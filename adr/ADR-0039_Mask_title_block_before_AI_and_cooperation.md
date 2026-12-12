# ADR-0039 - Zakrytie rohovej pečiatky výkresu pred AI a pred dopytom na kooperáciu

**Status:** Draft  
**Date:** 2026-12-09  
**Decided by:** Chief Engineering Knowledge Architect (čo sa nesmie odoslať: spoločný dotazník, otázky 9–11 a 13); Software Architect (technické riešenie, rozpor rozhodnutý 2026-12-09 v prospech Marcovej odpovede)  

## Context

Vyťaženie výkresu (ADR-0034) posiela do Claude celý PDF výkres vrátane rohovej pečiatky a titulného bloku. V nich je názov firmy zákazníka a meno konštruktéra. Rovnaký PDF by dnes odišiel aj s dopytom na kooperáciu výroby.

Marco v spoločnom dotazníku (2026-12-06) rozhodol:

- mená zákazníkov a kontakty nesmú ísť do AI ani na GitHub (otázka 9),
- výkres smie ísť do Claude iba **bez rohovej pečiatky a titulného bloku** a rovnako sa posiela dopyt na kooperáciu (otázky 9 a 10),
- kým to EOS nevie spoľahlivo urobiť sám, EOS pečiatku zakryje, ukáže náhľad a **človek pred odoslaním skontroluje a potvrdí**. Bez potvrdenia sa výkres neodošle (otázka 11),
- zákazku s dôvernosťou `restricted` smie Claude čítať iba vtedy, keď to Marco pri nej výslovne povolí (otázka 13).

Robinove odpovede z toho istého dňa (pečiatku vidieť smie, `restricted` nikdy) Robino 2026-12-09 zrušil.

Text v PDF nie je iba obraz. Aj keď sa pečiatka prekreslí bielym obdĺžnikom, textová vrstva PDF ju môže stále obsahovať. Zakrytie preto funguje iba vtedy, keď sa odošle **obrázok strany**, nie pôvodný PDF.

## Decision

Návrh:

1. **Do Claude ide obrázok strany, nie PDF.** Stranu vykreslí `pypdfium2` (existujúca závislosť `.[pdf]`, ADR-0035), oblasť pečiatky sa vyplní plnou farbou priamo v obrázku a odošle sa iba tento obrázok. Bez `.[pdf]` sa výkres do Claude neodošle vôbec.
2. **Oblasť pečiatky** je obdĺžnik v podieloch strany. Predvolená poloha je pravý dolný roh, kde má titulný blok byť podľa ISO 7200 (presný rozmer treba overiť v norme a uviesť so zdrojom). Človek obdĺžnik na náhľade posunie alebo zväčší a môže pridať ďalší, napr. pre logo alebo text v hlavičke.
3. **Náhľad a potvrdenie.** Pred prvým odoslaním výkresu zákazky EOS ukáže zakryté strany. Odoslanie sa povolí až po potvrdení s menom a časom. Potvrdenie platí pre konkrétny súbor (SHA-256 z manifestu, ADR-0019) a oblasti. Pri novej revízii súboru sa pýta znova.
4. **Rovnaký krok pre dopyt na kooperáciu.** Príloha dopytu je PDF zložený zo zakrytých obrázkov, nie pôvodný súbor.
5. **Zákazky `restricted`:** AI je pri nich vždy predvolene vypnuté, aj keď server zapína AI pre nové zákazky (`EOS_AI_PREDVOLENE`). Zapnutie prepínačom pri zákazke je výslovné povolenie a zapíše sa do auditného logu. Dnes EOS dôvernosť `restricted` v UI nastaviť nevie, takže pravidlo platí od chvíle, keď sa to bude dať.
6. **Prechodné obdobie.** Zakrytie je zapnuté predvolene. Premenná servera `EOS_ZAKRYTIE_PECIATKY=0` vráti posielanie pôvodného PDF, iba ak to Software Architect výslovne rozhodne. Kým body 1–3 nie sú nasadené, vyťaženie výkresu posiela pôvodný PDF. Software Architect rozhodne, či vyťaženie do nasadenia vypnúť (`EOS_AI_PREDVOLENE=0` a vypnúť AI pri existujúcich zákazkách), alebo ho nechať bežať s vedomím porušenia otázky 11.

