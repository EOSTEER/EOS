# BACKLOG

## Stabilný diel a technické vydanie

[CDR-0027](docs/contracts/CDR-0027_EngineeringItem_Entity_Integration_Closure_Review.md): EngineeringItem v1 COMPLETE lokálne, čaká na publikovanie; EIT Active. Nasleduje kontrola pred publikovaním, nie implementácia ďalšej entity.

## Aktuálne: Phase 0.2C.4 Machine Entity v1

Profil CDR-0021 §64.7–64.8 je implementovaný. [Lokálne closure CDR-0023](docs/contracts/CDR-0023_Machine_Entity_Integration_Closure_Review.md) určilo stav COMPLETE; PR #8 bol zlúčený do main v commite `f0aeec5`. MachineModel, capability, prevádzkové údaje a onboarding ostávajú mimo rozsahu. Žiadna ďalšia doménová fáza nezačala.

## Aktuálne: uzavretie predpokladu Machine

Spoločná testovacia infraštruktúra je v lokálnom closure dokončená pre Supplier, ManufacturingProcess a Material. Blokér podľa ADR-0017 je CLOSED. Machine podľa CDR-0021 zostáva READY FOR IMPLEMENTATION, nie IMPLEMENTED; implementácia nie je aktivovaná. Ďalší krok je finálne review týchto lokálnych zmien. Dôkazy: [CDR-0022](docs/contracts/CDR-0022_ADR-0017_Shared_Test_Architecture_Closure_Review.md). Nižšie sekcie zachovávajú historický stav.

## Aktuálne: kontrola migrácie Material

Paralelná skúška Material podľa ADR-0017 je úspešná. Nasleduje review dôkazov a samostatné rozhodnutie o closure a vyradení; žiadna rodina v tomto kroku nestratila fixtures. Machine zostáva blokovaný. Staršie sekcie sú historické.

## Aktuálne: kontrola migrácie testov ManufacturingProcess

Supplier pilot bol prijatý ako dôkaz vzoru. Pre ManufacturingProcess je súbežné overenie dokončené; skontrolovať mapu a výsledky v tests/README.md pred samostatným rozhodnutím o vyradení. Material je samostatný nasledujúci migračný krok. Implementácia Machine čaká na dokončenie migrácie podľa ADR-0017.

### Predchádzajúci stav: kontrola pilotu spoločných testov

[ADR-0017](adr/ADR-0017_Shared_Entity_Test_Architecture.md) je Accepted. Spoločný runner a pilot Supplier sú pripravené na kontrolu ekvivalencie. Až po jej prijatí vyradiť doložene nahradené prípady a migrovať ManufacturingProcess, potom Material. ManufacturingProcess ako entita je COMPLETE (CDR-0020); migrácia jeho testov je iná úloha. Machine zostáva READY FOR IMPLEMENTATION podľa CDR-0021, ale čaká na dokončenie migrácie. Nižšie zostáva historický plán.

## Nasledujúce: Phase 0.2C.3-close - ManufacturingProcess Entity Integration Closure Review

Material a Supplier sú COMPLETE; SEC-0001/0002/0003 zostávajú CLOSED. ManufacturingProcess pre-design je dokončený a Phase 0.2C.3 je IMPLEMENTED podľa CDR-0019 Revision 1, nie COMPLETE. 290 úspešných testov, 23 schém. Nasleduje samostatné integračné closure review; Machine sa nezačína. Deferred process témy ostávajú evidované v CDR-0019 §62, bez duplicity alebo novej implementácie.

## Ďalšie otvorené položky

