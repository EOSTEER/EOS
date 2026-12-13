# ADR-0042 - Nastavenia firmy

**Status:** Accepted  
**Date:** 2026-12-13  
**Decided by:** Chief Engineering Knowledge Architect (čo patrí do nastavení firmy: spoločný dotazník, otázky 38, 39, 48, 49, 55–59, 66); Software Architect (kde a ako sa ukladajú)  

## Context

Marco v spoločnom dotazníku (2026-12-12) opakovane povedal, že **EOS nemá byť softvér iba pre jednu firmu**, ale komerčný softvér pre strojárske firmy. Firma, ktorá bude za EOS platiť, si musí vedieť nastaviť:

| Otázka | Čo si firma nastaví |
| --- | --- |
| 38 | stroje dielne a ich limity (najväčší priemer, dĺžka, hrúbka…) |
| 39 | operácie, ktoré idú vždy do kooperácie |
| 48, 49 | normy a knihy, ktoré firma má (papier alebo kúpené PDF), číslo a rok vydania |
| 55 | platca alebo neplatca DPH a sadzba podľa platného zákona |
| 56 | podmienky pod položkami ponuky (platnosť, zmena ceny pri zmene požiadavky…) |
| 58 | údaje firmy: názov, IČO, DIČ, IČ DPH, adresa, banka, kontakt, logo |
| 59, 66 | či firma používa modul Laser, ponúkané materiály a hrúbky |

Dnes sú tieto veci rozhádzané: parametre a vzorce v `parametre.json` (ADR-0034), sadzby laseru v profiloch (ADR-0036), oprávnenia v premenných prostredia servera (ADR-0030, PR #52), údaje firmy a DPH nikde. Otázku 6 (oddelenie údajov viacerých firiem) Marco zodpovedal tak, že EOS sa raz bude predávať iným firmám, ale dnes ju používa jedna.

## Decision

1. **Jeden súbor nastavení firmy** `intake/_eos/firma.json` (mimo gitu, ako kalkulácie a parametre) s vlastnou JSON Schema `scripts/calc/firma.schema.json`. Časti: `udaje` (otázka 58), `dph` (55), `podmienkyPonuky` (56), `dielna.stroje` (38), `kooperaciaVzdy` (39), `zdrojeFirmy` (48, 49), `moduly.laser` (59).
2. **Stránka Nastavenia firmy** v UI s formulármi pre každú časť. Zmena sa zapíše s menom a časom do histórie v súbore, rovnako ako zmeny parametrov.
3. **Bez čísel v kóde.** Sadzba DPH, limity strojov a texty podmienok zadáva firma. Agent smie navrhnúť predvolené znenie podmienok ponuky podľa bežnej praxe ako návrh, ktorý firma potvrdí.
4. **Číselné technické hodnoty ostávajú v Parametroch** (ADR-0034), lebo majú zdroj, históriu a prepočet kalkulácií. Nastavenia firmy nesú identitu a pravidlá firmy, nie strojárske konštanty.
5. **Jedna firma na inštaláciu.** Súbor má pole `firmaId`, aby sa dal neskôr rozdeliť pre viac firiem. Samotné oddelenie údajov viacerých firiem (otázka 6) je samostatné ADR, keď príde prvý ďalší zákazník.
6. **Oprávnenia** (PR #52, `EOS_MATERIAL_PRICES`, `EOS_ACTUAL_TIMES`, `EOS_LASER_*`) ostávajú zatiaľ v nastavení servera, kým Marco neodpovie otázky 51–53 (roly).

## Alternatives Considered

| Možnosť | Posúdenie |
| --- | --- |
| Všetko do `parametre.json` | Jeden súbor, ale mieša strojárske hodnoty so zdrojom a prepočtom s údajmi firmy (IČO, texty podmienok). Zamietnuté. |
| Premenné prostredia servera | Firma by si nič nenastavila sama v UI. Vhodné iba pre technické nastavenia. Zamietnuté. |
| Hneď viac firiem (tenant v každom súbore) | Predčasné, kým EOS používa jedna firma; zvýšilo by zložitosť každého modulu. Odložené na samostatné ADR. |
| SQLite | Mimo aktuálnej etapy A (ADR-0018). Zamietnuté. |

## Consequences

- Cenová ponuka (otázky 54–57) môže brať údaje firmy, DPH a podmienky z jedného miesta.
- Kooperácie a limity strojov môžu kontroly návrhu z výkresu (ADR-0034) použiť ako pravidlo firmy, nie pevný zoznam.
- Pri hodnote, ktorej zdroj je norma, ktorú firma nemá (`zdrojeFirmy`), EOS ukáže poznámku „potrebná norma …“ a hodnota ostane návrhom (otázka 49).

## Risks

- **Dva zdroje nastavení** (súbor firmy a premenné servera pre oprávnenia) do odpovedí 51–53. Opatrenie: SERVER.md uvádza oba.
- **Prenos medzi inštaláciami**: súbor je mimo gitu. Opatrenie: záloha spolu s `intake/_eos/` (SERVER.md, zálohy).

## Related Documents

- `docs/handoff/2026-12-06_spolocny-dotaznik_otazky.md`, otázky 6, 38, 39, 48, 49, 51–53, 55–59, 66
- `adr/ADR-0034_Extraction_checks_and_sourced_calculation.md` (parametre a vzorce so zdrojom), `adr/ADR-0036_Laser_cutting_quote_calculator_from_DXF.md`
- `adr/ADR-0018_Define_target_technology_stack.md` (etapy a technológie)

## Review Date

Pri prvej ďalšej firme, ktorá má EOS používať, alebo po implementácii cenovej ponuky.

## Change History

| Date | Change |
| --- | --- |
| 2026-12-13 | Návrh (Claude) podľa odpovedí Marca z 2026-12-12; implementácia až po schválení |
| 2026-12-13 | Schválené Software Architectom (Robino) v chate; implementácia vo vetve `feature/nastavenia-firmy` |
