# tests

## Príjem reálnej zákazky (ADR-0019)

| Súbor | Overenie |
| --- | --- |
| test_kalkulacia.py | Pracovná kalkulácia (ADR-0021): výpočet, sadzby, porovnanie s ponukou, história zmien, formát; kalkulácia bez Excelu (prázdna, pridanie a odobratie riadkov, množstvo, kópia podľa vzoru); import fiktívnej šablóny .xlsx a jej upozornenia. Import sa bez `openpyxl` preskočí. |
| test_claude_skills.py | Kópia `.claude/skills/` sa zhoduje s `.agents/skills/` (aj pri koncoch riadkov z Windows), názov skillu sa zhoduje s priečinkom, synchronizácia odstráni neplatné súbory. |
| test_chat_context.py | Výber starších správ, súhrnov a poznatkov podľa rozpočtu, revízie a oprávnení. Stream a izoláciu uložených konverzácií overuje `test_prevadzka.py`. |
| test_laser.py | Kalkulačka laserového rezania (ADR-0036): čítanie fiktívneho DXF (oblúky v polyline, diery, spájanie čiar do kontúr, otvorená kontúra, jednotky, ignorované entity, nečitateľný súbor), vzorec ceny, minimum, netto plocha, hodnota bez zdroja sa nepoužije, formát sadzieb; stránka Laser a Sadzby (bez sadzieb, cena z DXF, chybný vstup, uloženie sadzieb). UI časť sa bez `.[ui]` preskočí. |
| test_laser_job.py | Modul EOS Laser (ADR-0037): stavy dielu a pôvod údajov, ručná zmena s dôvodom ruší schválenie, revízie sa nemiešajú, schválenie iba plochého dielu, nečitateľný a iba PDF diel, cena dodávateľa a porovnanie; výrobný balík (iba schválené, originál DXF bez úprav, zmenený súbor zastaví export), balík pre dodávateľa bez interných údajov, skutočné časy z CSV; AI na PDF s náhradným klientom (iba známe kľúče, otázky na chýbajúce údaje, iba výkres v požiadavke); UI: nahratie, ponuka bez zdvojenia, schválenie, balík, oprávnenie, brána `aiProcessingAllowed`, potvrdenie návrhu AI, ponuka dodávateľa, história cien, skutočné časy. UI časť sa bez `.[ui]` preskočí. |
| test_web_ui.py | Lokálne UI nad fiktívnou zákazkou v dočasnom intake/: zoznam, detail, úprava, neplatná hodnota, sadzba, import mimo manifestu, model; nová zákazka s nahratím a náhľadom (vrátane ciest mimo manifestu), kalkulácia podľa vzoru a úpravy riadkov, odmietnutie POST z cudzej stránky, nástenka Stav (rozdelenie, odpoveď, vyriešenie, odmietnutie citlivého textu); import viacerých zákaziek naraz (jedna zákazka na názov, zvolené druhy, vynechané skryté súbory a nepovolené mená, odmietnutie neúplného vstupu bez založenia zákazky). Parametre a vzorce (ADR-0034): zmena s dôvodom, prepočet a dopad, prepnutie alternatívy, rozpis v kalkulácii, oprava riadku, skutočný čas. Bez `.[ui]` sa preskočí. |
| test_zakrytie.py | ADR-0039: predvolená oblasť pečiatky a jej vyplnenie v obrázku, bez potvrdenia nič do AI, po potvrdení iba obrázky (nie PDF), zmena oblastí alebo súboru ruší potvrdenie, UI čaká na potvrdenie a potom číta výkres. Bez `.[pdf]` sa preskočí. |
| test_zdrojovy_vypocet.py | Parametre a vzorce so zdrojom (ADR-0034): bezpečné vyhodnotenie vzorca (odmietnutie kódu), formát a významové chyby, zmena s dôvodom a históriou, alternatívy, prepočet kalkulácie, rozpis s dosadenými číslami, oprava riadku, scenár norma ↔ prax, návrh zmeny vzorca, odhad oproti skutočnosti, dopad zmeny. |
| test_vytazenie_vykresu.py | Vyťaženie výkresu (ADR-0034 krok 1 a 2, ADR-0035): čítanie označení polotovarov, kontroly položky (kóta, prídavok, akosť, počet, istota, neznámy polotovar), chýbajúce listy, CAD a množstvo, krížová kontrola počtov; nástroj s náhradným klientom (odmietnutie bez `aiProcessingAllowed`, úprava výstupu AI, uloženie, pokyny zo skillu, názov zákazky nejde do AI); výrezy do podkladov zákazky. Návrh kalkulácie z vyťaženia (priradenie tvaru k vzorcu, kusy, kontrola, potvrdenie, nahradenie nepotvrdených), automatické vyťaženie po nahratí výkresu v UI (predvolené AI, spustenie iba pri novom PDF, vypínač, chýbajúci kľúč ako stav). Výrezy sa bez `.[pdf]` preskočia, UI bez `.[ui]`. |
| test_status.py | Stavová nástenka (ADR-0022) v dočasnom priečinku: formát a id správy, neplatné hodnoty, blokovanie názvov zákazníkov z intake/, kontrola upravených súborov, odpovede, vyriešenie, stĺpce, príkazový riadok; platnosť správ v repozitári. |
| test_prevadzka.py | Prevádzkové záznamy, Gmail a stránky UI (ADR-0025) na fiktívnych dátach s falošným IMAP: validácia a cesty záznamov, import z prototypu, hľadanie a čítanie vlákien (priečinok podľa príznaku, UTF-8 dotaz, HTML text), koncept ako odpoveď bez odosielania, chybné heslo bez úniku, súbor s heslom 0600; UI: pripojenie Gmailu, ponuka z e-mailu → koncept → objednávka, riadky a chybné čísla, sklad a vstup pre hľadanie cien podľa schémy, povolený a cudzí Origin. ADR-0026: potvrdené SMTP odoslanie bez duplikátu a oddelená história rozhovorov a návrh dodávateľa s náhradou Claude API; autor návrhu z chatu podľa Tailscale identity (`EOS_NASTENKA_AUTORI`) a náhrada zámku po spadnutom procese. Výber modelu iba z povoleného zoznamu, model rozhovoru a spotreba tokenov za odpoveď, rozhovor a mesiac (formulár aj stream). Prílohy objednávky z Gmailu podľa zaškrtnutia a druhu, výpadok Gmailu nezruší zákazku, príloha iba zo správy vlákna; ponuka z kalkulácie (položka, množstvo, cena za kus, zákazník z objednávky, číslo CP, prepojenie so zákazkou, 409 bez kalkulácie). UI časť bez `.[ui]` preskočí. |
| test_zhoda.py | ADR-0040: zhoda návrhu ceny EOS so schválenou cenou (otázka 4): iba odoslané a uzavreté ponuky za 90 dní, ponuka bez návrhu je mimo rozmedzia, kritérium 95 % a celé obdobie. |
| test_chat_nastroje.py | Nástroje Clauda iba na čítanie (ADR-0027) v dočasnom repozitári: brána súborov (intake/, skryté, `..`, symbolický odkaz, nepovolený priečinok a prípona) a záznamov (čakajúce druhy, blokované kategórie KB), hľadanie a čítanie po riadkoch, cyklus nástrojov s obmedzením krokov, panel s prečítanými zdrojmi bez mena zákazníka v správach pre API. Hľadanie cien v chate (ADR-0038): iba weby dodávateľov z EOS, limit za hodinu, chyby ako text, nástroje mimo hlavného vlákna s udalosťami, ktoré držia spojenie. Bez `.[ui]` sa časť UI preskočí. |
| test_cloudflare_identity.py | Identita z Cloudflare Access (ADR-0030) s vlastným RSA kľúčom a falošnou sadou kľúčov cez stránku `/chat`: platný token otvorí chat; zlý podpis, iný `aud` a `iss`, expirovaný token, chýbajúce `exp`, neznámy `kid`, `alg none`, e-mail mimo zoznamu, samotná hlavička s e-mailom a Tailscale hlavička na doméne Cloudflare nie; spojenie mimo loopbacku, iná adresa, neúplné nastavenie a POST s cudzím Origin. Dôvod odmietnutia na úrovni WARNING bez tokenu a celého e-mailu; požiadavka bez tokenu na inej adrese sa nehlási. Bez `.[ui,cloudflare]` sa preskočí. |
| test_audit_log.py | Auditný log (`scripts/audit.py`) a skúška API (`scripts/ai/overenie_api.py`) s náhradou Claude API, IMAP a SMTP: hodnota nevytvorí falošný riadok logu a je skrátená, opakované nastavenie nezdvojí výstup; odoslanie ponuky, odpoveď chatu s tokenmi, chyba API so statusom a `request_id`, zlyhané prihlásenie Gmailu a cudzí Origin sa zapíšu bez textu správy, adresy zákazníka, hesla a kľúča; skúška API bez nastavenia skončí kódom 2, pri úspechu 0, pri chybe 1; hľadanie cien číta kľúč zo systemd credential ako chat. UI časť bez `.[ui]` preskočí. |
| test_hladanie_cien.py | Vyhľadanie cien (ADR-0024) s náhradným klientom bez skutočného API: obmedzenie nástrojov na domény dodávateľov, odmietnutie vstupu s údajmi zákazky alebo zlou doménou pred volaním API, pokračovanie po pause_turn, platnosť návrhu podľa schémy, vyradenie odkazu mimo domény, cena bez čísla alebo odkazu nie je „verejná“, neznámy a opakovaný dodávateľ, chýbajúci výsledok, príkazový riadok. Fiktívne domény example.com/org. |
| test_job_intake.py | Nástroj scripts/job_intake.py (new / scan / check) iba na fiktívnych súboroch v dočasnom priečinku: .gitignore, bezpečné predvolené hodnoty, kontrolné súčty, chýbajúce a nezapísané súbory, neplatný manifest, súbory zákazky v gite. |

