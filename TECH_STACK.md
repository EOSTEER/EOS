# TECH_STACK - Technologický rámec EOS

**Project:** EOS - Engineering Operating System  
**Document ID:** (pridelí sa po schválení, napr. `EOS-011`)  
**Version:** 0.2  
**Revision:** 1  
**Status:** Approved  
**Last update:** 2026-11-18  
**Document basis:** platné ADR + ADR-0018  

---

## 1. Účel

Jedno miesto, kde človek aj AI agent zistí, **na čom sa EOS programuje, čo je teraz povolené a čo je zakázané**. Agent nesmie vyberať knižnice, frameworky ani nástroje mimo tohto dokumentu.

## 2. Aktuálna etapa

> **Etapa A – Kontrakty.** Povolené sú iba technológie z riadku A v časti 3.
>
> **Výnimka – UI v0 (ADR-0021):** lokálna aplikácia `scripts/web/` (fastapi, uvicorn, jinja2, HTMX) a import excelovej šablóny `scripts/calc/` (openpyxl, xlrd), všetko ako voliteľné závislosti `.[ui,import]`. Iné technológie etapy D, B ani C výnimka nepovoľuje.
>
> **Výnimka – vyhľadanie cien (ADR-0024):** nástroj `scripts/ai/hladanie_cien.py` s voliteľnou závislosťou `.[ai]` (`anthropic`). Iné AI funkcie etapy E výnimka nepovoľuje.
> **Pracovná vetva ADR-0026:** rovnaká závislosť v `scripts/ai/chat_client.py` pre ručný chat s návrhom dodávateľa bez priameho zápisu a Gmail SMTP cez štandardnú knižnicu. Pred nasadením platí rozhodnutie ADR. ADR-0027 pridáva nástroje iba na čítanie v `scripts/ai/nastroje.py` cez tú istú závislosť.
>
> **Návrh – hľadanie cien v chate (ADR-0038, Draft):** nástroj chatu `eos_hladaj_ceny` v `scripts/ai/nastroje.py` volá existujúci `scripts/ai/hladanie_cien.py` (ADR-0024) cez tú istú závislosť `.[ai]`. Bez novej závislosti.
>
> **Návrh – vyťaženie výkresu a výrezy (ADR-0034, ADR-0035, Draft):** `scripts/ai/vytazenie_vykresu.py` používa tú istú závislosť `.[ai]` ako hladanie_cien; výrezy výkresu v `scripts/ai/vyrezy.py` cez voliteľnú závislosť `.[pdf]` (`pypdfium2`, `Pillow`). Bez `.[pdf]` vyťaženie beží bez obrázkov. Tá istá závislosť zakrýva pečiatku pred AI (`scripts/ai/zakrytie.py`, ADR-0039, Draft); bez nej sa výkres do AI neodošle.
>
> **Návrh – identita cez Cloudflare Access (ADR-0030, Draft):** `scripts/web/tailnet_identity.py` overí podpis tokenu Cloudflare Access cez voliteľnú závislosť `.[cloudflare]` (`PyJWT[crypto]`). Bez nej funguje iba identita z Tailscale.

> **Návrh – modul EOS Laser (ADR-0036, ADR-0037, Draft):** kalkulačka a diely laseru v `scripts/calc/` a `scripts/web/laser_ui.py` iba so štandardnou knižnicou a existujúcimi závislosťami `.[ui]`; údaje z PDF výkresov preberá z vyťaženia výkresu (ADR-0034), sám Claude nevolá. Bez novej závislosti.

> **Návrh – ponuka na tlač a do PDF (ADR-0043, Draft):** stránka ponuky na tlač v `scripts/web/` (Jinja, CSS pre A4); PDF vytvorí prehliadač používateľa. Bez novej závislosti. Serverové PDF je samostatné rozhodnutie.

