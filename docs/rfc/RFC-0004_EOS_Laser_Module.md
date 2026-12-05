# RFC-0004 - Modul EOS Laser: ponuka a príprava výroby z plechových dielov

**Project:** EOS - Engineering Operating System  
**RFC ID:** RFC-0004  
**Version:** 0.1  
**Revision:** 1  
**Status:** Draft  
**Author:** Claude (návrh) pre Software Architecta a Chief Engineering Knowledge Architecta  
**Last update:** 2026-12-05  
**Document basis:** zadanie „EOS Laser – Automated Sheet Metal Quotation and Manufacturing Preparation“ (2026-12-05), ADR-0036  

---

## 1. Účel

Zadanie chce modul, ktorý z dopytu zákazníka (DXF, PDF, STEP, zoznam dielov) pripraví overenú cenu laserového rezania, ponuku a po schválení výrobný balík pre externého dodávateľa, neskôr pre vlastný CAM. Toto RFC odpovedá na prvých desať požadovaných výstupov zadania: posúdenie dnešného EOS, architektúru, dátový model, rozhranie, postup v UI, výber knižníc, plán, testy, riziká a kritériá prijatia MVP.

RFC nič nerozhoduje. Technické body schvaľuje Software Architect cez ADR, doménové body (model ceny, stavy, pravidlá výkresov) Chief Engineering Knowledge Architect. Otvorené rozhodnutia sú v časti 12.

## 2. Posúdenie dnešného EOS

### 2.1 Čo už existuje a dá sa použiť

| Požiadavka zadania | Stav v EOS | Kde |
| --- | --- | --- |
| Nahranie DXF, geometria, náhľad | Hotové vo vetve: dĺžka rezu, kontúry a prepichy, diery, netto plocha, rozmery, otvorené kontúry, jednotky, nepodporované entity | `scripts/calc/dxf.py`, `/laser` (ADR-0036, Draft) |
| Výpočet ceny bez hodnôt v kóde | Hotové vo vetve: čas, plech, ohyby, príprava, minimum, prirážka; každá sadzba so zdrojom N/L/P/V | `scripts/calc/laser.py`, `/laser/sadzby` |
| Pracovná kalkulácia zákazky s históriou zmien | Hotové | `scripts/calc/kalkulacia.py` (ADR-0021) |
| Zákazka, podklady zákazníka, kontrolný súčet, dôvernosť, súhlas s AI | Hotové: `intake/<JOB>/` mimo gitu, manifest s SHA-256, druhom, N/L/P/V a `aiProcessingAllowed` | `scripts/job_intake.py` (ADR-0019) |
| Ponuka, objednávka, dodávatelia, sklad | Hotové ako nástrojový formát: ponuka s položkami, objednávka s materiálom a operáciami, zoznam dodávateľov s e-mailom | `scripts/prevadzka/` (ADR-0025) |
| E-mail s potvrdením pred odoslaním | Hotové: koncept v Gmaile, odoslanie iba po potvrdení | ADR-0025, ADR-0026 |
| Hľadanie cien u dodávateľov | Hotové (nástroj) | `scripts/ai/hladanie_cien.py` (ADR-0024) |
| Ponuka v PDF a Exceli | Návrh | ADR-0028 (Draft) |
| Čítanie výkresov PDF cez AI, otázky na nejasnosti | Návrh, najprv skúška na starých zákazkách | ADR-0029, ADR-0033 (Draft) |
| Identita používateľa | Hotové: Tailscale alebo Cloudflare Access | `scripts/web/tailnet_identity.py` (ADR-0030) |
| Auditný log | Hotové: journald, bez obsahu a mien zákazníkov | `scripts/audit.py` |
| Znalostné entity | Material, Machine, ManufacturingProcess, EngineeringItem, Supplier ako kontrakty etapy A | `schemas/entities/` |

### 2.2 V čom sa zadanie nezhoduje s architektúrou EOS

