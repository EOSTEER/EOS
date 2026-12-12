"""Zakrytie rohovej pečiatky výkresu pred odoslaním do AI (ADR-0039).

Do Claude ide obrázok strany, nie PDF, lebo textová vrstva PDF by pečiatku niesla aj po prekreslení.
Oblasti na zakrytie sú obdĺžniky v podieloch strany. Predvolená oblasť je pravý dolný roh. Človek ju
na náhľade upraví a potvrdí. Potvrdenie platí pre súbor s konkrétnym SHA-256 z manifestu. Pri zmene
súboru alebo oblastí sa ruší.

Stav je v ``intake/_eos/zakrytie/<zákazka>.json`` mimo gitu (formát ``zakrytie.schema.json``, nástrojový).
Vykreslenie potrebuje voliteľnú závislosť ``.[pdf]`` (pypdfium2, Pillow) ako výrezy (ADR-0035).
"""

from __future__ import annotations

import io
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

SCHEMA = json.loads(Path(__file__).with_name("zakrytie.schema.json").read_text(encoding="utf-8"))
FORMAT_VERSION = "0.1.0"
MAX_STRAN = 50
MAX_OBLASTI = 10
# Predvolená oblasť: titulný blok je podľa ISO 7200 v pravom dolnom rohu výkresu. Rozmery sú iba začiatočný
# odhad pre náhľad (nie technická hodnota EOS); presné zakrytie nastaví a potvrdí človek.
PREDVOLENA_SIRKA_MM = 200
PREDVOLENA_VYSKA_MM = 80
# Vykreslenie pre AI: dlhšia strana obrázka najviac toľko pixelov (limit veľkosti obrázka v API, ADR-0039).
AI_MAX_PX = 2400
NAHLAD_MAX_PX = 900
_PT_NA_MM = 72 / 25.4


class ChybaZakrytia(ValueError):
    """Výkres sa nedá odoslať: chýba potvrdenie, súbor sa zmenil alebo nie je .[pdf]."""


def zapnute() -> bool:
    """Zakrytie je povinné; ``EOS_ZAKRYTIE_PECIATKY=0`` ho vypne iba na prechodné obdobie (ADR-0039 bod 6)."""
    return os.environ.get("EOS_ZAKRYTIE_PECIATKY", "1") != "0"


def _cas() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _pdfium():
    try:
        import pypdfium2 as pdfium
    except ImportError:
        raise ChybaZakrytia("Na serveri chýba .[pdf] (pypdfium2, Pillow); výkres sa bez zakrytia pečiatky do AI neodošle.") from None
    return pdfium


def predvolena_oblast(sirka_pt: float, vyska_pt: float) -> list[float]:
    """Pravý dolný roh strany v podieloch ``[x0, y0, x1, y1]`` (ľavý horný roh je 0, 0)."""
    w = min(1.0, PREDVOLENA_SIRKA_MM * _PT_NA_MM / max(sirka_pt, 1))
    h = min(1.0, PREDVOLENA_VYSKA_MM * _PT_NA_MM / max(vyska_pt, 1))
    return [round(1 - w, 4), round(1 - h, 4), 1.0, 1.0]


def rozmery_stran(pdf: bytes) -> list[tuple[float, float]]:
    pdfium = _pdfium()
    doc = pdfium.PdfDocument(pdf)
    try:
        out = []
        for i in range(min(len(doc), MAX_STRAN)):
            out.append(tuple(doc[i].get_size()))  # PDFium vracia rozmer po otočení strany, ako pri vykreslení
        return out
    finally:
        doc.close()


def vykresli(pdf: bytes, strana: int, oblasti: list[list[float]], max_px: int) -> bytes:
    """PNG strany (od 1) s vyplnenými oblasťami. Vypĺňa sa priamo v obrázku, nič z pôvodného textu neostane."""
    pdfium = _pdfium()
    from PIL import ImageDraw

    doc = pdfium.PdfDocument(pdf)
    try:
        if not 1 <= strana <= min(len(doc), MAX_STRAN):
            raise ChybaZakrytia(f"strana {strana} nie je v dokumente")
        page = doc[strana - 1]
        w, h = page.get_size()
        scale = max_px / max(w, h)
        obr = page.render(scale=scale).to_pil().convert("RGB")
    finally:
        doc.close()
    kresli = ImageDraw.Draw(obr)
    sw, sh = obr.size
    for x0, y0, x1, y1 in oblasti:
        kresli.rectangle([int(x0 * sw), int(y0 * sh), int(x1 * sw) + 1, int(y1 * sh) + 1], fill=(0, 0, 0))
    out = io.BytesIO()
    obr.save(out, "PNG", optimize=True)
    return out.getvalue()