## EngineeringItem v1

| Súbor | Overenie |
| --- | --- |
| test_entity_profiles.py a [tabuľka](fixtures/invalid-cases/engineering-item.json) | Dve fixtures, nezávislá kontrola 12+2 polí, 60 negatívnych prípadov a koreňový pôvod. |
| test_engineering_item_validation.py a owned_claim_checks.py | Tri testové metódy: stav CLS, chýbajúci druhý odkaz a oddelenie dôkazov. |

Úplná sada: 287 úspešných testov. [Dôkazy vrátane mutácií](../docs/contracts/CDR-0027_EngineeringItem_Entity_Integration_Closure_Review.md).

## Regresie Machine

test_machine_validation.py overuje integráciu Machine. owned_claim_checks.py obsahuje spoločné kontroly pre Material a Machine. Testovací profil pridáva dve fiktívne fixtures a 107 negatívnych prípadov; cielené testy chránia aj koreňové MAC ID a vnorené cesty po PR #7. Podrobnosti: [CDR-0023](../docs/contracts/CDR-0023_Machine_Entity_Integration_Closure_Review.md). Nižšie sú historické záznamy.

## Diagnostika vlastníka ValueRange

Regresia `test_value_range_errors_keep_owning_record_id` v `test_material_migration.py` porovnáva celý zoznam kódov, ciest, ID a závažností pre vnorený a samostatný rozsah. Pri obrátených hraniciach očakáva jednu aplikačnú chybu; pri príznaku inkluzivity bez príslušnej hranice zachováva aj existujúcu schémovú diagnostiku. Celá sada po oprave: 277/277.