> **Návrh – logy na serveri (ADR-0031, Draft):** Grafana OSS, Loki a Grafana Alloy ako služby systemd z `apt.grafana.com` na serveri EOS, iba cez Tailscale. Nie sú to závislosti Pythonu ani súčasť kódu EOS. Pred schválením ADR sa neinštalujú.

Etapu mení Software Architect (IT strana) po dohode s Chief Engineering Knowledge Architect. Agent nesmie použiť technológiu z neskoršej etapy ani „na skúšku“.

## 3. Cieľová architektúra po etapách (ADR-0018)

| Etapa | Cieľ | Technológie (pribúdajú) | Úložisko |
| --- | --- | --- | --- |
| **A. Kontrakty** ◀ teraz | schémy, validácia, testy | Python ≥3.11, štandardná knižnica, `jsonschema>=4.18` | JSON súbory v gite |
| **B. Dáta a prehľad** | prvé reálne záznamy, vyhľadávanie, HTML prehľad | `sqlite3` (štandardná knižnica), CLI `argparse` | JSON = zdroj pravdy, SQLite = generovaná kópia |
| **C. Výpočty a výstupy** | kalkulátory, cenová ponuka | `openpyxl`; PDF podľa samostatného rozhodnutia | ako B |
| **D. Interná aplikácia** | prezeranie a zadávanie v prehliadači | `fastapi`, `uvicorn`, `jinja2`, HTMX (1 statický súbor) | SQLite + export do JSON |
| **E. AI asistencia** | čítanie výkresov, návrhy | `anthropic` SDK v module `ai/` | ako D |

```
             ┌──────────── etapa D ────────────┐
 prehliadač ─┤ web/ (FastAPI + Jinja + HTMX)   │
             └───────────────┬─────────────────┘
   CLI `eos` ────────────────┤
                             ▼
   calc/ (čisté funkcie) ◀── store/ (SQLite, čisté SQL) ◀── build ── data/*.json (git)
        │                                                              ▲
        ▼                                                              │
   export/ (HTML, Excel, PDF)                     validation/ ── schemas/*.schema.json
```

## 4. Pevné pravidlá (platia vo všetkých etapách)

| Oblasť | Pravidlo | Zdroj |
| --- | --- | --- |
| Jazyk | iba Python, žiadny druhý backendový jazyk ani JS framework | ADR-0018 |
| Zdroj pravdy | JSON Schema v `schemas/`; kód, tabuľky a formuláre sa z nej odvodzujú | ADR-0002, ADR-0018 |
| Schémy | Draft 2020-12, uzavreté (`additionalProperties: false`), `$id` = `https://eos.local/schemas/…` | ADR-0009, ADR-0010 |
| Identifikátory | iba v `schemas/common/identifiers.schema.json`, prefixy podľa EOS-003 | ADR-0012 |
| Validácia | štruktúra cez `Draft202012Validator`, význam cez `scripts/validation/` | ADR-0013 |
| Kalkulátory | čisté funkcie, bez hardcoded technických hodnôt, výsledok nesie ID použitých záznamov | ADR-0003 |
| Databáza | `sqlite3` + čisté SQL, **bez ORM** | ADR-0018 |
| Výstupy AI a odhady | vždy označené ako návrh, kým ich neschváli človek | EOS-001 §8 |
| Testy | `unittest` (nie `pytest`) | `tests/README.md` |
| Dokumentácia | Markdown s governance hlavičkou, po slovensky s diakritikou; kód a JSON polia po anglicky; UTF-8 | ADR-0001, AGENTS.md |
| Git | práca vo vetvách, do `main` iba cez pull request | skill `eos-git-publish` |

## 5. Vždy zakázané

- Django, Flask, Streamlit, React, Vue, Next.js a iné frameworky mimo tabuľky,
- ORM (SQLAlchemy, Django ORM, Peewee…) a migračné nástroje ako zdroj pravdy,
- Pydantic, dataclasses alebo YAML ako **náhrada** JSON Schema,
- PostgreSQL alebo iný databázový server bez nového ADR,
- závislosti mimo tabuľky v časti 3 bez zápisu do tohto dokumentu,
- reálne technické, cenové alebo materiálové hodnoty bez zdrojovej klasifikácie (N/L/P/V),
- exporty a generované súbory ako autoritatívny zdroj znalostí.

