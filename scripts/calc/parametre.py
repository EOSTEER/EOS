"""Parametre a vzorce výpočtu so zdrojom a históriou (ADR-0034, MET-001).

Hodnoty (napr. hustota) a vzorce (napr. hmotnosť plechu) sú údaje v
``intake/_eos/parametre.json``, nie čísla v kóde. Každá zmena nesie kto, kedy a prečo.
Formát: ``parametre.schema.json`` (nástrojový formát, nie kontrakt EOS).
"""

from __future__ import annotations

import json
import os
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from . import vzorce as V

SCHEMA = json.loads(Path(__file__).with_name("parametre.schema.json").read_text(encoding="utf-8"))
# W = orientačná cena z webu s dátumom a odkazom (EOS-000 pravidlo 2, spoločný dotazník otázka 29).
TRIEDY = {"N": "norma", "L": "literatúra", "P": "prax firmy", "V": "overené na výrobe", "W": "web, orientačná cena"}
# Rozmery, ktoré vyťaženie výkresu vracia pre každý tvar polotovaru (vytazenie_vykresu.schema.json).
# Jakel má dve priradenia: za tepla (EN 10210-2, predvolene) a za studena (EN 10219-2); vyberá sa pri zákazke
# (spoločný dotazník, otázka 24). Vyťaženie výkresu vracia pre oba tvar rect_tube.
ROZMERY_TVARU = {"plate": ("t", "w", "l"), "round_bar": ("d", "l"), "round_tube": ("d", "t", "l"),
                 "rect_tube": ("a", "b", "t", "l"), "rect_tube_cold": ("a", "b", "t", "l")}
NAZVY_TVAROV = {"plate": "plech", "round_bar": "kruhová tyč", "round_tube": "kruhová rúra",
                "rect_tube": "jakel za tepla (EN 10210-2)", "rect_tube_cold": "jakel za studena (EN 10219-2)"}
JAKEL_NORMY = {"EN 10210-2": "rect_tube", "EN 10219-2": "rect_tube_cold"}
NAVRHY_SUBOR = Path(__file__).with_name("parametre_navrhy.json")


def navrhy() -> dict:
    """Hodnoty a vzorce so zdrojom pripravené na prevzatie (MET-001, odpovede Marca). Nič sa neprevezme samo."""
    return json.loads(NAVRHY_SUBOR.read_text(encoding="utf-8"))


def prevezmi_navrh(p: dict, id_: str, *, kto: str) -> dict:
    """Pridá návrh parametra alebo vzorca s jeho zdrojom; ak už existuje, nič nemení. Vzorec potrebuje svoje parametre."""
    n = navrhy()
    x = next((v for v in n["parametre"] + n["vzorce"] if v["id"] == id_), None)
    if x is None:
        raise KeyError(f"neznámy návrh {id_}")
    if any(y["id"] == id_ for y in p["parametre"] + p["vzorce"]):
        return p
    if x in n["parametre"]:
        return pridaj_parameter(p, id_=x["id"], nazov=x["nazov"], jednotka=x["jednotka"], hodnota=x["hodnota"],
                                zdroj=x["zdroj"], kto=kto)
    for pid in sorted(V.premenne(x["vyraz"]) - set(x["vstupy"]) - {y["id"] for y in p["parametre"]}):
        if any(y["id"] == pid for y in n["parametre"]):
            p = prevezmi_navrh(p, pid, kto=kto)  # vzorec si prevezme aj svoje navrhnuté parametre
    novy = pridaj_vzorec(p, id_=x["id"], nazov=x["nazov"], vyraz=x["vyraz"], jednotka=x["jednotka"], vstupy=x["vstupy"],
                         zdroj=x["zdroj"], kto=kto, platnost=x.get("platnost"))
    if x.get("overenie"):
        vzorec(novy, id_)["overenie"] = x["overenie"]
    return novy


def je_odhad(p: dict, vzorec_id: str) -> bool:
    """Vzorec bez záznamu o overení dáva odhad (otázka 23)."""
    try:
        return not (vzorec(p, vzorec_id).get("overenie") or "").strip()
    except KeyError:
        return True


def neoverena_hodnota(x: dict) -> bool:
    """Otázka 47: hodnota zo zdroja N alebo L ostáva návrhom, kým ju technológ alebo kalkulant neporovná so zdrojom."""
    return x["zdroj"]["trieda"] in ("N", "L") and not (x.get("overenie") or "").strip()


def nastav_overenie(p: dict, id_: str, overenie: str, *, kto: str, dovod: str) -> dict:
    """Zápis overenia vzorca (otázka 23) alebo hodnoty parametra (otázka 47)."""
    _over_dovod(kto, dovod)
    n = deepcopy(p)
    x = next((y for y in n["parametre"] if y["id"] == id_), None) or vzorec(n, id_)
    nove = overenie.strip()[:500] or None
    if nove != x.get("overenie"):
        x["historia"].append({"cas": _cas(), "kto": kto, "pole": "overenie", "povodne": x.get("overenie"), "nove": nove,
                              "dovod": dovod.strip()})
        x["overenie"] = nove
    return n


