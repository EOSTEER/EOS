"""Orientačná cena laserového rezania z geometrie a sadzieb (ADR-0036).

Čisté funkcie. V kóde nie sú žiadne technické ani obchodné hodnoty: rýchlosti rezu, časy,
sadzby, ceny a hustoty prichádzajú zo súboru sadzieb (laser_sadzby.schema.json) a každá
nesie zdrojovú klasifikáciu N/L/P/V. Hodnota bez zdroja sa nepoužije (EOS-000, ADR-0003).
Výsledok je návrh: pred ponukou ho skontroluje technológ.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

SCHEMA = json.loads(Path(__file__).with_name("laser_sadzby.schema.json").read_text(encoding="utf-8"))
FORMAT_VERSION = "0.1.0"

# Všeobecné sadzby: kľúč → (popis, jednotka, nápoveda). Iba texty pre UI, žiadne hodnoty.
GENERAL = {
    "machineRateEurPerMin": ("Sadzba stroja", "€/min", "Cena jednej minúty laseru vrátane energie, plynu, obsluhy a odpisov."),
    "rapidPerContourS": ("Presun a nábeh na kontúru", "s", "Čas rýchloposuvu hlavy medzi kontúrami a nábehu na rez, na jednu kontúru."),
    "handlingPerPieceMin": ("Manipulácia na kus", "min", "Vybratie dielu z tabule, odstránenie mikrospojov, uloženie."),
    "partGapMm": ("Medzera okolo dielu", "mm", "Pri spotrebe „obdĺžnik dielu“ sa k šírke aj výške pridá 2 × táto medzera."),
    "netAreaFactor": ("Koeficient odpadu", "×", "Pri spotrebe „netto plocha“ sa plocha dielu vynásobí týmto číslom (1,0 = bez odpadu)."),
    "bendEurPerBend": ("Cena ohybu", "€/ohyb", "Jeden ohyb na ohraňovacom lise na jednom kuse."),
    "bendSetupEur": ("Nastavenie ohraňovačky", "€/zákazka", "Pripočíta sa raz za zákazku, keď má diel aspoň jeden ohyb."),
    "jobSetupEur": ("Príprava zákazky", "€/zákazka", "Kontrola výkresu, programovanie, založenie tabule. Raz za zákazku."),
    "minimumOrderEur": ("Minimálna objednávka", "€", "Keď je súčet nižší, dopočíta sa doplatok do tejto sumy."),
    "markupPercent": ("Prirážka", "%", "Predaj = náklad × (1 + prirážka). Prirážka 25 % = marža 20 %."),
    "marginPercent": ("Cieľová marža", "%", "Predaj = náklad ÷ (1 − marža). Marža 25 % = prirážka 33,3 %."),
    "minFeatureMm": ("Najmenší rezateľný prvok", "mm", "Diera alebo výrez s menším rozmerom sa označí ako problém. Prázdne = nekontroluje sa."),
    "vatPercent": ("DPH", "%", "Iba na zobrazenie ceny s DPH. Bez nej stránka ukáže cenu bez DPH."),
}
COMMERCIAL = {"markup": "Prirážka na náklad", "margin": "Cieľová marža z predajnej ceny"}
MODES = {"internal": "Vlastná výroba (sadzby stroja)", "external": "Externý dodávateľ (jeho cena)"}
USAGE = {"bbox": "Obdĺžnik dielu + medzera", "net": "Netto plocha × koeficient odpadu"}
DEFAULT_USAGE = "net"  # spoločný dotazník, otázka 60: spotreba plechu = netto plocha × koeficient odpadu


def empty_rates() -> dict:
    return {"formatVersion": FORMAT_VERSION, "updated": None, "updatedBy": None, "machine": None,
            "general": {k: {"value": None, "source": None, "reference": None} for k in GENERAL}, "materials": []}


def format_errors(rates: Any) -> list[str]:
    validator = Draft202012Validator(SCHEMA, format_checker=FormatChecker())
    errors = [f"{'/'.join(map(str, e.path)) or '$'}: {e.message}" for e in validator.iter_errors(rates)]
    if not errors:
        ids = [m["id"] for m in rates["materials"]]
        if len(ids) != len(set(ids)):
            errors.append("materials: id materiálu sa opakuje")
        for m in rates["materials"]:
            th = [t["thicknessMm"] for t in m["thicknesses"]]
            if len(th) != len(set(th)):
                errors.append(f"materials/{m['id']}: hrúbka sa opakuje")
    return errors


def load_rates(path: Path) -> dict:
    """Načíta sadzby; keď súbor chýba, vráti prázdne sadzby. Neplatný súbor hodí ValueError."""
    if not path.is_file():
        return empty_rates()
    rates = json.loads(path.read_text(encoding="utf-8"))
    errors = format_errors(rates)
    if errors:
        raise ValueError("Súbor sadzieb nie je platný: " + "; ".join(errors[:5]))
    for k in GENERAL:
        rates["general"].setdefault(k, {"value": None, "source": None, "reference": None})
    return rates


def slug(name: str, taken: set[str]) -> str:
    """ID z názvu (malé písmená bez diakritiky), jedinečné voči `taken`."""
    base = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    base = re.sub(r"[^a-z0-9]+", "-", base).strip("-")[:32] or "material"
    out, i = base, 2
    while out in taken:
        out, i = f"{base}-{i}", i + 1
    return out


def save_stamp(rates: dict, who: str | None) -> dict:
    return {**rates, "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "updatedBy": who}


def save_rates(path: Path, rates: dict, who: str | None) -> dict:
    rates = save_stamp(rates, who)
    errors = format_errors(rates)
    if errors:
        raise ValueError("; ".join(errors[:5]))
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(rates, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
    return rates


def _sk(v: float, digits: int) -> str:
    return f"{v:.{digits}f}".replace(".", ",")


def _usable(v: dict | None) -> bool:
    return bool(v) and v.get("value") is not None and v.get("source") is not None


def _part_rects(geometry: dict) -> list[tuple[float, float]]:
    rects = geometry.get("partRects")
    if rects:
        return [tuple(r) for r in rects]
    return [(geometry["widthMm"], geometry["heightMm"])] * max(1, int(geometry.get("parts") or 1))


class _Values:
    """Zber použitých hodnôt so zdrojom; hodnota bez zdroja sa zapíše ako chýbajúca."""

    def __init__(self, rates: dict):
        self.general_rates, self.used, self.missing = rates["general"], [], []

    def need(self, label: str, unit: str, v: dict | None) -> float | None:
        if not _usable(v):
            self.missing.append(label)
            return None
        self.used.append({"label": label, "value": v["value"], "unit": unit, "source": v["source"],
                          "reference": v.get("reference")})
        return float(v["value"])

    def general(self, key: str) -> float | None:
        label, unit, _ = GENERAL[key]
        return self.need(label, unit, self.general_rates.get(key))

    def optional(self, key: str) -> float | None:
        return self.general(key) if _usable(self.general_rates.get(key)) else None


def _collect_rest(vals: "_Values", commercial: str) -> None:
    """Pri chýbajúcich hodnotách zapíše aj chýbajúce obchodné sadzby, aby ich používateľ videl naraz."""
    for key in ("markupPercent" if commercial == "markup" else "marginPercent", "jobSetupEur", "minimumOrderEur"):
        if not _usable(vals.general_rates.get(key)):
            vals.missing.append(GENERAL[key][0])


def _fail(missing: list[str], used: list | None = None) -> dict:
    return {"ok": False, "missing": missing, "used": used or [], "lines": []}


def _finish(vals: _Values, cost_lines: list[dict], once_lines: list[dict], quantity: int, commercial: str,
            extra: dict) -> dict:
    """Pripočíta prirážku alebo maržu k nákladom dielov, jednorazové položky a minimum."""
    if commercial not in COMMERCIAL:
        raise ValueError("commercial musí byť markup alebo margin")
    pct = vals.general("markupPercent" if commercial == "markup" else "marginPercent")
    setup, minimum = vals.general("jobSetupEur"), vals.general("minimumOrderEur")
    vat = vals.optional("vatPercent")
    if vals.missing:
        return _fail(vals.missing, vals.used)
    if commercial == "margin" and pct >= 100:
        return _fail(["Cieľová marža (musí byť menej ako 100 %)"], vals.used)
    cost = sum(x["eur"] for x in cost_lines)
    sell = cost * (1 + pct / 100) if commercial == "markup" else cost / (1 - pct / 100)
    label = f"Prirážka {_sk(pct, 1)} %" if commercial == "markup" else f"Marža {_sk(pct, 1)} %"
    detail = "náklad × prirážka" if commercial == "markup" else f"predaj = náklad ÷ (1 − {_sk(pct / 100, 3)})"
    lines = cost_lines + [{"key": "commercial", "label": label, "eur": sell - cost, "detail": detail}] + once_lines
    lines.append({"key": "setup", "label": "Príprava zákazky", "eur": setup, "detail": "raz za zákazku"})
    total = sum(x["eur"] for x in lines)
    if total < minimum:
        lines.append({"key": "minimum", "label": "Doplatok do minima", "eur": minimum - total,
                      "detail": "minimálna objednávka"})
        total = minimum
    return {"ok": True, "missing": [], "used": vals.used, "lines": lines, "costEur": cost, "commercial": commercial,
            "totalEur": total, "perPieceEur": total / quantity, "quantity": quantity, "vatPercent": vat,
            "setupEur": setup, "minimumEur": minimum,
            "totalWithVatEur": total * (1 + vat / 100) if vat is not None else None, **extra}


ONCE_KEYS = ("setup", "minimum")  # riadky, ktoré sa v zákazke počítajú raz, nie pri každom diele


def job_total(results: dict[str, dict | None]) -> dict:
    """Cena zákazky s viacerými dielmi: príprava a minimum raz za celú zákazku (spoločný dotazník, otázka 71).

    Každý diel prispeje svojou cenou bez prípravy a doplatku do minima. Pripočíta sa jedna príprava (najvyššia
    z profilov dielov) a ak je súčet pod minimom (najvyšším z profilov), jeden doplatok. Príprava a doplatok sa
    rozložia na diely podľa ich podielu na cene a tým do ceny za kus (otázka 61: príprava sa rozloží do kusov)."""
    ok = {pid: r for pid, r in results.items() if r and r.get("ok")}
    if not ok:
        return {"ok": False, "totalEur": 0.0, "parts": {}}
    var = {pid: sum(x["eur"] for x in r["lines"] if x["key"] not in ONCE_KEYS) for pid, r in ok.items()}
    setups = {r["setupEur"] for r in ok.values()}
    setup, minimum = max(setups), max(r["minimumEur"] for r in ok.values())
    subtotal = sum(var.values()) + setup
    surcharge = max(0.0, minimum - subtotal)
    once, base = setup + surcharge, sum(var.values())
    parts = {}
    for pid, r in ok.items():
        share = var[pid] / base if base > 0 else 1 / len(ok)
        total = var[pid] + once * share
        parts[pid] = {"totalEur": total, "perPieceEur": total / r["quantity"]}
    return {"ok": True, "setupEur": setup, "minimumEur": minimum, "surchargeEur": surcharge,
            "totalEur": subtotal + surcharge, "parts": parts, "setupsDiffer": len(setups) > 1}


def _check_inputs(quantity: int, bends: int, usage: str = "bbox") -> None:
    if quantity < 1 or bends < 0 or usage not in USAGE:
        raise ValueError("Počet kusov musí byť aspoň 1, ohyby nezáporné a spotreba bbox alebo net.")


def _bend_lines(vals: _Values, bends: int, quantity: int) -> tuple[list[dict], list[dict]]:
    if not bends:
        return [], []
    price, setup = vals.general("bendEurPerBend"), vals.general("bendSetupEur")
    if price is None or setup is None:
        return [], []
    return ([{"key": "bends", "label": "Ohyby", "eur": bends * price * quantity,
              "detail": f"{bends} ohyb/ks × {quantity} ks × cena ohybu"}],
            [{"key": "bendSetup", "label": "Nastavenie ohraňovačky", "eur": setup, "detail": "raz za zákazku"}])


def calculate(geometry: dict, rates: dict, material_id: str, thickness_mm: float, quantity: int,
              bends: int = 0, usage: str = "bbox", commercial: str = "markup") -> dict:
    """Cena pri vlastnej výrobe: čas stroja, plech a ohyby zo sadzieb profilu.

    geometry: cutLengthMm, pierces, netAreaMm2 a partRects (z DXF) alebo widthMm, heightMm, parts (ručne).
    Vráti ok=False a zoznam `missing`, keď chýba hodnota alebo jej zdroj.
    """
    _check_inputs(quantity, bends, usage)
    vals = _Values(rates)
    mat = next((m for m in rates["materials"] if m["id"] == material_id), None)
    if mat is None:
        return _fail(["materiál v sadzbách"])
    row = next((t for t in mat["thicknesses"] if t["thicknessMm"] == thickness_mm), None)
    if row is None:
        return _fail([f"hrúbka {thickness_mm:g} mm pre {mat['name']}"])
    th_label = f"{mat['name']} {thickness_mm:g} mm"
    src = {"source": row["source"], "reference": row.get("reference")}
    speed = vals.need(f"Rýchlosť rezu – {th_label}", "m/min", {"value": row["cutSpeedMPerMin"], **src})
    pierce = vals.need(f"Čas prepichu – {th_label}", "s", {"value": row["pierceS"], **src})
    density = vals.need(f"Hustota – {mat['name']}", "kg/m³", mat["densityKgM3"])
    price = vals.need(f"Cena plechu – {mat['name']}", "€/kg", mat["priceEurPerKg"])
    rate, rapid = vals.general("machineRateEurPerMin"), vals.general("rapidPerContourS")
    handling = vals.general("handlingPerPieceMin")
    gap = vals.general("partGapMm") if usage == "bbox" else None
    factor = vals.general("netAreaFactor") if usage == "net" else None
    bend_cost, bend_once = _bend_lines(vals, bends, quantity)
    if vals.missing:
        _collect_rest(vals, commercial)
        return _fail(vals.missing, vals.used)
    if speed <= 0:
        return _fail([f"Rýchlosť rezu – {th_label} (musí byť väčšia ako 0)"], vals.used)
    if usage == "net" and not geometry.get("netAreaMm2"):
        return _fail(["Netto plocha dielu (pri spotrebe „netto plocha“)"], vals.used)
    cut_min = geometry["cutLengthMm"] / 1000 / speed
    pierce_min = geometry["pierces"] * pierce / 60
    rapid_min = geometry["pierces"] * rapid / 60
    piece_min = cut_min + pierce_min + rapid_min + handling
    if usage == "bbox":
        area = sum((w + 2 * gap) * (h + 2 * gap) for w, h in _part_rects(geometry))
    else:
        area = geometry["netAreaMm2"] * factor
    kg = area * 1e-6 * thickness_mm * 1e-3 * density
    cost_lines = [
        {"key": "laser", "label": "Laser", "eur": piece_min * rate * quantity,
         "detail": f"{_sk(piece_min, 2)} min/ks × {quantity} ks × sadzba"},
        {"key": "material", "label": "Materiál", "eur": kg * price * quantity,
         "detail": f"{_sk(kg, 3)} kg/ks × {quantity} ks × €/kg"},
    ] + bend_cost
    return _finish(vals, cost_lines, bend_once, quantity, commercial, {
        "mode": "internal", "kgPerPiece": kg, "areaMm2PerPiece": area,
        "time": {"cutMin": cut_min, "pierceMin": pierce_min, "rapidMin": rapid_min, "handlingMin": handling,
                 "perPieceMin": piece_min, "totalMin": piece_min * quantity, "speedMPerMin": speed}})


def calculate_external(offer: dict, rates: dict, quantity: int, bends: int = 0, commercial: str = "markup") -> dict:
    """Cena pri výrobe u dodávateľa: jeho cena za kus a jednorazový poplatok + naše ohyby a príprava.

    offer: supplier, unitPriceEur, oneOffEur, source (N/L/P/V), reference (číslo ponuky dodávateľa).
    """
    _check_inputs(quantity, bends)
    vals = _Values(rates)
    name = offer.get("supplier") or "dodávateľ"
    src = {"source": offer.get("source"), "reference": offer.get("reference")}
    unit = vals.need(f"Cena za kus – {name}", "€/ks", {"value": offer.get("unitPriceEur"), **src})
    once = offer.get("oneOffEur")
    once = vals.need(f"Jednorazový poplatok – {name}", "€", {"value": once, **src}) if once is not None else 0.0
    bend_cost, bend_once = _bend_lines(vals, bends, quantity)
    if vals.missing:
        _collect_rest(vals, commercial)
        return _fail(vals.missing, vals.used)
    cost_lines = [{"key": "supplier", "label": f"Dodávateľ {name}", "eur": unit * quantity + once,
                   "detail": f"{_sk(unit, 2)} €/ks × {quantity} ks" + (f" + {_sk(once, 2)} € jednorazovo" if once else "")}]
    return _finish(vals, cost_lines + bend_cost, bend_once, quantity, commercial, {"mode": "external"})
