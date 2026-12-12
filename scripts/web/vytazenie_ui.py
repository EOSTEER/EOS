"""Automatické vyťaženie výkresov a návrh kalkulácie v UI (ADR-0034 krok 3 a 4).

Po nahratí PDF do Výkresov (ručne, presunutím, z Gmailu) sa pri zákazke s povoleným AI spustí na pozadí
vyťaženie (``scripts.ai.vytazenie_vykresu``), kontroly a návrh riadkov kalkulácie (``scripts.calc.navrh_kalkulacie``).
Stav je v ``intake/_eos/vytazenia/<zákazka>.stav.json``; stránka zákazky ho obnovuje, kým beží.
Nič sa neposiela ani nemení ponuka: riadky sú návrh, kým ich človek nepotvrdí.
"""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from typing import Any, Callable

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from scripts.audit import audit
from scripts.calc import kontroly as KO
from scripts.calc import navrh_kalkulacie as NK
from scripts.calc import parametre as PR

STAVY = {"bezi": "Číta sa výkres…", "hotovo": "Návrh pripravený", "chyba": "Vyťaženie zlyhalo",
         "caka": "Čaká na potvrdenie zakrytia pečiatky", "zastavene": "Návrh zastavený: chýba CAD model"}


def _cas() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _krokov(navrh: dict) -> int:
    """Krokov vyťaženia: každý PDF súbor + kontroly a výrezy (zhodne s vytazenie_vykresu.vytaz)."""
    return len({d["file"] for d in navrh["drawings"]}) + 1


def trvanie(od: str | None, do: str | None = None) -> str:
    """„1 min 20 s“ od začiatku behu po ``do`` alebo teraz."""
    if not od:
        return ""
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    try:
        start = datetime.strptime(od, fmt).replace(tzinfo=timezone.utc)
        koniec = datetime.strptime(do, fmt).replace(tzinfo=timezone.utc) if do else datetime.now(timezone.utc)
    except ValueError:
        return ""
    s = max(0, int((koniec - start).total_seconds()))
    return f"{s // 60} min {s % 60} s" if s >= 60 else f"{s} s"


def predvoleny_klient() -> Any:
    """Klient Claude API s kľúčom ako chat a hľadanie cien. Bez kľúča alebo balíka vyhodí RuntimeError."""
    try:
        import anthropic
    except ImportError:
        raise RuntimeError("Na serveri chýba balík anthropic (.[ai]).") from None
    from scripts.ai.chat_client import settings

    key, _ = settings()
    if not key:
        raise RuntimeError("Chýba API kľúč pre Claude (ANTHROPIC_API_KEY alebo credential anthropic_key).")
    return anthropic.Anthropic(api_key=key)


