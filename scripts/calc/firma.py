"""Nastavenia firmy (ADR-0042): identita a pravidlá firmy, ktorá EOS používa.

Súbor `intake/_eos/firma.json` je mimo gitu. Nie sú v ňom strojárske hodnoty (tie sú v Parametroch, ADR-0034),
iba údaje firmy, DPH, podmienky ponuky, stroje dielne, kooperácie, normy firmy a voliteľné moduly.
V kóde nie je žiadna sadzba DPH ani limit stroja: všetko zadáva firma.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

SCHEMA = json.loads((Path(__file__).with_name("firma.schema.json")).read_text(encoding="utf-8"))
UDAJE = {"nazov": "Názov firmy", "adresa": "Adresa", "ico": "IČO", "dic": "DIČ", "icDph": "IČ DPH",
         "registracia": "Zápis v registri", "banka": "Banka", "iban": "IBAN", "email": "E-mail",
         "telefon": "Telefón", "web": "Web"}
FORMY = {"papier": "na papieri", "pdf": "kúpené PDF", "kniha": "kniha"}

# Návrh podmienok ponuky podľa bežnej praxe (otázka 56). Je to návrh agenta bez čísel; firma ho upraví.
# {platnost} sa nahradí počtom dní z nastavení, ak je vyplnený.
NAVRH_PODMIENOK = (
    "Ponuka platí {platnost} od dátumu vystavenia.\n"
    "Ceny sú uvedené v EUR{dph}.\n"
    "Cena platí pre uvedené množstvo a podklady (výkresy, špecifikácia) zo dňa ponuky. Pri zmene množstva, "
    "výkresu, materiálu alebo požiadaviek si vyhradzujeme právo cenu a termín upraviť.\n"
    "Termín dodania plynie od potvrdenia objednávky a dodania kompletných podkladov.\n"
    "Doprava, balenie, atesty a skúšky nad rámec ponuky nie sú v cene, ak nie sú uvedené v položkách.\n"
    "Platobné podmienky podľa faktúry."
)


def _cas() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def prazdne(firma_id: str = "firma") -> dict:
    """Nastavenia pred prvým vyplnením. Modul Laser ostáva zapnutý, aby sa doterajšia práca nestratila."""
    return {"formatVersion": "0.1.0", "firmaId": firma_id, "udaje": {}, "logo": None,
            "dph": {"platca": None, "sadzbaPercent": None, "zdroj": None}, "platnostPonukyDni": None,
            "podmienkyPonuky": "", "kooperaciaVzdy": [], "zdrojeFirmy": [], "dielna": {"stroje": []},
            "moduly": {"laser": True}, "zmeny": []}


def chyby(firma: Any) -> list[str]:
    out = [f"{'/'.join(map(str, e.path)) or '$'}: {e.message}" for e in Draft202012Validator(SCHEMA).iter_errors(firma)]
    if not out and firma["dph"]["platca"] and (firma["dph"].get("sadzbaPercent") is None or not firma["dph"].get("zdroj")):
        out.append("Platca DPH potrebuje sadzbu aj zdroj (napr. zákon o DPH a jeho znenie).")
    return out


def nacitaj(cesta: Path) -> dict:
    if not cesta.exists():
        return prazdne()
    data = json.loads(cesta.read_text(encoding="utf-8"))
    if errs := chyby(data):
        raise ValueError(f"Nastavenia firmy majú chybný formát: {errs[0]}")
    return data


def uloz(cesta: Path, firma: dict, *, kto: str, cast: str) -> dict:
    """Uloží nastavenia s menom a časom zmeny. Pri chybe nič neprepíše."""
    nove = deepcopy(firma)
    nove["zmeny"] = (nove.get("zmeny") or []) + [{"cas": _cas(), "kto": kto[:200], "cast": cast[:100]}]
    if errs := chyby(nove):
        raise ValueError(errs[0])
    cesta.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=cesta.parent, prefix=".firma-", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(nove, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, cesta)
    return nove


def _norm(text: str) -> str:
    return re.sub(r"[\s:.-]+", "", (text or "").casefold())


def chyba_norma(citacia: str, firma: dict) -> bool:
    """Otázka 49: hodnota triedy N cituje normu, ktorú firma nemá v Nastaveniach → treba poznámku „potrebná norma“."""
    c = _norm(citacia)
    return not any(_norm(z["oznacenie"]) and _norm(z["oznacenie"]) in c for z in firma["zdrojeFirmy"])


def kooperacia(proces: str, firma: dict) -> str | None:
    """Otázka 39: ak firma dáva tento proces vždy do kooperácie, vráti položku zo zoznamu."""
    p = (proces or "").casefold()
    return next((k for k in firma["kooperaciaVzdy"] if k.casefold() in p), None)


def sucty(bez_dph: float, firma: dict) -> dict:
    """Súčty ponuky: bez DPH, DPH a s DPH podľa nastavenia firmy (otázky 55, 57)."""
    d = firma["dph"]
    if d["platca"] and d.get("sadzbaPercent") is not None:
        dph = round(bez_dph * d["sadzbaPercent"] / 100, 2)
        return {"bezDph": round(bez_dph, 2), "sadzba": d["sadzbaPercent"], "dph": dph, "sDph": round(bez_dph + dph, 2),
                "stav": "platca"}
    return {"bezDph": round(bez_dph, 2), "sadzba": None, "dph": None, "sDph": None,
            "stav": "neplatca" if d["platca"] is False else "nevyplnene"}


def navrh_podmienok(firma: dict) -> str:
    dni = firma.get("platnostPonukyDni")
    platnost = f"{dni} dní" if dni else "[doplň počet dní]"
    dph = {"platca": " bez DPH; DPH sa pripočíta podľa platných predpisov", "neplatca": "; nie sme platcami DPH",
           "nevyplnene": ""}[sucty(0, firma)["stav"]]
    return NAVRH_PODMIENOK.format(platnost=platnost, dph=dph)
