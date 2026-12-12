"""Kontroly vyťaženia výkresu v kóde, bez AI (ADR-0034 krok 2).

Vstup je návrh podľa ``scripts/ai/vytazenie_vykresu.schema.json`` a zoznam súborov zákazky z manifestu.
Výstup sú nálezy: ``error`` (nesmie ísť ďalej bez opravy), ``question`` (treba sa opýtať), ``info``.
Kontrola je nezávislá od AI, ktorá údaje čítala: porovnáva údaje medzi sebou a s podkladmi.
Neobsahuje technické hodnoty, iba porovnáva čísla z výkresu.
"""

from __future__ import annotations

import re
from collections import defaultdict

# Označenia polotovarov, ako ich píšu slovenské a české rozpisky. Neznáme označenie nie je chyba, iba otázka.
# Skratky PL a KR potvrdil Marco; TRKR a TROBD nie sú pevné, ale na výkresoch zákazníkov sa vyskytujú
# (spoločný dotazník, otázka 17). Normové značky prierezu podľa ČSN EN ISO 5261 (Leinveber, Vávra: Strojnické
# tabulky, Albra 2003, s. 135–137): značka, povinné rozmery, za pomlčkou dĺžka. Plochá tyč ▬ b × h je šírka × hrúbka.
_CISLO = r"(\d+(?:[.,]\d+)?)"
_X = r"\s*[x×]\s*"
_POMLCKA = r"\s*[-–]\s*"
OZNACENIA = [
    ("round_tube", re.compile(rf"^[Øø⌀]\s*{_CISLO}{_X}{_CISLO}{_POMLCKA}{_CISLO}$"), ("d", "t", "l")),
    ("round_bar", re.compile(rf"^[Øø⌀]\s*{_CISLO}{_POMLCKA}{_CISLO}$"), ("d", "l")),
    ("rect_tube", re.compile(rf"^▬\s*{_CISLO}{_X}{_CISLO}{_X}{_CISLO}{_POMLCKA}{_CISLO}$"), ("a", "b", "t", "l")),
    ("plate", re.compile(rf"^▬\s*{_CISLO}{_X}{_CISLO}{_POMLCKA}{_CISLO}$"), ("w", "t", "l")),
    ("rect_tube", re.compile(rf"^□\s*(?P<a>{_CISLO[1:-1]}){_X}(?P<t>{_CISLO[1:-1]}){_POMLCKA}(?P<l>{_CISLO[1:-1]})$"), "square"),
    ("plate", re.compile(rf"^(?:PL|P|FL|PLO)\s*{_CISLO}\s*[x×]\s*{_CISLO}\s*[x×]\s*{_CISLO}$", re.I), ("t", "w", "l")),
    ("round_tube", re.compile(rf"^(?:TRKR|TR|RÚRA|RURA)\s*[Øø]?\s*{_CISLO}\s*[x×]\s*{_CISLO}\s*[-–]\s*{_CISLO}$", re.I), ("d", "t", "l")),
    ("rect_tube", re.compile(rf"^(?:TROBD|TRJ|JAKEL)\s*{_CISLO}\s*[x×]\s*{_CISLO}\s*[x×]\s*{_CISLO}\s*[-–]\s*{_CISLO}$", re.I), ("a", "b", "t", "l")),
    ("round_bar", re.compile(rf"^(?:KR|KR\.|TYČ|TYC)\s*[Øø]?\s*{_CISLO}\s*[x×-]\s*{_CISLO}$", re.I), ("d", "l")),
]
POVINNE_ROZMERY = {"plate": {"t", "w", "l"}, "round_bar": {"d", "l"}, "round_tube": {"d", "t", "l"},
                   "rect_tube": {"a", "b", "t", "l"}}


