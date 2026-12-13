"""Nastavenia firmy a tlač cenovej ponuky (ADR-0042, ADR-0043).

Stránka /nastavenia: údaje firmy a logo, DPH, platnosť a podmienky ponuky, operácie vždy v kooperácii, normy
a knihy firmy, stroje dielne, voliteľný modul Laser. Stránka /ponuka/{id}/tlac: ponuka na tlač alebo uloženie
do PDF z prehliadača (množstvo, cena za kus, spolu; bez DPH, DPH, s DPH; podmienky a údaje firmy).
"""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from scripts.audit import audit
from scripts.calc import firma as F
from scripts.status import spravy as S

LUDIA_ZMIEN = {k: v for k, v in S.LUDIA.items() if k != "agent"}  # nastavenia mení človek
MAX_LOGO = 1_000_000
LOGO_TYPY = {b"\x89PNG\r\n\x1a\n": ("png", "image/png"), b"\xff\xd8\xff": ("jpg", "image/jpeg")}
CASTI = {"udaje": "Údaje firmy", "logo": "Logo", "dph": "DPH", "ponuka": "Ponuka", "kooperacia": "Kooperácie",
         "zdroje": "Normy a knihy", "stroje": "Stroje dielne", "moduly": "Moduly"}


def _text(v) -> str | None:
    v = str(v or "").strip()
    return v[:500] or None


def _riadky(form, nazov: str, polia: tuple[str, ...]) -> list[dict]:
    """Opakované riadky formulára (nazov-<i>-<pole>); prázdny riadok sa vynechá."""
    out, i = [], 0
    while f"{nazov}-{i}-{polia[0]}" in form:
        r = {p: _text(form.get(f"{nazov}-{i}-{p}")) for p in polia}
        if r[polia[0]]:
            out.append(r)
        i += 1
    return out