def _cas() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def prazdne() -> dict:
    return {"formatVersion": "0.1.0", "parametre": [], "vzorce": [], "nastavenia": {"prahNavrhuVzorca": 3}}


def chyby(p: Any) -> list[str]:
    """Chyby tvaru (schéma) aj významu: jedinečné id, vzorce používajú iba známe premenné."""
    out = [f"{'/'.join(map(str, e.path)) or '$'}: {e.message}"
           for e in Draft202012Validator(SCHEMA, format_checker=FormatChecker()).iter_errors(p)]
    if out:
        return out
    ids = [x["id"] for x in p["parametre"]] + [x["id"] for x in p["vzorce"]]
    out += [f"id {i} je použité viackrát" for i in sorted({i for i in ids if ids.count(i) > 1})]
    parametre = {x["id"] for x in p["parametre"]}
    for v in p["vzorce"]:
        kolizia = set(v["vstupy"]) & parametre
        if kolizia:
            out.append(f"vzorec {v['id']}: vstup {', '.join(sorted(kolizia))} má rovnaké meno ako parameter")
        try:
            nezname = V.premenne(v["vyraz"]) - set(v["vstupy"]) - parametre
        except V.ChybaVzorca as e:
            out.append(f"vzorec {v['id']}: {e}")
            continue
        if nezname:
            out.append(f"vzorec {v['id']}: neznáma premenná {', '.join(sorted(nezname))}")
    vzorce = {v["id"]: v for v in p["vzorce"]}
    for tvar, pr in (p.get("priradenia") or {}).items():
        v = vzorce.get(pr["vzorec"])
        if v is None:
            out.append(f"priradenie {tvar}: neznámy vzorec {pr['vzorec']}")
        elif set(pr["vstupy"]) != set(v["vstupy"]):
            out.append(f"priradenie {tvar}: vstupy {', '.join(sorted(pr['vstupy']))} nesedia so vzorcom "
                       f"{v['id']} ({', '.join(sorted(v['vstupy']))})")
        elif set(pr["vstupy"].values()) - set(ROZMERY_TVARU[tvar]):
            out.append(f"priradenie {tvar}: tvar {tvar} má iba rozmery {', '.join(ROZMERY_TVARU[tvar])}")
    return out


def nacitaj(cesta: Path) -> dict:
    if not Path(cesta).is_file():
        return prazdne()
    return json.loads(Path(cesta).read_text(encoding="utf-8"))


def uloz(cesta: Path, p: dict) -> None:
    c = chyby(p)
    if c:
        raise ValueError("; ".join(c[:5]))
    cesta = Path(cesta)
    cesta.parent.mkdir(parents=True, exist_ok=True)
    tmp = cesta.with_suffix(".tmp")
    tmp.write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, cesta)


def parameter(p: dict, id_: str) -> dict:
    for x in p["parametre"]:
        if x["id"] == id_:
            return x
    raise KeyError(f"neznámy parameter {id_}")


def vzorec(p: dict, id_: str) -> dict:
    for x in p["vzorce"]:
        if x["id"] == id_:
            return x
    raise KeyError(f"neznámy vzorec {id_}")


def hodnoty(p: dict, prepisy: dict[str, float] | None = None) -> dict[str, float]:
    """Aktuálne hodnoty parametrov; ``prepisy`` dočasne nahradí niektoré (scenár norma ↔ prax)."""
    return {**{x["id"]: x["hodnota"] for x in p["parametre"]}, **(prepisy or {})}


def _over_dovod(kto: str, dovod: str) -> None:
    if not (kto or "").strip():
        raise ValueError("Chýba, kto zmenu robí.")
    if not (dovod or "").strip():
        raise ValueError("Napíš dôvod zmeny. Bez neho sa zmena neuloží.")


def nastav(p: dict, id_: str, hodnota: float, *, kto: str, dovod: str, zdroj: dict | None = None) -> dict:
    """Nová hodnota parametra. So zdrojom sa zmení aj zdroj; bez neho ostáva pôvodný."""
    _over_dovod(kto, dovod)
    n = deepcopy(p)
    x = parameter(n, id_)
    povodne = {"hodnota": x["hodnota"], "zdroj": x["zdroj"]}
    x["hodnota"] = float(hodnota)
    if zdroj:
        x["zdroj"] = zdroj
    nove = {"hodnota": x["hodnota"], "zdroj": x["zdroj"]}
    if nove != povodne:
        x["historia"].append({"cas": _cas(), "kto": kto, "pole": "hodnota", "povodne": povodne,
                              "nove": nove, "dovod": dovod.strip()})
        x.pop("overenie", None)  # nová hodnota treba porovnať so zdrojom znova (otázka 47)
    return n


