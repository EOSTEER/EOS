# ADR-0043 - Cenová ponuka na tlač a do PDF

**Status:** Draft  
**Date:** 2026-12-13  
**Decided by:** Software Architect (technológia výstupu); Chief Engineering Knowledge Architect (obsah ponuky: spoločný dotazník, otázky 54–58)  

## Context

Marco chce cenovú ponuku z EOS (otázky 54–58): vlastný vzor nemajú, majú ho navrhnúť agenti; pri položke množstvo, cena za kus a spolu; cena bez DPH, DPH aj s DPH podľa toho, či je firma platca; podmienky podľa bežnej praxe; údaje firmy a logo z nastavení firmy (ADR-0042). Excel sa prestane používať (otázka 43), takže ponuka musí ísť zákazníkovi priamo z EOS.

TECH_STACK uvádza pri etape C: „PDF podľa samostatného rozhodnutia“. Toto ADR je to rozhodnutie pre prvú verziu.

## Decision

Návrh:

1. **Ponuka na tlač v prehliadači** `/ponuka/{id}/tlac`: samostatná stránka vo formáte A4 (CSS `@page`, `@media print`) s logom a údajmi firmy, položkami (množstvo, jednotka, cena za jednotku, spolu), súčtami podľa DPH firmy, platnosťou, termínom, podmienkami a poznámkou. Tlačidlo **Tlačiť / uložiť ako PDF** otvorí tlač prehliadača, kde sa dá vybrať „Uložiť ako PDF“.
2. **Bez novej závislosti.** Iba existujúce Jinja šablóny (ADR-0021). PDF vytvorí prehliadač používateľa, nie server.
3. **Neúplné nastavenia firmy** (chýba názov, IČO alebo DPH) stránka ukáže v lište, ktorá sa netlačí, s odkazom na Nastavenia firmy.
4. **Serverové PDF** (príloha e-mailu priamo z EOS, archív odoslaných ponúk) je samostatné rozhodnutie neskôr. Kandidáti sú v alternatívach.

## Alternatives Considered

| Možnosť | Posúdenie |
| --- | --- |
| PDF na serveri knižnicou čistého Pythonu (napr. fpdf2, reportlab) | Nová závislosť, rozloženie sa programuje ručne a líši sa od HTML náhľadu. Vhodné, keď EOS bude prikladať PDF k e-mailu sám. Odložené. |
| HTML → PDF na serveri (napr. WeasyPrint) | Ten istý vzhľad ako tlač z prehliadača, ale potrebuje systémové knižnice na serveri (Pango, Cairo). Odložené. |
| Excelová ponuka (openpyxl) | Marco chce Excel prestať používať (otázka 43). Zamietnuté. |

## Consequences

- Kalkulant pošle ponuku ako PDF uložené z prehliadača. Odoslanie e-mailom z EOS (ADR-0025) ostáva textové, PDF sa zatiaľ prikladá ručne.
- Vzhľad PDF závisí od prehliadača (okraje, hlavičky prehliadača). Návod: v tlači vypnúť „Hlavičky a päty“.

## Risks

- **Rôzny výsledok v prehliadačoch.** Opatrenie: jednoduché rozloženie bez závislosti od písma; skúška v Chrome a Safari pred prvou ostrou ponukou.
- **Ponuka sa po vytlačení zmení** a PDF u zákazníka nezodpovedá EOS. Opatrenie: pri serverovom PDF neskôr ukladať odoslanú verziu (alternatívy vyššie).

## Related Documents

- `adr/ADR-0042_Company_settings.md`
- `adr/ADR-0025_Quotes_orders_and_Gmail_in_EOS_UI_on_server.md`
- `docs/handoff/2026-12-06_spolocny-dotaznik_otazky.md`, otázky 43, 54–58
- `scripts/web/firma_ui.py`, `scripts/web/templates/ponuka_tlac.html`

## Review Date

Keď bude treba prikladať PDF k e-mailu priamo z EOS, alebo po prvých 20 ponukách odoslaných z EOS.

## Change History

| Date | Change |
| --- | --- |
| 2026-12-13 | Návrh a implementácia tlače z prehliadača (Claude); serverové PDF odložené na samostatné rozhodnutie |
