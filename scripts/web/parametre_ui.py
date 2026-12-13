"""Parametre a vzorce so zdrojom v UI (ADR-0034).

Stránka /parametre: hodnoty a vzorce so zdrojom N/L/P/V, kto a kedy ich zmenil a prečo, dopad zmeny
na ceny zákaziek, návrhy na zmenu vzorca z opakovaných opráv a odhad oproti skutočnosti.
V kalkulácii: rozpis čísla (vzorec, dosadené hodnoty, zdroj, výrez výkresu), oprava s dôvodom,
scenár norma ↔ prax a skutočný čas po dokončení.
"""

from __future__ import annotations

import re

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse

from scripts.audit import audit
from scripts.calc import kalkulacia as K
from scripts.calc import parametre as PR
from scripts.calc import zdrojovy_vypocet as Z
from scripts.status import spravy as S
from scripts.web.tailnet_identity import require_permission

ID_RE = re.compile(r"^[a-z][a-z0-9_]{0,40}$")
LUDIA_ZMIEN = {k: v for k, v in S.LUDIA.items() if k != "agent"}  # zmeny parametrov robí človek


def _cislo(hodnota: str) -> float:
    v = float(str(hodnota).replace(",", ".").replace(" ", "").replace(" ", ""))
    if v != v or v in (float("inf"), float("-inf")):
        raise ValueError
    return v


def _zdroj(trieda: str, citacia: str) -> dict | None:
    if not (citacia or "").strip():
        return None
    if trieda not in PR.TRIEDY:
        raise ValueError("Neznáma trieda zdroja.")
    return {"trieda": trieda, "citacia": citacia.strip()[:500]}


def _kto(kto: str) -> str:
    if kto not in LUDIA_ZMIEN:
        raise ValueError("Vyber, kto zmenu robí.")
    return kto


