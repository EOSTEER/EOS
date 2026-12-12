"""Výrobný balík ZIP, dopyt dodávateľom, ponuky dodávateľov a skutočné časy (ADR-0037, fázy 2 a 4).

Do balíka ide iba schválený diel, ktorého súbor sa po schválení nezmenil (kontrolný súčet).
DXF sa do balíka kopíruje bez zmeny, takže oblúky a ostatné entity ostanú ako u zákazníka.
Balík pre dodávateľa neobsahuje ceny, prirážku, maržu, meno zákazníka, mená ľudí ani poznámky.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import shutil
import unicodedata
import zipfile
from pathlib import Path

from . import laser_parts as LP

SAFE = re.compile(r"[^A-Za-z0-9._-]+")
# Stĺpce manifestu. Balík pre dodávateľa dostane iba stĺpce označené True.
MANIFEST_COLUMNS = [
    ("jobRef", True), ("partNumber", True), ("revision", True), ("dxfFile", True), ("material", True),
    ("thicknessMm", True), ("quantity", True), ("classification", True), ("cutLengthMm", True),
    ("pierces", True), ("bendsPerPiece", True), ("estimatedCutMinPerPiece", False), ("estimatedKgPerPiece", True),
    ("fileSha256", True), ("status", True), ("approvedBy", False), ("approvedAt", False), ("profile", False),
    ("notes", False),
]


def safe(text: str) -> str:
    """Názov súboru bez diakritiky a zvláštnych znakov (S235 → S235, Nerez 1.4301 → Nerez-1.4301)."""
    ascii_text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    return SAFE.sub("-", ascii_text).strip("-") or "x"


def _material_name(rates: dict | None, material_id: str) -> str:
    for m in (rates or {}).get("materials", []):
        if m["id"] == material_id:
            return m["name"]
    return material_id


PURPOSES = {"production": "Výroba (iba schválené diely)", "rfq": "Dopyt na nacenenie (diely bez chýb s úplnými údajmi)"}


def eligible(job: dict, purpose: str) -> list[dict]:
    ok = ("approved", "exported") if purpose == "production" else ("awaiting-approval", "approved", "exported")
    return [p for p in job["parts"] if LP.status(p) in ok and LP.value(p, "classification") == "flat"]


def build(job: dict, job_dir: Path, kind: str, purpose: str, rates_for, results: dict) -> tuple[bytes, list[dict], dict]:
    """ZIP bajty, zoznam dielov v balíku a manifest. rates_for(part) vráti profil dielu.

    purpose production: iba schválené ploché diely, súbor sa musí zhodovať so schváleným.
    purpose rfq: ploché diely bez chýb s úplnými údajmi (na nacenenie u dodávateľa pred schválením).
    results: partId → výsledok ceny (odhad času a hmotnosti). Hodí ValueError, keď nie je čo exportovať.
    """
    if kind not in ("internal", "supplier") or purpose not in PURPOSES:
        raise ValueError("Druh balíka je internal alebo supplier, účel production alebo rfq.")
    parts = eligible(job, purpose)
    if not parts:
        raise ValueError("Žiadny diel nie je schválený pre výrobu." if purpose == "production"
                         else "Žiadny plochý diel nemá úplné údaje bez chýb.")
    buf, rows, included = io.BytesIO(), [], []
    root = safe(job["jobRef"])
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for p in parts:
            data = (job_dir / p["file"]["path"]).read_bytes()
            expected = p["approval"]["fileSha256"] if purpose == "production" else p["file"]["sha256"]
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError(f"Výkres dielu {p['partNumber']} sa zmenil. Nahrajte ho ako novú revíziu a skontrolujte.")
            rates = rates_for(p)
            mat = _material_name(rates, LP.value(p, "material"))
            th = LP.value(p, "thicknessMm")
            qty = LP.value(p, "quantity")
            folder = f"{safe(mat)}_{str(th).removesuffix('.0').replace('.', ',')}mm"
            name = f"{safe(p['partNumber'])}_REV-{safe(p['revision'] or '0')}_QTY-{qty}.dxf"
            z.writestr(f"{root}/{folder}/{name}", data)
            if kind == "internal" and p.get("pdf"):
                pdf = job_dir / p["pdf"]["path"]
                if pdf.is_file():
                    z.writestr(f"{root}/original_drawings/{safe(p['partNumber'])}_REV-{safe(p['revision'] or '0')}.pdf",
                               pdf.read_bytes())
            res = results.get(p["id"]) or {}
            rows.append({
                "jobRef": job["jobRef"], "partNumber": p["partNumber"], "revision": p["revision"],
                "dxfFile": f"{folder}/{name}", "material": mat, "thicknessMm": th, "quantity": qty,
                "classification": LP.value(p, "classification"), "cutLengthMm": round(LP.value(p, "cutLengthMm") or 0, 1),
                "pierces": LP.value(p, "pierces"), "bendsPerPiece": LP.value(p, "bends") or 0,
                "estimatedCutMinPerPiece": round(res.get("time", {}).get("perPieceMin", 0), 3) if res.get("time") else None,
                "estimatedKgPerPiece": round(res["kgPerPiece"], 3) if res.get("kgPerPiece") else None,
                "fileSha256": expected, "status": LP.status(p),
                "approvedBy": (p["approval"] or {}).get("by"), "approvedAt": (p["approval"] or {}).get("at"),
                "profile": f"{p['approval']['profileId']} v{p['approval']['profileVersion']}" if p["approval"] else None,
                "notes": "; ".join(i["message"] for i in p["issues"]),
            })
            included.append({"partId": p["id"], "revision": p["revision"], "fileSha256": expected})
        cols = [c for c, public in MANIFEST_COLUMNS if public or kind == "internal"]
        out = io.StringIO()
        w = csv.DictWriter(out, fieldnames=cols, delimiter=";", extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        z.writestr(f"{root}/manufacturing_manifest.csv", "﻿" + out.getvalue())
        manifest = {"jobRef": job["jobRef"], "kind": kind, "parts": [{c: r[c] for c in cols} for r in rows]}
        z.writestr(f"{root}/manufacturing_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=1))
        z.writestr(f"{root}/README.txt", _readme(job["jobRef"], kind, purpose, len(rows)))
    return buf.getvalue(), included, manifest


def _readme(job_ref: str, kind: str, purpose: str, n: int) -> str:
    title = "Výrobný balík" if purpose == "production" else "Podklady na nacenenie"
    lines = [f"{title} {job_ref} – {n} dielov.", "",
             "DXF sú originály schválených revízií bez úprav, v mm. Priečinky: materiál_hrúbka.",
             "Názov súboru: číslo dielu_REV-revízia_QTY-počet kusov.",
             "manufacturing_manifest.csv (oddeľovač ;) a .json obsahujú rovnaké údaje.", ""]
    if kind == "supplier" and purpose == "rfq":
        lines.append("Prosíme o cenovú ponuku a termín dodania pre uvedené diely a množstvá.")
    elif kind == "supplier":
        lines.append("Výroba podľa objednávky. Uvedené diely a množstvá sú záväzné.")
    else:
        lines.append("Interný balík: obsahuje odhad času, schválenie a profil sadzieb. Neposielať von.")
    return "\n".join(lines) + "\n"


def next_package_id(job: dict) -> str:
    return f"PKG-{len(job['packages']) + 1:03d}"


def record_package(job: dict, kind: str, purpose: str, included: list[dict], path: str, data: bytes,
                   who: str | None, cam_folder: str | None = None) -> dict:
    pkg = {"id": next_package_id(job), "kind": kind, "purpose": purpose, "at": LP.now(), "by": who,
           "parts": included, "path": path, "sha256": hashlib.sha256(data).hexdigest(), "camFolder": cam_folder}
    job["packages"].append(pkg)
    if purpose == "production":
        for item in included:
            LP.part(job, item["partId"])["exported"].append({"packageId": pkg["id"], "at": pkg["at"]})
    LP.log(job, who, "package", None, f"{pkg['id']} {kind}/{purpose} {len(included)} dielov")
    return pkg


def copy_to_cam(data: bytes, cam_dir: Path, job_ref: str, package_id: str) -> Path:
    """Fáza 4: rozbalí balík do sledovaného priečinka CAM. Existujúci priečinok neprepíše."""
    target = cam_dir / f"{safe(job_ref)}_{package_id}"
    target.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for info in z.infolist():
            dest = (target / info.filename).resolve()
            if not dest.is_relative_to(target.resolve()):
                raise ValueError("Neplatná cesta v balíku.")
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(dest, "wb") as out:
                shutil.copyfileobj(src, out)
    return target


def supplier_email(job_ref: str, package_name: str, parts: list[dict], rates_for) -> tuple[str, str]:
    """Predmet a text dopytu pre dodávateľa: iba diely, materiál, hrúbka a množstvo."""
    lines = [f"Dobrý deň,", "", f"prosíme o cenovú ponuku na laserové rezanie dielov v prílohe ({package_name}):", ""]
    for p in parts:
        mat = _material_name(rates_for(p), LP.value(p, "material"))
        lines.append(f"- {p['partNumber']} rev. {p['revision'] or '–'}: {mat}, {LP.value(p, 'thicknessMm'):g} mm, "
                     f"{LP.value(p, 'quantity')} ks")
    lines += ["", "Uveďte prosím cenu za kus, jednorazové poplatky a termín dodania.", "", "Ďakujeme."]
    return f"Dopyt – laserové rezanie {job_ref}", "\n".join(lines)


def add_offer(job: dict, supplier: str, reference: str | None, source: str | None, lead_days: int | None,
              items: list[dict], who: str | None) -> dict:
    if not supplier.strip() or not items:
        raise ValueError("Ponuka dodávateľa potrebuje dodávateľa a aspoň jednu cenu.")
    if source not in ("N", "L", "P", "V", "W"):
        raise ValueError("Ponuka dodávateľa potrebuje zdroj (napr. V – písomná ponuka).")
    job.setdefault("supplierOffers", [])
    offer = {"id": f"OF-{len(job['supplierOffers']) + 1:03d}", "supplier": supplier.strip()[:200], "at": LP.now(),
             "by": who, "reference": (reference or "").strip()[:500] or None, "source": source,
             "leadTimeDays": lead_days, "items": items}
    for it in items:
        LP.part(job, it["partId"])
    job["supplierOffers"].append(offer)
    LP.log(job, who, "supplier-offer", None, f"{offer['id']} {offer['supplier']} {len(items)} položiek")
    return offer


def offer_for_part(job: dict, offer_id: str, part_id: str) -> dict:
    """Ponuka dodávateľa ako vstup pre externý režim ceny dielu."""
    offer = next((o for o in job.get("supplierOffers", []) if o["id"] == offer_id), None)
    item = next((i for i in (offer or {}).get("items", []) if i["partId"] == part_id), None)
    if not item:
        raise ValueError("Táto ponuka dodávateľa nemá cenu pre diel.")
    return {"supplier": offer["supplier"], "unitPriceEur": item["unitPriceEur"], "oneOffEur": item["oneOffEur"],
            "leadTimeDays": offer["leadTimeDays"], "source": offer["source"],
            "reference": offer["reference"], "offerId": offer["id"]}


def compare_offers(job: dict) -> list[dict]:
    """Pre každý diel ceny všetkých dodávateľov za celé množstvo (bez prirážky), zoradené od najnižšej."""
    out = []
    for p in job["parts"]:
        qty = LP.value(p, "quantity") or 0
        rows = []
        for o in job.get("supplierOffers", []):
            for it in o["items"]:
                if it["partId"] == p["id"]:
                    rows.append({"offerId": o["id"], "supplier": o["supplier"], "unitPriceEur": it["unitPriceEur"],
                                 "totalEur": it["unitPriceEur"] * qty + (it["oneOffEur"] or 0),
                                 "leadTimeDays": o["leadTimeDays"], "reference": o["reference"]})
        if rows:
            out.append({"part": p, "offers": sorted(rows, key=lambda r: r["totalEur"])})
    return out


def import_actuals(job: dict, text: str, source: str, who: str | None) -> tuple[int, list[str]]:
    """Fáza 4: skutočné časy z CSV (stĺpce partNumber;revision;cutTimeMinPerPiece). Vráti (počet, chyby)."""
    reader = csv.DictReader(io.StringIO(text.lstrip("﻿")), delimiter=";" if ";" in text.splitlines()[0] else ",")
    done, errors = 0, []
    for n, row in enumerate(reader, start=2):
        try:
            p = next(x for x in job["parts"] if x["partNumber"] == (row.get("partNumber") or "").strip()
                     and x["revision"] == (row.get("revision") or "").strip())
            minutes = float((row.get("cutTimeMinPerPiece") or "").replace(",", "."))
            if minutes < 0:
                raise ValueError
        except StopIteration:
            errors.append(f"Riadok {n}: diel a revízia nie sú v zákazke.")
            continue
        except ValueError:
            errors.append(f"Riadok {n}: čas musí byť nezáporné číslo.")
            continue
        p.setdefault("actuals", []).append({"at": LP.now(), "by": who, "source": source[:200],
                                            "cutTimeMinPerPiece": minutes, "note": None})
        done += 1
    if done:
        LP.log(job, who, "actuals", None, f"{done} skutočných časov z {source[:100]}")
    return done, errors