def precitaj_oznacenie(oznacenie: str) -> tuple[str, dict[str, float]] | None:
    """``PL 25x465x510`` → (``plate``, {t: 25, w: 465, l: 510}); ``▬ 50 × 10 – 100`` → (``plate``, {w: 50, t: 10, l: 100}).
    Neznámy tvar (aj □ tyč a ⬡, ktoré EOS zatiaľ nepočíta) → None, teda otázka."""
    text = " ".join((oznacenie or "").split())
    for tvar, vzor, mena in OZNACENIA:
        m = vzor.match(text)
        if not m:
            continue
        if mena == "square":  # □ b × t – l: štvorcová rúra, strany a = b
            a, t, l = (float(m.group(k).replace(",", ".")) for k in ("a", "t", "l"))
            return tvar, {"a": a, "b": a, "t": t, "l": l}
        return tvar, {k: float(v.replace(",", ".")) for k, v in zip(mena, m.groups())}
    return None


def _n(code: str, severity: str, text: str, item: dict | None = None, file: str | None = None) -> dict:
    return {"code": code, "severity": severity, "text": text, "itemId": item["id"] if item else None,
            "file": file if file is not None else (item["file"] if item else None)}


def _ref(it: dict) -> str:
    casti = [it.get("assembly"), f"poz. {it['position']}" if it.get("position") else None,
             it["stock"]["designation"] if it.get("stock") else it.get("name")]
    return " · ".join(c for c in casti if c)


def _cislo(v: float) -> str:
    return f"{v:g}".replace(".", ",")


def skontroluj_polozku(it: dict) -> list[dict]:
    out = []
    ref = _ref(it)
    if it["confidence"] != "high":
        out.append(_n("istota_citania", "question", f"{ref}: AI číta s istotou „{it['confidence']}“"
                      + (f" ({it['confidenceReason']})" if it.get("confidenceReason") else "") + ".", it))
    if it["kind"] != "stock":
        if it["kind"] == "purchased" and not it.get("name"):
            out.append(_n("nakup_bez_nazvu", "question", f"{ref}: nakupovaný diel bez názvu alebo normy.", it))
        return out
    if it.get("quantity") is None:
        out.append(_n("pocet_chyba", "question", f"{ref}: počet kusov nie je na výkrese.", it))
    if not (it.get("grade") or "").strip():
        out.append(_n("akost_chyba", "error", f"{ref}: chýba akosť materiálu.", it))
    st = it.get("stock")
    if not st:
        out.append(_n("polotovar_chyba", "error", f"{ref}: polotovar nie je uvedený. Prídavok a rozmer určí Marco.", it))
        return out
    precitane = precitaj_oznacenie(st["designation"])
    if precitane is None:
        out.append(_n("polotovar_neznamy", "question",
                      f"{ref}: označenie „{st['designation']}“ program nepozná; rozmery skontroluj ručne.", it))
    else:
        tvar, rozmery = precitane
        if tvar != st["shape"] or any(abs(rozmery[k] - st["dims"].get(k, -1)) > 1e-9 for k in rozmery):
            out.append(_n("polotovar_nesedi", "error",
                          f"{ref}: rozmery od AI {st['dims']} nesedia s označením „{st['designation']}“.", it))
    chyba_rozmer = POVINNE_ROZMERY.get(st["shape"], set()) - set(st["dims"])
    if chyba_rozmer:
        out.append(_n("rozmer_chyba", "error", f"{ref}: chýba rozmer {', '.join(sorted(chyba_rozmer))}.", it))
    rozmery_polotovaru = sorted(st["dims"].values())
    for k in it.get("stockDimsOnView") or []:
        if any(abs(k - r) < 1e-9 for r in rozmery_polotovaru):
            continue
        vacsie = [r for r in rozmery_polotovaru if r > k]
        if vacsie:
            # Či je to prídavok alebo zle prečítaná kóta, program nevie bez pravidla o prídavku (rozhoduje Marco).
            out.append(_n("kota_mensia", "question",
                          f"{ref}: kóta {_cislo(k)} je menšia než rozmer polotovaru {_cislo(min(vacsie))}. "
                          "Ak je to hotový rozmer, je to prídavok na obrábanie; inak skontroluj čítanie.", it))
        else:
            out.append(_n("kota_nesedi", "question",
                          f"{ref}: kóta {_cislo(k)} na pohľade je väčšia než polotovar {st['designation']}.", it))
    if it.get("stockDimsOnView") and not any(n["code"] in ("kota_nesedi", "kota_mensia") for n in out):
        out.append(_n("kota_sedi", "info", f"{ref}: kóty {', '.join(map(_cislo, it['stockDimsOnView']))} sedia s rozpiskou.", it))
    hotove = sorted(it.get("finishedDims") or [], reverse=True)
    if hotove:
        polotovar = sorted(rozmery_polotovaru, reverse=True)[:len(hotove)]
        if len(polotovar) < len(hotove) or any(h > p + 1e-9 for h, p in zip(hotove, polotovar)):
            out.append(_n("pridavok_zaporny", "error",
                          f"{ref}: hotový rozmer {', '.join(map(_cislo, hotove))} je väčší než polotovar.", it))
        else:
            out.append(_n("pridavok", "info", f"{ref}: polotovar je väčší než hotový diel; prídavok potvrdí Marco.", it))
    return out


