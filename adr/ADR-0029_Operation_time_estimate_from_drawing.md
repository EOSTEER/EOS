# ADR-0029 - Návrh operácií a časov z výkresu

**Status:** Draft  
**Date:** 2026-11-29  
**Decided by:** Software Architect (technika, AI, dáta mimo firmy); pravidlá operácií, časov a presnosti Chief Engineering Knowledge Architect  

## Context

Kalkulácia v EOS vzniká importom Excelu, kópiou podobnej zákazky alebo ručne (UI.md). Najviac času zaberá odhad operácií a časov na kus z výkresu. Kópia podobnej zákazky je iba štart a časy treba overiť.

Čítanie výkresov patrí do etapy **E** (`TECH_STACK.md`). ADR-0024 povolil z etapy E iba hľadanie cien a výslovne bez výkresov. Výkres je údaj zákazníka. Podľa ADR-0019 smie ísť podklad z `intake/` do AI iba pri `aiProcessingAllowed: true`. Marcova otázka 8 (ktoré údaje zákazníkov nesmú opustiť firmu) je otvorená; pre výkresy ju rozhodne otázka 5 v `docs/handoff/2026-11-29_udaje-pre-prevadzku_otazky.md`.

## Decision

Návrh v dvoch krokoch. **Krok 2 začne až po vyhodnotení kroku 1 a po odpovediach Marca.**

### Krok 1 – overenie na starých zákazkách (bez UI)

1. Nástroj `scripts/ai/odhad_casov.py` (príkazový riadok, rovnaký vzor ako `hladanie_cien.py`).
2. Vstup: PDF výkresu, množstvo a **referenčné zákazky z EOS**: kalkulácie podobných dielov s ich operáciami a časmi (`intake/_eos/kalkulacie/`). Claude nemá časy vymýšľať. Má ich odvodiť z vlastnej praxe firmy a rozdiel zdôvodniť.
3. Claude (Messages API, PDF ako dokument) vráti cez nástroj štruktúrovaný návrh:
   - čo z výkresu prečítal: materiál, rozmery polotovaru, hlavné prvky, tolerancie, drsnosti, tepelné spracovanie, s odkazom na miesto na výkrese,
   - postup operácií so strojom (iba stroje z EOS) a časom na kus,
   - pri každom čase: z ktorej referenčnej zákazky vychádza, prečo sa líši a istotu (vysoká, stredná, nízka),
   - čo z výkresu nevedel prečítať a na čo sa treba opýtať.
4. Výstup je JSON nástrojový formát `scripts/ai/odhad_casov.schema.json`, nie kontrakt EOS (ako ADR-0019 a ADR-0024).
5. **Vyhodnotenie:** Marco vyberie 10 až 20 hotových zákaziek so známymi skutočnými časmi. Nástroj ich odhadne bez ich vlastnej kalkulácie. Porovnanie odhadu so skutočnosťou po operáciách rozhodne, či má zmysel pokračovať a s akou presnosťou.

### Krok 2 – návrh v UI (po schválení výsledkov kroku 1)

6. V detaile zákazky tlačidlo **Navrhnúť operácie z výkresu**. Výsledok sa zobrazí ako návrh vedľa kalkulácie. Do kalkulácie ide **iba riadok, ktorý človek potvrdí**. Každý prevzatý riadok dostane v histórii zdroj „návrh AI“ a upozornenie, kým ho niekto neoverí.
7. Návrh nikdy sám nemení cenu ani ponuku.

### Spoločné pravidlá

8. Výkres ide do API iba pri `aiProcessingAllowed: true` v manifeste zákazky a v súlade s odpoveďou Marca na otázku 8. Meno zákazníka a cena do požiadavky nejdú.
9. Firemný kľúč `ANTHROPIC_API_KEY` ako v ADR-0024. Osobné predplatné Claude (Pro, Max) sa pre server a viac používateľov nepoužije.
10. Testy s náhradným klientom na fiktívnom výkrese. Skutočné API iba pri ručnom vyhodnotení.

## Alternatives Considered

| Možnosť | Dôvod, prečo nie |
| --- | --- |
| Claude odhadne časy bez referencií | Časy by neboli z praxe firmy a nedali by sa overiť. Pravidlo EOS: žiadne hodnoty bez zdroja. |
| Pravidlový kalkulátor časov (rezné podmienky, strojné časy) | Presnejší a vysvetliteľný, ale potrebuje doménový model strojov, nástrojov a procesov (etapa C). Môže prísť neskôr a AI návrh môže na neho nadviazať. |
| Čítanie CAD 3D modelov | Nie každá zákazka ho má a potrebuje ďalšie knižnice. Výkres PDF je pri každej zákazke. |
| Hneď tlačidlo v UI | Bez vyhodnotenia na starých zákazkách nevieme, či návrhu možno veriť. |

## Consequences

Pribudne druhá úzka časť etapy E. Výkresy zákazníkov sa budú posielať Anthropic API (iba so súhlasom podľa bodu 8). Volania API stoja peniaze podľa počtu strán výkresu. Kvalita závisí od počtu a podobnosti referenčných zákaziek.

## Risks

- Zlé prečítanie rozmeru alebo tolerancie z výkresu. Preto zoznam „čo som prečítal“ s odkazom na miesto na výkrese a potvrdenie človekom.
- Prílišná dôvera v návrh. Preto upozornenie pri každom prevzatom riadku.
- Výkresy s utajením alebo NDA. Preto `aiProcessingAllowed` a otázka 8.
- Málo referenčných zákaziek pre nový typ dielu. Návrh musí vtedy povedať nízku istotu.

## Related Documents

- `adr/ADR-0034_Extraction_checks_and_sourced_calculation.md` (návrh: AI iba číta, výpočet robí kód so zdrojmi)

- `adr/ADR-0019_Keep_real_job_intake_outside_git.md`
- `adr/ADR-0024_Supplier_price_search_with_Claude_API.md`
- `TECH_STACK.md` §3 (etapa E)
- `docs/handoff/2026-11-29_ponuka-a-odhad-casov_otazky.md`

## Review Date

Po vyhodnotení kroku 1 na referenčných zákazkách.
