# ADR-0037 - Modul EOS Laser: diely zákazky, schválenie, výrobný balík, dodávatelia, AI a CAM

**Status:** Draft  
**Date:** 2026-12-05  
**Decided by:** Software Architect (moduly, formáty, AI, oprávnenia); model ceny, stavy, pravidlá schválenia, dodávatelia a pravidlá výkresov Chief Engineering Knowledge Architect  

## Context

[RFC-0004](../docs/rfc/RFC-0004_EOS_Laser_Module.md) rozpracoval zadanie EOS Laser do fáz 1a–4. Fáza 1a je ADR-0036 (rýchla kalkulačka). Používateľ (2026-12-05) zadal pripraviť aj fázy 1b–4 ako návrh, s otázkami pre Marca; doménové rozhodnutia zatiaľ nepadli. Implementácia je preto vo vetve `feat/laser-kalkulacka` a každé doménové pravidlo je buď nastaviteľné, alebo označené ako dočasná predvoľba s otázkou v dotazníku.

## Decision

Návrh. Do `main` až po schválení tohto ADR a ADR-0036.

1. **Nástrojové formáty mimo gitu** (ako kalkulácia v0, ADR-0021), nie kontrakty EOS:
   - `scripts/calc/laser_job.schema.json` → `intake/_eos/laser/zakazky/<JOB>.json`: diely, revízie, údaje s pôvodom (`dxf`, `pdf-text`, `ai`, `customer-list`, `manual`), istotou a stavom overenia, ručné zmeny s dôvodom, spôsob ceny, schválenie, balíky, dopyty a ponuky dodávateľov, skutočné časy, história.
   - `scripts/calc/laser_sadzby.schema.json` rozšírená o hlavičku profilu a verziu → `intake/_eos/laser/profily/<id>/v<NNNN>.json`. Uložená verzia sa nemení (zápis iba ako nový súbor). Starší `sadzby.json` sa prevezme ako verzia 1 profilu `predvoleny`.
   - Podklad pre budúce CDR Job; automatická migrácia sa nesľubuje.
