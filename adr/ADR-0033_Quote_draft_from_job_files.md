# ADR-0033 - Návrh ponuky z podkladov zákazky: materiál a nakupované diely

**Status:** Draft  
**Date:** 2026-12-01  
**Decided by:** Software Architect (technika, AI, dáta mimo firmy); čo smie ísť do AI, pravidlá materiálu a cien Chief Engineering Knowledge Architect  

## Context

Marco chce, aby EOS z podkladov, ktoré k zákazke nahrá (výkres, dopyt, zoznam dielov), pripravil návrh ponuky: Claude podklady prečíta, nájde materiál a nakupované diely najprv u známych dodávateľov a až potom na webe. Čo nenájde alebo pri čom si nie je istý, sa opýta Marca.

Časti už existujú:

- podklady do zákazky: drag & drop (CHANGELOG 2026-11-29) a prílohy z Gmailu (CHANGELOG 2026-11-30),
- záznamy dodávateľov (`supplies`, `web`, `searchUrl`) a sklad v `scripts/prevadzka`,
- hľadanie cien na doménach dodávateľov (`scripts/ai/hladanie_cien.py`, ADR-0024),
- návrh operácií a časov z výkresu (ADR-0029, Draft), ktorý už má zoznam „na čo sa treba opýtať“,
- ponuka z kalkulácie (CHANGELOG 2026-11-30) a export ponuky (ADR-0028, Draft).

Chýba: vytiahnuť z podkladov **položky materiálu a nakupovaných dielov**, nájsť ich v sklade, u dodávateľov a na webe a viesť otázky pre Marca. ADR-0024 bod 2 obmedzuje hľadanie na domény dodávateľov a bod 6 zakazuje výkresy. Toto ADR od oboch bodov vedome odchyľuje, preto je potrebné.

**Dočasné pravidlo pre údaje (Software Architect, 2026-12-01):** Kým Marco neodpovie na dotazník `docs/handoff/2026-11-29_udaje-pre-prevadzku_otazky.md`, Claude smie pre tento nástroj čítať všetky podklady zákazky **okrem mena odosielateľa** (meno a e-mailová adresa kontaktnej osoby zákazníka). Ak Marco rozhodne inak, platí jeho odpoveď a nástroj sa upraví.

**Ďalšie dočasné rozhodnutia Software Architecta (2026-12-01)**, Marco ich môže zmeniť:

- hľadať sa smie u dodávateľov aj na otvorenom webe, bez obmedzenia krajiny (otázka 2 dotazníka),
- Claude sa pýta **vždy, keď si nie je istý**, a **najprv urobí plán**, ktorý Marco potvrdí (otázka 3),
- **prídavok na polotovar sa vždy pýta Marca**, nástroj žiadny nepredpokladá (otázka 4).

## Decision

Návrh v dvoch krokoch ako ADR-0029. **Krok 2 začne až po vyhodnotení kroku 1.**

### Krok 1 – nástroj na príkazový riadok, overenie na starých zákazkách

0. **Postup je v skille `.agents/skills/eos-navrh-ponuky/SKILL.md`**: plán, položky s dôkazom, poradie hľadania, kedy sa pýtať, výstup. Ten istý text použije nástroj ako pokyny pre Clauda (system prompt), aby Claude Code aj nástroj postupovali rovnako. Zmena postupu = zmena skillu.
1. Nástroj `scripts/ai/navrh_ponuky.py`: `python -m scripts.ai.navrh_ponuky <zákazka> > navrh.json`. Rovnaký vzor ako `hladanie_cien.py`: kľúč a model cez `chat_client.settings()`, náhradný klient v testoch.
1a. **Najprv plán.** Prvé volanie vráti iba plán: aké podklady, čo z nich čaká, čo už teraz chýba, odhad počtu položiek a hľadaní. Hľadanie začne až po potvrdení (`--pokracuj` na príkazovom riadku, v kroku 2 tlačidlo).
2. **Čítanie podkladov.** Claude dostane PDF výkresov ako dokument a text dopytu, e-mailu a tabuliek (`.xlsx`, `.csv`). Vráti cez nástroj zoznam položiek:
   - druh: polotovar (materiál, akosť, tvar, rozmer, dĺžka/hmotnosť), nakupovaný diel (ložisko, skrutka, tesnenie… s normou alebo označením) alebo služba (tepelné spracovanie, povrchová úprava),
   - množstvo na kus a na zákazku,
   - **kde to v podkladoch našiel** (súbor, strana, miesto na výkrese alebo citácia z textu),
   - istota (vysoká, stredná, nízka) a pri nižšej istote dôvod.