- [ADR-0043](adr/ADR-0043_Quote_print_and_PDF.md) (Draft): ponuka na tlač a PDF z prehliadača je implementovaná; Robino schváli alebo zvolí serverové PDF. Nastavenia firmy (ADR-0042, Accepted) sú hotové; firma ich vyplní na stránke Nastavenia.
- Hotové 2026-12-13 (vetva `feature/kniha-prax-laser`): kniha/norma predvolená a prax ako voľba pri zákazke (50), porovnanie hodnoty z knihy so zdrojom (47), laser: ohýbané diely s rozvinom (69), revízia dátumom (67), vrstvy DXF (68), zdroj L pre rýchlosti rezu (65).
- Čaká na Marca (doplňujúci dotazník): limity strojov v kontrolách návrhu (otázka 18 dotazníka), doprava (7), skutočný čas laseru (17). Dodávateľov laseru Ntec a Ares Zvolen (otázka 72) treba zapísať v EOS → Dodávatelia s overenými kontaktmi.
- [Doplňujúci dotazník pre Marca](docs/handoff/2026-12-13_doplnujuce-otazky_otazky.md) (19 otázok): produktové rozhodnutia, bez ktorých sa nedá dokončiť implementácia (zloženie výrobnej ceny, ±10 %, laser, zvyšok tyče, rezerva, zváranie, TPV výpočty Lite, stroje a ich kontrolované limity, prirážka na nastavenie ohraňovačky, oprávnenia). Zo spoločného dotazníka ostávajú 51–53 a 83.
- Odpovede Marca z 2026-12-12, ktoré ešte nie sú v kóde: vzorec času zvárania a rezné podmienky podľa TPV výpočty Lite (33–35, závisí od 31), presnosť ±10 % ako cieľ zhody časov (37), laser: návrh rýchlosti po 10 meraniach (75; čo zahŕňa skutočný čas, treba určiť), doprava podľa rozmeru a kg (73), dodávatelia laseru v EOS (72, kontakty overiť), kalkulačka pre zákazníkov (76, ADR), MRP (79, ADR).
- Odpovede Marca, ktoré ešte nie sú v kóde: overiť polomery jaklu za tepla v EN 10210-2 a pripraviť vzorec za studena (otázka 23), výška rezervy a odpad pri zvarencoch (25), zvyšok z celej dĺžky do skladu a kto ho platí (26), oddelenie údajov firiem pre iné firmy (6, potrebuje ADR), roly namiesto zoznamov e-mailov (7, 52), vzorce časov podľa operácií z kníh a noriem (30, 44), zdroje programu TPV výpočty Lite (31), skladba výrobnej ceny nastaviteľná firmou (36).
- [ADR-0041](adr/ADR-0041_Quotes_and_orders_in_Claude_chat_without_customer_names.md) (Draft): ponuky a objednávky v EOS chate bez mien a kontaktov (otázka 14), implementované za `EOS_CHAT_PONUKY`; ostáva schválenie ADR a zapnutie na serveri.
- Oprávnenia `EOS_MATERIAL_PRICES` a `EOS_ACTUAL_TIMES` (otázky 28, 41): na serveri nastaviť e-maily nákupcu, majstra a predajcu.
- [ADR-0039](adr/ADR-0039_Mask_title_block_before_AI_and_cooperation.md) (Draft): zakrytie pečiatky pred AI a kooperáciou je implementované vrátane dôvernosti `restricted` (bod 5); Robino rozhodne o prechodnom období (bod 6) a schváli ADR.
- [ADR-0038](adr/ADR-0038_Price_search_tool_in_Claude_chat.md) (Draft): hľadanie cien v EOS chate je implementované vo vetve `feature/chat-hladanie-cien` a otestované lokálne s náhradným API; ostáva schválenie ADR, na serveri `EOS_CHAT_CENY=1`, skúška so skutočným API a rozhodnutie, či smie chat hľadať nových dodávateľov na celom webe.
- [RFC-0004](docs/rfc/RFC-0004_EOS_Laser_Module.md) (Draft) a [ADR-0037](adr/ADR-0037_Laser_module_parts_approval_packages.md) (Draft): fázy 1b–4 modulu EOS Laser sú implementované ako návrh vo vetve `feat/laser-kalkulacka` s dočasnými predvoľbami; ostávajú Marcove odpovede (dotazník, otázky 1–21), schválenie ADR-0036/0035, overenie AI so skutočným API a na serveri nastavenie `EOS_LASER_APPROVERS`, `EOS_LASER_RATES`, `EOS_LASER_CAM_DIR`.
- [ADR-0036](adr/ADR-0036_Laser_cutting_quote_calculator_from_DXF.md) (Draft): stránka Laser (orientačná cena z DXF) a Sadzby a zdroje sú implementované vo vetve `feat/laser-kalkulacka` a otestované lokálne; ostáva schválenie ADR, Marcove odpovede v `docs/handoff/2026-12-05_laser-kalkulacka_otazky.md` a vyplnenie sadzieb so zdrojmi.
- [ADR-0032](adr/ADR-0032_CI_and_automatic_deployment.md) (Draft): testy na GitHube, kontrola Claude pri PR a automatické nasadenie `ops/deploy/` sú pripravené, skript nasadenia je overený lokálne; ostáva schválenie ADR, prvý PR (overí workflowy), ochrana vetvy `main` s kontrolou `tests` a secret `ANTHROPIC_API_KEY` (správca repozitára) a inštalácia na serveri podľa `docs/manual/SERVER.md` krok 7.
- [ADR-0030](adr/ADR-0030_Cloudflare_Access_identity_for_EOS_on_server.md) (Draft): identita z Cloudflare Access pre chat, Gmail a odoslanie ponuky je implementovaná a otestovaná lokálne; ostáva schválenie ADR, nasadenie na server s `EOS_CF_ORIGIN`, `EOS_CF_ACCESS_TEAM`, `EOS_CF_ACCESS_AUD` a overenie cez doménu.
- Pripravenosť na prevádzku: auditný log a skúška API (`python -m scripts.ai.overenie_api`) sú hotové lokálne; ostáva spustiť skúšku so skutočným kľúčom lokálne aj na serveri, nastaviť journald podľa `docs/manual/SERVER.md` krok 9 a skúšobnú obnovu zálohy.
- [ADR-0027](adr/ADR-0027_Read_only_EOS_tools_for_Claude_chat.md): Claude chat číta repozitár, dodávateľov, sklad, KB a nástenku; ostáva overenie na serveri so skutočným API a rozhodnutia Marca D1–D3 pre ponuky, objednávky a zákazky (etapa F3 plánu).
- [ADR-0025](adr/ADR-0025_Quotes_orders_and_Gmail_in_EOS_UI_on_server.md): ponuky, objednávky, sklad, dodávatelia, knowledge base a Gmail sú v EOS UI; ostáva nasadenie na server podľa `docs/manual/SERVER.md`, prenos údajov z prototypu a Marcova odpoveď na otázku 8 (či niektoré údaje zákazníkov nesmú byť ani na serveri). [ADR-0024](adr/ADR-0024_Supplier_price_search_with_Claude_API.md): nástroj `scripts/ai/hladanie_cien.py` je hotový; ostáva overenie proti skutočnému API a Marcovo rozhodnutie, ako zaradiť cenu z webu medzi N/L/P/V.
- Pre Supplier odložiť site/location a address model, contacts/persons a ich governance, scheme-aware external/legal identifiers, qualification, certifications a scoped capability model.
- Pre Supplier odložiť Material/StockMaterial supply a service/process capability relationships, commercial offer/procurement, ceny, lead times a payment terms, assessment/performance a corporate relationships/succession.
- Pred reálnym Supplier onboardingom uzavrieť identity/source verification a duplicate policy; širší Organization model zostáva research/design otázkou s MEDIUM rizikom. Zachovať stabilné SUP a historické referencie; generic entity resolver až podľa budúcich schválených väzieb.