## ADR-0017: aktuálne testy entít

Supplier, ManufacturingProcess a Material používajú ENTITY_PROFILES, tri tabuľky invalid-cases a malé zdieľané pomôcky. 41 explicitných riadkov, 239 pomenovaných deferred polí a 92 ďalších generovaných/zložených prípadov chránia 372 negatívnych vstupov. Špecifické testy zostávajú samostatné. Z pôvodných fixtures sa odstránilo iba 321 presne nahradených neplatných záznamov. Povinných zostáva všetkých 39 pôvodných platných príkladov entít a spoločný katalógový kontext. Sada: 276/276. Úplný inventár náhrad, metód a validačných dôkazov: [CDR-0022](../docs/contracts/CDR-0022_ADR-0017_Shared_Test_Architecture_Closure_Review.md). Nižšie sekcie zachovávajú historický stav.

## ADR-0017: Material, súbežné overenie

Na baseline bee4bc9 bolo 295 metód; po pridaní štyroch v `test_material_migration.py` je ich 299. Pôvodných 13 Material metód v test_validation a 10 v test_catalog_validation zostáva. Kontrakt a root provenance používa spoločný profil; význam claims, indexová kolekcia materials, katalógová politika, zdroje a replacement zostávajú viditeľné v špecifických testoch. Spoločný test vykoná 59 negatívnych prípadov (28 generovaných + 14 riadkov + 17 deferred), 18 kombinácií provenance a všetkých 16 platných fixtures. SubTest nie je ďalšia unittest metóda.

**Inventár platných vstupov.** Všetky majú prefix material- a príponu -valid.json: minimal-draft, description, notes; empty-source-links, populated-source-links; empty-properties, one-property, multiple-properties, same-property-multiple, conflicting-claims; empty-classifications, one-classification, multiple-classifications; properties-classifications; replaces, replaced-by. Kontextové vstupy vytvárajú testy s jednou spoločnou fictional-catalog-context.json, nie s ďalšími Material entitami na disku.

**Mapa neplatných vstupov.** Pôvodné súbory sú material-<názov>-invalid.json; množinu názvov porovnáva test s mapou pred validáciou. [Tabuľka](fixtures/invalid-cases/material.json) a nasledujúce pravidlá identifikujú všetkých 42 bez závislosti na poradí. Pre štrukturálne chyby je recordId koreňové id, ak existuje, inak null; referencedId je null a severity error. Tieto polia aj počet správ sa kontrolujú pre každý z oboch vstupov.

| Skupina pôvodných názvov | Nový prípad, pravidlo a cesta |
| --- | --- |
| 14 explicitných názvov v cases (identita, text, tvar kolekcií, náhrady, zdroj, klasifikácia) | Rovnaké name; každý riadok uvádza konkrétny kód aj presnú cestu. |
| 17 názvov odložených polí | deferred-F; pôvodný názov je kebab-case F, okrem family → materialFamily a type → materialType. additionalProperties na $.F. |
| missing-id/name/source-links a null-id/name/source-links | missing-F / F-null, pre F = id/name/sourceLinks. required alebo type na $.F. |
| empty-name, array-instead-of-object | name-empty / array: minLength na $.name alebo type na $. |
| empty-object | required pre každé z 12 povinných polí na jeho ceste. |
| invalid-property-record | required pre valueType, verificationStatus a sourceLinks pod $.properties[0]; oneOf na $.properties[0]. |
| malformed-source-link | required pre sourceReferenceId, sourceClass, usageType a verificationStatus pod $.sourceLinks[0]; anyOf na $.sourceLinks[0]. |

Voči uloženej minimal-draft fixture je jednopoložkových rozdielov **0**. Historický základ používa dva iné popisné reťazce: name a changeSummary. Je zostavený z minima a validovaný pred použitím, bez čítania očakávaného obsahu z neplatného súboru. Voči nemu je **40** zmien jedného koreňového poľa a **2** samostatné tvary ([] a {}). Z hľadiska obsahu: 1 vnorený chybný PropertyRecord a 1 vnorená Classification (okrem 2 chýb tvaru properties a 1 chyby tvaru classifications), 2 nesprávne náhrady a 4 chyby provenance vrátane 1 vnoreného SourceLink. Viacnásobné chyby nie sú sploštené do jednej. Presná zhoda JSON 42/42, presná diagnostika 42/42, iba významová náhrada 0, nezmapované 0.

**Významové dôkazy.** Neexistujúce PRP/UNT/CND/CLS na platnom nezávislom kontexte vydajú presne jednu chybu na mieste odkazu s MAT recordId a chýbajúcim referencedId. CLS matica overuje 5 stavov pri oboch politikách vrátane Deprecated warning. Existujúce testy naďalej kontrolujú duplicitné a konfliktné claims, kompatibilitu typu hodnoty, jednotky a podmienok, MeasurementQuality a vnorenú chybu ValueRange. Root zdroj nie je dôkazom claim; vnorené zdroje nenahrádzajú root. Náhrady sú iba štrukturálne MAT odkazy: bez resolvera cieľa, novej kontroly self-reference či povinného párovania.