def skontroluj_listy(drawings: list[dict]) -> list[dict]:
    """Chýbajúce listy výkresu: medzery v číslovaní a listy za posledným známym."""
    out = []
    podla_cisla: dict[str, list[dict]] = defaultdict(list)
    for d in drawings:
        if d.get("drawingNumber") and d.get("sheet"):
            podla_cisla[d["drawingNumber"]].append(d)
    for cislo, listy in sorted(podla_cisla.items()):
        mame = sorted({d["sheet"] for d in listy})
        celkom = max([d["sheetsTotal"] for d in listy if d.get("sheetsTotal")] or [max(mame)])
        chyba = [x for x in range(1, celkom + 1) if x not in mame]
        if chyba:
            out.append(_n("listy_chybaju", "error",
                          f"Výkres {cislo}: v podkladoch sú listy {', '.join(map(str, mame))}, chýbajú {', '.join(map(str, chyba))}"
                          + ("" if any(d.get("sheetsTotal") for d in listy) else " (celkový počet listov nie je uvedený)") + "."))
    return out


def _pozicia_v_nazve(assembly: str | None) -> str | None:
    m = re.search(r"\((\d+)\)\s*$", assembly or "")
    return m.group(1) if m else None


def skontroluj_pocty(items: list[dict]) -> list[dict]:
    """Krížová kontrola: celkový počet podzostavy na jej liste ↔ počty, ktoré od nej žiadajú nadradené zostavy."""
    out = []
    celkom: dict[str, tuple[float, dict]] = {}
    for it in items:
        poz = _pozicia_v_nazve(it.get("assembly"))
        if poz and it.get("quantityTotal") is not None:
            celkom.setdefault(poz, (it["quantityTotal"], it))
    pouzitie: dict[str, list[dict]] = defaultdict(list)
    for it in items:
        if it["kind"] == "subassembly" and it.get("position") and it.get("quantity"):
            pouzitie[it["position"]].append(it)
    for poz, odkazy in sorted(pouzitie.items()):
        if poz not in celkom:
            continue
        n, diel = celkom[poz]
        rodicia = [o for o in odkazy]
        if len(rodicia) == 1 and n % rodicia[0]["quantity"]:
            out.append(_n("pocty_nesedia", "question",
                          f"{diel['assembly']}: list uvádza {_cislo(n)} ks, {rodicia[0]['assembly']} potrebuje "
                          f"{_cislo(rodicia[0]['quantity'])} ks na zostavu. {_cislo(n)} sa nedá rozdeliť bezo zvyšku; "
                          "diel sa asi používa aj inde alebo je počet chybný.", diel))
        else:
            popis = ", ".join(f"{o['assembly']} {_cislo(o['quantity'])} ks" for o in rodicia)
            out.append(_n("pocty_info", "info", f"{diel['assembly']}: list uvádza {_cislo(n)} ks; použitie: {popis}.", diel))
    return out