def pouzi_alternativu(p: dict, id_: str, index: int, *, kto: str, dovod: str) -> dict:
    """Prepne parameter na inú hodnotu so zdrojom (napr. norma → prax). Doterajšia ostane ako alternatíva."""
    _over_dovod(kto, dovod)
    n = deepcopy(p)
    x = parameter(n, id_)
    if not 0 <= index < len(x["alternativy"]):
        raise KeyError("neznáma alternatíva")
    zvolena = x["alternativy"].pop(index)
    x["alternativy"].insert(index, {"hodnota": x["hodnota"], "zdroj": x["zdroj"]})
    povodne = {"hodnota": x["hodnota"], "zdroj": x["zdroj"]}
    x["hodnota"], x["zdroj"] = zvolena["hodnota"], zvolena["zdroj"]
    x.pop("overenie", None)
    x["historia"].append({"cas": _cas(), "kto": kto, "pole": "hodnota", "povodne": povodne,
                          "nove": zvolena, "dovod": dovod.strip()})
    return n


def uprav_vzorec(p: dict, id_: str, vyraz: str, *, kto: str, dovod: str, zdroj: dict | None = None) -> dict:
    _over_dovod(kto, dovod)
    n = deepcopy(p)
    x = vzorec(n, id_)
    povodne = {"vyraz": x["vyraz"], "zdroj": x["zdroj"]}
    x["vyraz"] = vyraz.strip()
    if zdroj:
        x["zdroj"] = zdroj
    if {"vyraz": x["vyraz"], "zdroj": x["zdroj"]} != povodne:
        x["historia"].append({"cas": _cas(), "kto": kto, "pole": "vyraz", "povodne": povodne,
                              "nove": {"vyraz": x["vyraz"], "zdroj": x["zdroj"]}, "dovod": dovod.strip()})
    c = chyby(n)
    if c:
        raise ValueError("; ".join(c[:3]))
    return n


def pridaj_parameter(p: dict, *, id_: str, nazov: str, jednotka: str, hodnota: float, zdroj: dict, kto: str) -> dict:
    n = deepcopy(p)
    n["parametre"].append({"id": id_, "nazov": nazov, "jednotka": jednotka, "hodnota": float(hodnota),
                           "zdroj": zdroj, "alternativy": [], "historia": [
                               {"cas": _cas(), "kto": kto, "pole": "vznik", "povodne": None,
                                "nove": {"hodnota": float(hodnota), "zdroj": zdroj}, "dovod": "nový parameter"}]})
    c = chyby(n)
    if c:
        raise ValueError("; ".join(c[:3]))
    return n


def pridaj_alternativu(p: dict, id_: str, hodnota: float, zdroj: dict, *, kto: str) -> dict:
    n = deepcopy(p)
    x = parameter(n, id_)
    x["alternativy"].append({"hodnota": float(hodnota), "zdroj": zdroj})
    x["historia"].append({"cas": _cas(), "kto": kto, "pole": "alternativy", "povodne": None,
                          "nove": {"hodnota": float(hodnota), "zdroj": zdroj}, "dovod": "nová alternatívna hodnota"})
    c = chyby(n)
    if c:
        raise ValueError("; ".join(c[:3]))
    return n


def pridaj_vzorec(p: dict, *, id_: str, nazov: str, vyraz: str, jednotka: str, vstupy: dict[str, str],
                  zdroj: dict, kto: str, platnost: str | None = None) -> dict:
    n = deepcopy(p)
    n["vzorce"].append({"id": id_, "nazov": nazov, "vyraz": vyraz.strip(), "jednotka": jednotka, "vstupy": vstupy,
                        "platnost": platnost, "zdroj": zdroj, "historia": [
                            {"cas": _cas(), "kto": kto, "pole": "vznik", "povodne": None,
                             "nove": {"vyraz": vyraz.strip()}, "dovod": "nový vzorec"}]})
    c = chyby(n)
    if c:
        raise ValueError("; ".join(c[:3]))
    return n


def prirad(p: dict, tvar: str, vzorec_id: str, vstupy: dict[str, str], *, kto: str) -> dict:
    """Priradí tvaru polotovaru vzorec hmotnosti. ``vstupy``: premenná vzorca → rozmer z výkresu."""
    if tvar not in ROZMERY_TVARU:
        raise ValueError(f"neznámy tvar {tvar}")
    if not (kto or "").strip():
        raise ValueError("Chýba, kto priradenie mení.")
    n = deepcopy(p)
    n.setdefault("priradenia", {})[tvar] = {"vzorec": vzorec_id, "vstupy": dict(vstupy)}
    c = chyby(n)
    if c:
        raise ValueError("; ".join(c[:3]))
    return n