def register(app: FastAPI, sablony, sklad, prevadzka, quote_total) -> dict:
    cesta = sklad.intake / "_eos" / "firma.json"
    sablony.env.globals.update(FIRMA_UDAJE=F.UDAJE, FIRMA_FORMY=F.FORMY, FIRMA_CASTI=CASTI)

    def firma() -> dict:
        try:
            return F.nacitaj(cesta)
        except ValueError:
            return F.prazdne()

    # Pre šablóny: modul Laser v navigácii (otázka 59), kooperácia pri operácii (39), potrebná norma (49).
    sablony.env.globals["modul_laser"] = lambda: firma()["moduly"]["laser"]
    sablony.env.globals["firma_kooperacia"] = lambda proces: F.kooperacia(proces, firma())
    sablony.env.globals["potrebna_norma"] = lambda citacia: F.chyba_norma(citacia, firma())

    def stranka(request: Request, chyba: str | None = None, ok: str = "", status_code: int = 200):
        f = firma()
        return sablony.TemplateResponse(request, "nastavenia.html", {
            "active": "nastavenia", "f": f, "chyba": chyba, "ok": ok, "LUDIA_ZMIEN": LUDIA_ZMIEN,
            "navrh_podmienok": F.navrh_podmienok(f)}, status_code=status_code)

    @app.get("/nastavenia", response_class=HTMLResponse)
    def nastavenia(request: Request, ok: str = ""):
        return stranka(request, ok=ok)

    @app.post("/nastavenia/logo")
    async def logo(request: Request, kto: str = Form(""), subor: UploadFile | None = File(None), zmazat: str = Form("")):
        if kto not in LUDIA_ZMIEN:
            return stranka(request, "Vyber, kto zmenu robí.", status_code=422)
        f = firma()
        if zmazat:
            f["logo"] = None
        else:
            data = await subor.read(MAX_LOGO + 1) if subor else b""
            typ = next((t for sig, t in LOGO_TYPY.items() if data.startswith(sig)), None)
            if not data or len(data) > MAX_LOGO or typ is None:
                return stranka(request, "Logo musí byť obrázok PNG alebo JPG do 1 MB.", status_code=422)
            nazov = f"firma-logo.{typ[0]}"
            (cesta.parent).mkdir(parents=True, exist_ok=True)
            for stare in cesta.parent.glob("firma-logo.*"):
                stare.unlink()
            (cesta.parent / nazov).write_bytes(data)
            f["logo"] = {"subor": nazov, "typ": typ[1]}
        F.uloz(cesta, f, kto=kto, cast="logo")
        audit("company.settings", part="logo")
        return RedirectResponse("/nastavenia?ok=logo", status_code=303)

    @app.get("/nastavenia/logo")
    def logo_obrazok():
        f = firma()
        if not f.get("logo") or not (cesta.parent / f["logo"]["subor"]).is_file():
            raise HTTPException(404)
        return Response((cesta.parent / f["logo"]["subor"]).read_bytes(), media_type=f["logo"]["typ"],
                        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})

    @app.post("/nastavenia/{cast}")
    async def uloz(request: Request, cast: str):
        if cast not in CASTI or cast == "logo":
            raise HTTPException(404)
        form = await request.form()
        kto = str(form.get("kto") or "")
        if kto not in LUDIA_ZMIEN:
            return stranka(request, "Vyber, kto zmenu robí.", status_code=422)
        f = firma()
        try:
            if cast == "udaje":
                f["udaje"] = {k: v for k in F.UDAJE if (v := _text(form.get(k)))}
            elif cast == "dph":
                platca = {"ano": True, "nie": False}.get(str(form.get("platca")))
                sadzba = str(form.get("sadzbaPercent") or "").replace(",", ".").strip()
                f["dph"] = {"platca": platca, "sadzbaPercent": float(sadzba) if sadzba else None,
                            "zdroj": _text(form.get("zdroj"))}
            elif cast == "ponuka":
                dni = str(form.get("platnostPonukyDni") or "").strip()
                f["platnostPonukyDni"] = int(dni) if dni else None
                f["podmienkyPonuky"] = str(form.get("podmienkyPonuky") or "").strip()[:5000]
            elif cast == "kooperacia":
                f["kooperaciaVzdy"] = list(dict.fromkeys(
                    x.strip()[:100] for x in str(form.get("kooperaciaVzdy") or "").splitlines() if x.strip()))
            elif cast == "zdroje":
                rows = _riadky(form, "zdroj", ("oznacenie", "vydanie", "forma"))
                f["zdrojeFirmy"] = [{"oznacenie": r["oznacenie"][:100], "vydanie": r["vydanie"],
                                     "forma": r["forma"] if r["forma"] in F.FORMY else "papier"} for r in rows]
            elif cast == "stroje":
                f["dielna"]["stroje"] = _riadky(form, "stroj", ("nazov", "druh", "limity", "zdroj"))
            elif cast == "moduly":
                f["moduly"]["laser"] = form.get("laser") == "ano"
                vrstvy = {k: list(dict.fromkeys(x.strip()[:100] for x in str(form.get(f"vrstvy_{k}") or "").split(",")
                                                 if x.strip())) for k in ("rez", "ohyb")}
                if vrstvy["rez"] or vrstvy["ohyb"]:
                    f["laserVrstvy"] = vrstvy
                else:
                    f.pop("laserVrstvy", None)
            F.uloz(cesta, f, kto=kto, cast=cast)
        except ValueError as e:
            return stranka(request, f"{CASTI[cast]}: neuložené – {e}", status_code=422)
        audit("company.settings", part=cast)
        return RedirectResponse(f"/nastavenia?ok={cast}#{cast}", status_code=303)

    @app.get("/ponuka/{id_}/tlac", response_class=HTMLResponse)
    def tlac_ponuky(request: Request, id_: str):
        """Cenová ponuka na tlač alebo uloženie do PDF z prehliadača (ADR-0043, otázky 54–58)."""
        try:
            q = prevadzka.get("ponuky", id_)
        except KeyError:
            raise HTTPException(404, "Ponuka neexistuje.") from None
        f = firma()
        dnes = date.today()
        platnost = dnes + timedelta(days=f["platnostPonukyDni"]) if f.get("platnostPonukyDni") else None
        chyba_udajov = [t for k, t in (("nazov", "názov"), ("ico", "IČO")) if not f["udaje"].get(k)]
        if f["dph"]["platca"] is None:
            chyba_udajov.append("DPH")
        return sablony.TemplateResponse(request, "ponuka_tlac.html", {
            "q": q, "f": f, "sucty": F.sucty(quote_total(q), f), "dnes": dnes, "platnost": platnost,
            "chyba_udajov": chyba_udajov}, headers={"Cache-Control": "no-store"})

    return {"firma": firma}
