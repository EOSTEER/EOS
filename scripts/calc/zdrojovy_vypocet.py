"""Kalkulácia napojená na vzorce a parametre so zdrojom (ADR-0034).

Riadok materiálu alebo operácie môže mať ``vypocet`` (id vzorca a vstupy z výkresu). Hodnota
(kg, resp. čas na kus) sa potom počíta zo vzorca a aktuálnych parametrov. Ručná ``oprava`` s dôvodom
má prednosť pred vzorcom. Všetko sú čisté funkcie nad slovníkmi; čísla prichádzajú zo vstupu.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone

from . import kalkulacia as K
from . import parametre as PR
from . import vzorce as V

POLE = {"material": "kg", "operacie": "casNaKusMin"}  # ktoré pole riadku vzorec počíta


def _cas() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _riadky(k: dict):
    for cast in POLE:
        for r in k[cast]:
            yield cast, r


def _riadok(k: dict, cast: str, id_: str) -> dict:
    if cast not in POLE:
        raise KeyError(f"nepodporovaná časť {cast}")
    for r in k[cast]:
        if r["id"] == id_:
            return r
    raise KeyError(f"{cast}: neznáme id {id_}")


def volby(k: dict) -> dict[str, float]:
    """Hodnoty parametrov zvolené pre túto zákazku (otázka 50: predvolene kniha alebo norma, prax ako voľba)."""
    return {pid: v["hodnota"] for pid, v in (k.get("volbyParametrov") or {}).items()}


def hodnota_vzorca(r: dict, p: dict, prepisy: dict | None = None) -> float:
    """Hodnota riadku podľa vzorca (bez ohľadu na opravu). Vyhodí KeyError/ChybaVzorca pri chybe."""
    v = PR.vzorec(p, r["vypocet"]["vzorec"])
    out = V.vyhodnot(v["vyraz"], {**PR.hodnoty(p, prepisy), **r["vypocet"]["vstupy"]})
    return round(out * r["vypocet"].get("nasobok", 1), 4)


def prepocitaj(k: dict, p: dict, prepisy: dict | None = None, *, zapis: str | None = None) -> tuple[dict, list[str]]:
    """Prepočíta riadky so vzorcom. Riadky s opravou berú hodnotu opravy.

    ``zapis`` (napr. „parameter hustota_ocel“) zapíše zmenené hodnoty do histórie kalkulácie.
    Vráti novú kalkuláciu a zoznam riadkov, ktoré sa nepodarilo spočítať.
    """
    n = deepcopy(k)
    chyby = []
    prepisy = {**volby(k), **(prepisy or {})}
    for cast, r in _riadky(n):
        if not r.get("vypocet"):
            continue
        pole = POLE[cast]
        try:
            nova = r["oprava"]["hodnota"] if r.get("oprava") else hodnota_vzorca(r, p, prepisy)
        except (KeyError, V.ChybaVzorca) as e:
            chyby.append(f"{r.get('diel', '')} ({cast} {r['id']}): {e}")
            continue
        if nova != r[pole]:
            if zapis:
                n["zmeny"].append({"cas": _cas(), "pole": f"{cast}.{r['id']}.{pole}", "povodne": r[pole],
                                   "nove": nova})
            r[pole] = nova
    return n, chyby


def pouzite_vzorce(k: dict) -> set[str]:
    return {r["vypocet"]["vzorec"] for _, r in _riadky(k) if r.get("vypocet")}


def pouzite_parametre(k: dict, p: dict) -> list[str]:
    ids = {x["id"] for x in p["parametre"]}
    out: set[str] = set()
    for vid in pouzite_vzorce(k):
        try:
            out |= V.premenne(PR.vzorec(p, vid)["vyraz"]) & ids
        except (KeyError, V.ChybaVzorca):
            pass
    return sorted(out)


def rozpis(k: dict, p: dict) -> dict[str, dict]:
    """Ku každému riadku so vzorcom: vzorec, dosadené čísla, výsledok, zdroje, oprava a dôkaz.

    Kľúč je ``<časť>.<id>``. Riadky bez vzorca majú iba dôkaz, ak ho majú.
    """
    out = {}
    zvolene = k.get("volbyParametrov") or {}
    hod = PR.hodnoty(p, volby(k))
    for cast, r in _riadky(k):
        kluc = f"{cast}.{r['id']}"
        info = {"pole": POLE[cast], "oprava": r.get("oprava"), "dokaz": r.get("dokaz"), "vzorec": None}
        if r.get("vypocet"):
            vid = r["vypocet"]["vzorec"]
            try:
                v = PR.vzorec(p, vid)
                premenne = {**hod, **r["vypocet"]["vstupy"]}
                text, cisla = V.dosadene(v["vyraz"], premenne)
                hodnota = hodnota_vzorca(r, p, volby(k))
                parametre = [PR.parameter(p, x) for x in sorted(V.premenne(v["vyraz"]) & set(hod))]
                info["vzorec"] = {"id": vid, "nazov": v["nazov"], "text": text, "cisla": cisla, "hodnota": hodnota,
                                  "jednotka": v["jednotka"], "nasobok": r["vypocet"].get("nasobok", 1),
                                  "zdroj": v["zdroj"], "platnost": v.get("platnost"),
                                  "vstupy": [{"meno": m, "popis": v["vstupy"].get(m, ""), "hodnota": x}
                                             for m, x in r["vypocet"]["vstupy"].items()],
                                  "parametre": [{"id": x["id"], "nazov": x["nazov"], "jednotka": x["jednotka"],
                                                 "hodnota": zvolene.get(x["id"], x)["hodnota"],
                                                 "zdroj": zvolene.get(x["id"], x)["zdroj"],
                                                 "preZakazku": x["id"] in zvolene,
                                                 "navrh": x["id"] not in zvolene and PR.neoverena_hodnota(x)}
                                                for x in parametre]}
            except (KeyError, V.ChybaVzorca) as e:
                info["vzorec"] = {"id": vid, "chyba": str(e)}
        if info["vzorec"] or info["dokaz"]:
            out[kluc] = info
    return out


def scenare(k: dict, p: dict) -> list[dict]:
    """Pre každý použitý parameter s alternatívou: koľko by stála zákazka s každou hodnotou."""
    out = []
    zvolene = k.get("volbyParametrov") or {}
    zaklad = K.vypocitaj(prepocitaj(k, p)[0])["spolu"]
    for pid in pouzite_parametre(k, p):
        x = PR.parameter(p, pid)
        if not x["alternativy"]:
            continue
        platna = zvolene.get(pid, x)["hodnota"]
        moznosti = []
        for i, m in enumerate([x] + x["alternativy"]):
            spolu = K.vypocitaj(prepocitaj(k, p, {pid: m["hodnota"]})[0])["spolu"]
            moznosti.append({"index": i, "hodnota": m["hodnota"], "zdroj": m["zdroj"], "predvolena": i == 0,
                             "aktualna": m["hodnota"] == platna, "spolu": spolu, "rozdiel": round(spolu - zaklad, 2)})
        out.append({"id": pid, "nazov": x["nazov"], "jednotka": x["jednotka"], "moznosti": moznosti,
                    "preZakazku": zvolene.get(pid)})
    return out


def zvol_hodnotu(k: dict, p: dict, pid: str, index: int | None, *, dovod: str, kto: str) -> dict:
    """Otázka 50: kalkulant pri zákazke zvolí inú hodnotu parametra (napr. prax firmy namiesto knihy) s dôvodom.

    ``index`` 0 alebo ``None`` vráti predvolenú hodnotu firmy. Riadky so vzorcom sa hneď prepočítajú a zmena
    ide do histórie kalkulácie."""
    x = PR.parameter(p, pid)
    moznosti = [x] + x["alternativy"]
    n = deepcopy(k)
    volby_k = n.setdefault("volbyParametrov", {})
    povodne = volby_k.get(pid)
    if not index:
        volby_k.pop(pid, None)
    else:
        if not 0 < index < len(moznosti):
            raise KeyError("neznáma alternatíva")
        if not (kto or "").strip() or not (dovod or "").strip():
            raise ValueError("Voľba inej hodnoty pre zákazku potrebuje meno a dôvod.")
        volby_k[pid] = {"hodnota": moznosti[index]["hodnota"], "zdroj": moznosti[index]["zdroj"],
                        "dovod": dovod.strip()[:300], "kto": kto}
    nove = volby_k.get(pid)
    if not volby_k:
        n.pop("volbyParametrov")
    if nove != povodne:
        n["zmeny"].append({"cas": _cas(), "pole": f"volbyParametrov.{pid}", "povodne": povodne, "nove": nove})
    return prepocitaj(n, p, zapis=f"voľba {pid}")[0]


def oprav(k: dict, cast: str, id_: str, hodnota: float, *, dovod: str, kto: str) -> dict:
    """Ručná oprava hodnoty riadku s dôvodom. Vzorec ostáva, oprava má prednosť."""
    if not (dovod or "").strip():
        raise ValueError("Napíš dôvod opravy. Bez neho sa oprava neuloží.")
    if not (kto or "").strip():
        raise ValueError("Chýba, kto opravu robí.")
    if hodnota < 0:
        raise ValueError("Hodnota nesmie byť záporná.")
    n = deepcopy(k)
    r = _riadok(n, cast, id_)
    pole = POLE[cast]
    povodne = r[pole]
    r["oprava"] = {"hodnota": float(hodnota), "dovod": dovod.strip(), "kto": kto.strip(), "cas": _cas()}
    r[pole] = float(hodnota)
    n["zmeny"].append({"cas": _cas(), "pole": f"{cast}.{id_}.oprava", "povodne": povodne,
                       "nove": {"hodnota": float(hodnota), "dovod": dovod.strip(), "kto": kto.strip()}})
    return n


def zrus_opravu(k: dict, p: dict, cast: str, id_: str) -> dict:
    n = deepcopy(k)
    r = _riadok(n, cast, id_)
    if not r.get("oprava"):
        return n
    stara = r.pop("oprava")
    n["zmeny"].append({"cas": _cas(), "pole": f"{cast}.{id_}.oprava", "povodne": stara, "nove": None})
    if r.get("vypocet"):
        try:
            r[POLE[cast]] = hodnota_vzorca(r, p)
        except (KeyError, V.ChybaVzorca):
            pass  # hodnota ostane posledná známa; rozpis ukáže chybu vzorca
    return n


def zapis_skutocnost(k: dict, op_id: str, minut: float | None) -> dict:
    n = deepcopy(k)
    r = _riadok(n, "operacie", op_id)
    if minut is not None and minut < 0:
        raise ValueError("Čas nesmie byť záporný.")
    povodne = r.get("skutocnyCasNaKusMin")
    if povodne == minut:
        return n
    r["skutocnyCasNaKusMin"] = minut
    n["zmeny"].append({"cas": _cas(), "pole": f"operacie.{op_id}.skutocnyCasNaKusMin", "povodne": povodne, "nove": minut})
    return n


def presnost(kalkulacie: list[dict], p: dict) -> list[dict]:
    """Odhad oproti skutočnosti po vzorcoch. Odchýlka = (odhad − skutočnosť) / skutočnosť.

    Odhad je hodnota vzorca (bez opravy), aby bolo vidno, o koľko sa mýli samotný vzorec.
    Operácie bez vzorca sa zhrnú zvlášť.
    """
    skupiny: dict[str, list[dict]] = {}
    for k in kalkulacie:
        for r in k["operacie"]:
            skut = r.get("skutocnyCasNaKusMin")
            if not skut:
                continue
            if r.get("vypocet"):
                try:
                    odhad = hodnota_vzorca(r, p)
                except (KeyError, V.ChybaVzorca):
                    continue
                kluc = r["vypocet"]["vzorec"]
            else:
                odhad, kluc = r["casNaKusMin"], ""
            skupiny.setdefault(kluc, []).append({"jobRef": k["jobRef"], "diel": r["diel"], "proces": r["proces"],
                                                 "odhad": odhad, "skutocnost": skut,
                                                 "odchylka": (odhad - skut) / skut})
    out = []
    for kluc, polozky in sorted(skupiny.items()):
        n = len(polozky)
        nazov = "bez vzorca (ručný odhad)"
        if kluc:
            try:
                nazov = PR.vzorec(p, kluc)["nazov"]
            except KeyError:
                nazov = kluc
        out.append({"vzorec": kluc, "nazov": nazov, "pocet": n, "polozky": polozky,
                    "priemer": sum(x["odchylka"] for x in polozky) / n,
                    "priemerAbs": sum(abs(x["odchylka"]) for x in polozky) / n})
    return out


def navrhy_zmeny_vzorca(kalkulacie: list[dict], p: dict) -> list[dict]:
    """Vzorce, ktoré ľudia opravili aspoň ``prahNavrhuVzorca``-krát: EOS navrhne zmeniť vzorec, nie riadok."""
    prah = p["nastavenia"]["prahNavrhuVzorca"]
    opravy: dict[str, list[dict]] = {}
    for k in kalkulacie:
        for cast, r in _riadky(k):
            if r.get("vypocet") and r.get("oprava"):
                try:
                    zo_vzorca = hodnota_vzorca(r, p)
                except (KeyError, V.ChybaVzorca):
                    continue
                opravy.setdefault(r["vypocet"]["vzorec"], []).append({
                    "jobRef": k["jobRef"], "diel": r.get("diel"), "vzorec": zo_vzorca, "oprava": r["oprava"]["hodnota"],
                    "pomer": r["oprava"]["hodnota"] / zo_vzorca if zo_vzorca else None, "dovod": r["oprava"]["dovod"],
                    "kto": r["oprava"]["kto"]})
    out = []
    for vid, polozky in sorted(opravy.items()):
        if len(polozky) < prah:
            continue
        pomery = [x["pomer"] for x in polozky if x["pomer"]]
        try:
            nazov = PR.vzorec(p, vid)["nazov"]
        except KeyError:
            nazov = vid
        out.append({"vzorec": vid, "nazov": nazov, "pocet": len(polozky), "polozky": polozky,
                    "priemernyPomer": sum(pomery) / len(pomery) if pomery else None})
    return out


def pocet_oprav(kalkulacie: list[dict]) -> dict[str, int]:
    out: dict[str, int] = {}
    for k in kalkulacie:
        for _, r in _riadky(k):
            if r.get("vypocet") and r.get("oprava"):
                out[r["vypocet"]["vzorec"]] = out.get(r["vypocet"]["vzorec"], 0) + 1
    return out


def dopad(kalkulacie: list[dict], stare: dict, nove: dict) -> list[dict]:
    """Ako sa zmení cena každej zákazky, ak sa parametre zmenia zo ``stare`` na ``nove``."""
    out = []
    for k in kalkulacie:
        if not any(r.get("vypocet") for _, r in _riadky(k)):
            continue
        pred = K.vypocitaj(prepocitaj(k, stare)[0])["spolu"]
        po = K.vypocitaj(prepocitaj(k, nove)[0])["spolu"]
        if round(po - pred, 2):
            out.append({"jobRef": k["jobRef"], "nazov": k.get("nazov"), "pred": pred, "po": po,
                        "rozdiel": round(po - pred, 2)})
    return out