# ---------- stav a potvrdenie -------------------------------------------------

def cesta(sklad: Any, job_ref: str) -> Path:
    return sklad.intake / "_eos" / "zakrytie" / f"{job_ref}.json"


def chyby(stav: Any) -> list[str]:
    return [f"{'/'.join(map(str, e.path)) or '$'}: {e.message}" for e in Draft202012Validator(SCHEMA).iter_errors(stav)]


def nacitaj(sklad: Any, job_ref: str) -> dict:
    p = cesta(sklad, job_ref)
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"formatVersion": FORMAT_VERSION, "jobRef": job_ref, "subory": {}}


def uloz(sklad: Any, stav: dict) -> None:
    c = chyby(stav)
    if c:
        raise ChybaZakrytia("; ".join(c[:3]))
    p = cesta(sklad, stav["jobRef"])
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(stav, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def _subor_manifestu(sklad: Any, job_ref: str, rel: str) -> dict:
    f = next((x for x in sklad.zakazka(job_ref)["subory"] if x["path"] == rel), None)
    if f is None:
        raise KeyError(rel)
    return f


def zaznam_suboru(sklad: Any, job_ref: str, rel: str, stav: dict | None = None) -> dict:
    """Záznam súboru; pri novom alebo zmenenom súbore (iný SHA-256) predvolené oblasti a bez potvrdenia."""
    stav = stav if stav is not None else nacitaj(sklad, job_ref)
    sha = _subor_manifestu(sklad, job_ref, rel)["sha256"]
    z = stav["subory"].get(rel)
    if z is None or z["sha256"] != sha:
        pdf = sklad.cesta_suboru(job_ref, rel).read_bytes()
        z = {"sha256": sha, "strany": [{"oblasti": [predvolena_oblast(w, h)]} for w, h in rozmery_stran(pdf)],
             "potvrdene": None}
        stav["subory"][rel] = z
    return z


def nastav_oblasti(sklad: Any, job_ref: str, rel: str, strana: int, oblasti: list[list[float]]) -> dict:
    """Nové oblasti strany. Každá zmena zruší potvrdenie súboru."""
    if len(oblasti) > MAX_OBLASTI:
        raise ChybaZakrytia(f"Najviac {MAX_OBLASTI} oblastí na stranu.")
    for o in oblasti:
        if len(o) != 4 or not (0 <= o[0] < o[2] <= 1 and 0 <= o[1] < o[3] <= 1):
            raise ChybaZakrytia("Oblasť musí mať ľavý horný roh menší než pravý dolný, v rozsahu 0–100 %.")
    stav = nacitaj(sklad, job_ref)
    z = zaznam_suboru(sklad, job_ref, rel, stav)
    if not 1 <= strana <= len(z["strany"]):
        raise ChybaZakrytia(f"strana {strana} nie je v dokumente")
    z["strany"][strana - 1]["oblasti"] = [[round(float(v), 4) for v in o] for o in oblasti]
    z["potvrdene"] = None
    uloz(sklad, stav)
    return z


def potvrd(sklad: Any, job_ref: str, rel: str, kto: str) -> dict:
    if not (kto or "").strip():
        raise ChybaZakrytia("Chýba, kto zakrytie potvrdzuje.")
    stav = nacitaj(sklad, job_ref)
    z = zaznam_suboru(sklad, job_ref, rel, stav)
    z["potvrdene"] = {"kto": kto.strip()[:60], "cas": _cas()}
    uloz(sklad, stav)
    return z


def potvrdene(sklad: Any, job_ref: str, rel: str) -> bool:
    z = nacitaj(sklad, job_ref)["subory"].get(rel)
    try:
        sha = _subor_manifestu(sklad, job_ref, rel)["sha256"]
    except KeyError:
        return False
    return bool(z and z["potvrdene"] and z["sha256"] == sha)


def strany_pre_ai(sklad: Any, job_ref: str, rel: str) -> list[bytes]:
    """PNG všetkých strán so zakrytými oblasťami. Bez platného potvrdenia odmietne (ADR-0039 bod 3)."""
    if not potvrdene(sklad, job_ref, rel):
        raise ChybaZakrytia(f"{rel}: zakrytie pečiatky nie je potvrdené. Skontroluj náhľad pri zákazke a potvrď ho.")
    z = nacitaj(sklad, job_ref)["subory"][rel]
    pdf = sklad.cesta_suboru(job_ref, rel).read_bytes()
    return [vykresli(pdf, i + 1, s["oblasti"], AI_MAX_PX) for i, s in enumerate(z["strany"])]
