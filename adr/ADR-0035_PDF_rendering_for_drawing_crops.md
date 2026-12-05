# ADR-0035 - Vykreslenie PDF výkresu pre výrezy k vyťaženým údajom

**Status:** Draft  
**Date:** 2026-12-05  
**Decided by:** Software Architect  

## Context

ADR-0034 chce pri každom údaji vyťaženom z výkresu ukázať výrez výkresu, odkiaľ údaj pochádza. Vďaka tomu človek overí rozmer alebo akosť jedným pohľadom a nemusí hľadať v A1 výkrese. Claude vracia miesto na strane ako obdĺžnik (`location.bbox`). Na výrez treba stranu PDF vykresliť do obrázka a orezať ju.

Výkresy z AutoCADu a Inventoru sú vektorové PDF bez textovej vrstvy (overené na štyroch výkresoch reálnej zákazky 2026-12-05), takže text z PDF vytiahnuť nejde. Výrez je jediný spôsob, ako údaj ukázať. `TECH_STACK.md` nemá knižnicu na vykreslenie PDF. ADR-0018 dáva PDF do etapy C „podľa samostatného rozhodnutia“, a to rozhodnutie je toto ADR.

## Decision

1. **pypdfium2 a Pillow ako voliteľná závislosť `.[pdf]`** (`pypdfium2>=4.30`, `Pillow>=10`). Použité iba v `scripts/ai/vyrezy.py`.
2. Bez `.[pdf]` vyťaženie funguje ďalej, iba bez obrázkov (`crop: null`). Test výrezov sa vtedy preskočí, preto `.[pdf]` patrí do plnej sady na GitHube aj na serveri (`tests.yml`, `claude-review.yml`, `eos-deploy.sh`, `SERVER.md`).
3. Výrez sa uloží ako PNG do podkladov zákazky (priečinok `ine`, záznam v manifeste), teda mimo gitu ako všetky podklady (ADR-0019). Rozlíšenie vykreslenia je nastavenie zobrazenia, nie technická hodnota.
4. Knižnica sa nepoužíva na čítanie textu ani na úpravu PDF zákazníka. Pôvodný súbor ostáva nezmenený.

## Alternatives Considered

| Možnosť | Licencia | Systémové závislosti | Prečo nie |
| --- | --- | --- | --- |
| **pypdfium2 + Pillow** (vybrané) | Apache-2.0 / BSD-3 (PDFium), MIT-CMU (Pillow) | žiadne, hotové balíky pre Linux, macOS aj Windows | vybrané: rovnaký engine ako Chrome, presné vykreslenie vektorových výkresov |
| PyMuPDF (fitz) | AGPL-3.0 alebo komerčná | žiadne | AGPL pri službe na serveri vyžaduje zverejnenie zdrojov celej aplikácie alebo kúpu licencie |
| pdf2image | MIT | Poppler (`pdftoppm`) cez `apt` | ďalší balík v systéme na serveri aj na Windows u vývojára; volá externý program |
| Poppler `pdftoppm` priamo cez `subprocess` | GPL (program) | Poppler | to isté ako vyššie, navyše skladanie príkazov a dočasných súborov |
| Výrez v prehliadači (pdf.js) | Apache-2.0 | žiadne | JavaScriptová knižnica mimo HTMX (TECH_STACK §5); obrázok by nebol uložený pri zákazke |
| Bez výrezov, iba číslo strany a opis miesta | – | – | pri A1 výkrese s 30 pozíciami človek údaj hľadá; prínos ADR-0034 by sa stratil |

## Consequences

Pribudne voliteľná závislosť s natívnou knižnicou PDFium (hotové balíky, asi 3 MB). Na serveri treba raz doinštalovať `.[pdf]` a obnoviť kópiu skriptu nasadenia (`SERVER.md`, krok 7). Pri každom vyťažení pribudnú do podkladov zákazky obrázky výrezov.

## Risks

- **Bezpečnosť:** PDFium spracúva súbory od zákazníkov. Je to engine prehliadača Chrome, aktívne udržiavaný; balík treba aktualizovať spolu s ostatnými závislosťami. Vykresľuje sa iba prvých 50 strán.
- **Zlý obdĺžnik od AI:** výrez ukáže iné miesto. Preto je pri výreze opis miesta a kontrola v kóde (ADR-0034 krok 2); výrez je pomôcka, nie dôkaz správnosti.
- **Opakované vyťaženie** pridá nové výrezy vedľa starých (podklady sa neprepisujú). Upratanie rieši až UI návrhu (ADR-0034 krok 4).

## Related Documents

- `adr/ADR-0034_Extraction_checks_and_sourced_calculation.md`
- `adr/ADR-0018_Define_target_technology_stack.md`
- `adr/ADR-0019_Keep_real_job_intake_outside_git.md`
- `TECH_STACK.md`

## Review Date

Pri prechode na etapu C alebo pri potrebe čítať text z PDF.