| Zadanie predpokladá | EOS dnes | Návrh |
| --- | --- | --- |
| databázové schémy | JSON súbory; SQLite až v etape B (TECH_STACK §3) | nástrojový formát JSON v `intake/` ako kalkulácia v0; prechod na SQLite s etapou B |
| REST API | serverom vykreslené stránky (FastAPI + Jinja + HTMX) | cesty HTML + HTMX; JSON rozhranie iba pre budúci CAM (fáza 4) |
| frontendové komponenty | šablóny Jinja a `eos.css`, žiadny JS framework (TECH_STACK §5) | rovnaký vzor |
| oddelenie tenantov | jedna firma, interný systém | nerieši sa; dôvernosť zákazníka cez `intake/` a manifest |
| roly a oprávnenia | iba povolené zoznamy loginov (`EOS_GMAIL_USERS`, `EOS_CHAT_USERS`) | rovnaký vzor: `EOS_LASER_APPROVERS` pre schválenie, `EOS_LASER_RATES` pre sadzby |
| entita zákazky, dielu na zákazke, výkresu a revízie | neexistuje; Job a operácia čakajú na CDR (UI `/model`, „Čo model ešte nevie“) | nástrojový formát dielu zákazky; neskôr podklad pre CDR Job |
| knižnice ezdxf, Shapely, PyMuPDF, OCC, FreeCAD | žiadna nie je v TECH_STACK | po jednej cez ADR, podľa fázy (časť 7) |

### 2.3 Čo chýba úplne

Zoznam dielov na zákazke so stavmi, revízie výkresov, schválenie technológom, rozlíšenie prirážky a marže, režim ceny „externý dodávateľ“, ponuky dodávateľov a ich porovnanie, výrobný balík ZIP, dopyt pre dodávateľa bez interných údajov, nákupná objednávka, profily strojov s verziami, kontrola prekrytí, duplicít a samoprieniku kontúr, export DXF.

## 3. Architektúra modulu

Žiadna nová služba ani server. Modul je časť existujúcej aplikácie.

```
prehliadač ── scripts/web/laser_ui.py (Jinja + HTMX)
                     │
                     ▼
scripts/laser/  (čisté funkcie, bez webu)
  geometry.py    čítanie a kontrola DXF (dnešný calc/dxf.py)
  pricing.py     cena: interne / externe, prirážka / marža (dnešný calc/laser.py)
  parts.py       zoznam dielov zákazky, stavy, revízie, schválenie, zmeny s dôvodom
  package.py     výrobný balík ZIP: interný a pre dodávateľa
  suppliers.py   dopyt dodávateľom, ich ponuky, porovnanie
  profiles.py    profily strojov a dodávateľov, tabuľky rezných parametrov s verziami
                     │
                     ▼
intake/<JOB>/vykresy/…            originály zákazníka (manifest, SHA-256)  ← nemení sa
intake/<JOB>/_laser/laser.json    diely, analýzy, ceny, schválenia, história
intake/<JOB>/vyroba/laser/…       vygenerované balíky ZIP
intake/_eos/laser/profily/…       profily a tabuľky (každá verzia je nový súbor)
```

Pravidlá toku (EOS-000): originál zákazníka sa nikdy neprepíše; analýza nesie verziu parsera a SHA-256 súboru; cena nesie ID a verziu profilu; schválenie nesie SHA-256 geometrie, ktorú technológ videl. Zmena súboru po schválení schválenie zruší.

Presun `scripts/calc/dxf.py` a `laser.py` do `scripts/laser/` je súčasť fázy 1b. Stránka `/laser` ostáva ako rýchla kalkulačka bez zákazky.

## 4. Dátový model

Nástrojový formát `scripts/laser/laser_job.schema.json` (nie kontrakt EOS, ako kalkulácia v0). Keď vznikne CDR Job, slúži ako zoznam požiadaviek. Kľúče po anglicky (AGENTS.md bod 9).