3. **Hľadanie v poradí**, každá položka sa zastaví na prvej použiteľnej zhode, ale návrh ukáže, kde všade hľadal:
   1. **sklad EOS** (bez Clauda, porovnanie v kóde),
   2. **záznamy dodávateľov EOS**: dodávatelia, ktorých `supplies` alebo kategória zodpovedá položke,
   3. **weby týchto dodávateľov** cez `hladanie_cien` s obmedzením na ich domény,
   4. **otvorený web**, iba keď 1–3 nič nenašli. Výsledok má značku „web mimo známych dodávateľov“.
   Dotaz na web obsahuje iba opis položky (napr. „kruhová tyč 42CrMo4 Ø60“), nikdy meno zákazníka, číslo zákazky ani text výkresu.
4. **Otázky pre Marca.** Každá nejasnosť je samostatná otázka s odkazom na položku a miesto v podkladoch: nečitateľná alebo chýbajúca akosť, viac možných zhôd, žiadna zhoda, cena iba „na dopyt“, rozpor medzi výkresom a dopytom. Claude neodhaduje akosť ani rozmer, ktorý v podkladoch nie je. Otázka vzniká pri každej položke s istotou nižšou než „vysoká“ a **vždy pri prídavku na polotovar**.
5. **Meno odosielateľa sa do požiadavky nedostane.** EOS pred odoslaním nahradí meno a adresu odosielateľa (zo súhrnu objednávky z Gmailu a z hlavičky e-mailu) zástupným textom „[odosielateľ]“ v každom texte, ktorý do požiadavky skladá: e-mail, podpis, názvy súborov, text tabuliek. PDF výkresu ide bez zmeny (pozri Risks).
6. **Zákazka musí mať `aiProcessingAllowed: true`** v manifeste (ADR-0019 ostáva v platnosti). Dočasné pravidlo z Context určuje, že ho smie zapnúť Software Architect alebo Marco pri akejkoľvek zákazke vrátane `restricted`.
7. Výstup je JSON nástrojový formát `scripts/ai/navrh_ponuky.schema.json`, nie kontrakt EOS (ako ADR-0019, ADR-0024, ADR-0029).
8. **Vyhodnotenie:** na tých istých 10 až 20 uzavretých zákazkách ako ADR-0029 krok 1 porovnať návrh s tým, čo Marco reálne nakúpil a nacenil: koľko položiek našiel, koľko správne, koľko otázok bolo zbytočných.

### Krok 2 – panel v detaile zákazky (po schválení výsledkov kroku 1)

9. Tlačidlo **Navrhnúť materiál z podkladov**. Panel ukáže položky so zhodami a zoznam otázok. Marco odpovie priamo pri otázke, EOS prepočíta iba dotknuté položky.
10. Do kalkulácie ide **iba riadok, ktorý človek potvrdí**, so zdrojom „návrh AI“ a dátumom zistenia ceny. Ponuka sa potom robí cez existujúce „Vytvoriť ponuku z kalkulácie“. Návrh sám nikdy nemení kalkuláciu, ponuku ani nič neposiela.
11. Cena z webu nie je znalosť EOS (ADR-0024 bod 5) a jej zaradenie medzi N/L/P/V rozhoduje Marco (otázka 8 dotazníka o údajoch). Do toho času sa ukazuje ako „návrh AI, web, dátum“.

### Spoločné

12. Nástroje a operácie z výkresu rieši ADR-0029, toto ADR iba materiál, nakupované diely a služby. Spojenie oboch do jedného návrhu ponuky je ďalší krok po vyhodnotení oboch.
13. Testy s náhradným klientom na fiktívnych podkladoch: tvar výstupu, poradie hľadania (sklad pred webom), otázka pri nejasnej položke, meno odosielateľa sa v požiadavke nevyskytne, odmietnutie bez `aiProcessingAllowed`. Skutočné API iba pri ručnom vyhodnotení (`overenie_api`).