## Alternatives Considered

| Možnosť | Posúdenie |
| --- | --- |
| Prekresliť pečiatku v PDF a poslať PDF | Textová vrstva a metadáta PDF môžu pečiatku stále niesť. Zamietnuté. |
| Automatické rozpoznanie pečiatky bez kontroly človekom | Cieľ podľa Marca. Dnes nespoľahlivé; príde až keď bude overené na skutočných výkresoch. |
| Odstrániť iba text mien cez OCR | Logo a grafika by ostali; OCR je nová závislosť. Zamietnuté. |
| Poslať pôvodný PDF (dnešný stav) | Odporuje rozhodnutiu Marca. Iba prechodne podľa bodu 6. |

## Consequences

- Claude číta obrázok namiesto PDF s textom. Kvalitu čítania kót a rozpisky treba overiť na skutočných výkresoch, napr. F58, a porovnať s dnešným vyťažením.
- Obrázky s vysokým rozlíšením spotrebujú viac tokenov než PDF.
- Pečiatka nesie aj užitočné údaje (číslo výkresu, revízia, materiál). Tie zapíše človek alebo ich EOS prevezme z manifestu, nie z AI.
- Výrezy (ADR-0035) sa robia z rovnakých zakrytých obrázkov.

## Risks

- **Pečiatka mimo predvolenej oblasti** (iný formát, otočený list). Opatrenie: náhľad a potvrdenie človekom.
- **Zakrytie zasiahne kóty alebo rozpisku** pri pečiatke. Opatrenie: obdĺžnik sa dá upraviť; rozpiska nad pečiatkou ostane viditeľná.
- **Kontakty v tele výkresu** (poznámky s menom alebo telefónom) zakrytie neodstráni. Opatrenie: na náhľade sa dá pridať ďalšia oblasť.

## Related Documents

- `docs/handoff/2026-12-06_spolocny-dotaznik_otazky.md`, otázky 9–13
- `adr/ADR-0019_Keep_real_job_intake_outside_git.md`
- `adr/ADR-0034_Extraction_checks_and_sourced_calculation.md`, `adr/ADR-0035_PDF_rendering_for_drawing_crops.md`
- ISO 7200 (údaje v titulnom bloku): poloha a rozmer treba overiť v norme

## Review Date

Po prvom porovnaní vyťaženia z obrázkov a z PDF na skutočnom výkrese.

## Change History

| Date | Change |
| --- | --- |
| 2026-12-09 | Návrh (Claude) podľa odpovedí Marca a rozhodnutia Robina z 2026-12-09 |
| 2026-12-09 | Implementácia bodov 1–3 a 5 čiastočne (Claude, na zadanie Robina): `scripts/ai/zakrytie.py`, panel pri zákazke, čítanie výkresu iba zo zakrytých obrázkov; prechodné vypnutie `EOS_ZAKRYTIE_PECIATKY=0`. Bod 4 (dopyt na kooperáciu) netreba: balík pre dodávateľa laseru PDF výkresy neobsahuje (`laser_package.py`) a iný dopyt s výkresom EOS dnes neposiela. Bod 5 (`restricted`) čaká, kým sa dá dôvernosť nastaviť v UI. |
| 2026-12-12 | Implementácia bodu 5 (Claude): dôvernosť sa nastavuje v hlavičke zákazky; prechod na `restricted` vypne AI a zapnutie chce výslovné povolenie pri zákazke (audit `job.ai_toggle` s `restricted_consent`). |