**Zistený parameter** (`extracted`) – každý údaj o diele, ktorý nie je výpočet:

| Pole | Význam |
| --- | --- |
| `value`, `unit` | hodnota; `null` = nezistené, nikdy sa nedopĺňa odhadom |
| `origin` | `dxf`, `pdf-text`, `ai`, `customer-list`, `manual` |
| `originRef` | súbor a miesto (strana, entita, bunka) |
| `confidence` | `high`, `medium`, `low` |
| `validation` | `unverified`, `confirmed`, `rejected` (+ kto a kedy) |

**Diel** (`parts[]`): `id` (P-001), `partNumber`, `name`, `revision`, `files[]` (cesta v `intake`, SHA-256, druh dxf/pdf/step), `classification` (flat, bent, welded, machined, unsuitable, unknown – ako `extracted`), `material`, `thicknessMm`, `quantity` (každé ako `extracted`), `geometry` (výsledok analýzy + `parserVersion` + `fileSha256`), `issues[]` (kód, závažnosť, miesto), `status`, `pricing`, `overrides[]` (pole, stará a nová hodnota, dôvod, kto, kedy), `approval` (kto, kedy, `geometrySha256`).

**Stavy dielu** (zo zadania): `pending-analysis` → `analysed` | `manual-cad-required` | `validation-failed` → `awaiting-approval` → `approved` → `exported`. Prechod na `approved` iba pre plochý diel bez chýb a iba používateľom zo zoznamu schvaľovateľov.

**Profil** (`profily/<id>/<verzia>.json`): `id`, `version`, `validFrom`, `kind` (`internal` – vlastný stroj, `supplier` – cenník dodávateľa), sadzby a tabuľka hrúbok ako dnes v `laser_sadzby.schema.json`, každá hodnota s N/L/P/V. Uložená verzia sa nemení, zmena = nová verzia.

**Ponuka dodávateľa** (`supplierOffers[]`): ID dodávateľa z prevádzky, diely a ceny, dodacia lehota, platnosť, odkaz na súbor ponuky, kto zapísal.

**Balík** (`packages[]`): ID, druh (`internal` / `supplier`), dátum, kto, zoznam dielov s SHA-256, SHA-256 ZIP.

Zmeny v `schemas/`: žiadne, kým nie je CDR Job. Zmena v `prevadzka.schema.json`: položka ponuky dostane voliteľný odkaz `laserPart` (ako `jobRef` pri ponuke).

## 5. Rozhranie (cesty v aplikácii)

| Cesta | Čo robí | Fáza |
| --- | --- | --- |
| `GET/POST /laser` | rýchla kalkulačka bez zákazky (hotové) | 1a |
| `GET/POST /laser/profily` | profily a tabuľky s verziami (nahradí `/laser/sadzby`) | 1b |
| `GET /zakazka/{job}/laser` | zoznam dielov so stavmi a súčtom | 1b |
| `POST /zakazka/{job}/laser/subory` | nahratie DXF/PDF/CSV/XLSX do `intake`, zápis do manifestu, nová revízia pri zhode čísla dielu | 1b |
| `POST /zakazka/{job}/laser/{part}/analyza` | analýza a kontrola geometrie | 1b |
| `POST /zakazka/{job}/laser/{part}/pole/{key}` | ručná zmena s povinným dôvodom | 1b |
| `POST /zakazka/{job}/laser/do-ponuky` | položky do existujúcej ponuky | 1b |
| `POST /zakazka/{job}/laser/{part}/schvalit` | schválenie technológom | 2 |
| `POST /zakazka/{job}/laser/balik` (`druh=internal|supplier`) | výrobný balík ZIP, stiahnutie cez `GET` | 2 |
| `POST /zakazka/{job}/laser/dopyt` | koncept e-mailu dodávateľom s balíkom pre dodávateľa | 2 |
| `POST /zakazka/{job}/laser/ponuka-dodavatela` | zápis ponuky dodávateľa, porovnanie | 2 |
| `GET /api/laser/...` (JSON) | stav úloh pre CAM, sledovaný priečinok | 4 |