- Pre Material odložiť designation, MaterialCondition / delivery-state, chemistry/composition, structured NormReference linkage, equivalence a riadený onboarding reálnych dát.
- Pre Material odložiť replacement target resolution, persistence/history a Decision-based claim promotion/conflict resolution; generic entity resolver zostáva samostatnou runtime úlohou.

- Definovať rodičovský lifecycle kontext pre povinnosť neprázdnych `sourceLinks` vo vnorenom PropertyRecord.
- Navrhnúť budúci requirement/tolerance kontrakt pre výrobné, konštrukčné, rozmerové, geometrické a akceptačné tolerancie; finálny názov, prefix a implementácia zatiaľ nie sú prijaté.
- Definovať minimálnu štruktúru záznamu zákazky.
- Pripraviť šablóny dokumentov `FRM`.
- Pred rozšírením MeasurementQuality stabilizovať význam `accuracy`, declared error, repeatability a reproducibility.
- Pre Observation vyriešiť PROJECT/EXPERIMENT scope, všeobecné alebo nečíselné výsledky, korekcie a supersession, identitu aktéra, prílohy a verifikáciu dôkazu.
- Pre Unit Catalog odložiť quantity kind, dimension model, conversion model, aliases a reálnu katalógovú populáciu.
- Pre Condition Type Catalog odložiť evaluation-mode policy, jednotkové obmedzenia, multiplicitu a logické kombinácie.
- Pre Property Catalog odložiť canonical unit, required Conditions, condition multiplicity, MeasurementQuality policy, classifications, aliases/equivalence a reálnu property populáciu.
- Pre Classification Catalog odložiť classification systems, external codes, hierarchy, aliases/localization, equivalence a applicability.
- Pre runtime odložiť všeobecný entity resolver, referenčnú integritu entít, persistence a načítanie reálnych katalógových dát.

