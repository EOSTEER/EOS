"""EOS UI v0 – lokálna webová aplikácia (ADR-0021, etapa D podľa ADR-0018).

Beží na 127.0.0.1. Na serveri ju sprístupní Tailscale (ADR-0025) iba pre vašu súkromnú sieť.
Číta zákazky z intake/, pracovné kalkulácie z intake/_eos/kalkulacie/ a prevádzkové záznamy
(ponuky, objednávky, sklad, dodávatelia, knowledge base) z intake/_eos/prevadzka/. Von posiela
správy cez Gmail a ručne zadaný chat cez Claude API, iba na pokyn používateľa.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from email.utils import parseaddr
from threading import Lock
from pathlib import Path
from urllib.parse import urlencode, urlsplit

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.datastructures import UploadFile as StarletteUploadFile

from scripts.audit import audit
from scripts.calc import import_sablona as I
from scripts.calc import kalkulacia as K
from scripts import gmail as G
from scripts import prevadzka as P
from scripts.ai.nastroje import Nastroje, price_search_from_settings
from scripts.status import spravy as S
from scripts.export_viewer import AREAS, TRANSLATIONS, load_schemas, load_translations

from . import claude_chat, firma_ui, laser_ui, parametre_ui, prevadzka_ui, vytazenie_ui
from .sklad import DOVERNOST, JOB_RE as JOB_REF_RE, KATEGORIE, Sklad
from .tailnet_identity import authorized_user

# Polia, ktoré sa dajú v UI prepísať číslom (časť → kľúče).
CISELNE_POLIA = {
    "operacie": {"casNaKusMin", "kusov"},
    "material": {"kg", "eurZaKg"},
    "nakup": {"eurZaKs", "kusov"},
    "dalsie": {"eurZaKs", "kusov"},
}
POLOZKY_PONUKY = [K.PRACA, K.TESNENIA, K.PRIPRAVKY, K.NAKUP, K.DOKUMENTACIA, K.KOOPERACIA, K.DOPRAVA]
PRIECINKY = {"vykresy": "Výkresy", "modely": "3D modely", "dopyt": "Dopyt", "ponuka": "Ponuka / kalkulácia",
             "objednavka": "Objednávka", "vyroba": "Výroba", "merania": "Merania",
             "korespondencia": "Korešpondencia", "ine": "Iné"}

# Skupina s viac podkladmi sa na stránke zákazky zobrazí zbalená; výrezy z výkresov vždy zbalené.
SKUPINA_OTVORENA_DO = 10
VYREZY = "vyrezy"


def skupiny_podkladov(subory: list[dict]) -> list[dict]:
    """Podklady zákazky po priečinkoch v poradí PRIECINKY; automatické výrezy (ADR-0035) zvlášť na konci."""
    skupiny: dict[str, list[dict]] = {}
    for f in subory:
        cesta = str(f.get("path", ""))
        priecinok = cesta.split("/", 1)[0] if "/" in cesta else ""
        if priecinok == "ine" and cesta.split("/")[-1].startswith("vyrez_"):
            priecinok = VYREZY
        skupiny.setdefault(priecinok, []).append(f)
    poradie = [*PRIECINKY, *sorted(k for k in skupiny if k not in PRIECINKY and k != VYREZY), VYREZY]
    nazvy = {**PRIECINKY, VYREZY: "Výrezy z výkresov (automaticky)", "": "Bez priečinka"}
    return [{"kluc": k, "nazov": nazvy.get(k, k), "subory": skupiny[k],
             "otvorena": k != VYREZY and len(skupiny[k]) <= SKUPINA_OTVORENA_DO}
            for k in poradie if k in skupiny]


TU = Path(__file__).resolve().parent
ROOT = TU.parents[1]

# Čo dnešný model EOS nevie uniesť (vertical slice V949, 2026-11-15). Rozhoduje Marco.
MEDZERY = [
    ("Zákazka a operácia", "Zákazník, množstvo, termín; operácia = diel, typ procesu, čas na kus. Formáty ID existujú, schémy nie. Dnes ich nahrádza pracovná kalkulácia v tejto aplikácii."),
    ("Väzby dielu", "Diel (EIT) sa nedá spojiť s materiálom, polotovarom, výkresom ani zostavou."),
    ("Polotovar", "Tvar, rozmery, norma polotovaru a cena za kg. Prefix POL existuje, schéma nie."),
    ("Hodnoty v katalógoch", "Bez hustoty a jednotiek EOS nevypočíta hmotnosť z rozmerov."),
    ("Nakupované diely a služby", "Hlavy valcov, ložiská, tesnenia, vyváženie, pretesnenie."),
    ("Kontrola odkazov", "Validátor overuje jeden záznam; odkaz na neexistujúci zdroj prejde."),
]


def cislo(v) -> str:
    if v is None:
        return "–"
    s = f"{v:,.2f}".replace(",", " ").replace(".", ",")
    return s


def cas(v) -> str:
    if v is None:
        return "–"
    return (f"{v:.2f}".rstrip("0").rstrip(".")).replace(".", ",")


def rozdiel(v) -> str:
    if v is None:
        return ""
    return ("+" if v > 0 else "−" if v < 0 else "±") + cislo(abs(v))


def cislo_z_formulara(hodnota: str) -> float:
    v = float(str(hodnota).replace(",", ".").replace(" ", "").replace("\u00a0", ""))
    if v < 0 or v != v:
        raise ValueError
    return v


def zmena(v) -> str:
    if v is None:
        return "–"
    if isinstance(v, dict):
        return " · ".join(str(v[x]) for x in ("diel", "proces", "nazov") if v.get(x))
    if isinstance(v, bool):
        return "áno" if v else "nie"
    if isinstance(v, (int, float)):
        return cas(v)
    return str(v)


LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1", "testserver"}
MAX_IMPORT_FILES = 300  # najviac súborov naraz pri presune zákaziek na stránku Zákazky


def create_app(root: Path = ROOT, intake: Path | None = None, status: Path | None = None,
               allowed_hosts: set[str] | None = None, gmail_config: Path | None = None, imap_factory=None,
               vytazenie_klient=None, vytazenie_synchronne: bool = False) -> FastAPI:
    # EOS_AI_PREDVOLENE=0 vypne predvolené povolenie AI pre nové zákazky (ADR-0034, rozhodnutie 2026-12-05).
    sklad = Sklad(intake or root / "intake", ai_predvolene=os.getenv("EOS_AI_PREDVOLENE", "1") != "0")
    povolene = LOCAL_HOSTS | {h.strip().lower() for h in (allowed_hosts or set()) if h.strip()}
    povolene |= {h.strip().lower() for h in os.environ.get("EOS_ALLOWED_HOSTS", "").split(",") if h.strip()}
    for setting in ("EOS_SERVE_ORIGIN", "EOS_CF_ORIGIN"):  # ADR-0026, ADR-0030
        serve_host = urlsplit(os.getenv(setting, "")).hostname
        if serve_host:
            povolene.add(serve_host)
    nastenka = S.Nastenka(status or root / "status" / "spravy", intake=sklad.intake)
    app = FastAPI(title="EOS", docs_url=None, redoc_url=None, openapi_url=None)
    app.mount("/static", StaticFiles(directory=TU / "static"), name="static")

    @app.middleware("http")
    async def iba_z_tejto_aplikacie(request: Request, call_next):
        # Zmeny (POST) prijme iba z vlastných stránok: cudzia stránka v prehliadači nesmie
        # poslať formulár na 127.0.0.1 (ochrana proti CSRF bez tokenov).
        if request.method == "POST":
            origin = request.headers.get("origin")
            if origin and urlsplit(origin).hostname not in povolene:
                audit("post.rejected", reason="origin", origin_host=urlsplit(origin).hostname or "-")
                return HTMLResponse("Požiadavka z inej stránky bola odmietnutá.", status_code=403)
            if request.headers.get("sec-fetch-site") == "cross-site":
                audit("post.rejected", reason="cross-site")
                return HTMLResponse("Požiadavka z inej stránky bola odmietnutá.", status_code=403)
        return await call_next(request)
    sablony = Jinja2Templates(directory=TU / "templates")
    sablony.env.filters["eur"] = cislo
    sablony.env.filters["cas"] = cas
    sablony.env.filters["rozdiel"] = rozdiel
    sablony.env.filters["zmena"] = zmena
    sablony.env.globals["skupiny_podkladov"] = skupiny_podkladov
    sablony.env.globals["SPOSOBY_NAKUPU"] = K.SPOSOBY_NAKUPU  # otázka 26
    sablony.env.globals["DOVERNOST"] = DOVERNOST  # otázka 13
    sablony.env.globals.update(LUDIA=S.LUDIA, PRE=S.PRE, TYPY=S.TYPY, ZAVAZNOST=S.ZAVAZNOST,
                               PRIECINKY=PRIECINKY, POLOZKY_PONUKY=POLOZKY_PONUKY)
    # Verzia statických súborov v odkazoch (?v=…): po aktualizácii EOS prehliadač nenačíta starý CSS/JS z cache.
    sablony.env.globals["static_v"] = hashlib.sha256(b"".join(
        p.read_bytes() for p in sorted((TU / "static").glob("*")) if p.is_file())).hexdigest()[:10]
    sablony.env.globals["otvorene_spravy"] = lambda: sum(1 for x in nastenka.vsetky()
                                                         if x["stav"] == "otvorene" and not x.get("odpovedNa"))
    TRANSLATIONS.update(load_translations(root / "scripts" / "viewer_sk.json"))

    # --- ponuky, objednávky, sklad, dodávatelia, knowledge base, Gmail (ADR-0025) -------
    app.state.imap_factory = imap_factory
    def mailbox_path(request):
        if "EOS_GMAIL_USERS" not in os.environ:
            return gmail_config
        user = authorized_user(request, "EOS_GMAIL_USERS")
        if not user:
            raise HTTPException(403, "Nemáš povolenie pripojiť Gmail.")
        base = gmail_config or G.config_path()
        return base.parent / "accounts" / (hashlib.sha256(user.encode()).hexdigest() + ".json")

    def gmail_provider(request):
        try:
            path = mailbox_path(request)
        except HTTPException:
            return None
        return G.Gmail.from_config(path, imap_factory)

    def gmail_saver(request, address, password):
        path = mailbox_path(request)
        if address and password:
            G.save_config(address, password, path)
        else:
            G.delete_config(path)
    prevadzka = P.Prevadzka(sklad.intake)
    # ADR-0038: hľadanie cien v chate iba pri EOS_CHAT_CENY=1 (predvolene vypnuté).
    eos_nastroje = Nastroje(root, prevadzka, nastenka,
                            price_search=price_search_from_settings() if os.getenv("EOS_CHAT_CENY") == "1" else None)
    supplier_proposal = claude_chat.register(app, sablony, sklad.intake / "_eos" / "chat", nastenka, eos_nastroje)
    prevadzka_ui.register(app, sablony, prevadzka, gmail_provider, gmail_saver, supplier_proposal)
    firma_ui.register(app, sablony, sklad, prevadzka, prevadzka_ui.quote_total)  # ADR-0042, ADR-0043
    laser_ui.register(app, sablony, sklad.intake, sklad, prevadzka, prevadzka_ui.next_quote_number,
                      gmail_provider)  # ADR-0034, ADR-0035

    def zakazka_alebo_404(job_ref: str) -> dict:
        try:
            return sklad.zakazka(job_ref)
        except KeyError:
            raise HTTPException(404, f"Zákazka {job_ref} nie je v intake/") from None

    def ine_kalkulacie(job_ref: str) -> list[dict]:
        out = []
        for z in sklad.zakazky():
            if z["jobRef"] != job_ref and z["kalkulacia"]:
                kk = sklad.nacitaj_kalkulaciu(z["jobRef"])
                out.append({"jobRef": z["jobRef"], "nazov": z["nazov"], "mnozstvo": kk["mnozstvo"]})
        return out

    def kontext_kalkulacie(job_ref: str, k: dict | None, chyba: str | None = None) -> dict:
        if k is None:
            return {"k": None, "jobRef": job_ref, "chyba": chyba, "vzory": ine_kalkulacie(job_ref)}
        v = K.vypocitaj(k)
        jednotna = K.vypocitaj(k, jednotna_sadzba=k["sadzby"]["pracaEurH"])
        predaj = (K.vypocitaj(k, jednotna_sadzba=k["sadzby"]["predajEurH"])
                  if k["sadzby"].get("predajEurH") else None)
        return {"k": k, "v": v, "jobRef": job_ref, "porovnanie": K.porovnanie(k, v), **pui["kontext_kalkulacie"](k),
                "jednotna": jednotna, "predaj": predaj, "chyba": chyba,
                "diely": list(dict.fromkeys([o["diel"] for o in k["operacie"]] + [m["diel"] for m in k["material"]]))}

    def vykresli_kalkulaciu(request: Request, job_ref: str, k: dict | None, chyba: str | None = None):
        return sablony.TemplateResponse(request, "_kalkulacia.html", kontext_kalkulacie(job_ref, k, chyba))

    pui = parametre_ui.register(app, sablony, sklad, vykresli_kalkulaciu)  # ADR-0034
    vyt = vytazenie_ui.register(app, sablony, sklad, vykresli_kalkulaciu, synchronne=vytazenie_synchronne,
                                **({"klient": vytazenie_klient} if vytazenie_klient else {}))

    app.state.laser_on_pdf = vyt["spusti"]  # PDF nahraté cez Laser – diely (ADR-0037)

    def podpis_vykresov(job_ref: str) -> frozenset:
        try:
            return frozenset(f["sha256"] for f in sklad.zakazka(job_ref)["subory"]
                             if f.get("category") == "drawing" and f["path"].lower().endswith(".pdf"))
        except KeyError:
            return frozenset()

    def po_nahrati(job_ref: str, pred: frozenset) -> None:
        """Nový PDF výkres → automatické vyťaženie (ADR-0034), ak má zákazka povolené AI. Iný podklad (napr. CAD
        model) dokončí návrh, ktorý čakal na model (otázka 20)."""
        if podpis_vykresov(job_ref) - pred:
            vyt["spusti"](job_ref)
        else:
            vyt["po_zmene_podkladov"](job_ref)

    @app.get("/", response_class=HTMLResponse)
    def zakazky(request: Request, importovane: str = "", preskocene: str = ""):
        zoznam = sklad.zakazky()
        for z in zoznam:
            k = sklad.nacitaj_kalkulaciu(z["jobRef"])
            if k:
                v = K.vypocitaj(k)
                z["spolu"], z["zaKus"], z["upozorneni"] = v["spolu"], v["zaKus"], len(k["upozornenia"])
                ref = (k.get("referencia") or {}).get("spolu")
                z["ponuka"] = ref
                z["sedi"] = ref is None or abs(v["spolu"] - ref) < 0.015
                z["mnozstvo"] = k["mnozstvo"]
        nove = [ref for ref in importovane.split(",") if JOB_REF_RE.fullmatch(ref)]
        return sablony.TemplateResponse(request, "zakazky.html", {
            "zakazky": zoznam, "intake": sklad.intake, "importovane": nove, "preskocene": preskocene[:2000],
            "nazvy": sorted({(z.get("nazov") or "").strip().casefold() for z in zoznam} - {""}),
        })

    @app.post("/zakazky/import")
    async def import_zakaziek(request: Request):
        """Viac zákaziek naraz z presunutých priečinkov a súborov (drag & drop na stránke Zákazky).

        Formulár posiela pre každý súbor tri polia v rovnakom poradí: `nazov` (názov zákazky,
        teda skupina), `priecinok` (druh podkladu) a `subory`. Každý odlišný názov je nová zákazka.
        """
        async with request.form(max_files=MAX_IMPORT_FILES, max_fields=3 * MAX_IMPORT_FILES + 10) as form:
            return await _import_zakaziek(form)

    async def _import_zakaziek(form):
        kto = str(form.get("kto", "")).strip()
        nazvy = [str(n).strip()[:300] for n in form.getlist("nazov")]
        priecinky = [str(p) for p in form.getlist("priecinok")]
        subory = [f for f in form.getlist("subory") if isinstance(f, StarletteUploadFile)]
        if not subory or not (len(nazvy) == len(priecinky) == len(subory)):
            raise HTTPException(422, "Pretiahni aspoň jeden súbor.")
        if any(not n for n in nazvy):
            raise HTTPException(422, "Každá zákazka musí mať názov.")
        if any(p not in KATEGORIE for p in priecinky):
            raise HTTPException(422, "Neznámy druh podkladu.")
        skupiny: dict[str, list] = {}
        for nazov, priecinok, subor in zip(nazvy, priecinky, subory):
            skupiny.setdefault(nazov, []).append((priecinok, subor))
        vytvorene, preskocene = [], []
        for nazov, polozky in skupiny.items():
            try:
                with intake_lock:
                    job_ref = sklad.nova_zakazka(nazov, kto)
            except ValueError as error:
                raise HTTPException(422, str(error)) from None
            vytvorene.append(job_ref)
            pred = podpis_vykresov(job_ref)
            for priecinok, subor in polozky:
                meno = Path((subor.filename or "").replace("\\", "/")).name
                if not meno or meno.startswith("."):
                    continue  # .DS_Store a skryté súbory z priečinka
                try:
                    sklad.uloz_podklad(job_ref, priecinok, meno, await subor.read())
                except ValueError:
                    preskocene.append(f"{job_ref}/{meno}")
            po_nahrati(job_ref, pred)
        ciel = {"importovane": ",".join(vytvorene)}
        if preskocene:
            ciel["preskocene"] = ", ".join(preskocene)
        return RedirectResponse("/?" + urlencode(ciel), status_code=303)

    def order_summary_of(job_ref: str, z: dict) -> str:
        """Súhrn objednávky z Gmailu (riadky „Pole: hodnota“), ak ju zákazka má."""
        for file in z["subory"]:
            if re.fullmatch(r"objednavka/objednavka-[a-f0-9]{32}\.txt", file["path"]):
                try:
                    source = sklad.cesta_suboru(job_ref, file["path"])
                    with source.open(encoding="utf-8") as stream:
                        return stream.read(4096).partition("\n\nPôvodný e-mail\n")[0].strip()
                except (KeyError, OSError, UnicodeError):
                    return ""
        return ""

    @app.get("/zakazka/{job_ref}", response_class=HTMLResponse)
    def zakazka(request: Request, job_ref: str, preskocene: str = ""):
        z = zakazka_alebo_404(job_ref)
        k = sklad.nacitaj_kalkulaciu(job_ref)
        ponuky = sorted((q for q in prevadzka.list("ponuky") if q.get("jobRef") == job_ref),
                        key=lambda q: q.get("updatedAt", ""), reverse=True)
        return sablony.TemplateResponse(request, "zakazka.html", {
            "z": z, "preskocene": preskocene, "order_summary": order_summary_of(job_ref, z), "ponuky": ponuky,
            **kontext_kalkulacie(job_ref, k), **vyt["kontext"](job_ref),
        })

    @app.post("/zakazka/{job_ref}/ponuka")
    def ponuka_z_kalkulacie(job_ref: str):
        """Nová ponuka (koncept) z kalkulácie: položka = zákazka, množstvo a cena za kus z výpočtu.

        Zákazníka a e-mail prevezme zo súhrnu objednávky z Gmailu, ak ho zákazka má. Cenu treba skontrolovať.
        """
        z = zakazka_alebo_404(job_ref)
        k = sklad.nacitaj_kalkulaciu(job_ref)
        if not k:
            raise HTTPException(409, "Zákazka ešte nemá kalkuláciu.")
        cena = K.odporucana_cena(k, K.vypocitaj(k), pui["koeficient_firmy"]())
        # Do ponuky ide odporúčaná predajná cena (výrobná × koeficient, otázka 36); bez koeficientu výrobná cena s upozornením.
        spolu, za_kus = (cena["spolu"], cena["zaKus"]) if cena["spolu"] is not None else (cena["vyrobnaCena"], cena["vyrobnaZaKus"])
        popis = (f"odporúčaná predajná cena {spolu:.2f} € = výrobná {cena['vyrobnaCena']:.2f} € × koeficient {cena['koeficient']:g}"
                 if cena["spolu"] is not None else
                 f"výrobná cena {spolu:.2f} € BEZ koeficientu (koeficient firmy nie je nastavený v Parametroch)")
        polia = dict(line.split(": ", 1) for line in order_summary_of(job_ref, z).splitlines() if ": " in line)
        nazov = (z.get("nazov") or job_ref).strip()[:300]
        ponuka = {
            "id": P.new_id("cp"), "number": prevadzka_ui.next_quote_number(prevadzka), "status": "draft",
            "subject": nazov, "jobRef": job_ref,
            "items": [{"name": nazov, "qty": k["mnozstvo"], "unit": "ks", "unitPrice": za_kus,
                       "note": f"Z kalkulácie {job_ref}"}],
            "notes": f"Cena z kalkulácie EOS {job_ref}: {popis}. Pred odoslaním skontroluj.",
            # Pôvodný návrh EOS pre porovnanie so schválenou cenou (ADR-0040, otázka 4).
            "eosProposal": {"totalEur": spolu, "unitEur": za_kus, "qty": k["mnozstvo"], "at": P.now(), "jobRef": job_ref,
                            "productionCostEur": cena["vyrobnaCena"], "coefficient": cena["koeficient"]},
        }
        for pole, kluc in (("Zákazník", "customer"), ("Kontaktný e-mail", "email")):
            if polia.get(pole):
                ponuka[kluc] = polia[pole].strip()[:300]
        ulozena = prevadzka.save("ponuky", ponuka)
        audit("quote.from_job", job=job_ref, quote=ulozena["id"])
        return RedirectResponse(f"/ponuka/{ulozena['id']}", status_code=303)

    @app.post("/zakazka/{job_ref}/import")
    def importuj(request: Request, job_ref: str, subor: str = Form(...)):
        zakazka_alebo_404(job_ref)
        try:
            cesta = sklad.cesta_suboru(job_ref, subor)
            k = I.importuj(cesta, job_ref, relativna_cesta=subor)
            sklad.uloz_kalkulaciu(k)
        except KeyError:
            raise HTTPException(400, "Súbor nie je v manifeste zákazky.") from None
        except I.ChybaImportu as e:
            z = sklad.zakazka(job_ref)
            return sablony.TemplateResponse(request, "zakazka.html",
                                            {"z": z, **kontext_kalkulacie(job_ref, None, str(e))}, status_code=422)
        return RedirectResponse(f"/zakazka/{job_ref}", status_code=303)

    def uprav(request: Request, job_ref: str, pole: str, hodnota: str):
        k = sklad.nacitaj_kalkulaciu(job_ref)
        if k is None:
            raise HTTPException(404, "Zákazka nemá kalkuláciu.")
        try:
            cislo_hodnota = cislo_z_formulara(hodnota)
            if pole == "mnozstvo" and cislo_hodnota == 0:
                raise ValueError
        except ValueError:
            return vykresli_kalkulaciu(request, job_ref, k, f"„{hodnota}“ nie je nezáporné číslo. Zmena sa neuložila.")
        try:
            nova = K.zmen(k, pole, cislo_hodnota)
            sklad.uloz_kalkulaciu(nova)
        except (KeyError, ValueError) as e:
            return vykresli_kalkulaciu(request, job_ref, k, f"Zmena sa neuložila: {e}")
        return vykresli_kalkulaciu(request, job_ref, nova)

    @app.post("/zakazka/{job_ref}/operacia/{op_id}", response_class=HTMLResponse)
    def uprav_operaciu(request: Request, job_ref: str, op_id: str, casNaKusMin: str = Form(...)):
        return uprav(request, job_ref, f"operacie.{op_id}.casNaKusMin", casNaKusMin)

    @app.post("/zakazka/{job_ref}/operacia/{op_id}/nastavenie", response_class=HTMLResponse)
    def uprav_nastavenie(request: Request, job_ref: str, op_id: str, hodnota: str = Form("")):
        """Čas nastavenia stroja raz za zákazku (otázka 40); prázdne pole = nastavenie nie je oddelené."""
        k = sklad.nacitaj_kalkulaciu(job_ref)
        if k is None:
            raise HTTPException(404, "Zákazka nemá kalkuláciu.")
        try:
            cislo = cislo_z_formulara(hodnota) if hodnota.strip() else None
        except ValueError:
            return vykresli_kalkulaciu(request, job_ref, k, f"„{hodnota}“ nie je nezáporné číslo. Zmena sa neuložila.")
        try:
            nova = K.zmen(k, f"operacie.{op_id}.casNastaveniaMin", cislo)
        except KeyError:
            raise HTTPException(404, "Neznáma operácia.") from None
        sklad.uloz_kalkulaciu(nova)
        return vykresli_kalkulaciu(request, job_ref, nova)

    @app.post("/zakazka/{job_ref}/sadzba", response_class=HTMLResponse)
    def uprav_sadzbu(request: Request, job_ref: str, pracaEurH: str = Form(...)):
        return uprav(request, job_ref, "sadzby.pracaEurH", pracaEurH)

    @app.post("/zakazka/{job_ref}/operacia/{op_id}/sadzba", response_class=HTMLResponse)
    def zjednot_sadzbu(request: Request, job_ref: str, op_id: str):
        k = sklad.nacitaj_kalkulaciu(job_ref)
        if k is None:
            raise HTTPException(404, "Zákazka nemá kalkuláciu.")
        nova = K.zmen(k, f"operacie.{op_id}.sadzbaEurH", None)
        sklad.uloz_kalkulaciu(nova)
        return vykresli_kalkulaciu(request, job_ref, nova)

    @app.post("/zakazka/{job_ref}/material/{m_id}/nakup", response_class=HTMLResponse)
    def sposob_nakupu(request: Request, job_ref: str, m_id: str, sposob: str = Form("")):
        """Celá dĺžka so zvyškom na sklad alebo presná dĺžka (spoločný dotazník, otázka 26)."""
        k = sklad.nacitaj_kalkulaciu(job_ref)
        if k is None:
            raise HTTPException(404, "Zákazka nemá kalkuláciu.")
        if sposob and sposob not in K.SPOSOBY_NAKUPU:
            raise HTTPException(422, "Neznámy spôsob nákupu.")
        try:
            nova = K.zmen(k, f"material.{m_id}.sposobNakupu", sposob or None)
        except KeyError:
            raise HTTPException(404, "Neznámy riadok materiálu.") from None
        sklad.uloz_kalkulaciu(nova)
        return vykresli_kalkulaciu(request, job_ref, nova)

    @app.post("/zakazka/{job_ref}/nakup/{n_id}/zapocitat", response_class=HTMLResponse)
    def prepni_zapocitanie(request: Request, job_ref: str, n_id: str):
        k = sklad.nacitaj_kalkulaciu(job_ref)
        if k is None:
            raise HTTPException(404, "Zákazka nemá kalkuláciu.")
        cast = "nakup" if any(n["id"] == n_id for n in k["nakup"]) else "dalsie"
        polozka = next((n for n in k[cast] if n["id"] == n_id), None)
        if polozka is None:
            raise HTTPException(404, "Neznáma položka.")
        nova = K.zmen(k, f"{cast}.{n_id}.zapocitat", not polozka["zapocitat"])
        sklad.uloz_kalkulaciu(nova)
        return vykresli_kalkulaciu(request, job_ref, nova)

    # --- nová zákazka a podklady -------------------------------------------------
    order_query = 'in:inbox newer_than:90d (objednávka OR Bestellung OR "purchase order")'
    intake_lock = Lock()
    order_fields = (
        ("customer", "Zákazník", r"zákazník|objednávateľ|customer"),
        ("email", "Kontaktný e-mail", None),
        ("number", "Číslo objednávky", r"číslo objednávky|po number|bestellnummer"),
        ("quantity", "Množstvo", r"množstvo|počet kusov|quantity|menge"),
        ("due", "Požadovaný termín", r"termín dodania|požadovaný termín|delivery date|liefertermin"),
    )

    def order_message(gmail, thread):
        if not gmail:
            raise ValueError("Najprv pripoj Gmail.")
        messages = gmail.thread(thread)
        if not messages:
            raise ValueError("Vlákno objednávky sa nenašlo.")
        return messages[0]

    def order_defaults(message):
        name, email = parseaddr(message.get("from", ""))
        fields = {"customer": name or email, "email": email}
        for key, _, labels in order_fields:
            if labels:
                match = re.search(rf"^(?:{labels})[ \t]*:[ \t]*(\S[^\r\n]*)",
                                  message.get("text", ""), flags=re.IGNORECASE | re.MULTILINE)
                if match:
                    fields[key] = match.group(1).strip()[:300]
        return fields

    def job_form(**values):
        return {"active": "zakazky", "dalsie": sklad.dalsie_cislo(), "fields": order_fields,
                "query": order_query, **values}

    @app.get("/nova", response_class=HTMLResponse)
    def nova_formular(request: Request, vlakno: str = "", hladat: bool = False, q: str = ""):
        gmail = gmail_provider(request)
        values = job_form(gmail=gmail, query=q or order_query)
        try:
            if vlakno:
                message = order_message(gmail, vlakno)
                values.update(source=message, thread=vlakno, nazov=message.get("subject", "")[:300],
                              order=order_defaults(message))
            elif hladat and gmail:
                values["results"] = gmail.search(q or order_query)
        except (G.GmailError, ValueError) as error:
            values["chyba"] = str(error)
        return sablony.TemplateResponse(request, "nova.html", values)

    @app.post("/nova")
    async def nova_zakazka(request: Request, nazov: str = Form(""), kto: str = Form(""),
                           priecinok: str = Form("vykresy"), subory: list[UploadFile] = File(default=[]),
                           vlakno: str = Form("")):
        if priecinok not in KATEGORIE:
            priecinok = "ine"
        if not vlakno:
            try:
                with intake_lock:
                    job_ref = sklad.nova_zakazka(nazov, kto)
            except ValueError as error:
                return sablony.TemplateResponse(request, "nova.html", job_form(
                    chyba=str(error), nazov=nazov, kto=kto, gmail=gmail_provider(request)), status_code=422)
            return await uloz_podklady(job_ref, priecinok, subory)

        gmail = gmail_provider(request)
        form = await request.form()
        order = {key: str(form.get(key, "")).strip()[:300] for key, _, _ in order_fields}
        message = None
        try:
            message = order_message(gmail, vlakno)
            key = hashlib.sha256(f"{gmail.address.casefold()}:{vlakno}".encode()).hexdigest()[:32]
            filename = f"objednavka-{key}.txt"
            summary = [f"{label}: {order[field]}" for field, label, _ in order_fields if order[field]]
            original = [f"Od: {message.get('from', '')}", f"Dátum: {message.get('date', '')}",
                        f"Predmet: {message.get('subject', '')}", f"Message-ID: {message.get('messageId', '')}",
                        f"Prílohy: {', '.join(message.get('attachments', []))}", "", message.get("text", "")]
            with intake_lock:
                existing = next(sklad.intake.glob(f"JOB-*/objednavka/{filename}"), None)
                if existing:
                    return RedirectResponse(f"/zakazka/{existing.parents[1].name}", status_code=303)
                job_ref = sklad.nova_zakazka(nazov, kto)
                sklad.uloz_podklad(job_ref, "objednavka", filename,
                                   ("\n".join(summary) + "\n\nPôvodný e-mail\n" + "\n".join(original)).encode("utf-8"))
        except (G.GmailError, ValueError) as error:
            return sablony.TemplateResponse(request, "nova.html", job_form(
                chyba=str(error), nazov=nazov, kto=kto, gmail=gmail, source=message,
                order=order, thread=vlakno), status_code=422)
        return await uloz_podklady(job_ref, priecinok, subory,
                                   uloz_prilohy_z_gmailu(gmail, vlakno, message, job_ref, form), pred=frozenset())

    def uloz_prilohy_z_gmailu(gmail, vlakno: str, message: dict, job_ref: str, form) -> list[str]:
        """Prílohy objednávky, ktoré používateľ zaškrtol (`prilohy` = poradie), do zvoleného druhu podkladu.

        Vráti mená, ktoré sa neuložili. Chyba Gmailu zákazku nezruší, prílohy sa dajú nahrať ručne.
        """
        vybrane = {int(i) for i in form.getlist("prilohy") if str(i).isdigit()}
        if not vybrane:
            return []
        try:
            subory = gmail.attachment_files(vlakno, message.get("uid", ""))
        except G.GmailError:
            return [f"prílohy z Gmailu ({len(vybrane)})"]
        preskocene = []
        for index, (meno, obsah) in enumerate(subory):
            if index not in vybrane:
                continue
            druh = str(form.get(f"priloha-{index}", "dopyt"))
            if druh not in KATEGORIE or not obsah:
                preskocene.append(meno)
                continue
            try:
                sklad.uloz_podklad(job_ref, druh, meno, obsah)
            except ValueError:
                preskocene.append(meno)
        return preskocene

    async def uloz_podklady(job_ref: str, priecinok: str, subory: list[UploadFile], preskocene: list[str] | None = None,
                            pred: frozenset | None = None):
        preskocene = list(preskocene or [])
        pred = podpis_vykresov(job_ref) if pred is None else pred
        for f in subory:
            if not f.filename:
                continue
            try:
                sklad.uloz_podklad(job_ref, priecinok, f.filename, await f.read())
            except ValueError:
                preskocene.append(f.filename)
        po_nahrati(job_ref, pred)
        ciel = f"/zakazka/{job_ref}"
        if preskocene:
            ciel += "?" + urlencode({"preskocene": ", ".join(preskocene)})
        return RedirectResponse(ciel, status_code=303)

    @app.post("/zakazka/{job_ref}/podklady")
    async def nahraj_podklady(job_ref: str, priecinok: str = Form("vykresy"),
                              subory: list[UploadFile] = File(default=[])):
        zakazka_alebo_404(job_ref)
        if priecinok not in KATEGORIE:
            raise HTTPException(400, "Neznámy druh podkladu.")
        return await uloz_podklady(job_ref, priecinok, subory)

    @app.get("/zakazka/{job_ref}/subor/{cesta:path}")
    def subor(job_ref: str, cesta: str):
        zakazka_alebo_404(job_ref)
        try:
            p, typ = sklad.nahlad(job_ref, cesta)
        except KeyError:
            raise HTTPException(404, "Súbor nie je v manifeste zákazky alebo sa nedá zobraziť.") from None
        return FileResponse(p, media_type=typ, content_disposition_type="inline", filename=p.name,
                            headers={"X-Content-Type-Options": "nosniff",
                                     "Content-Security-Policy": "sandbox; default-src 'none'; img-src 'self'; style-src 'unsafe-inline'"
                                     if p.suffix.lower() == ".svg" else "frame-ancestors 'self'"})

    # --- kalkulácia bez Excelu ------------------------------------------------------
    @app.post("/zakazka/{job_ref}/kalkulacia/nova")
    def nova_kalkulacia(request: Request, job_ref: str, mnozstvo: str = Form(...), pracaEurH: str = Form(""),
                        vzor: str = Form("")):
        z = zakazka_alebo_404(job_ref)
        if sklad.nacitaj_kalkulaciu(job_ref) is not None:
            raise HTTPException(409, "Zákazka už kalkuláciu má.")
        try:
            ks = cislo_z_formulara(mnozstvo)
            if ks == 0:
                raise ValueError
            if vzor:
                zdroj = sklad.nacitaj_kalkulaciu(vzor)
                if zdroj is None:
                    raise HTTPException(404, "Vzorová zákazka nemá kalkuláciu.")
                k = K.skopiruj(zdroj, job_ref, nazov=z["nazov"], mnozstvo=ks)
                if pracaEurH.strip():
                    k["sadzby"]["pracaEurH"] = cislo_z_formulara(pracaEurH)
            else:
                k = K.prazdna(job_ref, nazov=z["nazov"], mnozstvo=ks, praca_eur_h=cislo_z_formulara(pracaEurH))
        except ValueError:
            return sablony.TemplateResponse(request, "zakazka.html", {"z": z, **kontext_kalkulacie(
                job_ref, None, "Množstvo musí byť kladné číslo a sadzba nezáporné číslo.")}, status_code=422)
        sklad.uloz_kalkulaciu(k)
        return RedirectResponse(f"/zakazka/{job_ref}", status_code=303)

    @app.post("/zakazka/{job_ref}/mnozstvo", response_class=HTMLResponse)
    def uprav_mnozstvo(request: Request, job_ref: str, mnozstvo: str = Form(...)):
        return uprav(request, job_ref, "mnozstvo", mnozstvo)

    @app.post("/zakazka/{job_ref}/pole/{cast}/{id_}/{kluc}", response_class=HTMLResponse)
    def uprav_pole(request: Request, job_ref: str, cast: str, id_: str, kluc: str, hodnota: str = Form(...)):
        if kluc not in CISELNE_POLIA.get(cast, set()):
            raise HTTPException(404, "Toto pole sa nedá upraviť.")
        return uprav(request, job_ref, f"{cast}.{id_}.{kluc}", hodnota)

    @app.post("/zakazka/{job_ref}/pridaj/{cast}", response_class=HTMLResponse)
    def pridaj_riadok(request: Request, job_ref: str, cast: str, diel: str = Form(""), proces: str = Form(""),
                      nazov: str = Form(""), polotovar: str = Form(""), material: str = Form(""),
                      a: str = Form("0"), b: str = Form("0"), polozkaPonuky: str = Form("")):
        k = sklad.nacitaj_kalkulaciu(job_ref)
        if k is None or cast not in CISELNE_POLIA:
            raise HTTPException(404, "Zákazka nemá kalkuláciu.")
        try:
            x, y = cislo_z_formulara(a or "0"), cislo_z_formulara(b or "0")
        except ValueError:
            return vykresli_kalkulaciu(request, job_ref, k, "Čísla musia byť nezáporné. Riadok sa nepridal.")
        pp = polozkaPonuky if polozkaPonuky in POLOZKY_PONUKY else None
        if cast == "operacie":
            if not diel.strip() or not proces.strip():
                return vykresli_kalkulaciu(request, job_ref, k, "Operácia potrebuje diel a proces.")
            riadok = {"diel": diel.strip(), "proces": proces.strip(), "casNaKusMin": x, "kusov": y, "sadzbaEurH": None}
            if pp and pp != K.PRACA:
                riadok["polozkaPonuky"] = pp
        elif cast == "material":
            if not diel.strip():
                return vykresli_kalkulaciu(request, job_ref, k, "Materiál potrebuje diel.")
            riadok = {"diel": diel.strip(), "polotovar": polotovar.strip() or None,
                      "material": material.strip() or None, "kg": x, "eurZaKg": y}
        else:
            if not nazov.strip():
                return vykresli_kalkulaciu(request, job_ref, k, "Položka potrebuje názov.")
            riadok = {"nazov": nazov.strip(), "eurZaKs": x, "kusov": y, "zapocitat": True}
            if pp:
                riadok["polozkaPonuky"] = pp
        nova = K.pridaj(k, cast, riadok)
        sklad.uloz_kalkulaciu(nova)
        return vykresli_kalkulaciu(request, job_ref, nova)

    @app.post("/zakazka/{job_ref}/odober/{cast}/{id_}", response_class=HTMLResponse)
    def odober_riadok(request: Request, job_ref: str, cast: str, id_: str):
        k = sklad.nacitaj_kalkulaciu(job_ref)
        if k is None:
            raise HTTPException(404, "Zákazka nemá kalkuláciu.")
        try:
            nova = K.odober(k, cast, id_)
        except KeyError:
            raise HTTPException(404, "Neznámy riadok.") from None
        sklad.uloz_kalkulaciu(nova)
        return vykresli_kalkulaciu(request, job_ref, nova)

    # --- stavová nástenka (ADR-0022) ---------------------------------------------------
    def kontext_stavu(vsetky: bool = False, chyba: str | None = None, formular: dict | None = None) -> dict:
        return {"active": "stav", "marco": nastenka.pre("marco", aj_vyriesene=vsetky),
                "robino": nastenka.pre("robino", aj_vyriesene=vsetky), "vsetky": vsetky,
                "chyba": chyba, "f": formular or {}}

    @app.get("/stav", response_class=HTMLResponse)
    def stav(request: Request, vsetky: int = 0):
        return sablony.TemplateResponse(request, "stav.html", kontext_stavu(bool(vsetky)))

    @app.post("/stav")
    def stav_nova(request: Request, autor: str = Form(...), pre: str = Form(""), typ: str = Form("feedback"),
                  tema: str = Form(""), text: str = Form(""), odpovedNa: str = Form("")):
        try:
            if odpovedNa:
                povodna = nastenka.nacitaj(odpovedNa)
                tema = tema or f"Re: {povodna['tema']}"[:120]
                # Odpoveď ide druhému človeku; agent si odpovede prečíta zo súborov.
                pre = pre or {"marco": "robino", "robino": "marco"}.get(autor, "oba")
            nastenka.pridaj(autor=autor, pre=pre, typ=typ, tema=tema, text=text, odpoved_na=odpovedNa or None)
        except (KeyError, ValueError) as e:
            return sablony.TemplateResponse(request, "stav.html", kontext_stavu(
                chyba=f"Správa sa neuložila: {e}", formular={"autor": autor, "pre": pre, "typ": typ,
                                                               "tema": tema, "text": text}), status_code=422)
        return RedirectResponse("/stav", status_code=303)

    @app.post("/stav/{id_}/vyriesit")
    def stav_vyries(id_: str, kto: str = Form(...), znovu: str = Form("")):
        if kto not in S.LUDIA:
            raise HTTPException(400, "Neznámy človek.")
        try:
            nastenka.vyries(id_, kto, znovu_otvor=bool(znovu))
        except KeyError:
            raise HTTPException(404, "Neznáma správa.") from None
        return RedirectResponse("/stav", status_code=303)

    @app.get("/model", response_class=HTMLResponse)
    def model(request: Request):
        schemy = load_schemas(root)
        oblasti = []
        poradie = ["entities", "knowledge-core", "catalogs", "common", "root"]
        for kluc, nazov, popis in sorted(AREAS, key=lambda a: poradie.index(a[0]) if a[0] in poradie else 99):
            polozky = [s for s in schemy if s["area"] == kluc]
            if polozky:
                oblasti.append({"nazov": nazov, "popis": popis, "schemy": polozky})
        return sablony.TemplateResponse(request, "model.html", {"oblasti": oblasti, "medzery": MEDZERY,
                                                                "pocet": len(schemy)})

    return app


app = create_app()
