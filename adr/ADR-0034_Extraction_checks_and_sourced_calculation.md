# ADR-0034 - Návrh ponuky z výkresu: AI iba číta, kontroly a výpočet robí kód so zdrojmi

**Status:** Draft  
**Date:** 2026-12-05  
**Decided by:** Software Architect (rozdelenie krokov, moduly); vzorce, zdroje a ich platnosť Chief Engineering Knowledge Architect  

## Context

ADR-0029 navrhuje, aby Claude z výkresu prečítal údaje **a zároveň** odhadol operácie a časy z referenčných zákaziek. ADR-0033 rieši materiál a nakupované diely. Oba návrhy necháva výpočet hmotnosti, materiálu a časov na Claudovi alebo na človeku.

Overený postup z praxe (pilot L.E.V., Plzeň, 10/2026) delí prácu inak: **AI iba vyťaží vopred definované údaje** z výkresu, **kontroly** odchytia nezhody a výnimky, **výpočet** robí obyčajný kód a **človek** potvrdí výsledok. Ak existuje CAD súbor, údaje sa berú priamo z neho.

Test na piatich výkresoch reálnych zákaziek (2026-12-05, spracované iba lokálne, nič neodišlo do API) potvrdil, že:

- z rozpisky a pečiatky sa dá vytiahnuť 64 položiek s pozíciou, počtom, polotovarom a akosťou,
- jednoduchá kontrola „rozmer polotovaru z rozpisky ↔ kóta na pohľade“ sedela pri všetkých 27 porovnaniach, teda overuje čítanie bez človeka,
- kontroly odhalili skutočné problémy podkladov (chýbajúce listy výkresu, rozpor počtu kusov medzi listami, odkaz na CAD pre chýbajúce kóty, chýbajúca príloha dopytu, chýbajúce množstvo),
- firemná šablóna počíta hmotnosť s hustotou 8 kg/dm³, normy pre hutné výrobky používajú 7,85 kg/dm³. Bez zdroja pri vzorci by sa rozdiel nikdy neukázal.

Požiadavka Software Architecta: **každý výpočet musí mať zdroj** (norma, odborná kniha, katalóg výrobcu alebo zdokumentovaná prax firmy), nie iba kód.

## Decision

Návrh ponuky z výkresu sa delí na štyri kroky. Každý má jedného vlastníka.

| Krok | Kto | Výstup |
| --- | --- | --- |
| 1. Vyťaženie | AI (alebo priame čítanie CAD) | pevný formulár: rozpiska (pozícia, počet, polotovar, akosť), pečiatka (číslo výkresu, revízia, materiál, tepelné spracovanie), kóty potrebné na kontrolu, **miesto na výkrese** a istota pri každom údaji |
| 2. Kontroly | kód | zoznam nálezov: chyba / otázka / info, s odkazom na súbor a pozíciu |
| 3. Výpočet | kód | hmotnosť, materiál, časy; **pri každom čísle ID vzorca a ID zdroja** |
| 4. Potvrdenie | človek | do kalkulácie ide iba potvrdený riadok (ako ADR-0029 bod 6 a ADR-0033 bod 10) |

1. **AI nepočíta a neodhaduje.** Claude v kroku 1 nevracia hmotnosť, cenu ani čas. Tým sa mení ADR-0029 krok 1 bod 3 (odhad časov Claudom): časy počíta krok 3 zo vzorcov. Návrh časov Claudom z referenčných zákaziek ostáva iba ako záloha pre operácie, pre ktoré EOS vzorec nemá, a je označený „návrh AI bez vzorca“.
2. **Kontroly** (`scripts/calc/kontroly.py`, čisté funkcie bez AI):
   - polotovar z rozpisky ↔ kóty na pohľade,
   - hotový rozmer ≤ polotovar (prídavok je kladný),
   - každý polotovar má akosť a počet kusov,
   - krížová kontrola listov: počty podzostáv na liste zostavy ↔ počty na liste dielu,
   - úplnosť podkladov: chýbajúce listy, odkazy na CAD alebo prílohy, ktoré nie sú v zákazke, chýbajúce množstvo zákazky,
   - istota čítania nižšia než „vysoká“ → otázka.
3. **Vzorce sú znalosť, nie kód.** Každý vzorec má záznam s ID, opisom premenných, jednotkami, rozsahom platnosti a odkazom na `SourceReference` (`SRC-xxxxxx`, trieda N/L/P/V). Konštanty (hustota, rezné podmienky, sadzby) sú samostatné hodnoty so zdrojom, nikdy čísla v kóde (AGENTS.md bod 4). Prvý zoznam vzorcov a zdrojov je v `docs/methodologies/MET-001_Vypocet_polotovaru_a_casov.md`.
4. **Keď je pre jednu veličinu viac zdrojov** (napr. hustota 7,85 kg/dm³ podľa normy oproti 8 kg/dm³ zo šablóny), EOS ukáže obe a rozdiel v eurách, kým Marco neurčí, ktorý platí a prečo.
5. **Najprv CAD.** Ak je v zákazke CAD súbor, krok 1 číta údaje z neho a PDF slúži iba na kontrolu. Knižnica na čítanie CAD nie je v `TECH_STACK.md`, preto ju navrhne samostatné ADR. Do toho času nález „výkres odkazuje na CAD, CAD chýba“ je chyba, nie odhad.
6. **História dielov.** Rovnaké číslo výkresu a revízia v staršej kalkulácii sa ponúknu ako východisko pred výpočtom. Iná revízia je iba ponuka s upozornením.
7. **Formát vyťaženia** je nástrojový JSON `scripts/ai/vytazenie_vykresu.schema.json` (rovnako ako ADR-0029 a ADR-0033, nie kontrakt EOS). Pre ADR-0029 aj ADR-0033 je spoločný, výkres sa číta raz.
8. Pravidlá ADR-0019 a ADR-0033 o `aiProcessingAllowed` a mene odosielateľa platia bez zmeny.