**Vyradenie:** A = všetkých 42 neplatných vstupov má presnú náhradu; obe pôvodné metódy iterácie fixtures sú kandidátmi na budúce vyradenie po kontrole ich assertions. B = žiadny vstup nahradený iba významovo. C = ponechať všetkých 16 platných príkladov, všetky ostatné pôvodné metódy (vrátane presných indexových ciest a kontextových testov) a kontextovú fixture do samostatného closure. D = žiadny nevyriešený prípad. Nič sa teraz nemaže. Deväť dočasných porúch v pamäti preukázalo citlivosť na required, vlastníctvo PropertyRecord, cestu PRP, nesprávnu náhradu, MAT recordId aj všetky štyri referencedId. Produkcia zostala nezmenená.

## ADR-0017: ManufacturingProcess, súbežné overenie

Supplier pilot je ukončený ako dôkaz vzoru. Pre TEC sa 27 pôvodných metód a 11 platných/148 neplatných fixtures stále spúšťa spolu s profilom v `test_entity_profiles.py`. Jeho povinné polia zahŕňajú description, voliteľné sú iba classifications a notes. Index má definíciu manufacturingProcess bez kolekcie. Nová tabuľka [manufacturing-process.json](fixtures/invalid-cases/manufacturing-process.json) obsahuje 12 explicitných prípadov a 125 samostatne pomenovaných vylúčených polí, nie jeden zástupný príklad. Spolu s 30 generovanými vstupmi ide o 167 spoločných negatívnych prípadov; prázdny objekt sa posudzuje navyše. Root provenance má 18 kombinácií.

**Mapa všetkých 148 názvov.** Pôvodná cesta je `fixtures/invalid/entities/manufacturing-process-<názov>-invalid.json`. Úplný inventár tvoria nasledujúce disjunktné skupiny. Spustiteľná mapa v `test_manufacturing_process_legacy_equivalence` vyžaduje rovnosť množín názvov so skutočným adresárom (nielen počet):

| Pôvodný názov | Cieľ | Očakávaný kód a cesta |
| --- | --- | --- |
| Každý z 12 názvov v cases | rovnaký name | presný expect.errorCode a expect.path z príslušného riadka |
| deferred-F pre každé zo 125 polí v deferred | deferred-F | schema_validation.additionalProperties na $.F |
| missing-F / null-F pre id, name, description, sourceLinks | missing-F / F-null | schema_validation.required / schema_validation.type na $.F |
| empty-name | name-empty | schema_validation.minLength na $.name |
| array-root | array | schema_validation.type na $ |
| empty-object | prázdny objekt | presne 13 schema_validation.required na $.F, jedno pre každé povinné F |

146 vstupov sa líši od platného minima jedným koreňovým poľom, ďalšie sú presne [] a {}. Zachovaná je aj pôvodná fiktívna hodnota odloženého poľa (TEC a SUP ju majú rozdielnu). Pre každý pár sa porovná pôvodný dekódovaný JSON s rekonštrukciou a obe verejné validačné cesty s očakávaným zoznamom (errorCode, path, recordId, referencedId, severity) vrátane početnosti. Zhoda 148/148; žiadna aproximácia.

**Čo ponechať.** A: po samostatnom review sú všetky vstupy s presnou mapou kandidátmi na vyradenie individuálnych neplatných súborov; zatiaľ ostávajú. Kontroly uzavretosti, minima, metadát, indexu a iterácie fixtures majú spoločné pokrytie; pred odstránením metódy porovnať aj jej doplnkové assertions. B: ponechať platné vstupy pre odlišné tvary a významové testy: povinný description, TEC ako subject Observation, klasifikačné politiky, presné TEC/CLS ID, chýbajúci cieľ bez následných katalógových chýb, kontrolu počtu root diagnostík, pozitívny vstup po odstránení zakázaného poľa. Named deferred prípady chránia aj hranice Operation/routing, Machine, Material, Supplier, CuttingTool, vlastností, parametrov, capability, času/ceny a hierarchie. C: žiadny z 148 vstupov nemá neúplnú ekvivalenciu. Nič sa v tomto kroku nevyraďuje.

**Dôkazy:** poškodenie povinnosti description, povolenie parameters, zámena očakávanej cesty malformed-tec, zmena fiktívnej hodnoty deferred-properties a strata TEC recordId pri invalid-classification vyvolali očakávané zlyhania príslušných subTest. Mutácie boli iba v pamäti. Baseline 294 → 295 metód (+1 kontrola ekvivalencie). Bez migrácie Material alebo implementácie Machine.

## Pilot ADR-0017: Supplier

Nová rodina sa počas pilotu nepridáva. Spustenie z koreňa: `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`. Spoločný profil, generátor a kontrola ekvivalencie sú v `test_entity_profiles.py`; cesty a čerstvé vstupy v `validation_support.py`. SUP a TEC už používajú spoločné načítanie, ale iba Supplier je v ENTITY_PROFILES. Testy špecifických doménových pravidiel zostávajú na mieste.

**Mapa pilotu:** pre každý pôvodný `invalid/entities/supplier-<názov>-invalid.json` je stabilné ID prípadu `supplier/<názov>`. Test ekvivalencie kontroluje rovnosť celého dekódovaného JSON pre každý súbor, bez ignorovania polí. V `invalid-cases/supplier.json` je 15 explicitných mutácií a 97 deferred polí. Missing/null, prázdny name a koreň typu pole generuje profil; dva zložené vstupy (empty-object, sourceLinks-malformed) majú samostatné očakávané zoznamy diagnostík. Celkovo 140 jednotlivých negatívnych kontrol plus 2 zložené, 18 kontrol root provenance, iterácia všetkých 12 platných fixtures. Pôvodné metódy aj všetky fixtures sa stále spúšťajú. Súbežný výsledok: 294/294 metód, bez failures/errors/skipped. SubTest nie je samostatná unittest metóda.

