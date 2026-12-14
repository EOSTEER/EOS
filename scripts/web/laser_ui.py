"""Stránky EOS Laser (ADR-0036, ADR-0037): rýchla kalkulačka, profily, diely zákazky, balíky, dodávatelia.

Výkres sa ukladá iba do priečinka zákazky (manifest, kontrolný súčet), v rýchlej kalkulačke sa neukladá.
Profily a diely sú v intake/_eos/laser/ mimo gitu. Výsledok ceny je návrh pre technológa.
Schválenie a zmenu profilov smú obmedziť zoznamy EOS_LASER_APPROVERS a EOS_LASER_RATES.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from urllib.parse import urlsplit
from email.message import EmailMessage
from pathlib import Path

from fastapi import HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from starlette.datastructures import UploadFile

from scripts.audit import audit
from scripts.calc import dxf as D
from scripts.calc import firma as F
from scripts.calc import laser as L
from scripts.calc import laser_package as PK
from scripts.calc import laser_parts as LP
from scripts.calc import laser_profiles as PR
from scripts import prevadzka as P

from .tailnet_identity import require_permission

MAX_DXF_BYTES = 5 * 1024 * 1024  # technický limit nahrávania, nie výrobný údaj
MAX_PDF_BYTES = 20 * 1024 * 1024
SOURCES = {"N": "N – norma", "L": "L – literatúra", "P": "P – prax", "V": "V – overené výrobou", "W": "W – web, orientačná cena"}
GEOMETRY_FIELDS = ("dlzka", "prepichy", "sirka", "vyska", "plocha", "dielov")
COOKIE = "eos_kto"
SUGGESTIONS = json.loads((Path(__file__).resolve().parents[1] / "calc" / "laser_dodavatelia_navrhy.json").read_text(encoding="utf-8"))
LASER_CATEGORY = "Laserové rezanie"


def _key(text) -> str:
    return "".join(ch for ch in str(text or "").casefold() if ch.isalnum())


def _domain(url) -> str:
    host = urlsplit(url if "//" in str(url or "") else f"//{url or ''}").hostname or ""
    return host.removeprefix("www.")


def _num(raw, *, integer: bool = False) -> float | int | None:
    text = str(raw or "").replace(",", ".").replace(" ", "").replace(" ", "")
    if not text:
        return None
    v = float(text)
    if v < 0 or v != v or v == float("inf"):
        raise ValueError
    return int(round(v)) if integer else v


def _sk(v: float, digits: int) -> str:
    return f"{v:.{digits}f}".replace(".", ",")


def _value(form, prefix: str, errors: list[str], label: str) -> dict:
    try:
        v = _num(form.get(f"{prefix}-value"))
    except ValueError:
        errors.append(f"{label}: hodnota musí byť nezáporné číslo")
        v = None
    src = form.get(f"{prefix}-source") or None
    ref = str(form.get(f"{prefix}-ref") or "").strip()[:300] or None
    return {"value": v, "source": src if src in SOURCES else None, "reference": ref}


def rates_from_form(form) -> tuple[dict, list[str]]:
    """Zloží sadzby z formulára profilu. Vráti (sadzby, chyby)."""
    errors: list[str] = []
    rates = L.empty_rates()
    rates["machine"] = str(form.get("machine") or "").strip()[:200] or None
    for key, (label, _, _) in L.GENERAL.items():
        rates["general"][key] = _value(form, f"g-{key}", errors, label)
    indexes = sorted({int(m.group(1)) for k in form.keys() if (m := re.fullmatch(r"m-(\d+)-name", k))})
    for i in indexes + ["new"]:
        p = f"m-{i}"
        name = str(form.get(f"{p}-name") or "").strip()[:120]
        if form.get(f"{p}-del") or not name:
            continue
        taken = {m["id"] for m in rates["materials"]}
        mid = str(form.get(f"{p}-id") or "")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", mid) or mid in taken:
            mid = L.slug(name, taken)
        mat = {"id": mid, "name": name,
               "densityKgM3": _value(form, f"{p}-density", errors, f"{name} – hustota"),
               "priceEurPerKg": _value(form, f"{p}-price", errors, f"{name} – cena"), "thicknesses": []}
        rows = sorted({m.group(1) for k in form.keys() if (m := re.fullmatch(rf"{p}-t-(\d+|new)-thickness", k))},
                      key=lambda x: (x == "new", int(x) if x.isdigit() else 0))
        for j in rows:
            t = f"{p}-t-{j}"
            if form.get(f"{t}-del") or not str(form.get(f"{t}-thickness") or "").strip():
                continue
            try:
                th = _num(form.get(f"{t}-thickness"))
                speed, pierce = _num(form.get(f"{t}-speed")), _num(form.get(f"{t}-pierce"))
                if not th or speed == 0:
                    raise ValueError
            except ValueError:
                errors.append(f"{name}: hrúbka a rýchlosť musia byť kladné čísla, prepich nezáporný")
                continue
            src = form.get(f"{t}-source") or None
            mat["thicknesses"].append({"thicknessMm": th, "cutSpeedMPerMin": speed, "pierceS": pierce,
                                       "source": src if src in SOURCES else None,
                                       "reference": str(form.get(f"{t}-ref") or "").strip()[:300] or None})
        mat["thicknesses"].sort(key=lambda r: r["thicknessMm"])
        rates["materials"].append(mat)
    return rates, errors


def geometry_from_form(form) -> tuple[dict | None, list[str]]:
    values, errors = {}, []
    for key in GEOMETRY_FIELDS:
        try:
            values[key] = _num(form.get(key), integer=key in ("prepichy", "dielov"))
        except ValueError:
            errors.append(f"Pole „{key}“ musí byť nezáporné číslo.")
    if errors or not values.get("dlzka"):
        return None, errors
    return {"cutLengthMm": values["dlzka"], "pierces": values.get("prepichy") or 0,
            "widthMm": values.get("sirka") or 0.0, "heightMm": values.get("vyska") or 0.0,
            "netAreaMm2": values.get("plocha") or 0.0, "parts": values.get("dielov") or 1}, errors


def preview_of(analysed: dict) -> dict:
    b = analysed["bbox"]
    pad = max(b["w"], b["h"]) * 0.04 or 1.0
    return {"paths": D.svg_paths(analysed), "w": b["w"], "h": b["h"],
            "viewBox": f"{b['x0'] - pad:.2f} {-b['y1'] - pad:.2f} {b['w'] + 2 * pad:.2f} {b['h'] + 2 * pad:.2f}"}


def register(app, sablony, intake: Path, sklad=None, prevadzka: P.Prevadzka | None = None,
             next_quote_number=None, gmail_provider=None) -> None:
    laser_dir = intake / "_eos" / "laser"
    profiles, jobs = PR.Profiles(laser_dir), LP.LaserJobs(laser_dir)

    def dxf_layers() -> dict | None:
        """Vrstvy rezu a ohybu z nastavení firmy (otázka 68); bez nastavenia sa reže všetko."""
        try:
            return F.nacitaj(intake / "_eos" / "firma.json").get("laserVrstvy")
        except ValueError:
            return None
    sablony.env.globals.update(LASER_GENERAL=L.GENERAL, LASER_USAGE=L.USAGE, LASER_DEFAULT_USAGE=L.DEFAULT_USAGE, LASER_SOURCES=SOURCES,
                               LASER_COMMERCIAL=L.COMMERCIAL, LASER_MODES=L.MODES, LASER_STATUS=LP.STATUS,
                               LASER_CLASS=LP.CLASSIFICATION, LASER_VALUES=LP.VALUES, LASER_KINDS=PR.KINDS,
                               LASER_PURPOSES=PK.PURPOSES, LASER_REQUIRED=LP.REQUIRED, laser_status=LP.status)

    # --- spoločné ---------------------------------------------------------------------------
    def who(request: Request, form=None) -> str | None:
        name = str(form.get("kto") or "").strip()[:120] if form is not None else ""
        return name or request.cookies.get(COOKIE) or None

    def remember(resp, form):
        name = str(form.get("kto") or "").strip()[:120]
        if name:
            resp.set_cookie(COOKIE, name, max_age=60 * 60 * 24 * 365, samesite="strict", httponly=True)
        return resp

    def allowed(request: Request, setting: str) -> None:
        require_permission(request, setting)

    def profile_or_none(profile_id: str | None, version: int | None = None) -> dict | None:
        if not profile_id:
            return None
        try:
            return profiles.get(profile_id, version)
        except (KeyError, ValueError):
            return None

    def default_profile_id(kind: str = "internal") -> str | None:
        found = profiles.list(kind)
        return found[0]["id"] if found else None

    def job_or_404(job_ref: str) -> tuple[dict, dict]:
        if sklad is None:
            raise HTTPException(404)
        try:
            return sklad.zakazka(job_ref), jobs.load(job_ref)
        except KeyError:
            raise HTTPException(404, f"Zákazka {job_ref} nie je v intake/") from None

    def rates_for(p: dict) -> dict | None:
        if p["approval"] and p["approval"]["profileId"]:
            return profile_or_none(p["approval"]["profileId"], p["approval"]["profileVersion"])
        return profile_or_none(p["pricing"]["profileId"] or default_profile_id())

    def part_result(p: dict) -> dict | None:
        return LP.price(p, rates_for(p))

    def ai_allowed(z: dict) -> bool:
        return z.get("aiPovolene") is True

    # --- rýchla kalkulačka (ADR-0036) -------------------------------------------------------
    def quick_page(request: Request, ctx: dict, status: int = 200):
        internal = profiles.list("internal")
        pid = ctx.get("f", {}).get("profil") or (internal[0]["id"] if internal else None)
        base = {"active": "laser", "rates": profile_or_none(pid) or L.empty_rates(), "profiles": internal,
                "profile_id": pid, "rates_error": None, "f": {}, "geo": None, "preview": None, "result": None,
                "errors": [], "warnings": [], "filename": None, "manual": False}
        base.update(ctx)
        return sablony.TemplateResponse(request, "laser.html", base, status_code=status)

    @app.get("/laser", response_class=HTMLResponse)
    def laser_page(request: Request):
        return quick_page(request, {})

    @app.post("/laser", response_class=HTMLResponse)
    async def laser_calc(request: Request):
        form = await request.form()
        f = {k: str(v) for k, v in form.items() if not isinstance(v, UploadFile)}
        rates = profile_or_none(f.get("profil") or default_profile_id()) or L.empty_rates()
        errors, warnings, preview, filename, analysed = [], [], None, None, None
        upload = form.get("subor")
        if isinstance(upload, UploadFile) and upload.filename:
            data = await upload.read(MAX_DXF_BYTES + 1)
            await upload.close()
            filename = upload.filename[:120]
            if len(data) > MAX_DXF_BYTES:
                errors.append(f"Súbor je väčší ako {MAX_DXF_BYTES // (1024 * 1024)} MB.")
            else:
                try:
                    analysed = D.analyse(data.decode("utf-8", errors="replace"), layers=dxf_layers())
                except D.DxfError as e:
                    errors.append(str(e))
            if analysed:
                warnings = [i["message"] for i in analysed["issues"]]
                preview = preview_of(analysed)
                audit("laser.dxf", sha=hashlib.sha256(data).hexdigest()[:12], pierces=analysed["pierces"],
                      length_mm=round(analysed["cutLengthMm"]))
        manual = bool(form.get("rucne")) or analysed is None
        if analysed and not manual:
            rects = analysed["partRects"]
            f.update(dlzka=_sk(analysed["cutLengthMm"], 1), prepichy=str(analysed["pierces"]),
                     plocha=_sk(analysed["netAreaMm2"], 0), dielov=str(analysed["parts"]),
                     sirka=_sk(max((r[0] for r in rects), default=analysed["bbox"]["w"]), 1),
                     vyska=_sk(max((r[1] for r in rects), default=analysed["bbox"]["h"]), 1))
            geo = {"cutLengthMm": analysed["cutLengthMm"], "pierces": analysed["pierces"],
                   "netAreaMm2": analysed["netAreaMm2"], "partRects": rects, "parts": analysed["parts"]}
        else:
            geo, geo_errors = geometry_from_form(form)
            errors += geo_errors
        result = None
        try:
            qty = max(1, _num(form.get("kusov"), integer=True) or 1)
            bends = _num(form.get("ohyby"), integer=True) or 0
            thickness = _num(form.get("hrubka"))
        except ValueError:
            errors.append("Počet kusov, ohyby a hrúbka musia byť nezáporné čísla.")
            qty, bends, thickness = 1, 0, None
        # Predvolene netto plocha (otázka 60), ale iba keď je plocha známa; inak obdĺžnik.
        usage = f.get("spotreba") if f.get("spotreba") in L.USAGE else (
            L.DEFAULT_USAGE if geo and geo.get("netAreaMm2") else "bbox")
        f.setdefault("spotreba", usage)
        commercial = f.get("obchod") if f.get("obchod") in L.COMMERCIAL else "markup"
        if geo and thickness and f.get("material"):
            result = L.calculate(geo, rates, f["material"], thickness, qty, bends, usage, commercial)
        return quick_page(request, {"f": f, "rates": rates, "geo": geo, "preview": preview, "result": result,
                                    "errors": errors, "warnings": warnings, "filename": filename,
                                    "manual": manual and analysed is not None})

    @app.get("/laser/navod", response_class=HTMLResponse)
    def laser_manual(request: Request):
        """Používateľský návod EOS Laser (statická stránka s fiktívnymi snímkami obrazovky)."""
        return sablony.TemplateResponse(request, "laser_navod.html", {"active": "laser"})

    # --- profily s verziami ---------------------------------------------------------------
    def rates_page_ctx(request, pid, rates, chyby, ok, readonly, kto):
        names = sorted({s["name"] for s in (prevadzka.list("dodavatelia") if prevadzka else [])
                        if "laser" in (s.get("category", "") + " " + s.get("supplies", "")).casefold()}
                       | {s["name"] for s in SUGGESTIONS["suppliers"]}, key=str.casefold)
        return {"active": "laser", "profiles": profiles.list(), "rates": rates, "profile_id": pid, "supplier_names": names,
                "versions": profiles.versions(pid) if pid else [], "chyby": chyby, "ok": ok,
                "readonly": readonly, "kto": kto}

    @app.get("/laser/sadzby", response_class=HTMLResponse)
    def rates_page(request: Request, profil: str = "", verzia: int | None = None, ok: str = ""):
        found = profiles.list()
        pid = profil or (found[0]["id"] if found else "")
        rates = profile_or_none(pid, verzia) if pid else None
        latest = (profiles.versions(pid) or [0])[-1] if pid else 0
        return sablony.TemplateResponse(request, "laser_sadzby.html", rates_page_ctx(
            request, pid, rates, [], ok, bool(verzia and verzia != latest), who(request)))

    @app.post("/laser/sadzby/novy", response_class=HTMLResponse)
    async def profile_create(request: Request):
        allowed(request, "EOS_LASER_RATES")
        form = await request.form()
        try:
            pid = profiles.create(str(form.get("name") or ""), str(form.get("kind") or ""), who(request, form))
        except ValueError as e:
            raise HTTPException(422, str(e)) from None
        audit("laser.profile.created", profile=pid)
        return remember(RedirectResponse(f"/laser/sadzby?profil={pid}", status_code=303), form)

    @app.post("/laser/sadzby", response_class=HTMLResponse)
    async def rates_save(request: Request):
        allowed(request, "EOS_LASER_RATES")
        form = await request.form()
        pid = str(form.get("profil") or "")
        current = profile_or_none(pid)
        if current is None:
            raise HTTPException(404, "Profil neexistuje.")
        rates, errors = rates_from_form(form)
        version = None
        if not errors:
            try:
                version = profiles.save(pid, rates, who(request, form))
            except ValueError as e:
                errors.append(str(e))
        if errors:
            rates["profile"] = current["profile"]
            return sablony.TemplateResponse(request, "laser_sadzby.html", rates_page_ctx(
                request, pid, rates, errors, "", False, who(request, form)), status_code=422)
        audit("laser.rates.saved", profile=pid, version=version, materials=len(rates["materials"]))
        return remember(RedirectResponse(f"/laser/sadzby?profil={pid}&ok=1", status_code=303), form)

    # --- dodávatelia laseru: návrhy z webu, vlastné firmy, história cien ------------------
    def known_suppliers() -> list[dict]:
        return prevadzka.list("dodavatelia") if prevadzka else []

    def is_known(s: dict, known: list[dict]) -> dict | None:
        for k in known:
            if _key(k.get("name")) == _key(s.get("name")) or (s.get("web") and _domain(k.get("web")) == _domain(s["web"])):
                return k
        return None

    def add_supplier(record: dict) -> dict:
        known = known_suppliers()
        existing = is_known(record, known)
        if existing:
            return existing
        base = P.slug(record["name"], "d")
        record["id"] = base if not any(r["id"] == base for r in known) else P.new_id("d")
        return prevadzka.save("dodavatelia", record)

    @app.post("/laser/dodavatelia/pridat", response_class=HTMLResponse)
    async def supplier_add(request: Request):
        if prevadzka is None:
            raise HTTPException(503)
        form = await request.form()
        if form.get("navrh") is not None:
            try:
                s = SUGGESTIONS["suppliers"][int(str(form.get("navrh")))]
            except (ValueError, IndexError):
                raise HTTPException(404, "Neznámy návrh.") from None
            record = {"name": s["name"], "category": LASER_CATEGORY, "status": "verify",
                      "supplies": s["supplies"], "location": s.get("location") or "", "web": s.get("web") or "",
                      "email": s.get("email") or "",
                      "note": f"Návrh z webu ({s['source']}, zistené {SUGGESTIONS['found']}). Overiť kontakt, e-mail na dopyty a ponuku."}
        else:
            name, email = str(form.get("name") or "").strip()[:300], str(form.get("email") or "").strip()[:300]
            if not name:
                return supplier_page(request, err=["Vyplňte názov firmy."], status=422)
            if email and ("@" not in email or " " in email):
                return supplier_page(request, err=["E-mail nemá správny tvar."], status=422)
            record = {"name": name, "category": LASER_CATEGORY, "status": "verify",
                      "supplies": str(form.get("supplies") or "").strip()[:500] or "Laserové rezanie",
                      "location": str(form.get("location") or "").strip()[:300],
                      "web": str(form.get("web") or "").strip()[:300], "email": email,
                      "note": str(form.get("note") or "").strip()[:1000]}
        try:
            saved = add_supplier({k: v for k, v in record.items() if v != ""} | {"name": record["name"]})
        except P.RecordError as e:
            return supplier_page(request, err=[str(e)], status=422)
        audit("laser.supplier.added", supplier=saved["id"])
        return RedirectResponse(f"/laser/dodavatelia?ok={saved['id']}", status_code=303)

    def supplier_page(request: Request, ok: str = "", err: list[str] | None = None, status: int = 200):
        known = known_suppliers()
        mine = sorted((s for s in known if "laser" in (s.get("category", "") + " " + s.get("supplies", "")).casefold()),
                      key=lambda s: s.get("name", "").casefold())
        suggestions = [{**s, "idx": i, "known": is_known(s, known)} for i, s in enumerate(SUGGESTIONS["suppliers"])]
        added = next((s for s in known if s["id"] == ok), None) if ok else None
        return sablony.TemplateResponse(request, "laser_dodavatelia.html", {
            "active": "laser", "rows": price_history(), "mine": mine, "suggestions": suggestions,
            "found": SUGGESTIONS["found"], "added": added, "err": err or []}, status_code=status)

    @app.get("/laser/dodavatelia", response_class=HTMLResponse)
    def supplier_history(request: Request, ok: str = ""):
        return supplier_page(request, ok)

    def price_history() -> list[dict]:
        rows = []
        for path in sorted(jobs.root.glob("JOB-*.json")) if jobs.root.is_dir() else []:
            try:
                job = jobs.load(path.stem)
            except (KeyError, ValueError):
                continue
            for o in job.get("supplierOffers", []):
                for it in o["items"]:
                    p = next((x for x in job["parts"] if x["id"] == it["partId"]), None)
                    if p:
                        rows.append({"jobRef": job["jobRef"], "supplier": o["supplier"], "at": o["at"],
                                     "part": p["partNumber"], "material": LP.value(p, "material"),
                                     "thickness": LP.value(p, "thicknessMm"), "qty": LP.value(p, "quantity"),
                                     "unit": it["unitPriceEur"], "lead": o["leadTimeDays"], "source": o["source"]})
        rows.sort(key=lambda r: r["at"], reverse=True)
        return rows

    # --- diely zákazky (fázy 1b–4) ---------------------------------------------------------
    def job_page(request: Request, job_ref: str, msg: list[str] | None = None, err: list[str] | None = None,
                 status: int = 200):
        z, job = job_or_404(job_ref)
        results = {p["id"]: part_result(p) for p in job["parts"]}
        suppliers = sorted((s for s in prevadzka.list("dodavatelia") if s.get("email")),
                           key=lambda s: (s.get("name") or "").casefold()) if prevadzka else []
        spolu = L.job_total(results)  # príprava a minimum raz za zákazku (otázka 71)
        total = spolu["totalEur"]
        mat_names = {}
        for p in job["parts"]:
            mid = LP.value(p, "material")
            mats = (rates_for(p) or {}).get("materials", [])
            mat_names[p["id"]] = next((m["name"] for m in mats if m["id"] == mid), mid)
        return sablony.TemplateResponse(request, "laser_zakazka.html", {"mat_names": mat_names,
            "active": "zakazky", "z": z, "job": job, "results": results, "total": total, "spolu": spolu,
            "suppliers": suppliers, "comparison": PK.compare_offers(job), "msg": msg or [], "err": err or [],
            "kto": who(request), "ai_allowed": ai_allowed(z), "cam_dir": os.environ.get("EOS_LASER_CAM_DIR"),
            "counts": {s: sum(1 for p in job["parts"] if LP.status(p) == s) for s in LP.STATUS}},
            status_code=status)

    def save_and_back(job: dict, url: str, form, msg: str = ""):
        jobs.save(job)
        sep = "&" if "?" in url else "?"
        return remember(RedirectResponse(url + (f"{sep}ok={msg}" if msg else ""), status_code=303), form)

    @app.get("/zakazka/{job_ref}/laser", response_class=HTMLResponse)
    def job_laser(request: Request, job_ref: str, ok: str = ""):
        return job_page(request, job_ref, [ok] if ok else None)

    @app.post("/zakazka/{job_ref}/laser/subory", response_class=HTMLResponse)
    async def job_upload(request: Request, job_ref: str):
        _, job = job_or_404(job_ref)
        form = await request.form()
        kto, msgs, errs, new_pdf = who(request, form), [], [], False
        uploads = [u for u in form.getlist("subory") if isinstance(u, UploadFile) and u.filename]
        if not uploads:
            return job_page(request, job_ref, err=["Vyberte aspoň jeden súbor DXF alebo PDF."], status=422)
        given_number = str(form.get("cislo") or "").strip()
        revision = str(form.get("revizia") or "").strip()
        for u in uploads:
            ext = Path(u.filename).suffix.lower()
            limit = MAX_PDF_BYTES if ext == ".pdf" else MAX_DXF_BYTES
            data = await u.read(limit + 1)
            await u.close()
            if ext not in (".dxf", ".pdf"):
                errs.append(f"{u.filename}: podporované sú iba DXF a PDF (STEP a zoznamy dielov neskôr).")
                continue
            if len(data) > limit:
                errs.append(f"{u.filename}: súbor je väčší ako {limit // (1024 * 1024)} MB.")
                continue
            number = given_number if len(uploads) == 1 and given_number else Path(u.filename).stem
            try:
                rel = sklad.uloz_podklad(job_ref, "vykresy", u.filename, data)
                info = {"path": rel, "name": Path(rel).name, "sha256": hashlib.sha256(data).hexdigest()}
                if ext == ".pdf":
                    _, m = LP.add_pdf(job, number, revision, info, kto)
                    new_pdf = True
                else:
                    analysis, error = None, None
                    try:
                        analysis = D.analyse(data.decode("utf-8", errors="replace"), layers=dxf_layers())
                    except D.DxfError as e:
                        error = str(e)
                    _, m = LP.add_drawing(job, number, revision, info, analysis, error, kto)
                msgs.append(m)
                audit("laser.upload", job=job_ref, kind=ext[1:], sha=info["sha256"][:12])
            except ValueError as e:
                errs.append(f"{u.filename}: {e}")
        jobs.save(job)
        on_pdf = getattr(app.state, "laser_on_pdf", None)
        if new_pdf and on_pdf:  # nový PDF výkres → automatické vyťaženie (ADR-0034), ak má zákazka povolené AI
            on_pdf(job_ref)
        return remember(job_page(request, job_ref, msgs, errs, 422 if errs and not msgs else 200), form)

    def _actual(p: dict, result: dict | None) -> dict | None:
        if not p.get("actuals") or not result or not result.get("time"):
            return None
        last, est = p["actuals"][-1], result["time"]["perPieceMin"]
        return {**last, "estimate": est, "deviation": (last["cutTimeMinPerPiece"] - est) / est * 100 if est else None}

    def part_page(request: Request, job_ref: str, part_id: str, msg=None, err=None, status: int = 200):
        z, job = job_or_404(job_ref)
        try:
            p = LP.part(job, part_id)
        except KeyError:
            raise HTTPException(404, "Diel neexistuje.") from None
        preview = None
        if p["file"]:
            try:
                path = (z["priecinok"] / p["file"]["path"]).resolve()
                if path.is_relative_to(z["priecinok"].resolve()):
                    preview = preview_of(D.analyse(path.read_text(encoding="utf-8", errors="replace"), layers=dxf_layers()))
            except (OSError, D.DxfError):
                preview = None
        rates = rates_for(p)
        result = LP.price(p, rates)
        return sablony.TemplateResponse(request, "laser_diel.html", {
            "active": "zakazky", "z": z, "job": job, "p": p, "preview": preview, "rates": rates,
            "result": result, "extra_issues": LP.small_features(p, rates),
            "internal": profiles.list("internal"), "supplier_profiles": profiles.list("supplier"),
            "offers": [o for o in job.get("supplierOffers", []) if any(i["partId"] == p["id"] for i in o["items"])],
            "history": [h for h in job["history"] if h["part"] == p["id"]], "msg": msg or [], "err": err or [],
            "kto": who(request), "ai_allowed": ai_allowed(z), "actual": _actual(p, result)}, status_code=status)

    @app.get("/zakazka/{job_ref}/laser/{part_id}", response_class=HTMLResponse)
    def job_part(request: Request, job_ref: str, part_id: str, ok: str = ""):
        return part_page(request, job_ref, part_id, [ok] if ok else None)

    async def part_action(request: Request, job_ref: str, part_id: str, action):
        _, job = job_or_404(job_ref)
        form = await request.form()
        try:
            LP.part(job, part_id)
            message = action(job, form, who(request, form))
        except KeyError:
            raise HTTPException(404, "Diel neexistuje.") from None
        except ValueError as e:
            return part_page(request, job_ref, part_id, err=[str(e)], status=422)
        return save_and_back(job, f"/zakazka/{job_ref}/laser/{part_id}", form, message or "")

    @app.post("/zakazka/{job_ref}/laser/{part_id}/pole/{key}", response_class=HTMLResponse)
    async def part_value(request: Request, job_ref: str, part_id: str, key: str):
        if key not in LP.VALUES:
            raise HTTPException(404)

        def act(job, f, w):
            LP.set_value(job, part_id, key, str(f.get("hodnota") or ""), str(f.get("dovod") or ""), w)
            return "Uložené."
        return await part_action(request, job_ref, part_id, act)

    @app.post("/zakazka/{job_ref}/laser/{part_id}/cena", response_class=HTMLResponse)
    async def part_pricing(request: Request, job_ref: str, part_id: str):
        def act(job, f, w):
            mode = str(f.get("mode") or "internal")
            offer = PK.offer_for_part(job, str(f.get("offer")), part_id) if mode == "external" and f.get("offer") else None
            LP.set_pricing(job, part_id, {"mode": mode, "profileId": str(f.get("profil") or "") or None,
                                          "commercial": str(f.get("commercial") or "markup"),
                                          "usage": str(f.get("usage") or "bbox"), "offer": offer}, w)
            return "Spôsob ceny uložený."
        return await part_action(request, job_ref, part_id, act)

    @app.post("/zakazka/{job_ref}/laser/{part_id}/schvalit", response_class=HTMLResponse)
    async def part_approve(request: Request, job_ref: str, part_id: str):
        allowed(request, "EOS_LASER_APPROVERS")

        def act(job, f, w):
            if not w:
                raise ValueError("Schválenie potrebuje meno technológa.")
            p = LP.part(job, part_id)
            rates = rates_for(p)
            LP.approve(job, part_id, w, LP.price(p, rates), (rates or {}).get("profile"),
                       unfolding_confirmed=f.get("rozvin") == "ano")
            audit("laser.approve", job=job_ref, part=part_id)
            return "Diel je schválený pre výrobu."
        return await part_action(request, job_ref, part_id, act)

    @app.post("/zakazka/{job_ref}/laser/{part_id}/zrusit-schvalenie", response_class=HTMLResponse)
    async def part_unapprove(request: Request, job_ref: str, part_id: str):
        allowed(request, "EOS_LASER_APPROVERS")

        def act(job, f, w):
            LP.unapprove(job, part_id, w, str(f.get("dovod") or ""))
            return "Schválenie zrušené."
        return await part_action(request, job_ref, part_id, act)

    @app.post("/zakazka/{job_ref}/laser/{part_id}/cad", response_class=HTMLResponse)
    async def part_cad(request: Request, job_ref: str, part_id: str):
        def act(job, f, w):
            p = LP.part(job, part_id)
            reason = str(f.get("dovod") or "").strip()
            if not reason:
                raise ValueError("Uveďte, čo treba v CAD pripraviť.")
            p["cadRequired"] = True
            LP._invalidate(p)
            LP.log(job, w, "cad-required", part_id, reason)
            return "Diel je označený na prípravu v CAD."
        return await part_action(request, job_ref, part_id, act)

    @app.post("/zakazka/{job_ref}/laser/{part_id}/ai", response_class=HTMLResponse)
    async def part_ai(request: Request, job_ref: str, part_id: str):
        """Prevezme návrh z vyťaženia výkresov zákazky (ADR-0034). Laser sám nevolá Claude."""
        z, _ = job_or_404(job_ref)
        if not ai_allowed(z):
            raise HTTPException(403, "Zákazka nemá v manifeste povolené spracovanie AI (aiProcessingAllowed).")

        def act(job, f, w):
            from scripts.ai import vytazenie_vykresu as V
            p = LP.part(job, part_id)
            proposal, reason = LP.proposal_from_extraction(p, V.nacitaj(sklad, job_ref))
            if proposal is None:
                raise ValueError(reason)
            p["aiProposal"] = {"at": LP.now(), "by": w, **proposal}
            LP.log(job, w, "ai", part_id, f"{len(proposal['items'])} údajov z vyťaženia, {len(proposal['questions'])} otázok")
            return "Návrh z vyťaženia výkresu je pripravený. Prevezmite iba správne údaje."
        return await part_action(request, job_ref, part_id, act)

    @app.post("/zakazka/{job_ref}/laser/{part_id}/ai/{key}", response_class=HTMLResponse)
    async def part_ai_accept(request: Request, job_ref: str, part_id: str, key: str):
        def act(job, f, w):
            LP.apply_ai(job, part_id, key, w)
            return "Údaj prevzatý."
        return await part_action(request, job_ref, part_id, act)

    @app.post("/zakazka/{job_ref}/laser/do-ponuky", response_class=HTMLResponse)
    async def job_to_quote(request: Request, job_ref: str):
        z, job = job_or_404(job_ref)
        form = await request.form()
        kto = who(request, form)
        if prevadzka is None:
            raise HTTPException(503)
        priced = [(p, part_result(p)) for p in job["parts"]
                  if LP.status(p) in ("awaiting-approval", "approved", "exported")]
        priced = [(p, r) for p, r in priced if r and r.get("ok")]
        if not priced:
            return job_page(request, job_ref, err=["Žiadny diel nemá úplné údaje a cenu."], status=422)
        drafts = [q for q in prevadzka.list("ponuky") if q.get("jobRef") == job_ref and q.get("status") == "draft"]
        quote = drafts[0] if drafts else {
            "id": P.new_id("cp"), "number": next_quote_number(prevadzka) if next_quote_number else "",
            "status": "draft", "subject": (z.get("nazov") or job_ref)[:300], "jobRef": job_ref, "items": [],
            "notes": f"Laserové diely z EOS {job_ref}. Cena je návrh, pred odoslaním skontroluj."}
        spolu = L.job_total({p["id"]: r for p, r in priced})  # príprava a minimum raz za zákazku (otázka 71)
        refs = tuple(f"{job_ref}/{p['id']}@" for p, _ in priced)
        items = [i for i in quote.get("items", []) if not str(i.get("laserPart") or "").startswith(refs)]
        for p, _ in priced:
            r = spolu["parts"][p["id"]]
            rates = rates_for(p) or {}
            prof = rates.get("profile") or {}
            mat = next((m["name"] for m in rates.get("materials", []) if m["id"] == LP.value(p, "material")),
                       LP.value(p, "material"))
            thickness = f"{LP.value(p, 'thicknessMm'):g} mm" if p["pricing"]["mode"] == "internal" or LP.value(p, "thicknessMm") else ""
            items.append({"name": f"{p['partNumber']} rev. {p['revision'] or '–'} – laser, {mat} {thickness}".strip()[:300],
                          "qty": LP.value(p, "quantity"), "unit": "ks", "unitPrice": round(r["perPieceEur"], 2),
                          "note": f"EOS Laser {job_ref}/{p['id']}, {L.MODES[p['pricing']['mode']]}, "
                                  f"profil {prof.get('id', '–')} v{prof.get('version', '–')}"[:300],
                          "laserPart": f"{job_ref}/{p['id']}@{p['revision']}"})
            p["quoted"] = {"quoteId": quote["id"], "at": LP.now(), "by": kto, "unitPriceEur": round(r["perPieceEur"], 4),
                           "totalEur": round(r["totalEur"], 4), "profileId": prof.get("id"), "profileVersion": prof.get("version")}
        quote["items"] = items
        saved = prevadzka.save("ponuky", quote)
        LP.log(job, kto, "quote", None, f"{saved['id']} {len(priced)} dielov")
        jobs.save(job)
        audit("laser.quote", job=job_ref, quote=saved["id"], parts=len(priced))
        return remember(RedirectResponse(f"/ponuka/{saved['id']}", status_code=303), form)

    def make_package(z: dict, job: dict, kind: str, purpose: str, kto: str | None) -> tuple[dict, bytes]:
        results = {p["id"]: part_result(p) or {} for p in job["parts"]}
        data, included, _ = PK.build(job, z["priecinok"], kind, purpose, rates_for, results)
        pkg_id = PK.next_package_id(job)
        rel = sklad.uloz_podklad(job["jobRef"], "vyroba", f"{PK.safe(job['jobRef'])}_{pkg_id}_{kind}_{purpose}.zip", data)
        cam, cam_dir = None, os.environ.get("EOS_LASER_CAM_DIR")
        if cam_dir and kind == "internal" and purpose == "production":
            cam = str(PK.copy_to_cam(data, Path(cam_dir), job["jobRef"], pkg_id))
        pkg = PK.record_package(job, kind, purpose, included, rel, data, kto, cam)
        audit("laser.package", job=job["jobRef"], package=pkg["id"], kind=kind, purpose=purpose, parts=len(included))
        return pkg, data

    @app.post("/zakazka/{job_ref}/laser/balik", response_class=HTMLResponse)
    async def job_package(request: Request, job_ref: str):
        z, job = job_or_404(job_ref)
        form = await request.form()
        kind, purpose = str(form.get("druh") or ""), str(form.get("ucel") or "")
        if purpose == "production":
            allowed(request, "EOS_LASER_APPROVERS")
        try:
            pkg, _ = make_package(z, job, kind, purpose, who(request, form))
        except ValueError as e:
            return job_page(request, job_ref, err=[str(e)], status=422)
        msg = f"Balík {pkg['id']} je pripravený" + (f" a rozbalený do priečinka CAM ({pkg['camFolder']})" if pkg["camFolder"] else "")
        return save_and_back(job, f"/zakazka/{job_ref}/laser", form, msg + ".")

    @app.get("/zakazka/{job_ref}/laser/balik/{pkg_id}")
    def job_package_download(job_ref: str, pkg_id: str):
        z, job = job_or_404(job_ref)
        pkg = next((x for x in job["packages"] if x["id"] == pkg_id), None)
        if not pkg:
            raise HTTPException(404)
        path = (z["priecinok"] / pkg["path"]).resolve()
        if not path.is_relative_to(z["priecinok"].resolve()) or not path.is_file():
            raise HTTPException(404)
        return FileResponse(path, media_type="application/zip", filename=path.name)

    @app.post("/zakazka/{job_ref}/laser/dopyt", response_class=HTMLResponse)
    async def job_rfq(request: Request, job_ref: str):
        z, job = job_or_404(job_ref)
        form = await request.form()
        kto = who(request, form)
        ids = set(form.getlist("dodavatel"))
        chosen = [s for s in (prevadzka.list("dodavatelia") if prevadzka else []) if s["id"] in ids and s.get("email")]
        if not chosen:
            return job_page(request, job_ref, err=["Vyberte aspoň jedného dodávateľa s e-mailom."], status=422)
        try:
            pkg, data = make_package(z, job, "supplier", "rfq", kto)
        except ValueError as e:
            return job_page(request, job_ref, err=[str(e)], status=422)
        parts = [LP.part(job, i["partId"]) for i in pkg["parts"]]
        subject, body = PK.supplier_email(job_ref, Path(pkg["path"]).name, parts, rates_for)
        gmail = gmail_provider(request) if gmail_provider else None
        drafts, msgs = [], []
        for s in chosen if gmail else []:
            msg: EmailMessage = gmail.build_draft(s["email"], subject, body)
            msg.add_attachment(data, maintype="application", subtype="zip", filename=Path(pkg["path"]).name)
            try:
                gmail.save_draft(msg)
                drafts.append(s["name"])
            except Exception:  # výpadok Gmailu nezruší balík; používateľ pošle ručne
                msgs.append(f"Koncept pre {s['name']} sa nepodarilo uložiť.")
        job["supplierRequests"].append({"id": f"RQ-{len(job['supplierRequests']) + 1:03d}", "at": LP.now(), "by": kto,
                                        "suppliers": [s["name"] for s in chosen], "packageId": pkg["id"], "drafts": drafts})
        LP.log(job, kto, "rfq", None, f"{pkg['id']} → {', '.join(s['name'] for s in chosen)}")
        audit("laser.rfq", job=job_ref, package=pkg["id"], suppliers=len(chosen), drafts=len(drafts))
        if gmail is None:
            msgs.append(f"Balík {pkg['id']} je pripravený. Gmail nie je pripojený: stiahnite ho a pošlite dodávateľom ručne.")
        else:
            msgs.append(f"Koncepty e-mailov v Gmaile: {', '.join(drafts) or 'žiadne'}. Pred odoslaním ich skontrolujte.")
        jobs.save(job)
        return remember(job_page(request, job_ref, msgs), form)

    @app.post("/zakazka/{job_ref}/laser/ponuka-dodavatela", response_class=HTMLResponse)
    async def job_supplier_offer(request: Request, job_ref: str):
        _, job = job_or_404(job_ref)
        form = await request.form()
        items = []
        try:
            for p in job["parts"]:
                unit, once = _num(form.get(f"cena-{p['id']}")), _num(form.get(f"jednorazovo-{p['id']}"))
                if unit is not None:
                    items.append({"partId": p["id"], "unitPriceEur": unit, "oneOffEur": once})
            lead = _num(form.get("lehota"), integer=True)
        except ValueError:
            return job_page(request, job_ref, err=["Ceny a lehota musia byť nezáporné čísla."], status=422)
        try:
            PK.add_offer(job, str(form.get("dodavatel") or ""), str(form.get("cislo") or ""),
                         str(form.get("zdroj") or "") or None, lead, items, who(request, form))
        except ValueError as e:
            return job_page(request, job_ref, err=[str(e)], status=422)
        return save_and_back(job, f"/zakazka/{job_ref}/laser", form, "Ponuka dodávateľa uložená.")

    @app.post("/zakazka/{job_ref}/laser/skutocne-casy", response_class=HTMLResponse)
    async def job_actuals(request: Request, job_ref: str):
        _, job = job_or_404(job_ref)
        form = await request.form()
        upload = form.get("subor")
        if not isinstance(upload, UploadFile) or not upload.filename:
            return job_page(request, job_ref, err=["Vyberte súbor CSV so skutočnými časmi."], status=422)
        text = (await upload.read(1024 * 1024)).decode("utf-8", errors="replace")
        await upload.close()
        if "cutTimeMinPerPiece" not in (text.splitlines() or [""])[0]:
            return job_page(request, job_ref, err=["CSV potrebuje stĺpce partNumber;revision;cutTimeMinPerPiece."], status=422)
        done, errs = PK.import_actuals(job, text, f"CSV {upload.filename[:100]}", who(request, form))
        jobs.save(job)
        return remember(job_page(request, job_ref, [f"Načítané skutočné časy: {done}."], errs), form)