Každý `POST` ide cez existujúcu kontrolu pôvodu požiadavky a zapisuje auditnú udalosť bez obsahu výkresu.

## 6. Postup v UI

1. Detail zákazky → nový panel **Laser** → nahratie súborov (jeden alebo viac DXF, PDF, zoznam dielov).
2. Tabuľka dielov: číslo, revízia, materiál, hrúbka, kusy, dĺžka rezu, stav (farebný štítok), cena. Filter podľa stavu.
3. Detail dielu: náhľad (dnešný), zistené parametre so zdrojom a istotou, upozornenia s miestom vo výkrese, voľba materiálu a hrúbky, rozpis ceny, história zmien. Ručná zmena vyžaduje dôvod.
4. **Schváliť** (iba schvaľovateľ) → **Pridať do ponuky** → ponuka ako dnes (ADR-0025, PDF podľa ADR-0028).
5. Po objednávke: **Výrobný balík** – náhľad obsahu (priečinky podľa materiálu a hrúbky, manifest) a stiahnutie. Pre dodávateľa iný profil exportu (časť 8 zadania).
6. Dodávatelia: výber, koncept dopytu, zápis ich ponúk, porovnanie, prenos ceny do ponuky zákazníkovi s prirážkou alebo maržou.

## 7. Výber knižníc

Dnes stačí štandardná knižnica (fáza 1a). Ďalšie knižnice iba ako voliteľné závislosti `.[laser]`, každá cez ADR.

| Knižnica | Licencia | Na čo | Odporúčanie |
| --- | --- | --- | --- |
| ezdxf | MIT, čistý Python | úplné čítanie DXF (bloky INSERT, vrstvy, všetky entity, binárny DXF), **zápis DXF s oblúkmi** pre výrobný balík | áno, fáza 2 (export); čítanie môže prevziať v 1b |
| Shapely (GEOS) | BSD | samoprienik, prekrytie, duplicity, minimálny rozmer prvku (zúženie obrysu), robustná plocha | áno, fáza 1b; bez nej iba obmedzené kontroly |
| pypdf | BSD | text a metadáta z PDF výkresu (číslo, revízia, rohová pečiatka) | áno, fáza 3 |
| PyMuPDF | AGPL-3.0 alebo komerčná | vektorové čiary z PDF | iba ak treba vektory; licenciu musí odsúhlasiť Software Architect |
| openpyxl, csv | MIT, štandardná knižnica | zoznam dielov od zákazníka | už v EOS (`.[import]`) |
| zipfile, hashlib | štandardná knižnica | balík, kontrolné súčty | áno |
| Open CASCADE / FreeCAD | LGPL, stovky MB | rozvinutie a profily zo STEP | nie v MVP; fáza 4, samostatný nástroj |
| Claude API (`anthropic`) | už v EOS | výklad PDF výkresov a požiadaviek | fáza 3, po vyhodnotení ADR-0029/0033 |

Verzie a licencie overiť pri písaní ADR.

## 8. Plán po fázach

| Fáza | Obsah | Predpoklad |
| --- | --- | --- |
| **1a** (hotové vo vetve) | `/laser`: DXF, geometria, sadzby so zdrojom, cena | schválenie ADR-0036 |
| **1b** | diely na zákazke, revízie, stavy, kontroly geometrie (Shapely), profily s verziami, interný aj externý režim ceny, prirážka vs. marža, ručné zmeny s dôvodom, položky do ponuky | ADR-0037 (modul a formát), ADR na Shapely, Marcove odpovede (dotazník ADR-0036) |
| **2** | schválenie, export DXF (ezdxf), manifest CSV/JSON, ZIP interný a pre dodávateľa, dopyt dodávateľom, ich ponuky a porovnanie, nákupná objednávka | ADR na ezdxf; súhrn v PDF podľa ADR-0028 |
| **3** | PDF: číslo, revízia, materiál, hrúbka, kusy, tolerancie, povrch; zoznam dielov z CSV/XLSX; chýbajúce a rozporné údaje; pri nemožnej rekonštrukcii stav „treba CAD“ | výsledky ADR-0029/0033 krok 1, `aiProcessingAllowed` |
| **4** | história cien dodávateľov, skutočné časy a náklady späť do profilov (zdroj V), sledovaný priečinok pre CAM, stav stroja | výber vlastného stroja a CAM |