Skúšky citlivosti (dočasné zmeny iba v pamäti): chybné voliteľné pole zlyhalo na profile Supplier, vynechané použitie mutácie na classifications-invalid-embedded, potlačený Review na prázdnom root sourceLinks a zmenená stará hodnota na deferred-website. Pred odstránením pôvodných vstupov treba prijať dôkazy pilotu podľa ADR-0017.

## Míľnik 0.2C.3 - ManufacturingProcess regresie

Aktuálne 290 úspešných unittest metód: pôvodných 263 nezmenených a 27 nových v `test_manufacturing_process_validation.py`. 0 failures/errors/skipped. Nové fiktívne fixtures: 11 valid a 148 invalid s prefixom manufacturing-process- v entity priečinkoch; žiadna produkčná populácia.

Testy kontrolujú central TEC/common metadata/SourceLink/Classification refs, index discovery, required description, minimum bez ostatných entít, všetky deferred root polia, presný dôvod a cestu invalid fixtures. CLS matica vykonáva všetkých 5 lifecycle stavov pri oboch policies vrátane Deprecated warningov, exact path, TEC recordId a CLS referencedId. Root source test overuje omitted/False/True flag bez duplicitnej chyby; Observation TEC subject ostáva platný.

Spustenie z koreňa: `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`.

Overené: 23 schém, 215 refs, JSON, UTF-8, Python compile. Python 3.12.14, jsonschema 4.26.0, referencing 0.37.0. Staršie počty nižšie sú historické.

## Míľnik 0.2C.2-close.1 - Corrective Supplier regresie

Aktuálne 263 úspešných unittest metód (196 v test_validation.py, 42 v test_catalog_validation.py, 25 v test_supplier_validation.py), 0 failures/errors/skipped. Pôvodných 260 metód zachovaných, 3 nové; existujúca CLS metóda je rozšírená, nie započítaná ako nová.

Nové entity source testy overujú Material aj Supplier pre Draft/Review/Approved, empty/populated sourceLinks a omitted/False/True flag: celý zoznam diagnostiky vrátane kategórie, kódu, cesty a recordId musí obsahovať presne jednu očakávanú chybu alebo byť prázdny. Tretia metóda chráni štyri katalógy, Observation a opt-in SourceReference. Pred runtime opravou entity testy zlyhali presne v štyroch explicit-True prípadoch.

Supplier nested CLS lifecycle test vytvorí izolovaný deep-copy platnej fiktívnej položky pre Draft, Review, Approved, Deprecated a Archived. Pred registráciou overí jej katalógový kontrakt; obe policies potom vykoná cez skutočný validate_with_context. Assertuje presný zoznam chýb/warningov, severity, nested path, Supplier recordId, CLS referencedId a počet warningov. Deprecated vetva sa vykoná pri oboch politikách. Shared fixture a fixture počty zostali nezmenené: 121 valid/523 invalid, Supplier 12/131.

Python 3.12.14, jsonschema 4.26.0, referencing 0.37.0. Historická sekcia 0.2C.2 nižšie opisuje implementačný míľnik; jej vtedajšie tvrdenie o Deprecated pokrytí opravuje tento corrective záznam a CDR-0018 Rev. 1.

## Míľnik 0.2C.2 - Supplier Entity v1

`test_supplier_validation.py` obsahuje 24 nových unittest metód. Supplier má 12 valid a 131 invalid fiktívnych fixtures s prefixom `supplier-` v existujúcich `fixtures/valid/entities/` a `fixtures/invalid/entities/`. Nové Supplier záznamy nie sú reálne dáta.

Testy overujú central SUP, common metadata, SourceLink a Classification refs, required/optional polia, Draft a Review/Approved provenance, vrstvy root/assignment provenance, viac priradení, odmietnutie každého zahrnutého deferred poľa ako additionalProperties a pozitívnu kontrolu po jeho odstránení. Indexový `$defs.supplier` sa overuje bez pridania kolekcie. Regression Observation so SUP subjectId nepridáva novú sémantiku.

Existujúci `fixtures/catalog-context/fictional-catalog-context.json` sa nemení. Kontextové testy používajú jeho Classification entries a overujú CLS existenciu, type mismatch, default/authoring lifecycle, Deprecated warning a presné error paths vrátane indexu 1. Nezavádzajú Supplier-specific applicability. Contract-only cesta nevyžaduje registry; explicitná context cesta zachováva pôvodné API.

Výsledok 14.10.2026: 260 passed, 0 failures, 0 errors, 0 skipped; všetkých pôvodných 236 regresií zostáva úspešných a nezmenených. Všetkých 22 schém a 201 `$ref` prešlo kontrolou. Python 3.12.14, jsonschema 4.26.0, referencing 0.37.0. Staršie počty nižšie patria historickým míľnikom.

## Míľnik 0.2C.1 - Material Entity v1

Material má 16 platných a 42 neplatných fiktívnych fixtures v priečinkoch `fixtures/valid/entities/` a `fixtures/invalid/entities/`. Neobsahujú reálne materiály, označenia, normové väzby, chemické zloženie ani technické odporúčania.