def register(app: FastAPI, sablony, sklad, vykresli_kalkulaciu) -> dict:
    """Pridá trasy. Vráti funkcie, ktoré app.py použije pri kalkulácii."""
    cesta = sklad.intake / "_eos" / "parametre.json"
    sablony.env.globals.update(TRIEDY=PR.TRIEDY, LUDIA_ZMIEN=LUDIA_ZMIEN, NAZVY_TVAROV=PR.NAZVY_TVAROV,
                               ROZMERY_TVARU=PR.ROZMERY_TVARU)
    sablony.env.filters["percento"] = lambda v: ("+" if v > 0 else "−" if v < 0 else "±") + f"{abs(v) * 100:.0f} %"

    def parametre() -> dict:
        return PR.nacitaj(cesta)

    def kalkulacie() -> list[dict]:
        out = []
        for z in sklad.zakazky():
            if z["kalkulacia"]:
                out.append(sklad.nacitaj_kalkulaciu(z["jobRef"]))
        return out

    def koeficient_firmy() -> float | None:
        return PR.hodnoty(parametre()).get(K.KOEFICIENT_PREDAJA)

    def kontext_kalkulacie(k: dict) -> dict:
        p = parametre()
        return {"rozpis": Z.rozpis(k, p), "scenare": Z.scenare(k, p),
                "cena": K.odporucana_cena(k, K.vypocitaj(k), PR.hodnoty(p).get(K.KOEFICIENT_PREDAJA)),
                "KOEFICIENT_PREDAJA": K.KOEFICIENT_PREDAJA}

    def prepocitaj_vsetko(p: dict, dovod: str) -> list[str]:
        """Po zmene parametra alebo vzorca prepočíta a uloží všetky kalkulácie, ktoré ho používajú."""
        chyby = []
        for k in kalkulacie():
            nova, ch = Z.prepocitaj(k, p, zapis=dovod)
            chyby += [f"{k['jobRef']}: {c}" for c in ch]
            if nova != k:
                sklad.uloz_kalkulaciu(nova)
        return chyby

    def stranka(request: Request, *, chyba: str | None = None, dopad: list | None = None, zmena: str | None = None,
                status_code: int = 200):
        p = parametre()
        vsetky = kalkulacie()
        return sablony.TemplateResponse(request, "parametre.html", {
            "active": "parametre", "p": p, "chyba": chyba, "dopad": dopad, "zmena": zmena,
            "pocet_oprav": Z.pocet_oprav(vsetky), "navrhy": Z.navrhy_zmeny_vzorca(vsetky, p),
            "presnost": Z.presnost(vsetky, p),
            "navrhy_hodnot": [x for x in PR.navrhy()["parametre"] + PR.navrhy()["vzorce"]
                              if not any(y["id"] == x["id"] for y in p["parametre"] + p["vzorce"])],
            "pouzitie": {x["id"]: sum(1 for k in vsetky if x["id"] in Z.pouzite_parametre(k, p)) for x in p["parametre"]},
        }, status_code=status_code)

    def zmen(request: Request, stare: dict, nove_fn, popis: str):
        try:
            nove = nove_fn()
            PR.uloz(cesta, nove)
        except (KeyError, ValueError) as e:
            return stranka(request, chyba=f"Zmena sa neuložila: {e}", status_code=422)
        dopad = Z.dopad(kalkulacie(), stare, nove)
        chyby = prepocitaj_vsetko(nove, popis)
        audit("parametre.change", what=popis)
        return stranka(request, dopad=dopad, zmena=popis,
                       chyba=("Niektoré riadky sa nedali prepočítať: " + "; ".join(chyby[:5])) if chyby else None)

    @app.get("/parametre", response_class=HTMLResponse)
    def zobraz(request: Request):
        return stranka(request)

    @app.post("/parametre/novy", response_class=HTMLResponse)
    def novy_parameter(request: Request, id_: str = Form(..., alias="id"), nazov: str = Form(...),
                       jednotka: str = Form(""), hodnota: str = Form(...), trieda: str = Form(...),
                       citacia: str = Form(...), kto: str = Form("")):
        p = parametre()

        def nove():
            if not ID_RE.match(id_):
                raise ValueError("Skratka smie mať iba malé písmená bez diakritiky, číslice a _ (napr. hustota_ocel).")
            zdroj = _zdroj(trieda, citacia)
            if not zdroj:
                raise ValueError("Parameter bez zdroja sa nedá uložiť.")
            return PR.pridaj_parameter(p, id_=id_, nazov=nazov.strip(), jednotka=jednotka.strip(),
                                       hodnota=_cislo(hodnota), zdroj=zdroj, kto=_kto(kto))
        return zmen(request, p, nove, f"nový parameter {id_}")

    @app.post("/parametre/{pid}/hodnota", response_class=HTMLResponse)
    def nastav_hodnotu(request: Request, pid: str, hodnota: str = Form(...), kto: str = Form(""),
                       dovod: str = Form(""), trieda: str = Form("P"), citacia: str = Form("")):
        p = parametre()
        return zmen(request, p, lambda: PR.nastav(p, pid, _cislo(hodnota), kto=_kto(kto), dovod=dovod,
                                                  zdroj=_zdroj(trieda, citacia)), f"parameter {pid}")

    @app.post("/parametre/{pid}/alternativa/nova", response_class=HTMLResponse)
    def nova_alternativa(request: Request, pid: str, hodnota: str = Form(...), trieda: str = Form(...),
                         citacia: str = Form(...), kto: str = Form("")):
        p = parametre()

        def nove():
            zdroj = _zdroj(trieda, citacia)
            if not zdroj:
                raise ValueError("Alternatíva bez zdroja sa nedá uložiť.")
            return PR.pridaj_alternativu(p, pid, _cislo(hodnota), zdroj, kto=_kto(kto))
        return zmen(request, p, nove, f"alternatíva parametra {pid}")

    @app.post("/parametre/{pid}/alternativa/{index}", response_class=HTMLResponse)
    def pouzi_alternativu(request: Request, pid: str, index: int, kto: str = Form(""), dovod: str = Form("")):
        p = parametre()
        return zmen(request, p, lambda: PR.pouzi_alternativu(p, pid, index, kto=_kto(kto), dovod=dovod),
                    f"parameter {pid}")

    @app.post("/vzorce/novy", response_class=HTMLResponse)
    def novy_vzorec(request: Request, id_: str = Form(..., alias="id"), nazov: str = Form(...), vyraz: str = Form(...),
                    jednotka: str = Form(""), vstupy: str = Form(""), trieda: str = Form(...), citacia: str = Form(...),
                    platnost: str = Form(""), kto: str = Form("")):
        p = parametre()

        def nove():
            if not ID_RE.match(id_):
                raise ValueError("Skratka vzorca smie mať iba malé písmená bez diakritiky, číslice a _.")
            zdroj = _zdroj(trieda, citacia)
            if not zdroj:
                raise ValueError("Vzorec bez zdroja sa nedá uložiť.")
            vst = {}
            for cast in filter(None, (x.strip() for x in vstupy.replace("\n", ";").split(";"))):
                meno, _, popis = cast.partition("=")
                vst[meno.strip()] = popis.strip()
            return PR.pridaj_vzorec(p, id_=id_, nazov=nazov.strip(), vyraz=vyraz, jednotka=jednotka.strip(),
                                    vstupy=vst, zdroj=zdroj, kto=_kto(kto), platnost=platnost.strip() or None)
        return zmen(request, p, nove, f"nový vzorec {id_}")

    @app.post("/vzorce/{vid}", response_class=HTMLResponse)
    def uprav_vzorec(request: Request, vid: str, vyraz: str = Form(...), kto: str = Form(""), dovod: str = Form(""),
                     trieda: str = Form("P"), citacia: str = Form("")):
        p = parametre()
        return zmen(request, p, lambda: PR.uprav_vzorec(p, vid, vyraz, kto=_kto(kto), dovod=dovod,
                                                        zdroj=_zdroj(trieda, citacia)), f"vzorec {vid}")

    @app.post("/parametre/navrh/{nid}", response_class=HTMLResponse)
    def prevezmi(request: Request, nid: str, kto: str = Form("")):
        """Prevezme hodnotu alebo vzorec so zdrojom z parametre_navrhy.json (MET-001, odpovede Marca)."""
        p = parametre()
        return zmen(request, p, lambda: PR.prevezmi_navrh(p, nid, kto=_kto(kto)), f"prevzatý návrh {nid}")

    @app.post("/parametre/{pid}/overenie", response_class=HTMLResponse)
    def overenie_hodnoty(request: Request, pid: str, overenie: str = Form(""), kto: str = Form(""), dovod: str = Form("")):
        """Otázka 47: technológ alebo kalkulant zapíše, že hodnotu porovnal s knihou alebo normou."""
        p = parametre()
        try:
            PR.parameter(p, pid)
        except KeyError:
            raise HTTPException(404, "Neznámy parameter.") from None
        return zmen(request, p, lambda: PR.nastav_overenie(p, pid, overenie, kto=_kto(kto), dovod=dovod or "overenie"),
                    f"overenie {pid}")

    @app.post("/vzorce/{vid}/overenie", response_class=HTMLResponse)
    def overenie(request: Request, vid: str, overenie: str = Form(""), kto: str = Form(""), dovod: str = Form("")):
        """Ako bol vzorec overený proti tabuľke normy; prázdne = výsledok je odhad (otázka 23)."""
        p = parametre()
        return zmen(request, p, lambda: PR.nastav_overenie(p, vid, overenie, kto=_kto(kto), dovod=dovod), f"overenie {vid}")

    @app.post("/parametre/priradenie/{tvar}", response_class=HTMLResponse)
    def prirad(request: Request, tvar: str, vzorec: str = Form(""), vstupy: str = Form(""), kto: str = Form("")):
        """Ktorý vzorec počíta hmotnosť polotovaru daného tvaru z vyťaženého výkresu (ADR-0034)."""
        p = parametre()

        def nove():
            vst = {}
            for cast in filter(None, (x.strip() for x in vstupy.replace("\n", ";").split(";"))):
                meno, _, rozmer = cast.partition("=")
                vst[meno.strip()] = rozmer.strip()
            return PR.prirad(p, tvar, vzorec, vst, kto=_kto(kto))
        return zmen(request, p, nove, f"priradenie tvaru {PR.NAZVY_TVAROV.get(tvar, tvar)}")

    # --- v kalkulácii ---------------------------------------------------------------
    def nacitaj_kalk(job_ref: str) -> dict:
        k = sklad.nacitaj_kalkulaciu(job_ref)
        if k is None:
            raise HTTPException(404, "Zákazka nemá kalkuláciu.")
        return k

    @app.post("/zakazka/{job_ref}/oprava/{cast}/{id_}", response_class=HTMLResponse)
    def oprava(request: Request, job_ref: str, cast: str, id_: str, hodnota: str = Form(...),
               dovod: str = Form(""), kto: str = Form("")):
        k = nacitaj_kalk(job_ref)
        try:
            nova = Z.oprav(k, cast, id_, _cislo(hodnota), dovod=dovod, kto=_kto(kto))
            sklad.uloz_kalkulaciu(nova)
        except KeyError:
            raise HTTPException(404, "Neznámy riadok.") from None
        except ValueError as e:
            return vykresli_kalkulaciu(request, job_ref, k, f"Oprava sa neuložila: {e or 'zlé číslo'}")
        audit("calc.override", job=job_ref, row=f"{cast}.{id_}")
        return vykresli_kalkulaciu(request, job_ref, nova)

    @app.post("/zakazka/{job_ref}/volba/{pid}", response_class=HTMLResponse)
    def volba(request: Request, job_ref: str, pid: str, index: str = Form("0"), dovod: str = Form(""), kto: str = Form("")):
        """Otázka 50: iná hodnota parametra (napr. prax firmy) iba pre túto zákazku, s menom a dôvodom."""
        k = nacitaj_kalk(job_ref)
        try:
            i = int(index or 0)
            nova = Z.zvol_hodnotu(k, parametre(), pid, i, dovod=dovod, kto=_kto(kto) if i else "")
            sklad.uloz_kalkulaciu(nova)
        except KeyError:
            raise HTTPException(404, "Neznámy parameter alebo alternatíva.") from None
        except ValueError as e:
            return vykresli_kalkulaciu(request, job_ref, k, f"Voľba sa neuložila: {e or 'zlé číslo'}")
        audit("calc.parameter_choice", job=job_ref, parameter=pid, own=i > 0)
        return vykresli_kalkulaciu(request, job_ref, nova)

    @app.post("/zakazka/{job_ref}/oprava/{cast}/{id_}/zrusit", response_class=HTMLResponse)
    def zrus_opravu(request: Request, job_ref: str, cast: str, id_: str):
        k = nacitaj_kalk(job_ref)
        try:
            nova = Z.zrus_opravu(k, parametre(), cast, id_)
        except KeyError:
            raise HTTPException(404, "Neznámy riadok.") from None
        sklad.uloz_kalkulaciu(nova)
        return vykresli_kalkulaciu(request, job_ref, nova)

    @app.post("/zakazka/{job_ref}/skutocnost/{op_id}", response_class=HTMLResponse)
    def skutocnost(request: Request, job_ref: str, op_id: str, hodnota: str = Form("")):
        require_permission(request, "EOS_ACTUAL_TIMES")  # oprávnenie role, nie meno (otázka 41)
        k = nacitaj_kalk(job_ref)
        try:
            minut = _cislo(hodnota) if hodnota.strip() else None
            nova = Z.zapis_skutocnost(k, op_id, minut)
            sklad.uloz_kalkulaciu(nova)
        except KeyError:
            raise HTTPException(404, "Neznáma operácia.") from None
        except ValueError as e:
            return vykresli_kalkulaciu(request, job_ref, k, f"Skutočný čas sa neuložil: {e or 'zlé číslo'}")
        return vykresli_kalkulaciu(request, job_ref, nova)

    @app.post("/zakazka/{job_ref}/koeficient", response_class=HTMLResponse)
    def koeficient(request: Request, job_ref: str, hodnota: str = Form(""), dovod: str = Form("")):
        """Koeficient len pre túto zákazku (otázka 36); prázdna hodnota vráti koeficient firmy."""
        k = nacitaj_kalk(job_ref)
        try:
            koef = _cislo(hodnota) if hodnota.strip() else None
            nova = K.nastav_koeficient(k, koef, dovod)
            sklad.uloz_kalkulaciu(nova)
        except ValueError as e:
            return vykresli_kalkulaciu(request, job_ref, k, f"Koeficient sa neuložil: {e or 'zlé číslo'}")
        audit("calc.coefficient", job=job_ref, own=koef is not None)
        return vykresli_kalkulaciu(request, job_ref, nova)

    return {"kontext_kalkulacie": kontext_kalkulacie, "koeficient_firmy": koeficient_firmy}