2. **Moduly** v `scripts/calc/` (presun do `scripts/laser/` podľa RFC-0004 je samostatná úloha): `dxf.py` (kontroly geometrie), `laser.py` (vlastná výroba aj dodávateľ, prirážka vs. marža), `laser_profiles.py`, `laser_parts.py`, `laser_package.py`; stránky v `scripts/web/laser_ui.py`. Sadzby laseru sú zatiaľ samostatné profily; zjednotenie s parametrami so zdrojom (ADR-0034, `scripts/calc/parametre.py`) je otvorená otázka pre Software Architecta.
3. **Kontroly geometrie iba štandardnou knižnicou:** otvorené kontúry, duplicitné entity (z dĺžky rezu sa vylúčia), samoprienik, dotyk alebo prienik kontúr (mriežka segmentov), nulové kontúry, chýbajúce jednotky, nerozložené bloky (chyba), malé diery podľa `minFeatureMm` z profilu. Shapely a ezdxf sa nepridávajú; ak sa ukáže, že nestačí, rieši sa samostatným ADR (RFC-0004 §7).
4. **Stavy dielu** podľa zadania: čaká na analýzu, analýza hotová, treba CAD, kontrola zlyhala, čaká na schválenie, schválené, exportované. Stav sa odvodzuje z údajov, neukladá sa. Každá zmena súboru, údaja alebo spôsobu ceny zruší schválenie.
5. **Schválenie** iba pre plochý diel bez chýb s úplnou cenou (dočasné pravidlo MVP zo zadania; otázka pre Marca). Ukladá meno, čas, SHA-256 súboru, profil a verziu a cenu. Oprávnenie: ak je nastavený `EOS_LASER_APPROVERS`, smú schvaľovať a tvoriť výrobný balík iba uvedení (identita z ADR-0030); inak každý s prístupom k EOS. Rovnako `EOS_LASER_RATES` pre profily.
6. **Cena:** vlastná výroba (profil stroja) alebo externý dodávateľ (jeho ponuka so zdrojom N/L/P/V); k nákladu prirážka (`náklad × (1 + p)`) alebo cieľová marža (`náklad ÷ (1 − m)`), obe z profilu so zdrojom. Predvoľba prirážka (otázka pre Marca).
7. **Ponuka:** tlačidlo zapíše diely s úplnou cenou do konceptu ponuky zákazky (ADR-0025); položka nesie `laserPart` (`JOB/P-xxx@revízia`, nové voliteľné pole v `prevadzka.schema.json`) a v poznámke profil a verziu. Opakovanie položky prepíše, nezdvojí.
8. **Výrobný balík ZIP** (`vyroba/` v priečinku zákazky, manifest zákazky): priečinky podľa materiálu a hrúbky, DXF bez úprav (zachované oblúky), `manufacturing_manifest.csv` a `.json`, README. Dva účely: `production` (iba schválené, kontrola SHA-256 voči schváleniu, diel sa označí ako exportovaný) a `rfq` (na nacenenie u dodávateľa pred schválením). Dva druhy: `internal` a `supplier`; balík pre dodávateľa vynechá ceny, odhad času, schválenie, mená, profil a poznámky. Súhrn v PDF čaká na ADR-0028.
9. **Dopyt dodávateľom:** balík `supplier/rfq` a v Gmaile koncept e-mailu s prílohou pre každého vybraného dodávateľa (nová metóda `Gmail.save_draft`). Nič sa neodošle samo (ADR-0026). Ponuky dodávateľov sa zapisujú ručne so zdrojom a porovnávajú; história cien naprieč zákazkami na `/laser/dodavatelia`.
10. **Údaje z PDF výkresov (fáza 3)** – laser **sám Claude nevolá**. Použije spoločné vyťaženie výkresov zákazky podľa ADR-0034 (`scripts/ai/vytazenie_vykresu.py`, `intake/_eos/vytazenia/<JOB>.json`), aby sa výkres čítal raz a jedným spôsobom. Tlačidlo v detaile dielu (iba pri `aiProcessingAllowed: true`, ADR-0019) vyberie výkres s číslom dielu a navrhne hrúbku (plech `plate`, kóta `t`), rozmery, počet, názov a akosť; ostatné z vyťaženia (číslo, revízia) je iba na kontrolu. Do dielu sa prevezme iba údaj, ktorý človek potvrdí (pôvod ostane `ai`). Z PDF sa nikdy negeneruje rezná geometria; diel iba s PDF má stav „treba CAD“.
11. **CAM (fáza 4) iba cez súbory:** ak je nastavený `EOS_LASER_CAM_DIR`, interný výrobný balík sa rozbalí aj do tohto priečinka (nikdy neprepíše existujúci). Skutočné časy sa načítajú z CSV (`partNumber;revision;cutTimeMinPerPiece`) a ukážu odchýlku od odhadu; sadzby sa samy nemenia. Žiadne NC/G-kód, riadenie stroja ani API výrobcov.

## Alternatives Considered

| Možnosť | Posúdenie |
| --- | --- |
| Čakať na odpovede Marca a až potom programovať | Čisté poradie, ale bez ukážky sa ťažšie odpovedá; zvolený návrh s predvoľbami a otázkami. |
| SQLite pre diely a profily | Etapa B nie je aktívna (TECH_STACK). |
| Shapely na kontroly geometrie | Robustnejšie pri zložitých tvaroch, ale nová závislosť; štandardná knižnica pokryje bežné diely (do ~1 200 kontúr pod 1 s). |
| Export DXF cez ezdxf | Netreba: do balíka ide originál schválenej revízie bez úprav, čo je bezpečnejšie ako prepis. |
| Odoslanie dopytu priamo e-mailom | ADR-0026 vyžaduje potvrdenie; koncept v Gmaile je bezpečnejší. |
| Vlastné volanie Claude pre laser | Prvý návrh vetvy; nahradené prevzatím z vyťaženia (ADR-0034), aby sa výkres nečítal dvakrát rôzne. |

