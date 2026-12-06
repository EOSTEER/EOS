# ADR-0038 - Hľadanie cien u dodávateľov ako nástroj EOS chatu

**Status:** Draft  
**Date:** 2026-12-05  
**Decided by:** Software Architect (technika); zaradenie ceny z webu medzi N/L/P/V ostáva na Chief Engineering Knowledge Architectovi (ADR-0024 bod 5)  

## Context

EOS chat (ADR-0026, ADR-0027) vie čítať repozitár, dodávateľov, sklad, knowledge base a nástenku, ale nevie nič zistiť na internete. Keď sa Marco v chate opýta na cenu (napr. laserového rezania alebo materiálu), chat odpovie, že ceny v EOS nie sú a hľadať nevie. Odpoveď je správna, ale nepomôže.

EOS už má nástroj `scripts/ai/hladanie_cien.py` (ADR-0024, Accepted). Hľadá ceny cez Claude API iba na weboch dodávateľov zo vstupu a vracia návrh s odkazom, citátom a časom zistenia. Spúšťa sa z príkazového riadka s pripraveným JSON súborom, takže ho Marco v praxi nepoužije. ADR-0024 v tabuľke alternatív uvádza „hľadanie cez Claude v chate“ s výhradou, že výsledok nie je opakovateľný ani v tvare, ktorý EOS prečíta. Toto ADR tú výhradu rieši tak, že chat volá ten istý nástroj a dostane ten istý overený tvar.

## Decision

Návrh:

1. **Nový nástroj chatu `eos_hladaj_ceny`** v `scripts/ai/nastroje.py`. Vstup: najviac 5 položiek (text, voliteľne množstvo a jednotka) a najviac 5 dodávateľov **zadaných iba cez `id` záznamu z EOS → Dodávatelia**.
2. **Domény berie EOS, nie Claude.** Doménu každého dodávateľa nástroj odvodí z poľa `web` jeho záznamu v EOS. Dodávateľ bez webu sa vynechá s vysvetlením. Claude nemôže zadať vlastnú doménu, takže platí obmedzenie ADR-0024 bod 2 a riziko „iba domény, ktoré Marco v zozname dodávateľov povolí“. Nového dodávateľa treba najprv navrhnúť (`propose_supplier`) a potvrdiť v EOS.
3. **Hľadanie robí nezmenený `hladanie_cien.search`** vrátane validácie vstupu (`cenovy_dopyt.schema.json`), kontroly odkazov na domény dodávateľov a pravidla „cena bez odkazu, meny alebo čísla nie je overiteľná“. Výsledok ide Claudovi ako dáta s poznámkou, že ide o návrh. Odkazy na produkty sa ukážu pod odpoveďou ako zdroje.
4. **Výsledok je vždy návrh.** Nič sa nezapisuje do EOS (ADR-0027 ostáva: chat nič nemení). Do ponuky alebo sadzieb laseru ho prepíše človek so zdrojom. ADR-0024 bod 5 platí bez zmeny.
5. **Obmedzenie nákladov.** Jedno hľadanie má najviac 5 vyhľadaní a 5 načítaní stránok (`EOS_CENY_MAX_SEARCHES`, `EOS_CENY_MAX_FETCHES`). Celý server spustí najviac `EOS_CENY_ZA_HODINU` hľadaní za hodinu (predvolene 10). Model hľadania je `EOS_AI_MODEL` rovnako ako v príkazovom riadku. Každé hľadanie sa zapíše do auditného logu (`chat.price_search`: výsledok, počet položiek a dodávateľov, volania API, tokeny), bez textu položiek.
6. **Chat počas hľadania nezamrzne.** Nástroje v streamovanom chate bežia mimo hlavného vlákna servera a server posiela prázdne udalosti, aby spojenie cez Cloudflare a Tailscale počas dlhšieho hľadania nespadlo.
7. **Bez údajov zákaziek** (ADR-0024 bod 6). Opis nástroja a systémový pokyn chatu povoľujú iba opis materiálu alebo služby, nie meno zákazníka ani číslo zákazky.
8. **Bez novej závislosti.** Používa existujúcu skupinu `.[ai]`.
9. **Predvolene vypnuté.** Na serveri sa zapína premennou `EOS_CHAT_CENY=1`; bez nej nástroj odpovie, že hľadanie nie je zapnuté.

## Alternatives Considered

| Možnosť | Posúdenie |
| --- | --- |
| Voľné hľadanie na celom webe (aj nových dodávateľov) | Užitočné pri hľadaní nových laserových dodávateľov, ale porušuje ADR-0024 bod 2 a riziko podmienok používania webov. Vyžaduje samostatné rozhodnutie Software Architecta aj Marca. |
| Domény zadáva Claude v nástroji | Jednoduchšie, ale Claude by mohol hľadať na webe, ktorý Marco nepovolil. Zamietnuté. |
| Stránka „Hľadanie cien“ v UI mimo chatu | Opakovateľnejšie, ale treba nový formulár. Môže prísť neskôr; nástroj chatu a stránka by zdieľali `hladanie_cien.search`. |
| Ponechať iba príkazový riadok | Marco ho nepoužíva; problém z chatu ostáva. |

## Consequences

- Marco sa v chate opýta „koľko stojí … u dodávateľa X“ a dostane návrh s odkazmi alebo „na dopyt“.
- Hľadá sa iba u dodávateľov, ktorí sú v EOS a majú vyplnený web.
- Volania API stoja peniaze. Obmedzenia v bode 5 a auditný log ukážu, koľko.
- `hladanie_cien.py` sa nemení.
- Tokeny hľadania sa nezapočítajú do panela spotreby chatu, iba do auditného logu a Claude Console.

## Risks

- **Text položky môže obsahovať údaje zákazky**, ak ich tam používateľ napíše. Opatrenie: pokyn v opise nástroja a v systémovom pokyne. Strojová kontrola nie je, rovnako ako v príkazovom riadku.
- **Dlhé hľadanie** (desiatky sekúnd). Opatrenie: limity v bode 5 a udalosti, ktoré držia spojenie (bod 6). Formulár bez streamovania čaká, kým hľadanie skončí.
- **Rozsah etapy E sa rozširuje.** Opatrenie: toto ADR povoľuje iba volanie existujúceho nástroja ADR-0024 z chatu, nič ďalšie.
- **Otvorené:** či má chat smieť hľadať nových dodávateľov na celom webe (alternatíva 1). Rozhodujú Software Architect a Marco.

## Related Documents

- `adr/ADR-0024_Supplier_price_search_with_Claude_API.md`
- `adr/ADR-0026_Confirm_quote_email_and_keep_Claude_sessions_in_EOS.md`
- `adr/ADR-0027_Read_only_EOS_tools_for_Claude_chat.md`
- `adr/ADR-0019_Keep_real_job_intake_outside_git.md`
- `TECH_STACK.md` §2, `docs/governance/EOS-001_System_Architecture.md` §8 (výstupy AI sú návrh)

## Review Date

Po prvých 10 hľadaniach z chatu na skutočnom API alebo do 2027-01-31, podľa toho, čo nastane skôr.

## Change History

| Date | Change |
| --- | --- |
| 2026-12-05 | Návrh (Claude) na podnet z chatu: chat nevedel zistiť ceny laserových dodávateľov |