## 6. Cieľová štruktúra kódu

```
src/eos/
  validation/   # dnešné scripts/validation (presun = samostatná úloha)
  store/        # JSON → SQLite, dotazy
  calc/         # kalkulátory
  export/       # HTML, Excel, PDF
  web/          # etapa D
  ai/           # etapa E
  cli.py        # príkaz `eos`
```

Kým nie je schválený presun, nový kód patrí do `scripts/` podľa existujúceho vzoru.

## 7. Nástroje pre vývojára (nepovinné)

| Nástroj | Účel | Stav |
| --- | --- | --- |
| GitHub Actions | `unittest` so všetkými voliteľnými závislosťami pri každom PR a pushi do `main` (Python 3.11 a 3.14), kontrola Claude pri PR (ADR-0032) | návrh (ADR-0032, Draft) |
| `eos-deploy` (systemd časovač) | server si po merge do `main` sám stiahne, otestuje a nasadí novú verziu; nie je to závislosť Pythonu (ADR-0032) | návrh (ADR-0032, Draft) |
| `ruff` | jednotný formát a lint, iba ako dev závislosť | návrh |
| `gh` (GitHub CLI) | pull requesty z príkazového riadka | odporúčané |

## 8. Príkazy

macOS / Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m unittest discover -s tests -v
```

Windows (PowerShell):

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -e .
.\.venv\Scripts\python -m unittest discover -s tests -v
```

## 9. Change History

| Date | Version | Revision | Author | Change |
| --- | --- | --- | --- | --- |
| 2026-11-04 | 0.1 | 0 | Návrh (Claude) | Zhrnutie platných ADR + návrhy P1–P5 |
| 2026-11-04 | 0.2 | 0 | Software Architect + Claude | Cieľová architektúra po etapách A–E podľa ADR-0018 (Accepted) |
| 2026-11-18 | 0.2 | 1 | Software Architect + Claude | Výnimka ADR-0024: voliteľná závislosť `.[ai]` (anthropic) iba pre vyhľadanie cien |
| 2026-11-29 | 0.2 | 2 | Claude (návrh) | ADR-0030 Draft: voliteľná závislosť `.[cloudflare]` (PyJWT[crypto]) pre identitu z Cloudflare Access |
| 2026-11-29 | 0.2 | 3 | Claude (návrh) | ADR-0031 Draft: Grafana, Loki a Alloy na serveri pre logy a audit, iba cez Tailscale |
| 2026-11-30 | 0.2 | 4 | Claude (návrh) | ADR-0032 Draft: GitHub Actions (testy, kontrola Claude) a automatické nasadenie `eos-deploy` |
| 2026-12-05 | 0.2 | 5 | Claude (návrh) | ADR-0034/0035 Draft: vyťaženie výkresu cez `.[ai]`, voliteľná závislosť `.[pdf]` (pypdfium2, Pillow) na výrezy |
| 2026-12-05 | 0.2 | 7 | Claude (návrh) | ADR-0038 Draft: hľadanie cien z EOS chatu cez existujúci nástroj ADR-0024, bez novej závislosti |
| 2026-12-05 | 0.2 | 6 | Claude (návrh) | ADR-0036/0037 Draft: modul EOS Laser bez novej závislosti; údaje z PDF preberá z vyťaženia výkresu (ADR-0034) |
| 2026-12-09 | 0.2 | 8 | Claude (návrh) | ADR-0039 Draft: zakrytie pečiatky cez existujúcu `.[pdf]`, bez novej závislosti |
| 2026-12-13 | 0.2 | 9 | Claude (návrh) | ADR-0043 Draft: cenová ponuka na tlač, PDF z prehliadača, bez novej závislosti |