## Consequences

- Marco vidí diely zákazky so stavmi, chybami geometrie, pôvodom každého údaja a cenou s rozpisom a zdrojmi; ponuka, schválenie, balík a dopyt sú v jednom mieste.
- Pribudlo päť modulov, dve nástrojové schémy, štyri šablóny a dva testovacie súbory; voliteľné pole `laserPart` v prevádzkovej schéme; `Gmail.save_draft`. Bez novej závislosti.
- Tri nové premenné prostredia: `EOS_LASER_APPROVERS`, `EOS_LASER_RATES`, `EOS_LASER_CAM_DIR`.

## Risks

- **Predvoľby bez rozhodnutia Marca** (prirážka, iba ploché diely na schválenie, každá kontúra = prepich, cena za diel s vlastnou prípravou a minimom) → dotazník; do `main` až po odpovediach.
- **Bez oprávnení** pri nenastavených zoznamoch môže schvaľovať každý s prístupom → na serveri nastaviť `EOS_LASER_APPROVERS`.
- **Cena za zákazku ráta prípravu a minimum pri každom diele** → súčet za viac dielov je vyšší ako pri jednej príprave; otázka pre Marca.
- **AI výstup** môže byť zlý → iba návrh, potvrdenie po údaji, istota a miesto na výkrese (kontroly ADR-0034).
- **Dve miesta so sadzbami so zdrojom** (profily laseru a parametre ADR-0034) → zjednotiť pred reálnym nasadením.
- **Súbory JSON** pri súbežnej práci dvoch ľudí na tej istej zákazke → posledný zápis vyhrá; zámok alebo SQLite neskôr.
- **Úprava položky ponuky v UI** stratí pole `laserPart` (formulár ponuky ho nepozná); odkaz ostáva v poznámke položky.

## Related Documents

- `docs/rfc/RFC-0004_EOS_Laser_Module.md`, `adr/ADR-0036_Laser_cutting_quote_calculator_from_DXF.md`
- `adr/ADR-0019_Keep_real_job_intake_outside_git.md`, `adr/ADR-0021_Local_UI_v0_and_working_calculation.md`
- `adr/ADR-0034_Extraction_checks_and_sourced_calculation.md` (vyťaženie výkresu, parametre so zdrojom), `adr/ADR-0024_Supplier_price_search_with_Claude_API.md`, `adr/ADR-0025_Quotes_orders_and_Gmail_in_EOS_UI_on_server.md`, `adr/ADR-0026_Confirm_quote_email_and_keep_Claude_sessions_in_EOS.md`
- `adr/ADR-0028_Quote_export_to_PDF_and_Excel.md`, `adr/ADR-0029_Operation_time_estimate_from_drawing.md`, `adr/ADR-0030_Cloudflare_Access_identity_for_EOS_on_server.md`
- `docs/handoff/2026-12-05_laser-kalkulacka_otazky.md`

## Review Date

Po odpovediach Marca na dotazník, najneskôr pred zlúčením vetvy `feat/laser-kalkulacka`.

## Change History

| Date | Change |
| --- | --- |
| 2026-12-13 | Príprava zákazky a doplatok do minima sa počítajú raz za celú zákazku (spoločný dotazník, otázka 71), nie pri každom diele; rozložia sa do cien dielov podľa ich podielu (otázka 61). Pri rôznych profiloch sa použije najvyššia príprava a najvyššie minimum. (Claude) |
| 2026-12-13 | Schválenie na výrobu aj pre ohýbané diely s potvrdeným rozvinom (otázka 69); revízia bez zadania = dnešný dátum (67); vrstvy DXF z nastavení firmy, ohybové čiary sa nerežú a navrhnú počet ohybov (68). (Claude) |