## Alternatives Considered

| Možnosť | Dôvod, prečo nie |
| --- | --- |
| Iba weby dodávateľov (ADR-0024 bez zmeny) | Bezpečnejšie, ale Marco chce nájsť aj to, čo známi dodávatelia nemajú. Otvorený web ostáva až posledný krok a s viditeľnou značkou. |
| Najprv otvorený web | Rýchlejšie výsledky, ale preskočí známe ceny a podmienky dodávateľov, s ktorými firma robí. |
| Claude rovno vytvorí ponuku | Menej klikania, ale nepotvrdené ceny a akosti by sa dostali k zákazníkovi. Rozhoduje Marco, Claude navrhuje. |
| Odstrániť mená aj z PDF výkresov (začiernenie rohovej pečiatky) | Rohová pečiatka nemá pevné miesto, začiernenie by bolo nespoľahlivé a mohlo by zakryť údaje o materiáli. Zatiaľ otázka pre Marca. |
| Spojiť s ADR-0029 do jedného nástroja | Jedno čítanie výkresu, ale dve rôzne úlohy s rôznym vyhodnotením. Spoja sa po kroku 1 oboch. |

## Consequences

Marco dostane zo súborov zákazky zoznam materiálu a dielov s cenami a odkazmi a krátky zoznam otázok namiesto ručného hľadania. Odchýlka od ADR-0024 (otvorený web, výkresy) je zapísaná tu, ADR-0024 ostáva v platnosti pre samotné hľadanie cien. Brána Clauda v chate (`scripts/ai/brana.py`) sa týmto nemení, nástroj má vlastnú kontrolu `aiProcessingAllowed` a mena odosielateľa. Žiadna nová závislosť: `anthropic` je v `.[ai]`, `.xlsx` sa číta cez `openpyxl` z `.[import]`.

## Risks

- **Meno na výkrese.** Rohová pečiatka výkresu často obsahuje firmu zákazníka alebo meno konštruktéra. Pri dočasnom pravidle ich Claude uvidí. Rozhodne Marco (otázka 1 v `docs/handoff/2026-12-01_navrh-ponuky-zo-suborov_otazky.md`).
- **Výkres odchádza k Anthropicu.** Pri firemnom kľúči sa podľa podmienok nepoužije na trénovanie. Pri širšom používaní zvážiť nulové uchovávanie dát (ZDR), ako v ADR-0029.
- **Ceny z otvoreného webu** môžu byť neaktuálne, bez zľavy, pre iné množstvo alebo z obchodu, s ktorým firma nerobí. Preto značka, dátum, odkaz a potvrdenie človekom.
- **Nesprávne prečítaná akosť alebo rozmer** je drahšia chyba než chýbajúca cena. Nástroj musí radšej položiť otázku než hádať; vyhodnotenie v kroku 1 to musí zmerať.
- **Cena volaní API** rastie s počtom strán výkresu a hľadaní. Limity hľadaní ako v `hladanie_cien` a spotreba v audite (`scripts/audit.py`).
- **Dočasné pravidlo** platí iba do odpovede Marca. Ak odpovie prísnejšie, nástroj sa obmedzí a už odoslané podklady sa vrátiť nedajú.

## Related Documents

- `adr/ADR-0034_Extraction_checks_and_sourced_calculation.md` (návrh: AI iba číta, výpočet robí kód so zdrojmi)

- `adr/ADR-0019_Keep_real_job_intake_outside_git.md`
- `adr/ADR-0024_Supplier_price_search_with_Claude_API.md`
- `adr/ADR-0028_Quote_export_to_PDF_and_Excel.md`
- `adr/ADR-0029_Operation_time_estimate_from_drawing.md`
- `docs/handoff/2026-11-29_udaje-pre-prevadzku_otazky.md`
- `docs/handoff/2026-12-01_navrh-ponuky-zo-suborov_otazky.md`
- `scripts/ai/hladanie_cien.py`
- `.agents/skills/eos-navrh-ponuky/SKILL.md`

## Review Date

Po vyhodnotení kroku 1.
