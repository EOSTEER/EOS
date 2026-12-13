"""Návrh kalkulácie z vyťaženého výkresu (ADR-0034 krok 3).

Každý polotovar z vyťaženia sa stane riadkom materiálu so vzorcom podľa tvaru (``priradenia`` v
parametre.json), nakupovaný diel riadkom nákupu. Riadky nesú značku ``navrh`` (nepotvrdené), výrez výkresu
a výsledok kontroly. Pri ďalšom vyťažení sa nepotvrdené riadky nahradia, potvrdené ostávajú.
Čisté funkcie; žiadne technické ani cenové hodnoty v kóde: ceny ostávajú 0 a doplní ich človek.
"""

from __future__ import annotations

from copy import deepcopy

from . import kalkulacia as K
from . import parametre as PR
from . import zdrojovy_vypocet as Z

KONTROLA = {"error": "chyba", "question": "otazka"}

# Nálezy, pri ktorých sa návrh kalkulácie nepohne (spoločný dotazník, otázka 20: výkres odkazuje na CAD model,
# ktorý v zákazke nie je → zastaviť návrh a vypýtať model od zákazníka).
BLOKUJUCE_KODY = ("cad_chyba",)


class NavrhZastaveny(Exception):
    """Návrh kalkulácie sa nevytvorí, kým sa neodstránia blokujúce nálezy."""


def blokery(navrh: dict) -> list[dict]:
    return [n for n in navrh.get("findings", []) if n["code"] in BLOKUJUCE_KODY]


def _je_navrh(r: dict) -> bool:
    return bool(r.get("navrh")) and not r["navrh"]["potvrdene"]


def _nalezy(navrh: dict) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for n in navrh["findings"]:
        if n.get("itemId") and n["severity"] != "info":
            out.setdefault(n["itemId"], []).append(n)
    return out


def _znacka(it: dict, nalezy: list[dict]) -> dict:
    kontrola = "chyba" if any(n["severity"] == "error" for n in nalezy) else (
        "otazka" if nalezy else "sedi")
    return {"zdroj": "vytazenie", "polozka": it["id"], "potvrdene": False, "kontrola": kontrola,
            "nalezy": [n["text"] for n in nalezy]}


def _diel(it: dict) -> str:
    casti = [it.get("assembly") or "", f"poz {it['position']}" if it.get("position") else ""]
    return " ".join(c for c in casti if c).strip() or it["id"]


def _pocet(it: dict, mnozstvo: float) -> float:
    """Kusov na zákazku (spoločný dotazník, otázka 18): kusy dielu v rozpiske × počet zostáv (dielov) z výkresu.
    Ak výkres počet neuvádza, berie sa množstvo zákazky z podkladov alebo zadané ručne."""
    zostav = it["quantityTotal"] if it.get("quantityTotal") is not None else mnozstvo
    return round((it.get("quantity") or 0) * zostav, 4)