### Rozhodnutia Software Architecta (2026-12-05)

9. **Vyťaženie sa spúšťa automaticky.** Po nahratí nového PDF do Výkresov (ručne, presunutím, z prílohy v Gmaile) sa pri zákazke s povoleným AI na pozadí spustí vyťaženie, kontroly a návrh kalkulácie. Vyhodnotenie na 10 až 20 starých zákazkách sa nečaká, lebo každý riadok ostáva návrhom („návrh AI“), kým ho človek nepotvrdí, a nič sa neposiela.
10. **Nová zákazka z UI má AI predvolene povolené** (`aiProcessingAllowed: true`) s vypínačom v detaile zákazky. Príkazový riadok `job_intake.py new` ostáva pri `false`. Celé predvolené povolenie sa vypne premennou `EOS_AI_PREDVOLENE=0`. Rozhodnuté podľa dočasného pravidla ADR-0033, kým Marco neodpovie na dotazník o údajoch.
11. **Priradenie tvaru polotovaru k vzorcu** (plech, tyč, rúra, jakel → vzorec hmotnosti a jeho vstupy) je údaj v `parametre.json`, meniteľný na stránke Parametre. Tvar bez priradenia dostane riadok bez hmotnosti a otázku.
12. **Návrh kalkulácie:** polotovar → riadok materiálu so vzorcom, výrezom a výsledkom kontroly; nakupovaný diel → riadok nákupu. Kusy = kusy na zostavu × kusy zostavy na jej liste × množstvo zákazky. Ceny ostávajú 0, doplní ich človek. Pri ďalšom vyťažení sa nahradia iba nepotvrdené riadky.

### Poradie práce

1. Marco odpovie na dotazník `docs/handoff/2026-12-05_vzorce-a-zdroje_otazky.md` (platné zdroje, hustota, prídavky, pôvod vzorcov v šablóne).
2. Kontroly (bod 2) a výpočet hmotnosti polotovaru so zdrojmi, testy na fiktívnych výkresoch.
3. Vzorce časov iba pre operácie, kde Marco potvrdí zdroj.
4. Napojenie na ADR-0029 a ADR-0033 krok 1.

## Alternatives Considered

| Možnosť | Dôvod, prečo nie |
| --- | --- |
| Ponechať ADR-0029: Claude odhaduje časy z referenčných zákaziek | Odhad sa nedá overiť vzorcom ani zdrojom; pri novom type dielu nemá z čoho vychádzať. Ostáva ako záloha (bod 1). |
| Vzorce ponechať v Exceli šablóny a iba ich importovať | Excel nemá zdroj vzorca, rozsah platnosti ani históriu zmien. Vzorce zo šablóny sa prevezmú ako zdroj triedy P, ak ich Marco potvrdí. |
| Normatívy času z literatúry pre všetky operácie hneď | Presné, ale veľa práce a treba vybrať knihy a katalógy. Začína sa hmotnosťou, kde sú normy jednoznačné. |
| Kontroly robí Claude | Kontrola by bola tá istá AI, ktorá údaje čítala. Kontrola v kóde je nezávislá a zadarmo. |

## Consequences

Claude v návrhu ponuky robí menej a jednoduchšiu vec, preto je lacnejší a ľahšie sa vyhodnotí (počet správne vyťažených polí). Každé číslo v kalkulácii vie povedať, z ktorého vzorca a zdroja je. Pribudne metodika MET-001 a zdrojové záznamy `SRC`. Rozdiely medzi normou a praxou firmy budú viditeľné.

## Risks

- **Licencie noriem.** Normy EN sú platené. Do EOS sa zapisuje iba odkaz, vydanie a vzorec vlastnými slovami, nie text normy (`copyrightNote` v `SourceReference`).
- **Normatívy času** sa z kníh nedajú prevziať bez kontroly na vlastnej dielni. Vzorec z knihy (trieda L) potrebuje overenie na zákazkách (trieda P).
- **Vydanie normy.** Niektoré údaje sa medzi vydaniami presunuli (napr. EN 10029:1991 obsahovala aj hmotnosť, vydanie 2010 má v názve iba rozmery a tvar). Pri každom zdroji treba overiť platné vydanie.
- **Zjednodušené vzorce** (napr. jakel bez rádiusov) musia mať v zázname uvedený rozsah a chybu, inak sa budú používať aj tam, kde neplatia.

## Related Documents

- `adr/ADR-0035_PDF_rendering_for_drawing_crops.md` (knižnica na výrezy, bod 5 a výrezy pri údajoch)

- `adr/ADR-0003_Separate_engineering_knowledge_from_calculation_code.md`
- `adr/ADR-0006_Treat_source_references_as_first_class_entities.md`
- `adr/ADR-0029_Operation_time_estimate_from_drawing.md`
- `adr/ADR-0033_Quote_draft_from_job_files.md`
- `docs/methodologies/MET-001_Vypocet_polotovaru_a_casov.md`
- `docs/handoff/2026-12-05_vzorce-a-zdroje_otazky.md`
- L.E.V.: AI čtení PDF výkresů, https://levision.cz/blog/ai-cteni-pdf-vykresu/ (prístup 2026-12-05)

## Review Date

Po odpovediach na dotazník 2026-12-05 a po prvých kontrolách na fiktívnych výkresoch.
