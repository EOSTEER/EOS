# ADR-0028 - Export cenovej ponuky do PDF a Excelu

**Status:** Draft  
**Date:** 2026-11-29  
**Decided by:** Software Architect (technika a závislosti); obsah a podmienky ponuky Chief Engineering Knowledge Architect  

## Context

V EOS UI (ADR-0025) sa dá ponuka zostaviť a poslať ako text v koncepte Gmailu. Zákazník však bežne očakáva ponuku ako dokument: PDF na prílohu, prípadne Excel, ktorý si upraví alebo vloží do svojho systému. Dnes ho Marco robí ručne mimo EOS, takže položky a ceny sa prepisujú dvakrát.

`TECH_STACK.md` zaraďuje cenovú ponuku do etapy **C** (`openpyxl`; PDF podľa samostatného rozhodnutia). Etapa C nie je aktívna. Výnimka ADR-0021 povoľuje `openpyxl` iba na import kalkulačnej šablóny.

## Decision

Návrh:

1. **Predčasne povoliť úzku časť etapy C:** export jednej ponuky z EOS UI do PDF a do Excelu. Kalkulátory a iné výstupy etapy C ostávajú mimo.
2. **PDF bez novej závislosti.** Nová stránka `/ponuky/{id}/tlac` je HTML s tlačovým štýlom (`@media print`, A4). PDF vznikne v prehliadači cez *Tlačiť → Uložiť ako PDF*. Server PDF negeneruje.
3. **Excel cez `openpyxl`,** ktorý už je vo voliteľnej skupine `.[import]`. Odkaz `/ponuky/{id}/xlsx` vráti súbor `.xlsx` s rovnakým obsahom ako PDF: hlavička firmy, údaje ponuky, tabuľka položiek a súčty. Bunky súčtov sú vzorce, aby úprava množstva alebo ceny v Exceli prepočítala súčet.
4. **Údaje firmy mimo gitu.** Hlavička (názov, sídlo, IČO, DIČ, IČ DPH, kontakt, banka, logo) a predvolené podmienky (platnosť ponuky, platobné a dodacie podmienky, sadzba DPH) sú v `intake/_eos/prevadzka/firma.json`. EOS ich edituje na novej stránke Nastavenia. Kým súbor chýba, dokument má viditeľné miesto „doplň údaje firmy“ a export sa dá použiť iba ako náhľad.
5. **Obsah dokumentu** berie iba to, čo ponuka v EOS už má: číslo, dátum, zákazník, predmet, položky (názov, množstvo, jednotka, jednotková cena, poznámka), súčet bez DPH, termín a poznámka. DPH a sumu s DPH zobrazí, iba ak je sadzba v nastaveniach vyplnená. Interné údaje (kalkulácia, marža, dodávatelia, ceny nákupu) do dokumentu nejdú.
6. **Pripojenie ku konceptu v Gmaile** nie je súčasťou tohto rozhodnutia. Dokument sa zatiaľ prikladá ručne.
7. **Testy** v `tests/test_prevadzka.py`: obsah tlačovej stránky, súčty, chýbajúce údaje firmy, `.xlsx` sa dá otvoriť cez `openpyxl` a vzorce sedia s `quote_total`. Pri chýbajúcom `.[import]` sa test Excelu preskočí.

## Alternatives Considered

| Možnosť | Dôvod, prečo nie |
| --- | --- |
| PDF na serveri (`weasyprint`, `reportlab`) | Nová závislosť, pri `weasyprint` aj systémové knižnice. Tlač z prehliadača dáva rovnaký výsledok bez nich. Dá sa doplniť neskôr, ak bude PDF treba prikladať automaticky. |
| Iba Excel | Zákazníci bežne čakajú PDF, ktoré sa nedá omylom zmeniť. |
| Vyplniť Marcovu excelovú šablónu | Šablóny sú rôzne a obsahujú internú kalkuláciu. Hrozí únik interných čísel k zákazníkovi. |
| Údaje firmy v gite | Repozitár je spoločný. Bankové spojenie a kontakty patria k prevádzke, nie ku kódu. |

## Consequences

Ponuka sa zostaví raz v EOS a odíde ako PDF alebo Excel. `openpyxl` sa začne používať aj na zápis. `TECH_STACK.md` dostane riadok výnimky. Vznikne nová stránka Nastavenia s údajmi firmy.

## Risks

- PDF z prehliadača sa môže líšiť medzi prehliadačmi (okraje, hlavička prehliadača). Návod v `docs/manual/UI.md` uvedie odporúčané nastavenie tlače.
- Excel je upraviteľný. Zákazník alebo kolega môže zmeniť cenu bez stopy v EOS. Za platnú ponuku sa považuje uložená ponuka v EOS.
- Texty podmienok (platnosť, platba, dodanie) určuje Marco. Kým ich nevyplní, dokument ich nezobrazí.

## Related Documents

- `adr/ADR-0021_Local_UI_v0_and_working_calculation.md`
- `adr/ADR-0025_Quotes_orders_and_Gmail_in_EOS_UI_on_server.md`
- `TECH_STACK.md` §2, §3
- `docs/handoff/2026-11-29_ponuka-a-odhad-casov_otazky.md`

## Review Date

Po prvých piatich ponukách odoslaných ako PDF alebo Excel.