Nových 22 unittest metód overuje Draft 2020-12 schému, centrálny MAT `$ref`, common metadata, SourceLink, PropertyRecord a Classification refs, schema index, minimum bez voliteľných znalostí, paralelné a konfliktné claims, root lifecycle provenance, condition-neutral root, zákaz Observation ownership a deferred polí a štrukturálne replacement odkazy.

Context-aware testy používajú existujúci fiktívny CatalogRegistry a dokazujú PRP/CND/UNT/CLS resolution, lifecycle a compatibility bez Material-local duplikácie. Overujú kategórie aj úplné cesty vrátane `$.properties[0].quantity.unitId`, `$.properties[0].conditions[0].conditionTypeId` a `$.classifications[0].classificationId`. Platný, ale neexistujúci MAT replacement odkaz zámerne nevyvolá `reference_integrity`, pretože generic entity resolver zatiaľ neexistuje.

Kompletná sada má 236 testov vrátane všetkých pôvodných 214 regresií. Spustenie z koreňa projektu:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Míľnik 0.2B.2.5 - Catalog-aware / Reference-integrity Integration

Súbor `test_catalog_validation.py` pridáva 32 `unittest` integračných testov. Pokrýva immutable registry, všetky štyri katalógové rodiny, duplicate a type mismatch, explicitný context, contract-only kompatibilitu, presné vrstvy a cesty chýb, UNT/CND/PRP/CLS resolution, lifecycle policy, shared PropertyRecord/Observation pravidlá, shared Condition pravidlá a dependency-aware potlačenie odvodených chýb.

`fixtures/catalog-context/fictional-catalog-context.json` obsahuje 15 výhradne fiktívnych testovacích položiek vo vysokom ID rozsahu. Každá položka pred registráciou prechádza vlastným katalógovým kontraktom. Fixture nie je produkčný katalóg, autoritatívny technický zdroj ani vstup pre automatický loader.

Kompletná sada má 214 testov: 182 pôvodných regresií a 32 nových integračných testov. Contract-only `validate(...)` naďalej nekontroluje katalógy; catalog-aware výsledok možno tvrdiť iba po úspešnom `validate_with_context(...)` s explicitným `ValidationContext`.

Spustenie z koreňa projektu:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Míľnik 0.2B.2.4 - Classification Catalog v1

Classification Catalog Entry má 9 platných a 34 neplatných fiktívnych fixtures v priečinkoch `fixtures/valid/catalogs/` a `fixtures/invalid/catalogs/`. Nepredstavujú reálne classifications, externé klasifikačné systémy ani autoritatívnu populáciu katalógu.

Štrnásť nových unittest testov overuje Draft 2020-12 schému, centrálny CLS a common metadata refs, SourceLink, povinný name a description, zámernú neunikátnosť name, lifecycle/provenance pri priamej aj indexovej validácii, replacement CLS odkazy, odmietnutie system/code/hierarchy/alias/equivalence/applicability polí a registráciu v schema indexe.

Kompletná sada má 182 testov. Úspešná validácia katalógovej položky nepotvrdzuje existenciu alebo použiteľnosť CLS cieľa ani kompatibilitu embedded Classification s rodičom. Spustenie z koreňa projektu:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Míľnik 0.2B.2.3 - Property Catalog v1

Property Catalog Entry má 11 platných a 44 neplatných fiktívnych fixtures v priečinkoch `fixtures/valid/catalogs/` a `fixtures/invalid/catalogs/`. Nepredstavujú reálne properties, jednotky, condition types ani autoritatívnu populáciu katalógu.

Šestnásť nových unittest testov overuje Draft 2020-12 schému, centrálne PRP/UNT/CND a common metadata refs, SourceLink, povinný name a description, uzavretý a unikátny `allowedValueTypes`, povinný UNT allow-list, voliteľný CND allow-list, lifecycle/provenance pri priamej aj indexovej validácii, replacement PRP odkazy, odmietnutie deferred polí a registráciu v schema indexe.

Kompletná sada má 168 testov. Úspešná validácia katalógovej položky nepotvrdzuje existenciu PRP, UNT alebo CND cieľa ani kompatibilitu PropertyRecord/Observation s katalógovou policy. Spustenie z koreňa projektu:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Míľnik 0.2B.2.2 - Condition Type Catalog v1

Condition Type Catalog Entry má 8 platných a 38 neplatných fiktívnych fixtures v priečinkoch `fixtures/valid/catalogs/` a `fixtures/invalid/catalogs/`. Nepredstavujú reálne typy podmienok ani autoritatívnu populáciu katalógu.

Pätnásť nových unittest testov overuje Draft 2020-12 schému, centrálny CND a common metadata refs, SourceLink, povinný name, uzavretý a unikátny `allowedValueForms`, podmienenú reference-prefix policy, jej presnú zhodu s aktuálnym Condition reference unionom, lifecycle/provenance pri priamej aj indexovej validácii, replacement CND odkazy, odmietnutie deferred polí a schema index.

Kompletná sada má 152 testov. Úspešná validácia katalógovej položky nepotvrdzuje existenciu CND alebo reference targetu a validácia Condition ešte nepoužíva katalógovú kompatibilitu. Spustenie z koreňa projektu:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Míľnik 0.2B.2.1 - Unit Catalog v1

Unit Catalog Entry má 8 platných a 31 neplatných fiktívnych fixtures v priečinkoch `fixtures/valid/catalogs/` a `fixtures/invalid/catalogs/`. Nepredstavujú reálne jednotky ani autoritatívnu populáciu katalógu.

