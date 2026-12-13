# ADR-0041 - Ponuky a objednávky v EOS chate bez mien a kontaktov zákazníkov

**Status:** Draft  
**Date:** 2026-12-12  
**Decided by:** Chief Engineering Knowledge Architect (čo smie Claude vidieť: spoločný dotazník, otázky 9 a 14); Software Architect (brána, zapnutie na serveri)  

## Context

ADR-0027 (Accepted) dovolil Claudovi v EOS chate čítať repozitár, dodávateľov, sklad, knowledge base a nástenku. Ponuky, objednávky, zákazky a kalkulácie brána (`scripts/ai/brana.py`) odmieta, kým Marco nerozhodne D1–D3.

Marco v spoločnom dotazníku rozhodol:

- otázka 9: do žiadnej AI ani na GitHub nesmú ísť **mená zákazníkov** a **kontakty** (e-maily, telefóny); ceny smú,
- otázka 14: Claude v paneli smie čítať **ponuky a objednávky, ale bez mien a kontaktov zákazníkov**; položky a ceny vidieť smie.

O zákazkách a kalkuláciách v chate (D2) Marco zatiaľ nerozhodol.

## Decision

Návrh:

1. **Ponuky a objednávky idú do Clauda iba ako výber polí** (`brana.redact`), nikdy celý záznam:
   - ponuka: id, číslo, stav, termín, zákazka, objednávka, položky (názov, množstvo, jednotka, cena za kus), súčet a pôvodný návrh EOS (cena, výrobná cena, koeficient),
   - objednávka: id, číslo, ponuka, stav, termín, položky (názov, množstvo, jednotka), materiál (názov, množstvo, jednotka, stav, dodávateľ z EOS), operácie (diel, proces, stroj, minúty, kusy, hotovo).
2. **Nikdy nejdú:** zákazník, e-mail, predmet, poznámky, text e-mailu, údaje z Gmailu a poznámky pri položkách a materiáli.
3. **V textoch, ktoré idú, sa nahradí** meno zákazníka z toho istého záznamu značkou „[zákazník]“, e-mailové adresy „[e-mail]“ a telefónne čísla „[telefón]“.
4. Hľadanie podľa textu prebieha iba v tom, čo Claude uvidí. Hľadanie podľa mena zákazníka preto nič nenájde a neprezradí, že taký zákazník existuje.
5. **Zapnutie na serveri:** `EOS_CHAT_PONUKY=1`. Predvolene vypnuté, kým Software Architect ADR neschváli. Bez zapnutia brána odmietne s vysvetlením.
6. Zákazky a kalkulácie ostávajú zatvorené (D2), Gmail nikdy (ADR-0025 bod 4).

ADR-0027 sa nemení. Toto ADR ho dopĺňa o rozhodnutie Marca pre ponuky a objednávky.

## Alternatives Considered

| Možnosť | Posúdenie |
| --- | --- |
| Poslať celý záznam bez polí `customer` a `email` | Predmet, poznámky a text e-mailu často obsahujú meno alebo kontakt. Zamietnuté, platí zoznam povolených polí. |
| Nahrádzať mená všetkých zákazníkov zo všetkých záznamov | Presnejšie, ale treba zoznam zákazníkov, ktorý EOS zatiaľ nevedie. Môže sa doplniť, keď bude entita zákazníka. |
| Zapnúť hneď bez nastavenia servera | Rozhodnutie Marca je jasné, ale technické schválenie patrí Software Architectovi. Preto prepínač. |

## Consequences

- Claude vie odpovedať na otázky „aké ponuky sú otvorené“, „koľko je v objednávke materiálu na objednanie“ alebo „aký koeficient sme použili“ bez mena zákazníka.
- Odpovede chatu o ponukách nebudú obsahovať meno zákazníka. Človek ho vidí v EOS.

## Risks

- **Meno inej osoby alebo firmy v názve položky** (napr. konštruktér v názve dielu) sa nenahradí, lebo EOS pozná iba zákazníka z toho istého záznamu. Opatrenie: názvy položiek písať bez mien; pri entite zákazníka doplniť nahrádzanie zo zoznamu.
- **Telefónne číslo v neobvyklom tvare** vzor nemusí zachytiť. Opatrenie: kontakty sa do položiek nepíšu (otázka 9).
- **Dlhé čísla v názve položky** (napr. viac rozmerov oddelených medzerou) môže vzor telefónu nahradiť značkou. Nič neprezradí, iba zhorší odpoveď.

## Related Documents

- `adr/ADR-0027_Read_only_EOS_tools_for_Claude_chat.md`
- `adr/ADR-0039_Mask_title_block_before_AI_and_cooperation.md`
- `docs/handoff/2026-12-06_spolocny-dotaznik_otazky.md`, otázky 9 a 14
- `scripts/ai/brana.py`, `scripts/ai/nastroje.py`, `tests/test_chat_nastroje.py`

## Review Date

Po mesiaci používania na serveri alebo keď vznikne entita zákazníka.

## Change History

| Date | Change |
| --- | --- |
| 2026-12-12 | Návrh a implementácia za prepínačom `EOS_CHAT_PONUKY` (Claude, na zadanie Robina) podľa odpovedí Marca na otázky 9 a 14 |