def register(app: FastAPI, sablony, sklad, vykresli_kalkulaciu, *,
             klient: Callable[[], Any] = predvoleny_klient, synchronne: bool = False) -> dict:
    """Pridá trasy a vráti funkcie pre app.py. ``synchronne`` = bez vlákna (testy)."""
    from scripts.ai import vytazenie_vykresu as VV
    from scripts.ai import zakrytie as ZK

    priecinok = sklad.intake / "_eos" / "vytazenia"
    parametre_cesta = sklad.intake / "_eos" / "parametre.json"
    zamok = threading.Lock()
    bezi: set[str] = set()
    znova: set[str] = set()
    sablony.env.globals["STAVY_VYTAZENIA"] = STAVY
    sablony.env.filters["trvanie"] = trvanie

    def cesta_stavu(job_ref: str):
        return priecinok / f"{job_ref}.stav.json"

    def zapis_stav(job_ref: str, stav: str, text: str = "", **dalsie) -> None:
        priecinok.mkdir(parents=True, exist_ok=True)
        tmp = cesta_stavu(job_ref).with_suffix(".tmp")
        tmp.write_text(json.dumps({"stav": stav, "cas": _cas(), "text": text, **dalsie}, ensure_ascii=False),
                       encoding="utf-8")
        os.replace(tmp, cesta_stavu(job_ref))

    def stav(job_ref: str) -> dict | None:
        p = cesta_stavu(job_ref)
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None

    def model() -> str:
        return os.getenv("EOS_AI_MODEL") or os.getenv("EOS_CLAUDE_MODEL") or VV.DEFAULT_MODEL

    def beh(job_ref: str) -> None:
        while True:
            zaciatok = _cas()
            zapis_stav(job_ref, "bezi", "Pripája sa ku Claude API.", hotovo=0, celkom=1, zaciatok=zaciatok)

            def priebeh(hotovo: int, celkom: int, text: str) -> None:
                zapis_stav(job_ref, "bezi", text, hotovo=hotovo, celkom=celkom + 1, zaciatok=zaciatok)

            try:
                navrh = VV.vytaz(sklad, job_ref, klient(), model=model(), priebeh=priebeh)
                priebeh(_krokov(navrh), _krokov(navrh), "Zapisuje sa návrh do kalkulácie")
                dokonci(job_ref, navrh, zaciatok)
            except Exception as e:  # stav ukáže príčinu; kľúč sa nikde nevypisuje
                zapis_stav(job_ref, "chyba", f"{type(e).__name__}: {e}"[:500], zaciatok=zaciatok)
                audit("drawing.extract.failed", job=job_ref, error=type(e).__name__)
            with zamok:
                if job_ref in znova:
                    znova.discard(job_ref)
                    continue  # počas behu prišiel ďalší výkres
                bezi.discard(job_ref)
                return

    def dokonci(job_ref: str, navrh: dict, zaciatok: str | None) -> None:
        """Návrh z vyťaženia zapíše do kalkulácie. Ak výkres odkazuje na chýbajúci CAD model, návrh sa zastaví
        a kalkulácia sa nemení (spoločný dotazník, otázka 20)."""
        pocty = {s: sum(1 for n in navrh["findings"] if n["severity"] == s) for s in ("error", "question")}
        with zamok:  # kalkuláciu medzitým mohol niekto meniť v UI
            z = sklad.zakazka(job_ref)
            try:
                k, chyby = NK.navrhni(sklad.nacitaj_kalkulaciu(job_ref), navrh, PR.nacitaj(parametre_cesta),
                                      job_ref=job_ref, nazov=z["nazov"])
            except NK.NavrhZastaveny:
                zapis_stav(job_ref, "zastavene", "Výkres odkazuje na CAD model, ktorý v zákazke nie je. Vypýtaj model od "
                           "zákazníka a nahraj ho do Modely; návrh sa potom dokončí sám.",
                           chyby=pocty["error"], otazky=pocty["question"], zaciatok=zaciatok)
                audit("drawing.proposal.blocked", job=job_ref, reason="cad_missing")
                return
            sklad.uloz_kalkulaciu(k)
        zapis_stav(job_ref, "hotovo", f"{len(navrh['items'])} položiek z {len(navrh['drawings'])} strán.",
                   chyby=pocty["error"], otazky=pocty["question"], nevypocitane=chyby, zaciatok=zaciatok)

    def po_zmene_podkladov(job_ref: str) -> None:
        """Po nahratí podkladov: ak bol návrh zastavený pre chýbajúci CAD model, kontroly sa zopakujú bez nového
        čítania výkresov (bez volania AI) a návrh sa dokončí, keď model v zákazke je."""
        s = stav(job_ref)
        navrh = VV.nacitaj(sklad, job_ref)
        if not s or s.get("stav") != "zastavene" or navrh is None:
            return
        try:
            navrh["findings"] = KO.skontroluj(navrh, sklad.zakazka(job_ref)["subory"])
        except KeyError:
            return
        VV.uloz(sklad, navrh)
        dokonci(job_ref, navrh, s.get("zaciatok"))

    def spusti(job_ref: str) -> bool:
        """Spustí vyťaženie, ak má zákazka povolené AI a PDF výkres. Vráti, či sa spustilo."""
        try:
            z = sklad.zakazka(job_ref)
        except KeyError:
            return False
        if z.get("aiPovolene") is not True or not VV.vykresy_zakazky(z):
            return False
        if ZK.zapnute() and not all(ZK.potvrdene(sklad, job_ref, f["path"]) for f in VV.vykresy_zakazky(z)):
            # bez potvrdeného zakrytia pečiatky výkres do AI nejde (ADR-0039); spustí sa po potvrdení
            zapis_stav(job_ref, "caka", "Skontroluj zakrytie pečiatky pri výkresoch a potvrď ho.")
            return False
        with zamok:
            if job_ref in bezi:
                znova.add(job_ref)
                return True
            bezi.add(job_ref)
        zapis_stav(job_ref, "bezi", "Čaká na spustenie.")
        if synchronne:
            beh(job_ref)
        else:
            threading.Thread(target=beh, args=(job_ref,), name=f"vytazenie-{job_ref}", daemon=True).start()
        return True

    def zakrytie_kontext(job_ref: str) -> dict:
        """Stav zakrytia pečiatky každého PDF výkresu (ADR-0039)."""
        if not ZK.zapnute():
            return {"zakrytie": None}
        try:
            z = sklad.zakazka(job_ref)
        except KeyError:
            return {"zakrytie": None}
        stav_z = ZK.nacitaj(sklad, job_ref)
        out, chyba = [], None
        for f in VV.vykresy_zakazky(z):
            try:
                zaznam = ZK.zaznam_suboru(sklad, job_ref, f["path"], stav_z)
            except ZK.ChybaZakrytia as e:
                chyba = str(e)
                break
            except Exception:  # poškodené PDF: ukáže sa bez náhľadu
                out.append({"subor": f["path"], "strany": [], "potvrdene": None, "poskodene": True})
                continue
            out.append({"subor": f["path"], "strany": zaznam["strany"], "potvrdene": zaznam["potvrdene"],
                        "poskodene": False})
        return {"zakrytie": {"subory": out, "chyba": chyba}}

    def kontext(job_ref: str) -> dict:
        s = stav(job_ref)
        navrh = VV.nacitaj(sklad, job_ref)
        return {"vytazenie_stav": s, "vytazenie": navrh,
                "navrhy": NK.pocet_navrhov(sklad.nacitaj_kalkulaciu(job_ref)), **zakrytie_kontext(job_ref)}

    def vykres_alebo_404(job_ref: str, subor: str) -> None:
        try:
            z = sklad.zakazka(job_ref)
        except KeyError:
            raise HTTPException(404, "Neznáma zákazka.") from None
        if subor not in {f["path"] for f in VV.vykresy_zakazky(z)}:
            raise HTTPException(404, "Výkres nie je v zákazke.")

    @app.get("/zakazka/{job_ref}/zakrytie/nahlad")
    def zakrytie_nahlad(job_ref: str, subor: str, strana: int = 1):
        """PNG strany tak, ako pôjde do Claude: so zakrytými oblasťami (ADR-0039)."""
        vykres_alebo_404(job_ref, subor)
        try:
            zaznam = ZK.zaznam_suboru(sklad, job_ref, subor)
            if not 1 <= strana <= len(zaznam["strany"]):
                raise HTTPException(404, "Strana nie je v dokumente.")
            png = ZK.vykresli(sklad.cesta_suboru(job_ref, subor).read_bytes(), strana,
                              zaznam["strany"][strana - 1]["oblasti"], ZK.NAHLAD_MAX_PX)
        except ZK.ChybaZakrytia as e:
            raise HTTPException(503, str(e)) from None
        return Response(png, media_type="image/png", headers={"Cache-Control": "no-store"})

    @app.post("/zakazka/{job_ref}/zakrytie/oblasti")
    async def zakrytie_oblasti(request: Request, job_ref: str):
        """Oblasti strany v percentách. Pridať, odobrať a uložiť; každá zmena zruší potvrdenie."""
        form = await request.form()
        subor, strana, akcia = str(form.get("subor", "")), int(form.get("strana") or 1), str(form.get("akcia", "ulozit"))
        vykres_alebo_404(job_ref, subor)
        oblasti = []
        for i in range(ZK.MAX_OBLASTI):
            hodnoty = [str(form.get(f"o{i}-{k}", "")).replace(",", ".").strip() for k in ("x0", "y0", "x1", "y1")]
            if not any(hodnoty) or akcia == f"odobrat-{i}":
                continue
            try:
                oblasti.append([float(v) / 100 for v in hodnoty])
            except ValueError:
                raise HTTPException(422, "Oblasť musí mať štyri čísla v percentách.") from None
        if akcia == "pridat":
            oblasti.append([0.0, 0.0, 0.2, 0.1])
        try:
            ZK.nastav_oblasti(sklad, job_ref, subor, strana, oblasti)
        except ZK.ChybaZakrytia as e:
            raise HTTPException(422, str(e)) from None
        audit("drawing.mask_edit", job=job_ref, page=strana, areas=len(oblasti))
        return RedirectResponse(f"/zakazka/{job_ref}#zakrytie", status_code=303)

    @app.post("/zakazka/{job_ref}/zakrytie/potvrdit")
    def zakrytie_potvrdit(job_ref: str, subor: str = Form(...), kto: str = Form("")):
        """Človek skontroloval náhľad. Po potvrdení všetkých výkresov sa spustí čítanie výkresov."""
        vykres_alebo_404(job_ref, subor)
        try:
            ZK.potvrd(sklad, job_ref, subor, kto)
        except ZK.ChybaZakrytia as e:
            raise HTTPException(422, str(e)) from None
        audit("drawing.mask_confirm", job=job_ref, by=kto.strip()[:60])
        spusti(job_ref)
        return RedirectResponse(f"/zakazka/{job_ref}#zakrytie", status_code=303)

    @app.post("/zakazka/{job_ref}/vytazenie")
    def spusti_rucne(job_ref: str):
        try:
            sklad.zakazka(job_ref)
        except KeyError:
            raise HTTPException(404, "Neznáma zákazka.") from None
        if not spusti(job_ref):
            if (stav(job_ref) or {}).get("stav") == "caka":
                return RedirectResponse(f"/zakazka/{job_ref}#zakrytie", status_code=303)
            raise HTTPException(409, "Zákazka nemá povolené AI alebo nemá PDF výkres vo Výkresoch.")
        return RedirectResponse(f"/zakazka/{job_ref}", status_code=303)

    @app.get("/zakazka/{job_ref}/vytazenie/stav", response_class=HTMLResponse)
    def stav_fragment(request: Request, job_ref: str):
        try:
            z = sklad.zakazka(job_ref)
        except KeyError:
            raise HTTPException(404, "Neznáma zákazka.") from None
        return sablony.TemplateResponse(request, "_vytazenie.html", {"z": z, "jobRef": job_ref, **kontext(job_ref)})

    @app.post("/zakazka/{job_ref}/ai")
    def prepni_ai(job_ref: str, povolenie: str = Form("")):
        """Zapne alebo vypne AI pri zákazke. Pri dôvernosti ``restricted`` treba výslovné povolenie pri tejto zákazke
        (spoločný dotazník, otázka 13); zapíše sa do auditného logu."""
        try:
            z = sklad.zakazka(job_ref)
        except KeyError:
            raise HTTPException(404, "Neznáma zákazka.") from None
        zapnut = not z.get("aiPovolene")
        if zapnut and z.get("doveronost") == "restricted" and povolenie != "ano":
            raise HTTPException(409, "Zákazka má najvyššiu dôvernosť. AI zapni iba s výslovným povolením pri tejto zákazke.")
        sklad.nastav_ai(job_ref, zapnut)
        audit("job.ai_toggle", job=job_ref, allowed=str(zapnut).lower(),
              **({"restricted_consent": "true"} if zapnut and z.get("doveronost") == "restricted" else {}))
        return RedirectResponse(f"/zakazka/{job_ref}", status_code=303)

    @app.post("/zakazka/{job_ref}/doveronost")
    def doveronost(job_ref: str, hodnota: str = Form(...)):
        try:
            sklad.nastav_doveronost(job_ref, hodnota)
        except KeyError:
            raise HTTPException(404, "Neznáma zákazka.") from None
        except ValueError as e:
            raise HTTPException(422, str(e)) from None
        audit("job.confidentiality", job=job_ref, level=hodnota)
        return RedirectResponse(f"/zakazka/{job_ref}", status_code=303)

    def ulozena(job_ref: str, nova: dict):
        sklad.uloz_kalkulaciu(nova)

    @app.post("/zakazka/{job_ref}/navrh/potvrdit", response_class=HTMLResponse)
    def potvrd_vsetky(request: Request, job_ref: str):
        with zamok:
            k = sklad.nacitaj_kalkulaciu(job_ref)
            if k is None:
                raise HTTPException(404, "Zákazka nemá kalkuláciu.")
            nova, pocet = NK.potvrd_bez_nalezov(k)
            ulozena(job_ref, nova)
        audit("calc.draft_confirm", job=job_ref, rows=pocet)
        return vykresli_kalkulaciu(request, job_ref, nova)

    @app.post("/zakazka/{job_ref}/navrh/{cast}/{id_}/potvrdit", response_class=HTMLResponse)
    def potvrd_riadok(request: Request, job_ref: str, cast: str, id_: str):
        with zamok:
            k = sklad.nacitaj_kalkulaciu(job_ref)
            if k is None:
                raise HTTPException(404, "Zákazka nemá kalkuláciu.")
            try:
                nova = NK.potvrd(k, cast, id_)
            except KeyError:
                raise HTTPException(404, "Neznámy návrhový riadok.") from None
            ulozena(job_ref, nova)
        return vykresli_kalkulaciu(request, job_ref, nova)

    @app.post("/zakazka/{job_ref}/jakel", response_class=HTMLResponse)
    def jakel(request: Request, job_ref: str, norma: str = Form(...)):
        """Jakle v zákazke za tepla alebo za studena; nepotvrdené návrhy sa prepočítajú (otázka 24)."""
        if norma not in PR.JAKEL_NORMY:
            raise HTTPException(422, "Neznámy druh jaklu.")
        with zamok:
            k = sklad.nacitaj_kalkulaciu(job_ref)
            if k is None:
                raise HTTPException(404, "Zákazka nemá kalkuláciu.")
            nova = dict(k, jakelNorma=norma)
            navrh = VV.nacitaj(sklad, job_ref)
            if navrh is not None and not NK.blokery(navrh):
                nova, _ = NK.navrhni(nova, navrh, PR.nacitaj(parametre_cesta), job_ref=job_ref, nazov=k.get("nazov"))
            ulozena(job_ref, nova)
        audit("calc.rect_tube_standard", job=job_ref, standard=norma)
        return vykresli_kalkulaciu(request, job_ref, nova)

    return {"spusti": spusti, "kontext": kontext, "po_zmene_podkladov": po_zmene_podkladov}