Pätnásť nových unittest testov overuje Draft 2020-12 schému, centrálny UNT a property-level common metadata refs, SourceLink, povinný name a symbol, zámernú neunikátnosť symbolu, existujúci lifecycle, source pravidlo pri priamej aj indexovej validácii, replacement UNT formát, odmietnutie root verificationStatus a všetkých deferred polí a registráciu v schema indexe.

Kompletná sada má 137 testov. Unit Catalog v1 nekontroluje existenciu UNT záznamov, symbolové kolízie, replacement cykly, quantity-kind alebo dimension kompatibilitu ani konverzie. Spustenie z koreňa projektu:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Míľnik 0.2B.1.7 - Observation Contract

Observation má 10 platných a 45 neplatných fiktívnych fixtures v Knowledge Core priečinkoch. Pätnásť nových `unittest` testov overuje Draft 2020-12 schému, centrálny OBS a PRP formát, všetkých osem povolených subject ID rodín, GLOBAL/JOB podmienky, Quantity/ValueRange discriminator, odmietnutie PropertyRecord a arbitrary payloadu, povinný `observedAt`, spoločné metadata a registráciu v schema indexe.

Regresie dokazujú, že obrátený ValueRange, záporná MeasurementQuality uncertainty, nulová resolution a významové pravidlá ValueRange vo vnorenom Condition sa zachytia aj v Observation s úplnou cestou. `sourceLinks` je povinné pole; prázdny Draft prejde, kým Review/Approved bez zdroja vracia `application_validation.source_links_required`.

Úspešná validácia nepotvrdzuje existenciu subject, JOB, PRP ani katalógovú kompatibilitu. Nekontroluje persistence immutability, evidence promotion ani Decision workflow. Po korektívnom uzatvorení 0.2B.1 má kompletná sada 122 testov. Suite-level preflight pri chýbajúcom `jsonschema` alebo `referencing` skončí chybou a nenulovým návratovým kódom, nie úspešným preskočením testov.

Formát `sourceReferenceId` kontroluje iba JSON Schema. Platne formátovaný, ale nevyriešený SRC identifikátor zostáva platný, kým 0.2B.2 nezavedie skutočný resolver záznamov; budúca kontrola existencie musí používať kategóriu `reference_integrity`. Spustenie z koreňa projektu:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Míľnik 0.2B.1.6 - PropertyRecord Contract

Testy používajú `unittest` a existujúci EOS validátor. PropertyRecord má 10 platných a 40 neplatných fiktívnych fixtures v Knowledge Core priečinkoch. Pokrytie overuje centrálny PRP `$ref`, povinný discriminator `valueType`, presne jednu vetvu `quantity` alebo `valueRange`, všetky znovupoužité kontrakty, štyri VerificationStatus stavy, povinné ale potenciálne prázdne `sourceLinks`, viac podmienok a odmietnutie deferred, identity a lifecycle polí.

Kritické regresie dokazujú, že obrátené hranice ValueRange, záporná MeasurementQuality uncertainty a nulová resolution zostávajú aplikačnými chybami aj pri vnorení v PropertyRecord, s úplnou cestou k poľu. Kompozičná kontrola pokrýva aj ValueRange vo vnorenom Condition. Schema a aplikačné chyby zostávajú rozlíšiteľné.

Platný PRP alebo UNT formát nepotvrdzuje existenciu katalógovej položky ani kompatibilitu. Kontextová povinnosť neprázdnych zdrojov, Property Catalog pravidlá a Decision workflow nie sú predmetom týchto testov.

Kompletná sada má 105 testov. Spustenie z koreňa projektu:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Míľnik 0.2B.1.5 - Classification Contract

Testy používajú `unittest` a existujúci EOS validátor. Nové fixtures majú názvy `classification-*-valid.json` a `classification-*-invalid.json` v príslušných `tests/fixtures/valid/knowledge-core/` a `tests/fixtures/invalid/knowledge-core/` priečinkoch. Obsahujú iba fiktívne CLS a SRC identifikátory, nie reálne katalógové či zdrojové záznamy.

Pokrytie zahŕňa 4 platné a 26 neplatných fixtures, centrálny CLS `$ref`, znovupoužitie SourceLink, povinné `classificationId`, voliteľné a prázdne `sourceLinks`, viac zdrojov a zachovanie existujúceho pravidla bez unikátnosti. Neplatné fixtures sa kontrolujú podľa očakávaného schema error kódu a presnej cesty. Testy odmietajú metadáta, lifecycle, koreňový `verificationStatus`, `evaluationMode`, poznámky, voľný text a ostatné nepovolené polia; overujú vnorené chyby cez index, viac chýb naraz a rozlíšenie existujúcej kategórie `reference_integrity`.

Úspech Classification testov potvrdzuje štruktúru. Existencia a použiteľnosť CLS cieľa, externý pôvod a z neho vyplývajúca povinnosť `sourceLinks` sa ešte nekontrolujú; katalógová validácia je odložená do `0.2B.2`. Aj platný odkaz bez zdrojov môže byť po zavedení katalógu sémanticky neplatný. Test neprítomnosti odhadu pôvodu dokumentuje toto obmedzenie, nie jeho budúcu platnosť.

Kompletná sada má 92 testov vrátane pôvodných 80 testov a regresií Quantity, ValueRange, MeasurementQuality a Condition. Spustenie z koreňa projektu:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Míľnik 0.2B.1.4 - Condition Contract

Testy pre `Condition` používajú iba `unittest` a existujúcu validačnú vrstvu.

Platné a neplatné fixture sú v:

- `tests/fixtures/valid/knowledge-core/`
- `tests/fixtures/invalid/knowledge-core/`

Pokrytie zahŕňa:

- povinné `conditionTypeId` vo formáte `CND-xxxxxx`,
- povinné `evaluationMode` s hodnotami `mandatory`, `limiting`, `descriptive`, `recommended` a `contextual`,
- presne jednu hodnotovú formu z `quantity`, `valueRange`, `textValue`, `booleanValue` alebo `referenceId`,
- notes-only objekt ako neplatný,
- vnorené `Quantity` a `ValueRange` cez `$ref`,
- neprázdne `textValue` a `referenceId`,
- obmedzenie `referenceId` na existujúce centrálne podporované EOS identifikátory,
- zákaz entity metadát, lifecycle polí, `sourceLinks`, `verificationStatus` a `propertyId`,
- presné cesty k vnoreným chybám,
- dostupnosť `Condition` cez centrálny schema index,
- regresiu `Quantity`, `ValueRange` a `MeasurementQuality`.

Pre `Condition` nebolo pridané nové aplikačné pravidlo; kontraktové pravidlá tohto míľnika sú pokryté JSON Schema Draft 2020-12.

## Míľnik 0.2B.1.3 - MeasurementQuality Contract

Testy pre `MeasurementQuality` používajú iba `unittest` a existujúcu validačnú vrstvu.

Platné a neplatné fixture sú v:

- `tests/fixtures/valid/knowledge-core/`
- `tests/fixtures/invalid/knowledge-core/`

Pokrytie zahŕňa:

- `uncertainty`, nulovú `uncertainty`, `resolution` a `confidenceLevel`,
- hranice `confidenceLevel` 0 a 1,
- kombinácie štruktúrovaných polí a voliteľné `notes`,
- empty object a notes-only objekt ako neplatné,
- zápornú neistotu cez aplikačnú validáciu,
- nulové a záporné rozlíšenie cez aplikačnú validáciu,
- neplatné vnorené `Quantity`,
- presné cesty k vnoreným chybám,
- zákaz metadát, lifecycle polí, `sourceLinks`, `verificationStatus`,
- zákaz tolerančných polí a odložených polí `accuracy`, `repeatability`, `reproducibility`,
- rozlíšenie `schema_validation` a `application_validation`,
- dostupnosť `MeasurementQuality` cez centrálny schema index.

## Míľnik 0.2B.1.2 - ValueRange Contract

Testy pre `ValueRange` používajú iba `unittest` a existujúcu validačnú vrstvu.

Platné a neplatné fixture sú v rovnakých Knowledge Core priečinkoch ako `Quantity`:

- `tests/fixtures/valid/knowledge-core/`
- `tests/fixtures/invalid/knowledge-core/`

Pokrytie zahŕňa:

- uzavretý, otvorený a polootvorený rozsah,
- jednostranne ohraničené rozsahy,
- rovnaké hranice,
- zápornú až kladnú fiktívnu hodnotu,
- voliteľné `notes`,
- chýbajúci `unitId`,
- chýbajúce obe hranice,
- obrátené hranice cez aplikačnú validáciu,
- inkluzivitu bez príslušnej hranice,
- nesprávne typy hraníc,
- neplatný `UNT` identifikátor,
- `additionalProperties: false`,
- zákaz entity metadát, `sourceLinks`, `tolerance` a `uncertainty`,
- rozlíšenie `schema_validation` a `application_validation`,
- dostupnosť `ValueRange` cez centrálny schema index.

## Míľnik 0.2B.1.1 - Quantity Contract

Testy pre `Quantity` používajú iba `unittest` a existujúcu validačnú vrstvu.

Platné fixture sú v:

- `tests/fixtures/valid/knowledge-core/`

Neplatné fixture sú v:

- `tests/fixtures/invalid/knowledge-core/`

Pokrytie zahŕňa:

- platné celé číslo,
- platné desatinné číslo,
- platnú zápornú hodnotu,
- platnú nulu,
- platné voliteľné `notes`,
- chýbajúce povinné polia,
- nesprávny typ `value`,
- neplatný prefix `unitId`,
- malé písmená v prefixe `unitId`,
- neúplné nulové doplnenie `unitId`,
- `additionalProperties: false`,
- zákaz metadát entity vo value objecte,
- viac chýb v jednom zázname,
- presné cesty k chybným poliam,
- dostupnosť `Quantity` cez centrálny schema index.

Tento priečinok je určený pre budúce testy schém, dátových kontraktov a kalkulačných modulov.

Vo fáze 0.2A obsahuje testy základných dátových kontraktov.

Používa sa `unittest` zo štandardnej knižnice Pythonu. Projekt zatiaľ neprechádza na `pytest`.

Fixtures sú fiktívne a netechnické. Nesmú obsahovať reálne materiálové hodnoty, normové tabuľky, výrobné časy, ceny ani rezné podmienky.

Phase 0.2A.1 dopĺňa auditné testy pre:

- lokálne `$ref`,
- povinné polia,
- enumy,
- regex patterny,
- `additionalProperties: false`,
- neplatné dátumy a verzie,
- vnorený `SourceLink`,
- nepodporované JSON Schema kľúčové slová,
- viac chýb v jednom zázname,
- presné cesty k chybným poliam.

## Lokálne spustenie testov

V koreňovom priečinku projektu:

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -e .
.\.venv\Scripts\python -m unittest discover -s tests -p "test_*.py" -v
```

Ak `jsonschema` nie je nainštalované, integračné testy validácie sú blokované. Takýto stav sa nesmie považovať za úspešný testovací beh.
