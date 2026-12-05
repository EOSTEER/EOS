"""Výrezy výkresu k vyťaženým položkám (ADR-0035).

Podľa ``location.bbox`` z vyťaženia vykreslí stranu PDF a uloží obrázok výrezu do podkladov zákazky
(priečinok ``ine``), aby človek videl údaj priamo na výkrese. Potrebuje voliteľnú závislosť ``.[pdf]``
(pypdfium2, Pillow); bez nej ``import`` zlyhá a návrh ostane bez obrázkov.
"""

from __future__ import annotations

import io
from pathlib import Path

import pypdfium2 as pdfium

DPI = 150          # rozlíšenie vykreslenia; nastavenie zobrazenia, nie technická hodnota
OKRAJ = 0.01       # okraj okolo obdĺžnika ako podiel strany, aby text na hrane nebol odrezaný
MAX_STRAN = 50


def vyrez(pdf: bytes, strana: int, bbox: list[float]) -> bytes:
    """PNG výrezu strany (číslovanie od 1) podľa obdĺžnika ``[x0, y0, x1, y1]`` v podieloch strany."""
    doc = pdfium.PdfDocument(pdf)
    try:
        if not 1 <= strana <= min(len(doc), MAX_STRAN):
            raise ValueError(f"strana {strana} nie je v dokumente")
        obr = doc[strana - 1].render(scale=DPI / 72).to_pil()
    finally:
        doc.close()
    w, h = obr.size
    x0, y0, x1, y1 = (max(0.0, bbox[0] - OKRAJ), max(0.0, bbox[1] - OKRAJ),
                      min(1.0, bbox[2] + OKRAJ), min(1.0, bbox[3] + OKRAJ))
    out = io.BytesIO()
    obr.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h))).convert("RGB").save(out, "PNG", optimize=True)
    return out.getvalue()


def dopln_vyrezy(navrh: dict, sklad, job_ref: str) -> int:
    """Ku každej položke s obdĺžnikom uloží výrez a zapíše cestu do ``crop``. Vráti počet výrezov."""
    pocet = 0
    cache: dict[str, bytes] = {}
    for it in navrh["items"]:
        bbox = it["location"].get("bbox")
        if not bbox:
            continue
        if it["file"] not in cache:
            cache[it["file"]] = sklad.cesta_suboru(job_ref, it["file"]).read_bytes()
        try:
            png = vyrez(cache[it["file"]], it["page"], bbox)
        except (ValueError, pdfium.PdfiumError):
            continue  # zlá strana alebo poškodené PDF: položka ostane bez obrázka
        nazov = f"vyrez_{Path(it['file']).stem}_s{it['page']}_{it['id']}.png"
        it["crop"] = sklad.uloz_podklad(job_ref, "ine", nazov, png)
        pocet += 1
    return pocet
