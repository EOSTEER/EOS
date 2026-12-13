"""Diely laseru na zákazke: revízie výkresov, stavy, ručné zmeny s dôvodom, schválenie (ADR-0037).

Nástrojový formát laser_job.schema.json v intake/_eos/laser/zakazky/<JOB>.json mimo gitu.
Každý údaj dielu nesie pôvod, istotu a stav overenia. Chýbajúci údaj ostane prázdny,
nikdy sa nedoplní odhadom. Originál výkresu je v priečinku zákazky a nemení sa.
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

from jsonschema import Draft202012Validator, FormatChecker

from . import laser as L

SCHEMA = json.loads(Path(__file__).with_name("laser_job.schema.json").read_text(encoding="utf-8"))
FORMAT_VERSION = "0.1.0"
JOB_RE = re.compile(r"^JOB-[0-9]{4}-[0-9]{4}$")

# Stavy zo zadania EOS Laser. Hodnota: (popis, nápoveda, farba štítka).
STATUS = {
    "pending-analysis": ("Čaká na analýzu", "Diel nemá výkres DXF, ktorý by sa dal analyzovať.", ""),
    "analysed": ("Analýza hotová", "Doplňte druh dielu, materiál, hrúbku a počet kusov.", "blue"),
    "manual-cad-required": ("Treba pripraviť v CAD", "Z podkladov sa nedá spoľahlivo získať rezná geometria.", "warn"),
    "validation-failed": ("Kontrola zlyhala", "Geometria má chybu (otvorená kontúra, prienik, duplicita…). Oprava v CAD a nová revízia.", "bad"),
    "awaiting-approval": ("Čaká na schválenie", "Údaje sú úplné. Technológ skontroluje geometriu a cenu.", "warn"),
    "approved": ("Schválené pre výrobu", "Technológ schválil túto revíziu a cenu.", "ok"),
    "exported": ("Exportované", "Diel je vo výrobnom balíku.", "ok"),
}
CLASSIFICATION = {
    "flat": "Plochý diel (iba rez)", "bent": "Ohýbaný plechový diel", "welded": "Zváraný celok",
    "machined": "Obrábaný diel", "unsuitable": "Nevhodný na laser", "unknown": "Neurčené",
}
# Údaje dielu: kľúč → (popis, jednotka, typ). Typ určuje prevod z formulára.
VALUES = {
    "name": ("Názov dielu", "", "text"),
    "classification": ("Druh dielu", "", "classification"),
    "material": ("Materiál", "", "text"),
    "thicknessMm": ("Hrúbka", "mm", "number"),
    "quantity": ("Počet kusov", "ks", "int"),
    "bends": ("Ohyby na kus", "ks", "int"),
    "cutLengthMm": ("Dĺžka rezu", "mm", "number"),
    "pierces": ("Prepichy", "ks", "int"),
    "netAreaMm2": ("Netto plocha", "mm²", "number"),
    "widthMm": ("Šírka", "mm", "number"),
    "heightMm": ("Výška", "mm", "number"),
    "parts": ("Dielov vo výkrese", "ks", "int"),
}
REQUIRED = ("classification", "material", "thicknessMm", "quantity")
GEOMETRY_KEYS = ("cutLengthMm", "pierces", "netAreaMm2", "widthMm", "heightMm", "parts")


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def extracted(value: Any = None, unit: str = "", origin: str | None = None, origin_ref: str | None = None,
              confidence: str | None = None, validation: str = "unverified") -> dict:
    return {"value": value, "unit": unit, "origin": origin, "originRef": origin_ref,
            "confidence": confidence, "validation": validation}


def new_job(job_ref: str) -> dict:
    return {"formatVersion": FORMAT_VERSION, "jobRef": job_ref, "parts": [], "packages": [],
            "supplierRequests": [], "history": []}


def format_errors(job: Any) -> list[str]:
    validator = Draft202012Validator(SCHEMA, format_checker=FormatChecker())
    return [f"{'/'.join(map(str, e.path)) or '$'}: {e.message}" for e in validator.iter_errors(job)]


class LaserJobs:
    """Súbory dielov laseru po zákazkách."""

    def __init__(self, laser_dir: Path):
        self.root = laser_dir / "zakazky"

    def path(self, job_ref: str) -> Path:
        if not JOB_RE.fullmatch(job_ref):
            raise KeyError(job_ref)
        return self.root / f"{job_ref}.json"

    def load(self, job_ref: str) -> dict:
        p = self.path(job_ref)
        if not p.is_file():
            return new_job(job_ref)
        job = json.loads(p.read_text(encoding="utf-8"))
        errors = format_errors(job)
        if errors:
            raise ValueError("Súbor dielov laseru nie je platný: " + "; ".join(errors[:5]))
        return job

    def save(self, job: dict) -> None:
        errors = format_errors(job)
        if errors:
            raise ValueError("; ".join(errors[:5]))
        p = self.path(job["jobRef"])
        p.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=p.parent, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(job, f, ensure_ascii=False, indent=1)
        os.replace(tmp, p)


def log(job: dict, who: str | None, action: str, part_id: str | None = None, detail: str = "") -> None:
    job["history"].append({"at": now(), "by": who, "action": action, "part": part_id, "detail": detail[:500]})


def part(job: dict, part_id: str) -> dict:
    for p in job["parts"]:
        if p["id"] == part_id:
            return p
    raise KeyError(part_id)


def _geometry_values(analysis: dict, file_name: str) -> dict:
    rects = analysis["partRects"] or [(analysis["bbox"]["w"], analysis["bbox"]["h"])]
    raw = {"cutLengthMm": analysis["cutLengthMm"], "pierces": analysis["pierces"],
           "netAreaMm2": analysis["netAreaMm2"], "widthMm": max(r[0] for r in rects),
           "heightMm": max(r[1] for r in rects), "parts": analysis["parts"]}
    out = {k: extracted(round(v, 3) if isinstance(v, float) else v, VALUES[k][1], "dxf", file_name, "high")
           for k, v in raw.items()}
    if analysis.get("bendLines") and analysis["parts"] == 1:  # ohybové čiary z vrstvy ohybu (otázka 68)
        out["bends"] = extracted(analysis["bendLines"], VALUES["bends"][1], "dxf", f"{file_name}, vrstva ohybu", "medium")
    return out


def _summary(analysis: dict) -> dict:
    keep = ("parserVersion", "cutLengthMm", "pierces", "openContours", "parts", "holes", "netAreaMm2",
            "bbox", "duplicates", "featureSizesMm", "warnings")
    out = {k: analysis[k] for k in keep}
    out["partRects"] = [list(r) for r in analysis["partRects"]]
    return out


def _invalidate(p: dict) -> None:
    p["approval"] = None


def _revision(job: dict, part_number: str, revision: str) -> str:
    """Revízia dielu. Keď ju zákazník nemá (prázdne pole), nový diel dostane dnešný dátum; kalkulant ju môže
    prepísať napr. číslom dopytu (otázka 67). Existujúci diel si bez zadania ponechá svoju revíziu."""
    r = revision.strip()[:20]
    if r:
        return r
    existing = next((p for p in job["parts"] if p["partNumber"] == part_number), None)
    return existing["revision"] if existing else datetime.now(timezone.utc).date().isoformat()


def add_drawing(job: dict, part_number: str, revision: str, file_info: dict, analysis: dict | None,
                error: str | None, who: str | None) -> tuple[dict, str]:
    """Pridá výkres ako nový diel alebo novú revíziu existujúceho dielu.

    file_info: path (v priečinku zákazky), name, sha256. Rovnaké číslo dielu a revízia s iným
    súborom sa odmietne (ValueError), aby sa nezmiešali revízie.
    """
    part_number = part_number.strip()[:80]
    if not part_number:
        raise ValueError("Diel potrebuje číslo (napr. číslo výkresu).")
    revision = _revision(job, part_number, revision)
    existing = next((p for p in job["parts"] if p["partNumber"] == part_number), None)
    if existing and existing["revision"] == revision:
        if existing["file"] and existing["file"]["sha256"] == file_info["sha256"]:
            return existing, "Tento výkres už pri diele je, nič sa nezmenilo."
        raise ValueError(f"Diel {part_number} už má revíziu „{revision or '–'}“ s iným súborom. "
                         "Zadajte novú revíziu, aby sa revízie nezmiešali.")
    if existing:
        archived = {k: deepcopy(existing[k]) for k in ("revision", "file", "geometry", "issues", "approval")}
        archived.update(status=status(existing), archivedAt=now())
        existing["revisions"].append(archived)
        p, message = existing, f"Nová revízia {revision or '–'} dielu {part_number}; predošlá je v histórii a schválenie sa zrušilo."
    else:
        n = max((int(x["id"][2:]) for x in job["parts"]), default=0) + 1
        p = {"id": f"P-{n:03d}", "partNumber": part_number, "revision": revision, "file": None, "geometry": None,
             "issues": [], "cadRequired": False, "values": {k: extracted(unit=v[1]) for k, v in VALUES.items()},
             "pricing": {"mode": "internal", "profileId": None, "commercial": "markup", "usage": "net", "offer": None},
             "overrides": [], "approval": None, "quoted": None, "exported": [], "revisions": []}
        job["parts"].append(p)
        message = f"Nový diel {part_number}."
    p["revision"], p["file"] = revision, dict(file_info)
    _invalidate(p)
    if analysis:
        p["geometry"], p["issues"], p["cadRequired"] = _summary(analysis), list(analysis["issues"]), False
        for k, v in _geometry_values(analysis, file_info["name"]).items():
            p["values"][k] = v
    else:
        p["geometry"], p["cadRequired"] = None, True
        p["issues"] = [{"code": "unreadable", "severity": "error", "message": error or "Výkres sa nedá prečítať."}]
        for k in GEOMETRY_KEYS:
            p["values"][k] = extracted(unit=VALUES[k][1])
    if not p["values"]["name"]["value"]:
        p["values"]["name"] = extracted(Path(file_info["name"]).stem[:120], "", "dxf", "názov súboru", "low")
    log(job, who, "drawing", p["id"], f"{file_info['name']} rev {revision or '–'} sha {file_info['sha256'][:12]}")
    return p, message


def add_pdf(job: dict, part_number: str, revision: str, file_info: dict, who: str | None) -> tuple[dict, str]:
    """PDF výkres k dielu. Diel iba s PDF potrebuje prípravu v CAD: geometria z PDF sa negeneruje."""
    part_number = part_number.strip()[:80]
    if not part_number:
        raise ValueError("Diel potrebuje číslo (napr. číslo výkresu).")
    revision = _revision(job, part_number, revision)
    p = next((x for x in job["parts"] if x["partNumber"] == part_number), None)
    if p and p["revision"] != revision:
        raise ValueError(f"Diel {part_number} má revíziu „{p['revision'] or '–'}“. PDF inej revízie nahrajte spolu s jej DXF.")
    if p is None:
        n = max((int(x["id"][2:]) for x in job["parts"]), default=0) + 1
        p = {"id": f"P-{n:03d}", "partNumber": part_number, "revision": revision, "file": None, "geometry": None,
             "issues": [], "cadRequired": True, "values": {k: extracted(unit=v[1]) for k, v in VALUES.items()},
             "pricing": {"mode": "internal", "profileId": None, "commercial": "markup", "usage": "bbox", "offer": None},
             "overrides": [], "approval": None, "quoted": None, "exported": [], "revisions": []}
        p["values"]["name"] = extracted(Path(file_info["name"]).stem[:120], "", "pdf-text", "názov súboru", "low")
        job["parts"].append(p)
    p["pdf"] = dict(file_info)
    log(job, who, "pdf", p["id"], f"{file_info['name']} sha {file_info['sha256'][:12]}")
    return p, f"PDF pridané k dielu {part_number}." + (" Diel nemá DXF: treba pripraviť geometriu v CAD." if not p["file"] else "")


def apply_ai(job: dict, part_id: str, key: str, who: str | None) -> dict:
    """Prevezme jeden údaj z návrhu AI po potvrdení človekom; pôvod ostane „ai“."""
    p = part(job, part_id)
    item = next((i for i in (p.get("aiProposal") or {}).get("items", []) if i["key"] == key), None)
    if key not in VALUES or item is None or item["value"] is None:
        raise ValueError("Tento údaj z návrhu sa nedá prevziať.")
    new = parse_value(key, str(item["value"]))
    old = p["values"][key]["value"]
    p["values"][key] = extracted(new, VALUES[key][1], "ai", item["originRef"], item["confidence"], "confirmed")
    p["overrides"].append({"field": key, "old": old, "new": new, "reason": "prevzaté z návrhu AI", "by": who, "at": now()})
    _invalidate(p)
    log(job, who, "ai-accept", part_id, f"{key}: {old} → {new}")
    return p


def _norm(text) -> str:
    return "".join(ch for ch in str(text or "").casefold() if ch.isalnum())


def proposal_from_extraction(p: dict, navrh: dict | None) -> tuple[dict | None, str | None]:
    """Návrh údajov dielu z vyťaženia výkresu (ADR-0034: AI iba číta, intake/_eos/vytazenia/<JOB>.json).

    Výkres dielu sa hľadá podľa čísla výkresu alebo podľa PDF súboru dielu. Vráti (návrh, None)
    alebo (None, dôvod). Do dielu sa nič nezapíše; údaje prevezme človek cez apply_ai.
    """
    if not navrh:
        return None, "Pre zákazku ešte nie je vyťaženie výkresov (ADR-0034)."
    pdf_path = (p.get("pdf") or {}).get("path")
    drawings = [d for d in navrh.get("drawings", [])
                if _norm(d.get("drawingNumber")) == _norm(p["partNumber"]) or (pdf_path and d.get("file") == pdf_path)]
    if not drawings:
        return None, f"Vo vyťažení nie je výkres s číslom {p['partNumber']}."
    d = drawings[0]
    items = [i for i in navrh.get("items", []) if i.get("file") == d["file"] and i.get("page") == d["page"]]
    item = next((i for i in items if (i.get("stock") or {}).get("shape") == "plate"), items[0] if items else None)
    ref = f"{Path(d['file']).name} s. {d['page']}"
    conf = (item or {}).get("confidence") or "low"
    where = ((item or {}).get("location") or {}).get("description")
    origin_ref = f"{ref}: {where}" if where else ref
    out = []

    def add(key, value, note=None, confidence=None):
        if value is not None and value != "":
            out.append({"key": key, "value": value, "confidence": confidence or conf, "originRef": origin_ref, "note": note})

    add("partNumber", d.get("drawingNumber"), confidence="high")
    add("revision", d.get("revision"), confidence="high")
    add("name", (item or {}).get("name") or d.get("title"))
    add("material", (item or {}).get("grade") or d.get("material"), "akosť z výkresu – materiál vyberte v údajoch dielu")
    stock = (item or {}).get("stock") or {}
    dims = stock.get("dims") or {}
    if stock.get("shape") == "plate":
        add("thicknessMm", dims.get("t"), stock.get("designation"))
        add("widthMm", dims.get("w"))
        add("heightMm", dims.get("l"))
    add("quantity", (item or {}).get("quantityTotal") or (item or {}).get("quantity"))
    ids = {i.get("id") for i in items}
    questions = [q["text"] for q in navrh.get("questions", []) if q.get("itemId") in ids or q.get("itemId") is None][:30]
    if not stock or stock.get("shape") != "plate":
        questions.append("Vyťaženie nenašlo pri výkrese plech (shape plate) – skontrolujte hrúbku ručne.")
    return {"model": str(navrh.get("model") or "vyťaženie"),
            "file": {"path": d["file"], "name": Path(d["file"]).name, "sha256": d["sha256"]},
            "items": out, "questions": questions}, None


def parse_value(key: str, raw: str) -> Any:
    kind = VALUES[key][2]
    raw = str(raw or "").strip()
    if raw == "":
        return None
    if kind == "text":
        return raw[:120]
    if kind == "classification":
        if raw not in CLASSIFICATION:
            raise ValueError("Neznámy druh dielu.")
        return raw
    v = float(raw.replace(",", ".").replace(" ", "").replace(" ", ""))
    if v < 0 or v != v or v == float("inf"):
        raise ValueError(f"{VALUES[key][0]}: hodnota musí byť nezáporné číslo.")
    return int(round(v)) if kind == "int" else v


def set_value(job: dict, part_id: str, key: str, raw: str, reason: str, who: str | None) -> dict:
    """Ručná zmena údaja. Zmena už vyplneného údaja potrebuje dôvod; zapíše sa do histórie dielu."""
    if key not in VALUES:
        raise KeyError(key)
    p = part(job, part_id)
    new = parse_value(key, raw)
    old = p["values"][key]["value"]
    reason = (reason or "").strip()[:300]
    if new == old:
        if p["values"][key]["validation"] != "confirmed" and new is not None:
            p["values"][key]["validation"] = "confirmed"
            log(job, who, "confirm", part_id, key)
        return p
    if old is not None and not reason:
        raise ValueError(f"Zmena údaja „{VALUES[key][0]}“ potrebuje dôvod.")
    p["values"][key] = extracted(new, VALUES[key][1], "manual", who or "používateľ", "high",
                                 "confirmed" if new is not None else "unverified")
    p["overrides"].append({"field": key, "old": old, "new": new, "reason": reason or None, "by": who, "at": now()})
    _invalidate(p)
    log(job, who, "value", part_id, f"{key}: {old} → {new}" + (f" ({reason})" if reason else ""))
    return p


def set_pricing(job: dict, part_id: str, pricing: dict, who: str | None) -> dict:
    p = part(job, part_id)
    if pricing.get("mode") not in L.MODES or pricing.get("commercial") not in L.COMMERCIAL or pricing.get("usage") not in L.USAGE:
        raise ValueError("Neplatný spôsob ceny.")
    if pricing != p["pricing"]:
        p["pricing"] = pricing
        _invalidate(p)
        log(job, who, "pricing", part_id, f"{pricing['mode']} / {pricing['commercial']} / profil {pricing.get('profileId')}")
    return p


def value(p: dict, key: str) -> Any:
    return p["values"][key]["value"]


def status(p: dict) -> str:
    if p.get("approval") and p["file"] and p["approval"]["fileSha256"] == p["file"]["sha256"]:
        exported = [e for e in p["exported"] if e["at"] >= p["approval"]["at"]]
        return "exported" if exported else "approved"
    if p["cadRequired"]:
        return "manual-cad-required"
    if not p["file"]:
        return "pending-analysis"
    if any(i["severity"] == "error" for i in p["issues"]):
        return "validation-failed"
    if any(value(p, k) in (None, "unknown") for k in REQUIRED):
        return "analysed"
    return "awaiting-approval"


def pricing_geometry(p: dict) -> dict | None:
    if value(p, "cutLengthMm") is None:
        return None
    geo = {k: value(p, k) or 0 for k in GEOMETRY_KEYS}
    manual_size = any(p["values"][k]["origin"] == "manual" for k in ("widthMm", "heightMm", "parts"))
    if p["geometry"] and not manual_size:
        geo["partRects"] = [tuple(r) for r in p["geometry"]["partRects"]]
    return geo


def price(p: dict, rates: dict | None) -> dict | None:
    """Cena dielu podľa jeho spôsobu ceny. None, keď chýbajú údaje dielu; ok=False, keď chýbajú sadzby."""
    qty, thickness, material = value(p, "quantity"), value(p, "thicknessMm"), value(p, "material")
    if not qty or rates is None:
        return None
    pr, bends = p["pricing"], value(p, "bends") or 0
    if pr["mode"] == "external":
        if not pr.get("offer"):
            return {"ok": False, "missing": ["ponuka dodávateľa (cena za kus a zdroj)"], "used": [], "lines": []}
        return L.calculate_external(pr["offer"], rates, qty, bends, pr["commercial"])
    geo = pricing_geometry(p)
    if geo is None or not thickness or not material:
        return None
    return L.calculate(geo, rates, material, thickness, qty, bends, pr["usage"], pr["commercial"])


def small_features(p: dict, rates: dict | None) -> list[dict]:
    """Diery menšie ako najmenší rezateľný prvok z profilu (ak je zadaný so zdrojom)."""
    limit = (rates or {}).get("general", {}).get("minFeatureMm") or {}
    if not p["geometry"] or limit.get("value") is None or limit.get("source") is None:
        return []
    small = [s for s in p["geometry"]["featureSizesMm"] if s < limit["value"]]
    if not small:
        return []
    return [{"code": "small-feature", "severity": "warning",
             "message": f"{len(small)} dier alebo výrezov je menších ako {limit['value']:g} mm (najmenší {min(small):.2f} mm)."}]


APPROVABLE = ("flat", "bent")  # otázka 69: aj ohýbané diely, ak technológ potvrdí rozvin


def approve(job: dict, part_id: str, who: str | None, result: dict | None, profile: dict | None,
            unfolding_confirmed: bool = False) -> dict:
    """Schválenie technológom: plochý diel, alebo ohýbaný diel s potvrdeným rozvinom (otázka 69), bez chýb,
    s úplnými údajmi a cenou."""
    p = part(job, part_id)
    if status(p) != "awaiting-approval":
        raise ValueError(f"Diel v stave „{STATUS[status(p)][0]}“ sa nedá schváliť.")
    kind = value(p, "classification")
    if kind not in APPROVABLE:
        raise ValueError("Na výrobu sa schvaľujú ploché diely a ohýbané diely s potvrdeným rozvinom.")
    if kind == "bent" and not unfolding_confirmed:
        raise ValueError("Ohýbaný diel: potvrď, že DXF je rozvin a ohybové čiary nie sú v reze.")
    if not result or not result.get("ok"):
        raise ValueError("Diel nemá úplnú cenu.")
    p["approval"] = {"by": who, "at": now(), "fileSha256": p["file"]["sha256"],
                     "profileId": (profile or {}).get("id"), "profileVersion": (profile or {}).get("version"),
                     "unitPriceEur": round(result["perPieceEur"], 4), "totalEur": round(result["totalEur"], 4),
                     **({"unfoldingConfirmed": True} if kind == "bent" else {})}
    log(job, who, "approve", part_id, f"rev {p['revision'] or '–'} {p['approval']['totalEur']} €")
    return p


def unapprove(job: dict, part_id: str, who: str | None, reason: str) -> dict:
    p = part(job, part_id)
    if not reason.strip():
        raise ValueError("Zrušenie schválenia potrebuje dôvod.")
    _invalidate(p)
    log(job, who, "unapprove", part_id, reason.strip()[:300])
    return p