Mimo MVP natrvalo: NC/G-kód, priame riadenie stroja, automatické uvoľnenie neoverenej geometrie do výroby, geometria z odhadu AI.

## 9. Testy

- `unittest` (TECH_STACK §4), syntetické DXF generované v teste ako v `tests/test_laser.py`, žiadne výkresy zákazníkov.
- **Referenčné prípady** v `docs/methodologies/` (fáza 1b): obdĺžnik s dierou, oblúky v polyline, viac dielov, otvorená kontúra, palcové jednotky. Pri každom ručný výpočet, ktorý technológ overí kalkulačkou, a test na zhodu.
- Výpočet: dĺžka, plocha, hmotnosť, prevod jednotiek, prirážka vs. marža (napr. 25 % prirážka ≠ 25 % marža), minimum, externý režim.
- Kontroly geometrie: duplicita, prekrytie, samoprienik, otvorená kontúra, chýbajúce jednotky, malý prvok.
- Revízie: nová revízia zruší schválenie; balík odmietne zmiešať revízie.
- **Dôvernosť**: balík pre dodávateľa neobsahuje ceny, prirážku, maržu, meno zákazníka ani interné poznámky (kontrola obsahu každého súboru v ZIP).
- Oprávnenia: schválenie a zmena profilu bez povolenia → 403.
- Celý postup cez `TestClient`: nahratie → analýza → schválenie → ponuka → balík.
- Každý nový test musí vedieť zlyhať (`eos-write-tests` §5).

## 10. Riziká a obmedzenia

| Riziko | Dopad | Opatrenie |
| --- | --- | --- |
| DXF od zákazníkov sú rôzne: kóty, texty, rámik, ohybové čiary v tej istej vrstve | zlá dĺžka rezu, zlá cena | pravidlá vrstiev (rozhodne Marco), upozornenia, stav „treba CAD“ |
| Ohýbaný diel: DXF je rozvin s ohybovými čiarami | ohybové čiary by sa počítali ako rez | vrstvy a typy čiar; v MVP ohýbaný diel nejde do automatického exportu |
| Spotreba plechu bez nestingu | cena mimo skutočnosti pri malých dieloch | dva režimy odhadu, koeficient s N/L/P/V, neskôr skutočnosť (fáza 4) |
| Rezná medzera, nábehy, mikrospoje sa nepočítajú | rozdiel času | rieši CAM; v cene cez sadzby a skutočné časy |
| AI zle prečíta výkres | chybná ponuka | každý údaj z AI má istotu a čaká na potvrdenie; nič z AI nejde do geometrie |
| PDF na DXF nie je spoľahlivé | chybný výrobok | iba asistovaný postup, výsledok vždy kontroluje človek v CAD |
| Súbory JSON bez databázy | súbežné zápisy dvoch ľudí | atomický zápis ako dnes, zámok zákazky; SQLite s etapou B |
| Licencia PyMuPDF (AGPL) | povinnosť zverejniť kód pri distribúcii | uprednostniť pypdf, rozhodnutie cez ADR |
| Entita Job nie je navrhnutá | nástrojový formát sa bude raz prevádzať | formát drží požiadavky pre CDR Job, bez automatickej migrácie (ako ADR-0021 bod 7) |
| Výkresy zákazníka v AI | únik dôverných údajov | `aiProcessingAllowed` (ADR-0019), bez AI vo fázach 1–2 |