def skontroluj_podklady(navrh: dict, subory: list[dict]) -> list[dict]:
    """Odkazy na CAD a prílohy, ktoré v zákazke nie sú, a chýbajúce množstvo zákazky."""
    out = []
    kategorie = {s.get("category") for s in subory}
    for d in navrh["drawings"]:
        for r in d.get("references") or []:
            if r["kind"] == "cad" and "model" not in kategorie:
                out.append(_n("cad_chyba", "error",
                              f"{d['file']}: výkres odkazuje na CAD model („{r['text']}“), v zákazke žiadny model nie je.",
                              file=d["file"]))
            if r["kind"] == "attachment":
                out.append(_n("priloha_overit", "question", f"{d['file']}: výkres odkazuje na prílohu „{r['text']}“; over, či je v zákazke.",
                              file=d["file"]))
    # Počet kusov berie EOS najprv z výkresu (číslo pri pečiatke), potom z dopytu, inak ho zadá človek (otázka 18).
    mnozstvo = navrh["orderQuantity"]["value"]
    pocitane = [it for it in navrh["items"] if it["kind"] in ("stock", "purchased", "finished_part")]
    bez_vykresu = [it for it in pocitane if it.get("quantityTotal") is None]
    if mnozstvo is None and (bez_vykresu or not pocitane):
        out.append(_n("mnozstvo_chyba", "error", "Počet kusov nie je na výkrese ani v podkladoch. Zadaj ho ručne v kalkulácii."))
    if mnozstvo is not None:
        rozne = sorted({it["quantityTotal"] for it in pocitane if it.get("quantityTotal") is not None and it["quantityTotal"] != mnozstvo})
        if rozne:
            out.append(_n("pocet_rozpor", "question",
                          f"Výkres uvádza {', '.join(map(_cislo, rozne))} ks, podklady ({navrh['orderQuantity']['source'] or 'bez miesta'}) "
                          f"{_cislo(mnozstvo)} ks. EOS počíta podľa výkresu; ktorý počet platí?"))
    if not navrh["items"]:
        out.append(_n("ziadne_polozky", "error", "Z výkresov sa nepodarilo vyťažiť žiadnu položku."))
    return out


CASOVE_FAKTORY = {"roughness": "drsnosť povrchu", "heat_treatment": "tepelné spracovanie",
                  "hard_material": "ťažko obrobiteľný materiál", "deep_drilling": "hlboké vŕtanie", "thin_walls": "tenké steny"}


def skontroluj_casove_faktory(drawings: list[dict]) -> list[dict]:
    """Upozornenia na to, čo môže predĺžiť čas (spoločný dotazník, otázka 21). Čas neupravujú, rozhodne človek."""
    out = []
    for d in drawings:
        faktory = list(d.get("timeFactors") or [])
        if d.get("heatTreatment") and not any(f["kind"] == "heat_treatment" for f in faktory):
            faktory.append({"kind": "heat_treatment", "text": d["heatTreatment"]})
        for f in faktory:
            out.append(_n("cas_faktor", "question", f"{d['file']}, str. {d['page']}: {CASOVE_FAKTORY[f['kind']]} („{f['text']}“) "
                          "môže predĺžiť čas výroby; skontroluj čas operácií.", file=d["file"]))
    return out


PORADIE = {"error": 0, "question": 1, "info": 2}


def skontroluj(navrh: dict, subory: list[dict]) -> list[dict]:
    """Všetky kontroly. Nálezy zoradené: chyby, otázky, informácie."""
    out = (skontroluj_podklady(navrh, subory) + skontroluj_listy(navrh["drawings"]) + skontroluj_pocty(navrh["items"])
           + skontroluj_casove_faktory(navrh["drawings"]))
    for it in navrh["items"]:
        out += skontroluj_polozku(it)
    return sorted(out, key=lambda n: PORADIE[n["severity"]])
