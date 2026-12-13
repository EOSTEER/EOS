# ADR-0036 - Kalkulačka laserového rezania z DXF

**Status:** Draft  
**Date:** 2026-12-05  
**Decided by:** Software Architect (technika, modul, formát sadzieb); sadzby, materiály, hrúbky a model ceny Chief Engineering Knowledge Architect  

## Context

Pri dopyte na laserové rezanie treba rýchlo povedať orientačnú cenu. Dnes sa dĺžka rezu, počet prepichov a hmotnosť plechu odhadujú ručne z výkresu. Verejné kalkulačky (napr. itkap.sk, článok „Cenová ponuka za minútu“) počítajú cenu z geometrie DXF a cenníka dielne bez AI, aby bola vysvetliteľná a opakovateľná: materiál podľa hmotnosti plechu, čas stroja podľa rýchlosti rezu pre hrúbku, prepichy, ohyby, manipulácia, príprava a marža. Konkrétny vzorec ani sadzby nezverejňujú.

EOS je v etape A s výnimkou UI v0 (ADR-0021). Kalkulátory patria do etapy C a AGENTS.md nepovoľuje kalkulačku bez schváleného dátového kontraktu. Pracovná kalkulácia zákazky (ADR-0021) ukázala cestu: nástrojový formát mimo `schemas/`, súbory v `intake/_eos/` mimo gitu, výpočet ako čistá funkcia bez hodnôt v kóde.

## Decision

Návrh. Implementácia je pripravená vo vetve `feat/laser-kalkulacka`; do `main` ide až po schválení tohto ADR.

1. **Samostatná stránka Laser v UI v0** (`/laser`, položka v hornom menu). Orientačná cena pre jeden DXF: materiál, hrúbka, počet kusov, ohyby na kus, spôsob spotreby plechu. Výsledok je vždy označený ako **návrh**, ktorý pred ponukou skontroluje technológ. Prepojenie so zákazkou a s PDF ponukou (ADR-0028) je samostatný ďalší krok.
2. **Čítanie DXF iba štandardnou knižnicou** (`scripts/calc/dxf.py`). ASCII DXF, sekcia ENTITIES: LINE, ARC, CIRCLE, LWPOLYLINE a POLYLINE s oblúkmi (bulge), ELLIPSE, SPLINE. Výstup: dĺžka rezu, počet kontúr (= prepichov), otvorené kontúry, diely a diery podľa vnorenia, netto plocha, rozmery, upozornenia (bloky INSERT, texty, kóty, chýbajúce jednotky). Bez novej závislosti (napr. `ezdxf`). Binárny DXF, PDF a STEP nečíta.
3. **Výpočet ako čistá funkcia** (`scripts/calc/laser.py`). Čas na kus = dĺžka rezu ÷ rýchlosť rezu + prepichy × čas prepichu + kontúry × presun + manipulácia. Cena = čas × sadzba stroja + plech (plocha × hrúbka × hustota × €/kg) + ohyby, × (1 + prirážka); za zákazku príprava, nastavenie ohraňovačky pri ohyboch a doplatok do minimálnej objednávky. Model ceny potvrdí Chief Engineering Knowledge Architect (dotazník).
4. **Žiadne hodnoty v kóde.** Sadzby sú v `intake/_eos/laser/sadzby.json` mimo gitu, vo formáte `scripts/calc/laser_sadzby.schema.json` (nástrojový formát, nie kontrakt EOS, ako kalkulácia v ADR-0021). Každá hodnota nesie zdrojovú klasifikáciu N/L/P/V a odkaz na zdroj (EOS-000). Hodnota bez zdroja sa do výpočtu nepoužije a stránka povie, čo chýba. Výsledok vypíše všetky použité hodnoty s ich zdrojom (ADR-0003). Sadzby vypĺňa Marco na stránke `/laser/sadzby`; zmenu zapíše auditný log.
5. **Výkres sa neukladá.** Nahraný DXF sa spracuje v pamäti a zahodí. Limit veľkosti súboru je technický, nie výrobný údaj.
6. **Bez AI.** Čítanie PDF výkresov a odhad časov zostáva v ADR-0029.

## Alternatives Considered

| Možnosť | Posúdenie |
| --- | --- |
| Stránka v prehliadači s výpočtom v JavaScripte (prototyp na claude.ai) | Rýchla, ale výpočet mimo Pythonu a bez testov `unittest`, sadzby v prehliadači a bez zdrojov. TECH_STACK §4: iba Python. Prototyp slúžil ako ukážka. |
| Knižnica `ezdxf` | Úplnejšie čítanie DXF (bloky, binárny formát), ale nová závislosť mimo TECH_STACK. Dá sa doplniť samostatným ADR, ak štandardná knižnica nebude stačiť. |
| Rovno operácia v kalkulácii zákazky | Užitočné neskôr; najprv overiť výpočet na samostatnej stránke a potvrdiť model ceny. |
| Kontrakt EOS (schéma v `schemas/`) pre cenník | Doménové rozhodnutie a etapa C. Nástrojový formát mimo gitu je dočasný ako kalkulácia v0. |

## Consequences

- Marco dostane orientačnú cenu z DXF za pár sekúnd s rozpisom a zdrojom každej sadzby.
- Pribudnú dva moduly v `scripts/calc/`, jedna nástrojová schéma, dve stránky UI a testy. Žiadna nová závislosť.
- Bez vyplnených sadzieb stránka ukáže iba geometriu (dĺžka rezu, prepichy, rozmery, plocha), nie cenu.

## Risks

- **Nepresná geometria.** Nerozložené bloky, otvorené kontúry, kóty v DXF. Opatrenie: upozornenia, zvýraznené otvorené kontúry v náhľade, ručná oprava geometrie.
- **Cena bez rozloženia na tabuľu.** Spotreba plechu je odhad (obdĺžnik dielu s medzerou alebo netto plocha × koeficient), nie nesting. Opatrenie: výsledok je návrh; nesting je mimo rozsahu.
- **Zastarané sadzby.** Opatrenie: súbor nesie dátum a autora poslednej zmeny, stránka ich ukazuje.
- **Rozsah etapy C sa rozšíri bez rozhodnutia.** Opatrenie: toto ADR povoľuje iba túto kalkulačku.

## Related Documents

- `adr/ADR-0003_Separate_engineering_knowledge_from_calculation_code.md`
- `adr/ADR-0018_Define_target_technology_stack.md`, `TECH_STACK.md`
- `adr/ADR-0021_Local_UI_v0_and_working_calculation.md`
- `adr/ADR-0028_Quote_export_to_PDF_and_Excel.md`, `adr/ADR-0029_Operation_time_estimate_from_drawing.md`
- `docs/handoff/2026-12-05_laser-kalkulacka_otazky.md`
- `docs/governance/EOS-000_Development_Manifesto.md` (zdrojová klasifikácia N/L/P/V)

## Review Date

Po prvých 20 cenách porovnaných so skutočne vyrobenými zákazkami alebo pri aktivácii etapy C, podľa toho, čo nastane skôr.

## Change History

| Date | Change |
| --- | --- |
| 2026-12-13 | Predvolená spotreba plechu je netto plocha × koeficient odpadu (spoločný dotazník, otázka 60), iba keď je plocha známa; bez plochy sa netto nepočíta. Ručne zadaný diel a diel iba s PDF ostávajú pri obdĺžniku. (Claude) |