## 11. Kritériá prijatia MVP (fázy 1b a 2)

1. Na referenčných prípadoch sa dĺžka rezu a plocha zhodujú s ručným výpočtom do 0,1 %.
2. Každé číslo v cene má zdroj N/L/P/V a ID a verziu profilu; hodnota bez zdroja zastaví výpočet s vysvetlením.
3. Diel s otvorenou kontúrou, duplicitou, prekrytím alebo samoprienikom sa nedá schváliť.
4. Exportujú sa iba schválené diely, ktorých SHA-256 geometrie sa zhoduje so schválenou; zmena súboru schválenie zruší.
5. Balík pre dodávateľa neobsahuje ceny, prirážku, maržu, meno zákazníka ani interné poznámky (automatický test).
6. Ručná zmena sa uloží iba s dôvodom, menom a časom a je viditeľná v histórii dielu.
7. Položky z laseru sa dostanú do existujúcej ponuky a jej PDF.
8. Prirážka a marža sú v UI aj vo výpočte jasne odlíšené.
9. Marco overí nástroj na ním vybraných uzavretých zákazkách; povolenú odchýlku od skutočnej ceny určí on.
10. Celá sada testov prechádza, bez novej závislosti mimo schválených ADR.

## 12. Otvorené rozhodnutia

| # | Otázka | Kto |
| --- | --- | --- |
| R1 | Model ceny, spotreba plechu, zľavy, ohyby (dotazník `docs/handoff/2026-12-05_laser-kalkulacka_otazky.md`) | Marco |
| R2 | Predvolene prirážka alebo cieľová marža? | Marco |
| R3 | Pravidlá vrstiev DXF (rez, ohyb, gravírovanie, ignorovať) | Marco |
| R4 | Kto smie schvaľovať diely a meniť profily | Marco + Software Architect |
| R5 | Označovanie revízií a čísel dielov, keď ich zákazník nemá | Marco |
| R6 | Modul `scripts/laser/` a formát dielov zákazky (ADR-0037) | Software Architect |
| R7 | Shapely (fáza 1b) a ezdxf (fáza 2) ako `.[laser]` | Software Architect |
| R8 | Ktorí dodávatelia laseru a v akom formáte chcú podklady | Marco |

## 13. Súvisiace dokumenty

- `adr/ADR-0036_Laser_cutting_quote_calculator_from_DXF.md`
- `adr/ADR-0019_Keep_real_job_intake_outside_git.md`, `adr/ADR-0021_Local_UI_v0_and_working_calculation.md`, `adr/ADR-0025_Quotes_orders_and_Gmail_in_EOS_UI_on_server.md`
- `adr/ADR-0028_Quote_export_to_PDF_and_Excel.md`, `adr/ADR-0029_Operation_time_estimate_from_drawing.md`, `adr/ADR-0033_Quote_draft_from_job_files.md`
- `TECH_STACK.md`, `docs/governance/EOS-000_Development_Manifesto.md`

## 14. Change History

| Date | Version | Revision | Author | Change |
| --- | --- | --- | --- | --- |
| 2026-12-05 | 0.1 | 0 | Claude (návrh) | Prvá verzia: posúdenie, architektúra, model, rozhranie, UI, knižnice, plán, testy, riziká, kritériá MVP |
| 2026-12-05 | 0.1 | 1 | Claude (návrh) | Fázy 1b–4 implementované ako návrh podľa ADR-0037; fáza 3 preberá údaje z vyťaženia výkresu ADR-0034 (pôvodne tu označené ako ADR-0029/0033); odchýlky od tohto RFC: moduly ostali v `scripts/calc/`, bez Shapely a ezdxf (kontroly štandardnou knižnicou, export originálu DXF), stavy sa odvodzujú, nie ukladajú |