## Dokončené položky

- Dokončený Supplier pre-design, SI-0001 identity rozhodnutie, Supplier v1 a corrective closure Phase 0.2C.2 podľa CDR-0018 Revision 1. SEC-0001/0002/0003 CLOSED; automatická provenance zachovaná bez duplicitnej diagnostiky, všetkých 5 CLS lifecycle stavov overených pri oboch politikách, bez reálnych Supplier dát a nového frameworku.

- Dokončený Material pre-design, implementácia condition-neutral Material v1 a corrective closure Phase 0.2C.1 podľa CDR-0016 Revision 1: 25/25 criteria PASS, 236/236 testov, bez reálnych Material dát a generic entity resolvera.

- Dokončená a integračne skontrolovaná `Phase 0.2B.1 - Knowledge Core Contracts` so siedmimi schémami: `Quantity`, `ValueRange`, `MeasurementQuality`, `Condition`, `Classification`, `PropertyRecord` a `Observation`.
- Dokončená `Phase 0.2B.2 - Knowledge Catalogs` so štyrmi katalógovými kontraktmi: Unit Catalog, Condition Type Catalog, Property Catalog a Classification Catalog.
- Zavedené immutable `CatalogRegistry` a explicitný `ValidationContext` pre UNT, CND, PRP a CLS bez persistence alebo reálnych katalógových dát.
- Oddelené runtime vrstvy `reference_integrity` pre existenciu a typ od `catalog_validation` pre lifecycle a kompatibilitu.
- Integrované katalógové pravidlá pre PropertyRecord, Observation, Condition a Classification; closure baseline obsahuje 214 úspešných testov.
- Vytvorená samostatná schéma `DocumentRecord`, ktorá odlišuje verziu riadeného dokumentu od verzií registračného záznamu.
- Zavedená aplikačná validácia významových pravidiel `sourceLinks` v dostupnom lifecycle kontexte.
- Zavedené pravidlá formátu identifikátorov z `EOS-003` Revision 2 cez centrálne JSON Schema referencie.
- Zavedené a spustené unittest testy dátových kontraktov; Knowledge Core closure baseline obsahovala 122 testov.
- Rozhodnutý presný minimálny scope `0.2B.1`.
- Uzavretá architektonická fáza EOS.
- Prijaté RFC-0001, RFC-0002 a RFC-0003.
- Doplnené required prefixy v `EOS-003` Revision 2.
- Architecture Readiness Verdict zmenený na `READY`.

## Odložené položky

- Kalkulačky.
- Používateľské rozhranie.
- Import alebo čítanie výkresov.
- Databázový server.
- Automatické odhady času alebo ceny.
- Stored `Decision` contract.
- First-class `Relationship` object.
- Všeobecný `Event` object.
