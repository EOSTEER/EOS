# ADR-0040 - Zhoda návrhu ceny z EOS so schválenou cenou ponuky

**Status:** Draft  
**Date:** 2026-12-09  
**Decided by:** Chief Engineering Knowledge Architect (kritérium zhody: spoločný dotazník, otázka 4); Software Architect (uloženie a výpočet)  

## Context

Marco rozhodol, kedy EOS nahradí Excel pri kalkulácii a ponukách (spoločný dotazník, otázka 4):

- návrh ceny z EOS sa porovnáva s cenou ponuky, ktorú zadal alebo upravil človek; tá platí ako správna,
- aspoň **95 % ponúk** musí mať cenu z EOS v rozmedzí **±5 %** od schválenej ceny,
- overuje sa na **všetkých ponukách za 3 mesiace**, počas ktorých EOS a Excel bežia súbežne,
- EOS musí ukladať pôvodný návrh aj schválenú cenu.

Dnes ponuka z kalkulácie (`POST /zakazka/{job}/ponuka`) prevezme cenu z výpočtu do položky. Keď ju človek upraví, pôvodný návrh sa stratí.

## Decision

Návrh:

1. **Pôvodný návrh sa uloží do ponuky.** Pri vytvorení ponuky z kalkulácie sa zapíše `eosProposal`: cena spolu, cena za kus, množstvo, čas a zákazka. Ďalšie úpravy položiek ho nemenia.
2. **Schválená cena je súčet položiek ponuky**, ktorú človek odoslal alebo uzavrel (stav `sent`, `accepted`, `rejected`). Koncept (`draft`, `gmail_draft`) sa nepočíta.
3. **Prehľad zhody** (`/ponuky/zhoda`, čistá funkcia `scripts/calc/zhoda.py`) za posledných 90 dní podľa dátumu vytvorenia ponuky:
   - odchýlka každej ponuky: (návrh EOS − schválená cena) / schválená cena,
   - podiel ponúk s odchýlkou v rozmedzí ±5 %,
   - ponuka bez návrhu EOS (napr. iba z Excelu) sa počíta medzi ponuky mimo rozmedzia, lebo kritérium platí pre všetky ponuky,
   - kritérium je splnené, keď je podiel aspoň 95 % a porovnanie pokrýva celé 3 mesiace.
4. Hranice (95 %, ±5 %, 3 mesiace) sú rozhodnutie Marca, nie technické hodnoty. V kóde sú ako pomenované konštanty s odkazom na otázku 4.
5. Formát ponuky (`scripts/prevadzka/prevadzka.schema.json`) je nástrojový, nie kontrakt EOS. Pole `eosProposal` je voliteľné, staršie ponuky ostávajú platné.

## Alternatives Considered

| Možnosť | Posúdenie |
| --- | --- |
| Porovnávať s cenou z Excelu (import šablóny) | Marco chce porovnanie s cenou, ktorú schválil človek, nie so zošitom. Rozdiel EOS ↔ Excel ostáva v upozornení importu. |
| Zapísať schválenú cenu osobitne pri odoslaní | Presnejšie pri neskorých úpravách. Dnes sa položky po odoslaní nemenia, preto stačí súčet položiek. Ak sa to zmení, doplní sa zápis pri prechode do `sent`. |
| Ponuky bez návrhu EOS vynechať | Skresľuje výsledok v prospech EOS. Zamietnuté. |

## Consequences

- Robino a Marco vidia, či a kedy sa dá Excel vypnúť.
- Ponuky vytvorené ručne bez kalkulácie znižujú podiel. Podľa kritéria je to správne.
- Ponuky vytvorené pred touto zmenou nemajú `eosProposal`.

## Risks

- **Úprava položiek po odoslaní** zmení schválenú cenu spätne. Opatrenie: bod 2, Alternatíva 2, ak sa to začne diať.
- **Ponuka s viacerými zákazkami alebo položkami mimo kalkulácie** (doprava, balenie) zvýši odchýlku. Opatrenie: prehľad ukáže každú ponuku s odchýlkou, Marco rozhodne, či kritérium upraviť.

## Related Documents

- `docs/handoff/2026-12-06_spolocny-dotaznik_otazky.md`, otázka 4 (kritérium) a 36 (výrobná a predajná cena)
- `adr/ADR-0025_Quotes_orders_and_Gmail_in_EOS_UI_on_server.md`

## Review Date

Po prvých 3 mesiacoch súbežného behu.

## Change History

| Date | Change |
| --- | --- |
| 2026-12-09 | Návrh (Claude) podľa odpovede Marca na otázku 4 |
| 2026-12-12 | Návrh EOS v ponuke je odporúčaná predajná cena = výrobná cena × interný koeficient (otázka 36); `eosProposal` nesie aj výrobnú cenu a koeficient (`null` = bez koeficientu, vtedy výrobná cena). Bez koeficientu bude odchýlka od schválenej ceny systematicky záporná. |