def navrhni(k: dict | None, navrh: dict, p: dict, *, job_ref: str, nazov: str | None) -> tuple[dict, list[str]]:
    """Vráti kalkuláciu s návrhovými riadkami z vyťaženia a zoznam riadkov, ktoré sa nedali spočítať.
    Pri blokujúcom náleze (chýba CAD model) vyhodí ``NavrhZastaveny`` a kalkuláciu nemení."""
    if zastavenie := blokery(navrh):
        raise NavrhZastaveny(" ".join(n["text"] for n in zastavenie))
    hodnoty = PR.hodnoty(p)
    if k is None:
        mnozstvo = navrh["orderQuantity"]["value"] or 1
        k = K.prazdna(job_ref, nazov=nazov, mnozstvo=mnozstvo, praca_eur_h=hodnoty.get("sadzba_prace", 0))
        if navrh["orderQuantity"]["value"] is None:
            k["upozornenia"].append({"kod": "mnozstvo_z_navrhu", "text": "Množstvo zákazky nie je v podkladoch; "
                                     "návrh počíta s 1 ks. Oprav množstvo v kalkulácii.", "bunka": None, "dopadEur": None})
        if "sadzba_prace" not in hodnoty:
            k["upozornenia"].append({"kod": "sadzba_chyba", "text": "Sadzba práce nie je v parametroch (sadzba_prace); "
                                     "doplň ju v kalkulácii.", "bunka": None, "dopadEur": None})
    else:
        k = deepcopy(k)
    for cast in ("material", "nakup"):
        k[cast] = [r for r in k[cast] if not _je_navrh(r)]
    hotove = {r["navrh"]["polozka"] for cast in ("material", "nakup") for r in k[cast] if r.get("navrh")}
    nalezy = _nalezy(navrh)
    priradenia = p.get("priradenia") or {}
    for it in navrh["items"]:
        if it["id"] in hotove or it["kind"] in ("subassembly",):
            continue
        znacka = _znacka(it, nalezy.get(it["id"], []))
        pocet = _pocet(it, k["mnozstvo"])
        if it["kind"] == "purchased" or (it["kind"] == "finished_part" and not it.get("stock")):
            k = K.pridaj(k, "nakup", {"nazov": f"{_diel(it)} · {it.get('name') or 'diel'}", "eurZaKs": 0,
                                      "kusov": pocet or 1, "zapocitat": True, "navrh": znacka})
            continue
        st = it.get("stock") or {}
        riadok = {"diel": _diel(it), "polotovar": st.get("designation"), "material": it.get("grade"),
                  "kg": 0, "eurZaKg": 0, "navrh": znacka}
        tvar = st.get("shape")
        if tvar == "rect_tube":  # jakel za tepla alebo za studena podľa zákazky (otázka 24)
            tvar = PR.JAKEL_NORMY[k.get("jakelNorma") or "EN 10210-2"]
        pr = priradenia.get(tvar)
        if pr and all(r in st.get("dims", {}) for r in pr["vstupy"].values()):
            riadok["vypocet"] = {"vzorec": pr["vzorec"], "vstupy": {m: st["dims"][r] for m, r in pr["vstupy"].items()},
                                 "nasobok": pocet}
            if tvar in ("rect_tube", "rect_tube_cold") and PR.je_odhad(p, pr["vzorec"]):
                # Kým vzorec nie je overený proti tabuľke normy, hmotnosť jaklu je odhad (otázka 23).
                riadok["navrh"]["nalezy"].append(f"Hmotnosť jaklu je odhad ({PR.NAZVY_TVAROV[tvar]}): vzorec ešte nie je "
                                                 "overený proti tabuľke hmotností normy.")
                if riadok["navrh"]["kontrola"] == "sedi":
                    riadok["navrh"]["kontrola"] = "otazka"
        else:
            dovod = (f"Pre tvar {PR.NAZVY_TVAROV.get(tvar, tvar or '?')} nie je priradený vzorec."
                     if not pr else "Vyťaženie nevrátilo všetky rozmery pre vzorec.")
            riadok["navrh"]["nalezy"].append(dovod)
            if riadok["navrh"]["kontrola"] == "sedi":
                riadok["navrh"]["kontrola"] = "otazka"
        if it.get("crop"):
            riadok["dokaz"] = {"subor": it["crop"], "vykres": it["file"], "strana": it["page"],
                               "miesto": it["location"]["description"], "kontrola": riadok["navrh"]["kontrola"],
                               "text": " ".join(riadok["navrh"]["nalezy"]) or None}
        k = K.pridaj(k, "material", riadok)
    return Z.prepocitaj(k, p)


def potvrd(k: dict, cast: str, id_: str) -> dict:
    n = deepcopy(k)
    r = next((x for x in n[cast] if x["id"] == id_), None) if cast in ("material", "nakup") else None
    if r is None or not r.get("navrh"):
        raise KeyError(f"{cast}: neznámy návrhový riadok {id_}")
    r["navrh"]["potvrdene"] = True
    n["zmeny"].append({"cas": K._cas(), "pole": f"{cast}.{id_}.navrh", "povodne": "návrh AI", "nove": "potvrdené"})
    return n


def potvrd_bez_nalezov(k: dict) -> tuple[dict, int]:
    """Potvrdí všetky návrhové riadky, pri ktorých kontrola sedí. Vráti počet potvrdených."""
    n, pocet = k, 0
    for cast in ("material", "nakup"):
        for r in k[cast]:
            if _je_navrh(r) and r["navrh"]["kontrola"] == "sedi":
                n = potvrd(n, cast, r["id"])
                pocet += 1
    return n, pocet


def pocet_navrhov(k: dict | None) -> dict[str, int]:
    out = {"sedi": 0, "otazka": 0, "chyba": 0}
    for cast in ("material", "nakup"):
        for r in (k or {}).get(cast, []):
            if _je_navrh(r):
                out[r["navrh"]["kontrola"]] += 1
    return out
