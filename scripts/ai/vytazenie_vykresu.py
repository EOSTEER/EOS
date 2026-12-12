"""Vyťaženie PDF výkresov zákazky cez Claude API a kontroly v kóde (ADR-0034 krok 1 a 2).

Claude iba prečíta výkres a vyplní formulár (pokyny sú text skillu ``eos-vytazenie-vykresu``).
Kód potom výsledok upraví do ``vytazenie_vykresu.schema.json``, skontroluje ho (``scripts.calc.kontroly``)
a ak je nainštalované ``.[pdf]``, vyreže ku každej položke obrázok z výkresu (ADR-0035).
Výsledok je vždy návrh v ``intake/_eos/vytazenia/<zákazka>.json``; do kalkulácie ide iba to, čo potvrdí človek.

Príkazový riadok:
    python -m scripts.ai.vytazenie_vykresu JOB-2026-0001 [--intake intake] [--bez-vyrezov] [--model MODEL]

Potrebuje ``.[ai]`` (anthropic), API kľúč ako ``hladanie_cien`` a ``aiProcessingAllowed: true`` v manifeste.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from jsonschema import Draft202012Validator, FormatChecker

from scripts.audit import audit
from scripts.calc import kontroly as KO

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCHEMA_PATH = HERE / "vytazenie_vykresu.schema.json"
SKILL = ROOT / ".agents" / "skills" / "eos-vytazenie-vykresu" / "SKILL.md"
FORMAT_VERSION = "0.1.0"
DEFAULT_MODEL = "claude-sonnet-5-5"
RESULT_TOOL_NAME = "zapis_vytazenie"
MAX_TOKENS = 16000
MAX_REQUESTS = 3
MAX_PDF_BYTES = 30 * 1024 * 1024  # limit veľkosti dokumentu v jednej požiadavke
SHAPES = ("plate", "round_bar", "round_tube", "rect_tube", "other")
KINDS = ("stock", "purchased", "subassembly", "finished_part")
REF_KINDS = ("cad", "attachment", "sheet", "standard", "other")
# Čo podľa Marca najčastejšie predĺži čas a na prvý pohľad to nevidno (spoločný dotazník, otázka 21).
TIME_FACTOR_KINDS = ("roughness", "heat_treatment", "hard_material", "deep_drilling", "thin_walls")
CONF = ("high", "medium", "low")
DIM_KEYS = ("t", "w", "l", "d", "a", "b")

_NUM = {"type": ["number", "null"]}
_STR = {"type": ["string", "null"]}
RESULT_TOOL = {
    "name": RESULT_TOOL_NAME,
    "description": "Zapíše vyťaženie výkresu. Zavolaj raz na konci so všetkými stranami a položkami.",
    "input_schema": {
        "type": "object",
        "required": ["drawings", "items"],
        "properties": {
            "orderQuantity": {"type": "object", "properties": {"value": _NUM, "source": _STR}},
            "drawings": {"type": "array", "items": {"type": "object", "required": ["page"], "properties": {
                "page": {"type": "integer"}, "drawingNumber": _STR, "sheet": {"type": ["integer", "null"]},
                "sheetsTotal": {"type": ["integer", "null"]}, "title": _STR, "revision": _STR, "material": _STR,
                "heatTreatment": _STR, "notes": {"type": "array", "items": {"type": "string"}},
                "references": {"type": "array", "items": {"type": "object", "properties": {
                    "kind": {"type": "string", "enum": list(REF_KINDS)}, "text": {"type": "string"}}}},
                "timeFactors": {"type": "array", "items": {"type": "object", "properties": {
                    "kind": {"type": "string", "enum": list(TIME_FACTOR_KINDS)}, "text": {"type": "string"}}}}}}},
            "items": {"type": "array", "items": {"type": "object", "required": ["page", "kind", "confidence"], "properties": {
                "page": {"type": "integer"}, "sheet": {"type": ["integer", "null"]}, "assembly": _STR, "position": _STR,
                "quantity": _NUM, "quantityTotal": _NUM, "kind": {"type": "string", "enum": list(KINDS)}, "name": _STR,
                "stock": {"type": ["object", "null"], "properties": {
                    "designation": {"type": "string"}, "shape": {"type": "string", "enum": list(SHAPES)},
                    "dims": {"type": "object", "properties": {k: {"type": "number"} for k in DIM_KEYS}}}},
                "grade": _STR, "stockDimsOnView": {"type": "array", "items": {"type": "number"}},
                "finishedDims": {"type": "array", "items": {"type": "number"}},
                "location": {"type": "object", "properties": {"description": {"type": "string"},
                                                             "bbox": {"type": ["array", "null"], "items": {"type": "number"}}}},
                "confidence": {"type": "string", "enum": list(CONF)}, "confidenceReason": _STR}}},
            "questions": {"type": "array", "items": {"type": "object", "properties": {
                "text": {"type": "string"}, "position": _STR}}},
        },
    },
}


class ChybaVytazenia(RuntimeError):
    """Vyťaženie sa nedá spustiť alebo Claude nevrátil použiteľný výsledok."""


def pokyny() -> str:
    """Text skillu bez hlavičky a bez časti pre ručnú skúšku: rovnaký postup pre Claude Code aj nástroj."""
    text = SKILL.read_text(encoding="utf-8")
    text = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S)
    return text.split("\n## Ručná skúška", 1)[0].strip()


def chyby_vystupu(navrh: dict) -> list[str]:
    v = Draft202012Validator(json.loads(SCHEMA_PATH.read_text(encoding="utf-8")), format_checker=FormatChecker())
    return [f"{'/'.join(map(str, e.absolute_path)) or '$'}: {e.message}" for e in v.iter_errors(navrh)]


def _get(obj: Any, key: str, default: Any = None) -> Any:
    return obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)


def _str(v: Any, limit: int) -> str | None:
    if v is None or isinstance(v, (dict, list)):
        return None
    s = " ".join(str(v).split())
    return s[:limit] or None


def _num(v: Any, *, kladne: bool = False) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    if v != v or v < 0 or (kladne and v == 0):
        return None
    return float(v)


def _int(v: Any) -> int | None:
    return v if isinstance(v, int) and not isinstance(v, bool) and v >= 1 else None


def _nums(v: Any) -> list[float]:
    return [x for x in (_num(y, kladne=True) for y in (v if isinstance(v, list) else [])) if x is not None][:20]


def _bbox(v: Any) -> list[float] | None:
    if not isinstance(v, list) or len(v) != 4 or any(_num(x) is None or x > 1 for x in v):
        return None
    x0, y0, x1, y1 = (float(x) for x in v)
    return [x0, y0, x1, y1] if x1 > x0 and y1 > y0 else None


def normalizuj(surove: list[tuple[str, str, dict]], job_ref: str, *, model: str, api_calls: int, now: datetime) -> dict:
    """Výsledky Clauda (súbor, sha256, vstup nástroja) → návrh podľa schémy. Čo nesedí s pravidlami, vynechá alebo vynuluje."""
    drawings, items, questions = [], [], []
    mnozstvo = {"value": None, "source": None}
    for subor, sha, raw in surove:
        oq = raw.get("orderQuantity") if isinstance(raw.get("orderQuantity"), dict) else {}
        if mnozstvo["value"] is None and _num(oq.get("value"), kladne=True) is not None:
            mnozstvo = {"value": _num(oq["value"]), "source": _str(oq.get("source"), 300)}
        for d in raw.get("drawings") or []:
            if not isinstance(d, dict) or not _int(d.get("page")):
                continue
            refs = [{"kind": r["kind"], "text": _str(r.get("text"), 300)} for r in (d.get("references") or [])
                    if isinstance(r, dict) and r.get("kind") in REF_KINDS and _str(r.get("text"), 300)]
            faktory = [{"kind": f["kind"], "text": _str(f.get("text"), 300)} for f in (d.get("timeFactors") or [])
                       if isinstance(f, dict) and f.get("kind") in TIME_FACTOR_KINDS and _str(f.get("text"), 300)][:20]
            drawings.append({
                "file": subor, "sha256": sha, "page": d["page"], "drawingNumber": _str(d.get("drawingNumber"), 120),
                "sheet": _int(d.get("sheet")), "sheetsTotal": _int(d.get("sheetsTotal")), "title": _str(d.get("title"), 300),
                "revision": _str(d.get("revision"), 60), "material": _str(d.get("material"), 200),
                "heatTreatment": _str(d.get("heatTreatment"), 300),
                "notes": [n for n in (_str(x, 500) for x in (d.get("notes") or [])) if n][:30], "references": refs,
                "timeFactors": faktory})
        for it in raw.get("items") or []:
            if not isinstance(it, dict) or it.get("kind") not in KINDS or not _int(it.get("page")):
                continue
            st = it.get("stock") if isinstance(it.get("stock"), dict) else None
            stock = None
            if st and _str(st.get("designation"), 120):
                dims = st.get("dims") if isinstance(st.get("dims"), dict) else {}
                stock = {"designation": _str(st["designation"], 120),
                         "shape": st.get("shape") if st.get("shape") in SHAPES else "other",
                         "dims": {k: _num(dims[k]) for k in DIM_KEYS if _num(dims.get(k), kladne=True) is not None}}
            loc = it.get("location") if isinstance(it.get("location"), dict) else {}
            conf = it.get("confidence") if it.get("confidence") in CONF else "low"
            items.append({
                "id": f"P{len(items) + 1}", "file": subor, "page": it["page"], "sheet": _int(it.get("sheet")),
                "assembly": _str(it.get("assembly"), 200), "position": _str(it.get("position"), 40),
                "quantity": _num(it.get("quantity")), "quantityTotal": _num(it.get("quantityTotal")),
                "kind": it["kind"], "name": _str(it.get("name"), 300), "stock": stock, "grade": _str(it.get("grade"), 120),
                "stockDimsOnView": _nums(it.get("stockDimsOnView")), "finishedDims": _nums(it.get("finishedDims")),
                "location": {"description": _str(loc.get("description"), 300) or "neuvedené", "bbox": _bbox(loc.get("bbox"))},
                "confidence": conf,
                "confidenceReason": _str(it.get("confidenceReason"), 500) or (None if conf == "high" else "AI neuviedla dôvod"),
                "crop": None})
        pozicie = {}
        for it in items:
            if it["file"] == subor and it["position"]:
                pozicie.setdefault(it["position"], it["id"])
        for q in raw.get("questions") or []:
            text = _str(q.get("text"), 1000) if isinstance(q, dict) else None
            if text:
                questions.append({"text": text, "itemId": pozicie.get(_str(q.get("position"), 40) or "")})
    stamp = now.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    return {"formatVersion": FORMAT_VERSION, "status": "draft", "createdAt": stamp, "model": model, "apiCalls": api_calls,
            "jobRef": job_ref, "orderQuantity": mnozstvo, "drawings": drawings, "items": items, "questions": questions,
            "findings": []}


def poziadavka(pdf: bytes | None, nazov: str, model: str, strany: list[bytes] | None = None) -> dict:
    """Parametre pre client.messages.create. Do textu nejde zákazník ani e-mail.

    ``strany`` = PNG strán so zakrytou pečiatkou (ADR-0039); vtedy PDF do Claude nejde vôbec.
    Bez nich (zakrytie vypnuté na prechodné obdobie) ide pôvodný PDF ako dokument."""
    if strany is not None:
        obsah: list[dict] = []
        for i, png in enumerate(strany, 1):
            obsah += [{"type": "text", "text": f"Strana {i} z {len(strany)} (rohová pečiatka je zakrytá):"},
                      {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                                   "data": base64.b64encode(png).decode("ascii")}}]
    else:
        obsah = [{"type": "document", "source": {"type": "base64", "media_type": "application/pdf",
                                                 "data": base64.b64encode(pdf or b"").decode("ascii")}, "title": nazov}]
    return {
        "model": model, "max_tokens": MAX_TOKENS, "system": pokyny(), "tools": [RESULT_TOOL],
        "messages": [{"role": "user", "content": obsah + [
            {"type": "text", "text": f"Vyťaž výkres „{nazov}“ podľa pokynov a zapíš ho nástrojom {RESULT_TOOL_NAME}."}]}],
    }


def _as_param(block: Any) -> Any:
    """Blok odpovede späť do správy (ako v hladanie_cien)."""
    return block if isinstance(block, dict) else block.model_dump(exclude_none=True)


def vytaz_subor(pdf: bytes | None, nazov: str, client: Any, model: str, strany: list[bytes] | None = None) -> tuple[dict, int]:
    """Bez vynúteného nástroja (tool_choice), lebo niektoré modely ho nepodporujú (napr. s rozšíreným
    uvažovaním). Ak Claude nástroj nezavolá, dostane krátku pripomienku a skúsi to znova."""
    req = poziadavka(pdf, nazov, model, strany)
    messages = req.pop("messages")
    for calls in range(1, MAX_REQUESTS + 1):
        resp = client.messages.create(messages=messages, **req)
        content = list(_get(resp, "content", []) or [])
        for block in content:
            if _get(block, "type") == "tool_use" and _get(block, "name") == RESULT_TOOL_NAME:
                raw = _get(block, "input") or {}
                return (raw if isinstance(raw, dict) else {}), calls
        if _get(resp, "stop_reason") == "max_tokens":
            raise ChybaVytazenia(f"{nazov}: odpoveď presiahla limit dĺžky (príliš veľa položiek na jednom výkrese).")
        messages = messages + [{"role": "assistant", "content": [_as_param(b) for b in content] or "…"},
                               {"role": "user", "content": f"Zapíš výsledok nástrojom {RESULT_TOOL_NAME}, iba raz."}]
    raise ChybaVytazenia(f"{nazov}: Claude nevrátil formulár ani po {MAX_REQUESTS} pokusoch.")


def vykresy_zakazky(zakazka: dict) -> list[dict]:
    return [f for f in zakazka["subory"] if f.get("category") == "drawing" and f["path"].lower().endswith(".pdf")]


def vytaz(sklad: Any, job_ref: str, client: Any, *, model: str = DEFAULT_MODEL, vyrezy: bool = True,
          now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
          priebeh: Callable[[int, int, str], None] | None = None) -> dict:
    """Celý krok: kontrola povolenia, vyťaženie každého PDF, úprava, kontroly, výrezy, uloženie návrhu.

    ``priebeh(hotovo, celkom, text)`` dostane stav pred každým krokom (výkresy + kontroly a výrezy)."""
    hlas = priebeh or (lambda *_: None)
    z = sklad.zakazka(job_ref)
    if z.get("aiPovolene") is not True:
        raise ChybaVytazenia(f"{job_ref}: manifest nemá aiProcessingAllowed: true (ADR-0019). Výkresy nejdú do AI.")
    subory = vykresy_zakazky(z)
    if not subory:
        raise ChybaVytazenia(f"{job_ref}: zákazka nemá PDF výkres v kategórii Výkresy.")
    from . import zakrytie as ZK
    if ZK.zapnute():  # bez potvrdeného zakrytia pečiatky výkres do AI nejde (ADR-0039)
        nepotvrdene = [f["path"] for f in subory if not ZK.potvrdene(sklad, job_ref, f["path"])]
        if nepotvrdene:
            raise ChybaVytazenia(f"{job_ref}: zakrytie pečiatky nie je potvrdené pri {', '.join(nepotvrdene)} (ADR-0039).")
    surove, volania = [], 0
    celkom = len(subory) + 1  # každý výkres + kontroly a výrezy
    for i, f in enumerate(subory):
        hlas(i, celkom, f"AI číta výkres {i + 1} z {len(subory)}: {Path(f['path']).name}")
        cesta = sklad.cesta_suboru(job_ref, f["path"])
        pdf = cesta.read_bytes()
        if len(pdf) > MAX_PDF_BYTES:
            raise ChybaVytazenia(f"{f['path']}: súbor je väčší než {MAX_PDF_BYTES // 1024 // 1024} MB.")
        strany = None
        if ZK.zapnute():
            try:
                strany = ZK.strany_pre_ai(sklad, job_ref, f["path"])
            except ZK.ChybaZakrytia as e:
                raise ChybaVytazenia(str(e)) from None
        raw, calls = vytaz_subor(None if strany is not None else pdf, Path(f["path"]).name, client, model, strany)
        surove.append((f["path"], hashlib.sha256(pdf).hexdigest(), raw))
        volania += calls
    hlas(len(subory), celkom, "Program kontroluje údaje a vyrezáva miesta z výkresov")
    navrh = normalizuj(surove, job_ref, model=model, api_calls=volania, now=now())
    navrh["findings"] = KO.skontroluj(navrh, z["subory"])
    if vyrezy:
        try:
            from . import vyrezy as VY
        except ImportError:  # bez .[pdf] ostane návrh bez obrázkov
            VY = None
        if VY is not None:
            VY.dopln_vyrezy(navrh, sklad, job_ref)
    chyby = chyby_vystupu(navrh)
    if chyby:
        raise ChybaVytazenia("Návrh nezodpovedá formátu: " + "; ".join(chyby[:5]))
    uloz(sklad, navrh)
    audit("drawing.extract", job=job_ref, files=len(subory), items=len(navrh["items"]), calls=volania, masked=ZK.zapnute(),
          errors=sum(1 for n in navrh["findings"] if n["severity"] == "error"))
    return navrh


def cesta_navrhu(sklad: Any, job_ref: str) -> Path:
    return sklad.intake / "_eos" / "vytazenia" / f"{job_ref}.json"


def uloz(sklad: Any, navrh: dict) -> Path:
    p = cesta_navrhu(sklad, navrh["jobRef"])
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(navrh, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, p)
    return p


def nacitaj(sklad: Any, job_ref: str) -> dict | None:
    p = cesta_navrhu(sklad, job_ref)
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def _make_client():
    try:
        import anthropic
    except ImportError:
        raise SystemExit("Chýba balík anthropic. Nainštaluj: python -m pip install -e '.[ai]'")
    from .chat_client import settings

    key, _ = settings()
    if not key:
        raise SystemExit("Chýba API kľúč: premenná ANTHROPIC_API_KEY alebo systemd credential anthropic_key.")
    return anthropic.Anthropic(api_key=key)


def main(argv: list[str] | None = None, client: Any = None) -> int:
    from scripts.web.sklad import Sklad

    p = argparse.ArgumentParser(prog="python -m scripts.ai.vytazenie_vykresu", description="Vyťaženie výkresov zákazky (ADR-0034).")
    p.add_argument("zakazka", help="číslo zákazky, napr. JOB-2026-0001")
    p.add_argument("--intake", type=Path, default=ROOT / "intake")
    p.add_argument("--model", default=os.environ.get("EOS_AI_MODEL", DEFAULT_MODEL))
    p.add_argument("--bez-vyrezov", action="store_true", help="nevyrezávať obrázky z výkresov")
    a = p.parse_args(argv)
    sklad = Sklad(a.intake)
    try:
        navrh = vytaz(sklad, a.zakazka, client or _make_client(), model=a.model, vyrezy=not a.bez_vyrezov)
    except KeyError:
        print(f"Zákazka {a.zakazka} nie je v {a.intake}.", file=sys.stderr)
        return 2
    except ChybaVytazenia as e:
        print(str(e), file=sys.stderr)
        return 1
    except Exception as e:  # chyba Claude API (sieť, kľúč, limity); bez výpisu kľúča
        print(f"Chyba Claude API: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    pocty = {s: sum(1 for n in navrh["findings"] if n["severity"] == s) for s in ("error", "question", "info")}
    print(f"{len(navrh['items'])} položiek z {len(navrh['drawings'])} strán, {navrh['apiCalls']} volaní API. "
          f"Nálezy: {pocty['error']} chýb, {pocty['question']} otázok, {pocty['info']} info. "
          f"Uložené: {cesta_navrhu(sklad, a.zakazka)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
