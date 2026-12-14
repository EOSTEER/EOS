# CHANGELOG

## Kniha a prax, overenie hodnôt, laser (otázky 47, 50, 65, 67, 68, 69) - 2026-12-13

- **Kniha alebo norma predvolená, prax ako voľba pri zákazke** (otázka 50): v kalkulácii (Norma ↔ prax) tlačidlo **Použiť pre túto zákazku** s menom a dôvodom (`volbyParametrov`, `zdrojovy_vypocet.zvol_hodnotu`); riadky so vzorcom sa prepočítajú, voľba platí iba pre túto zákazku, **Vrátiť predvolenú** ju zruší. Na stránke Parametre upozornenie, keď platná hodnota nie je z knihy alebo normy, hoci taká alternatíva existuje.
- **Hodnota z knihy je návrh, kým ju niekto neporovná so zdrojom** (otázka 47): pri parametri so zdrojom N alebo L „návrh“ a formulár **Zapísať porovnanie so zdrojom**; zmena hodnoty porovnanie zruší. V rozpise kalkulácie značka „návrh“.
- **Laser:** ohýbaný diel sa dá schváliť na výrobu, ak technológ potvrdí rozvin (otázka 69); diel bez revízie dostane dnešný dátum, revíziu možno prepísať napr. číslom dopytu (67); vrstvy DXF na rez a ohyb v Nastaveniach firmy, ohybové čiary sa nerežú a navrhnú počet ohybov (68); nový riadok rýchlosti rezu má predvolený zdroj L (65).
- Doplňujúci dotazník: otázky 18 (ktoré limity strojov kontrolovať) a 19 (prirážka na nastavenie ohraňovačky).
- Testy: 492 → 500. Bez novej závislosti.

## Nastavenia firmy (ADR-0042) a ponuka na tlač (ADR-0043) - 2026-12-13

- **ADR-0042 schválené** (Robino, 2026-12-13). Nová stránka **Nastavenia** (`/nastavenia`, `scripts/web/firma_ui.py`, súbor `intake/_eos/firma.json` so schémou `scripts/calc/firma.schema.json`): údaje firmy a logo (otázka 58), DPH so sadzbou a zdrojom (55), platnosť a podmienky ponuky s návrhom podľa bežnej praxe (56), operácie vždy v kooperácii (39), normy a knihy firmy (48, 49), stroje dielne s limitmi a zdrojom (38), modul Laser (59). Každá zmena s menom a časom.
- **Ponuka na tlač a do PDF** (otázky 54–57, [ADR-0043](adr/ADR-0043_Quote_print_and_PDF.md) Draft): `/ponuka/{id}/tlac`, tlačidlo **Tlač / PDF** v ponuke. Množstvo, cena za jednotku a spolu; bez DPH, DPH a s DPH pre platcu, „Nie sme platcami DPH“ pre neplatcu. PDF vytvorí prehliadač, bez novej závislosti.
- **Využitie nastavení:** modul Laser vypnutý → bez odkazu v navigácii; operácia z kooperácií firmy bez riadku Kooperácia → upozornenie v kalkulácii; hodnota triedy N s normou, ktorú firma nemá → „potrebná norma“ na stránke Parametre (otázka 49).
- Testy: 481 → 492 (`tests/test_firma.py`). Bez novej závislosti.

## Odpovede Marca z 2026-12-12 (otázky 40, 60, 71) a návrh ADR-0042 - 2026-12-13

- **Čas nastavenia stroja oddelený od času na kus** (otázka 40): pri operácii pole „Nastavenie (min)“ (`casNastaveniaMin`), počíta sa raz za zákazku. Kópia kalkulácie s iným množstvom prepočíta iba čas na kus; pri operáciách bez oddeleného nastavenia na to upozorní.
- **Laser – príprava a minimum raz za zákazku** (otázka 71, ADR-0037): `laser.job_total` pripočíta jednu prípravu a jeden doplatok do minima za celú zákazku a rozloží ich do cien dielov podľa podielu (otázka 61). Platí v prehľade dielov aj v ponuke z laserových dielov.
- **Laser – spotreba plechu** (otázka 60, ADR-0036): predvolene netto plocha × koeficient odpadu, keď je plocha známa. Netto bez plochy kalkulačka odmietne (predtým by dala 0 kg plechu).
- **[ADR-0042](adr/ADR-0042_Company_settings.md) Draft – nastavenia firmy** (otázky 38, 39, 48, 49, 55–59, 66): návrh jedného súboru nastavení firmy a stránky v UI. Implementácia až po schválení.
- Testy: 475 → 481. Bez novej závislosti.

## Odpovede Marca v kóde (otázky 13, 14, 20, 26, 28, 36, 41) - 2026-12-12

- **Chýbajúci CAD model zastaví návrh** (otázka 20): pri náleze `cad_chyba` sa návrh kalkulácie nevytvorí, stav je „Návrh zastavený: chýba CAD model“. Po nahratí modelu do Modely sa kontroly zopakujú bez nového volania AI a návrh sa dokončí (`navrh_kalkulacie.blokery`, `vytazenie_ui.po_zmene_podkladov`).
- **Výrobná a odporúčaná predajná cena** (otázka 36): výrobná cena = súčet kalkulácie, odporúčaná = výrobná × interný koeficient. Koeficient firmy je parameter `koeficient_predaja` na stránke Parametre (bez hodnoty v kóde), koeficient zákazky s dôvodom má prednosť (`kalkulacia.predaj`). Ponuka z kalkulácie dostane odporúčanú cenu; bez koeficientu výrobnú s upozornením. `eosProposal` nesie výrobnú cenu a koeficient (ADR-0040).
- **Spôsob nákupu tyče a rúry** pri riadku materiálu: celá dĺžka so zvyškom na sklad alebo presná dĺžka (otázka 26, pole `sposobNakupu`).
- **Oprávnenia firmy** (otázky 28, 41): `EOS_MATERIAL_PRICES` (zmena cien materiálu) a `EOS_ACTUAL_TIMES` (zápis skutočných časov), rovnako ako laserové `EOS_LASER_*`; spoločná kontrola `tailnet_identity.require_permission`. Bez nastavenia smie každý.
- **Dôvernosť zákazky v UI** (otázka 13, ADR-0039 bod 5): výber v hlavičke zákazky. Prechod na `restricted` vypne AI; zapnutie chce výslovné povolenie pri zákazke a zapíše sa do auditu.
- **Ponuky a objednávky v chate bez mien a kontaktov** (otázka 14, [ADR-0041](adr/ADR-0041_Quotes_and_orders_in_Claude_chat_without_customer_names.md) Draft): iba vybrané polia, meno zákazníka, e-maily a telefóny v textoch nahradené. Zapnutie `EOS_CHAT_PONUKY=1`, predvolene vypnuté.
- Testy: 467 → 475 (`test_vytazenie_vykresu`, `test_kalkulacia`, `test_prevadzka`, `test_web_ui`, `test_chat_nastroje`). Bez novej závislosti.

## Zhoda návrhu EOS so schválenou cenou (otázka 4, ADR-0040 Draft) - 2026-12-09

- [ADR-0040](adr/ADR-0040_Quote_price_agreement_with_approved_price.md): kritérium Marca na nahradenie Excelu.
- Ponuka z kalkulácie ukladá **pôvodný návrh EOS** (`eosProposal`). Úpravy položiek ho nemenia.
- Stránka **Ponuky → Zhoda s Excelom** (`/ponuky/zhoda`, `scripts/calc/zhoda.py`): odchýlka návrhu od schválenej ceny, podiel v rozmedzí ±5 %, ponuky bez návrhu, pokryté obdobie a či je kritérium splnené.
- Testy `tests/test_zhoda.py`, rozšírený test ponuky z kalkulácie.

## Hustota a jakle podľa odpovedí Marca (otázky 22–26) - 2026-12-09

- **Návrhy hodnôt a vzorcov so zdrojom** (`scripts/calc/parametre_navrhy.json`) na prevzatie na stránke Parametre: hustota ocele 7,85 kg/dm³ (N, otázka 22), vzorec hmotnosti jaklu za tepla so zaoblenými rohmi a jeho polomery (EN 10210-2, označené NEOVERENÉ).
- **Overenie vzorca** (pole `overenie`): bez neho je vzorec odhad a riadok jaklu v návrhu kalkulácie má otázku (otázka 23).
- **Jakel za tepla / za studena pri zákazke** (`jakelNorma`, prepínač v kalkulácii) s vlastnými priradeniami `rect_tube` a `rect_tube_cold` (otázka 24). Prepnutie prepočíta nepotvrdené návrhy.
- MET-001 doplnená o rozhodnutia k otázkam 22–26 a 31–32.
- Testy v `tests/test_vytazenie_vykresu.py`, `tests/test_zdrojovy_vypocet.py`, `tests/test_web_ui.py`.

## Zdroje a ceny podľa odpovedí Marca (otázky 27–29, 31–32) - 2026-12-09

- **Trieda W** (orientačná cena z webu, s dátumom a odkazom) v EOS-000 pravidlo 2 a vo formátoch nástrojov: parametre, laserové sadzby a ponuky, knowledge base, ceny. Kontraktové schémy v `schemas/` sa nemenia, cena zatiaľ nie je znalosť EOS (ADR-0024 bod 5).
- **Stránka Ceny** (`/ceny`): cena materiálu za kg s dátumom, zdrojom a druhom zdroja. Cena z webu = W s povinným odkazom. Cena staršia ako `EOS_CENA_PLATNOST_DNI` (predvolene 60) je označená „stará“.
- Hľadanie cien v chate vracia ceny s triedou W.
- **Časy zo šablóny** sú iba návrh: import dáva upozornenie `casy_zo_sablony` (MET-001 §5).
- Testy v `tests/test_prevadzka.py` a `tests/test_kalkulacia.py`.

## Čítanie výkresu podľa odpovedí Marca (otázky 17, 18, 21) - 2026-12-09

- **Normové značky polotovarov** (ČSN EN ISO 5261, Leinveber–Vávra, Albra 2003, s. 135–137): `Ø d – l`, `Ø d × t – l`, `▬ b × h – l` (pásovina), `▬ b × h × t – l`, `□ b × t – l`. Skratky PL, KR, TRKR, TROBD ostávajú. Neznáme označenie (aj □ tyč a ⬡) je otázka.
- **Počet kusov**: najprv výkres (číslo pri pečiatke), potom množstvo z podkladov, inak ručne. Diel zostavy = kusy v rozpiske × počet zostáv. Počet z výkresu sa už nenásobí množstvom zákazky. Rozpor výkres ↔ podklady je otázka `pocet_rozpor`.
- **Skryté faktory času** (`timeFactors`: drsnosť, tepelné spracovanie, ťažko obrobiteľný materiál, hlboké vŕtanie, tenké steny) číta Claude, kontrola `cas_faktor` na ne upozorní. Tepelné spracovanie z pečiatky upozorní aj bez AI. Čas sa sám nemení.
- Testy v `tests/test_vytazenie_vykresu.py`; skill `eos-vytazenie-vykresu` doplnený.

## Zakrytie pečiatky pred AI (ADR-0039) - 2026-12-09

- Pri čítaní výkresu ide do Claude iba **obrázok strany so zakrytou pečiatkou**, nie PDF. Textová vrstva PDF tak pečiatku nenesie. Kód je v `scripts/ai/zakrytie.py`, formát `zakrytie.schema.json`, údaje v `intake/_eos/zakrytie/` mimo gitu.
- Panel **Pečiatka pred odoslaním do AI** pri zákazke: náhľad každej strany, oblasti v percentách (predvolene pravý dolný roh) a potvrdenie s menom. Bez potvrdenia sa nič neodošle. Nová verzia súboru alebo zmena oblastí potvrdenie zruší. Po potvrdení všetkých výkresov sa čítanie spustí samo.
- Bez `.[pdf]` sa výkres do AI neodošle. Prechodné vypnutie: `EOS_ZAKRYTIE_PECIATKY=0` (rozhoduje Robino).
- Testy v `tests/test_zakrytie.py`. Staršie testy čítania výkresu bežia s vypnutým zakrytím.

## Odpovede Marca v spoločnom dotazníku a rozhodnutia Robina - 2026-12-09

- Marcove odpovede na 35 z 83 otázok (1–32, 36, 41, 44; všetkých 15 s ★) v `docs/handoff/2026-12-06_spolocny-dotaznik_otazky.md`. Odstránená zdvojená odpoveď pri otázke 17 a zastaraná poznámka pri otázke 11.
- Rozpor s Robinovými odpoveďami (`docs/handoff/2026-12-06_udaje-ai-opravnenia_otazky.md`) pri pečiatke a zákazkách `restricted`: platí Marco (Robino 2026-12-09).
- [ADR-0039](adr/ADR-0039_Mask_title_block_before_AI_and_cooperation.md) (Draft): do Claude a do dopytu na kooperáciu iba obrázok strany so zakrytou pečiatkou, po náhľade a potvrdení človekom.


## UI: podklady zákazky po skupinách, nákup na celú šírku - 2026-12-06

- **Podklady** na stránke zákazky sú rozdelené po priečinkoch (Výkresy, Dopyt, …) do rozbaľovacích skupín. Skupina s viac ako 10 súbormi je zbalená. Automatické výrezy z výkresov (`ine/vyrez_*`, ADR-0035) majú vlastnú skupinu „Výrezy z výkresov (automaticky)“, ktorá je vždy zbalená (`skupiny_podkladov` v `scripts/web/app.py`).
- **Nákup a ďalšie položky** v kalkulácii sú na celú šírku pod materiálom, nie v polovičnom stĺpci.
- Obsah stránok je širší (najviac 1600 px namiesto 1280 px).
- Test: `tests/test_web_ui.py` (skupiny a ich stav). Bez novej závislosti.
## Návrh ADR-0038: hľadanie cien v EOS chate (Draft) - 2026-12-05

[ADR-0038](adr/ADR-0038_Price_search_tool_in_Claude_chat.md) a jeho implementácia na schválenie:
- **Nový nástroj chatu `eos_hladaj_ceny`** (`scripts/ai/nastroje.py`): najviac 5 položiek a 5 dodávateľov zadaných cez id z EOS → Dodávatelia. Doménu berie EOS z poľa `web` dodávateľa, Claude ju nezadáva. Hľadanie robí nezmenené `hladanie_cien.search` (ADR-0024). Výsledok je návrh s odkazmi, ktoré sa ukážu ako zdroje pod odpoveďou; nič sa neukladá.
- **Zapnutie na serveri** `EOS_CHAT_CENY=1` (predvolene vypnuté), limity `EOS_CENY_MAX_SEARCHES`, `EOS_CENY_MAX_FETCHES`, `EOS_CENY_ZA_HODINU`. Audit `chat.price_search` bez textu položiek. Návod: `docs/manual/SERVER.md`, `docs/manual/HLADANIE_CIEN.md`.
- **Streamovaný chat** spúšťa nástroje mimo hlavného vlákna servera a počas nich posiela prázdne udalosti, ktoré držia spojenie (`scripts/ai/chat_client.py`, `quote-chat.js` ich nezobrazí).
- Systémový pokyn chatu: kedy hľadať ceny a že každá cena je návrh s odkazom a časom zistenia.
- Testy: 4 nové metódy v `tests/test_chat_nastroje.py`. Bez novej závislosti.


## Návrh z výkresu: filter chyby / upozornenia / otázky AI - 2026-12-06

Panel **Návrh z výkresu** už nezaberá celú stránku: nad nálezmi je prepínač **Všetko / Chyby / Upozornenia / Otázky AI** s počtami (predvolene chyby, ak sú), zoznam má obmedzenú výšku s posúvaním a pri upozorneniach je prehľad podľa druhu (napr. `istota_citania`, `pocet_chyba`). Súhrnné okienka rozlišujú upozornenia z kontrol a otázky AI. Bez JavaScriptu (prepínače a CSS v `eos.css`), test v `tests/test_vytazenie_vykresu.py`.

## Vyťaženie výkresu: počet v krúžku, hotové kóty, otázky pre Marca - 2026-12-05

Podľa prvého ostrého čítania výkresu F58 na serveri (63 položiek, 44 riadkov bez nálezu): skill `eos-vytazenie-vykresu` výslovne berie číslo v krúžku („3ks“) ako `quantityTotal` pri každom riadku výkresu, prázdny počet pri jednodielnom výkrese ako 1 a do `stockDimsOnView` dáva iba kóty rovnaké s polotovarom (hotové rozmery patria do `finishedDims`). Kontrola rozlišuje kótu menšiu než polotovar (`kota_mensia`, možný prídavok) od kóty väčšej než polotovar (`kota_nesedi`); obe ostávajú otázkou, lebo pravidlo o prídavku určuje Marco. Dotazník 2026-12-05 doplnený o otázky 22 (skratky PL, KR, TRKR, TROBD) a 23 (význam čísla v krúžku).

## Priebeh čítania výkresov v paneli Návrh z výkresu - 2026-12-05

Panel ukazuje ukazovateľ priebehu: ktorý výkres AI práve číta (napr. „výkres 2 z 4: F58_list06.pdf“), krok, percentá a ako dlho čítanie beží; po skončení koľko trvalo. `vytazenie_vykresu.vytaz` hlási priebeh cez nový parameter `priebeh`, stav v `intake/_eos/vytazenia/<zákazka>.stav.json` má polia `hotovo`, `celkom`, `zaciatok`. Nový test.

## Oprava: vyťaženie výkresu s modelmi bez vynúteného nástroja - 2026-12-05

Na serveri vyťaženie zlyhalo s chybou 400 `tool_choice: type "tool" and "any" are not supported for this model`. `scripts/ai/vytazenie_vykresu.py` už nevynucuje nástroj; ak ho Claude nezavolá, dostane pripomienku a skúsi to znova (najviac 3 požiadavky na výkres). Nový test bez `tool_choice`. Testy 446 → 447.

## Dodávatelia laseru: návrhy firiem a vlastné firmy - 2026-12-05

- Stránka **Laser → Dodávatelia** (`/laser/dodavatelia`): vaši dodávatelia laseru (s upozornením na chýbajúci e-mail), formulár **Pridať vlastnú firmu** a **Návrhy z webu** – 18 slovenských firiem, ktoré na webe alebo vo firemnom katalógu uvádzajú laserové rezanie na zákazku (`scripts/calc/laser_dodavatelia_navrhy.json`, každá so zdrojom, zistené 2026-12-05, bez cien). **Pridať** zapíše firmu medzi dodávateľov (kategória Laserové rezanie, stav Na overenie, poznámka so zdrojom); rovnakú firmu nezdvojí. História cien ostala na tej istej stránke.
- Sadzby a zdroje: odkaz na dodávateľov a ponuka názvov firiem pri zakladaní profilu dodávateľa. Návod a dopyt v Laser – diely odkazujú na novú stránku.
- Testy: 447 → 448. Bez novej závislosti.

## Návod EOS Laser v aplikácii - 2026-12-05

- Nová stránka **Laser → Návod** (`/laser/navod`, šablóna `scripts/web/templates/laser_navod.html`): používateľský návod v 12 kapitolách so snímkami obrazovky s fiktívnymi údajmi (`scripts/web/static/laser-navod-*.webp`). Odkaz z kalkulačky, sadzieb aj dielov zákazky.
- PDF výkres nahratý cez **Laser – diely** teraz spustí automatické vyťaženie (ADR-0034, rovnako ako bežné nahratie podkladov); háčik `app.state.laser_on_pdf`.
- Testy: 446 → 447 (`tests/test_laser_job.py`). Bez novej závislosti.

## Automatický návrh kalkulácie z výkresu (ADR-0034 krok 3 a 4) - 2026-12-05

- **Automatické vyťaženie:** nové PDF vo Výkresoch (nahratie, presunutie, príloha z Gmailu) spustí na pozadí vyťaženie, kontroly a návrh kalkulácie (`scripts/web/vytazenie_ui.py`). Stav v `intake/_eos/vytazenia/<zákazka>.stav.json`, panel **Návrh z výkresu** v detaile zákazky sa obnovuje, kým beží. Chýbajúci kľúč alebo chyba API sa ukáže ako stav, nezhodí stránku.
- **AI predvolene povolené** pri novej zákazke z UI, vypínač v paneli; `EOS_AI_PREDVOLENE=0` to vypne. `job_intake.py new` ostáva pri `false`.
- **Priradenie tvaru polotovaru k vzorcu** v `parametre.json` (`priradenia`) a na stránke Parametre.
- **Návrh kalkulácie** `scripts/calc/navrh_kalkulacie.py`: polotovar → materiál so vzorcom, výrezom a kontrolou; nakupovaný diel → nákup; značka `navrh` (nové pole v `kalkulacia.schema.json`), potvrdenie riadku alebo všetkých, kde kontrola sedí; nové vyťaženie nahradí iba nepotvrdené riadky.
- ADR-0034 doplnené o rozhodnutia Software Architecta (body 9–12). Testy 414 → 418.

## Návrh ADR-0037: modul EOS Laser, fázy 1b–4 (Draft) - 2026-12-05

[ADR-0037](adr/ADR-0037_Laser_module_parts_approval_packages.md) a jeho implementácia na schválenie, s dočasnými predvoľbami a otázkami 9–21 v dotazníku pre Marca:
- **Diely zákazky** (`/zakazka/{job}/laser`, tlačidlo Laser – diely v detaile zákazky): nahratie DXF a PDF do `vykresy/`, revízie, stavy zo zadania, údaje s pôvodom, istotou a overením, ručné zmeny s dôvodom, história. Nástrojový formát `scripts/calc/laser_job.schema.json` v `intake/_eos/laser/zakazky/`.
- **Kontroly geometrie** v `scripts/calc/dxf.py` štandardnou knižnicou: duplicity (vylúčené z dĺžky rezu), samoprienik, prienik kontúr, nulové kontúry, bloky, jednotky, malé diery podľa profilu.
- **Profily s verziami** (`scripts/calc/laser_profiles.py`, `intake/_eos/laser/profily/<id>/v<NNNN>.json`); starý `sadzby.json` sa prevezme ako verzia 1. **Prirážka vs. marža** a **cena dodávateľa** v `scripts/calc/laser.py`; rozpis ceny má prirážku ako samostatný riadok.
- **Ponuka**: diely do konceptu ponuky zákazky, nové voliteľné pole `laserPart` v `prevadzka.schema.json`.
- **Schválenie a výrobný balík ZIP** (`scripts/calc/laser_package.py`): interný a pre dodávateľa, na výrobu a na nacenenie; DXF bez úprav, manifest CSV a JSON; balík pre dodávateľa bez interných údajov. **Dopyt dodávateľom** ako koncept v Gmaile s prílohou (nová `Gmail.save_draft`), ponuky dodávateľov, porovnanie, história cien `/laser/dodavatelia`.
- **Údaje z PDF výkresov** sa preberajú zo spoločného vyťaženia výkresu (ADR-0034, `intake/_eos/vytazenia/`), iba pri `aiProcessingAllowed: true`; laser sám Claude nevolá. Prevezme sa iba potvrdený údaj.
- **CAM cez súbory**: `EOS_LASER_CAM_DIR`, skutočné časy z CSV a odchýlka od odhadu. Oprávnenia `EOS_LASER_APPROVERS`, `EOS_LASER_RATES`.
- Testy: `tests/test_laser.py` (16 metód), `tests/test_laser_job.py` (12 metód), 0 failures/errors/skipped. Bez novej závislosti.

## Návrh RFC-0004: modul EOS Laser (Draft) - 2026-12-05

[RFC-0004](docs/rfc/RFC-0004_EOS_Laser_Module.md) odpovedá na zadanie „EOS Laser“: posúdenie dnešného EOS (čo sa dá použiť a v čom sa zadanie nezhoduje s architektúrou, napr. databáza, REST API, roly), architektúra modulu `scripts/laser/` v existujúcej aplikácii, nástrojový formát dielov zákazky so zdrojom a istotou každého údaja, stavy dielu, cesty v UI, postup v UI, výber knižníc (Shapely a ezdxf cez ADR, PyMuPDF iba po rozhodnutí o licencii AGPL), plán vo fázach 1a–4, testy, riziká, kritériá prijatia MVP a otvorené rozhodnutia R1–R8. Kód bez zmien.

## Návrh ADR-0036: kalkulačka laserového rezania z DXF (Draft) - 2026-12-05

[ADR-0036](adr/ADR-0036_Laser_cutting_quote_calculator_from_DXF.md) a jeho implementácia na schválenie:
- **Stránka Laser** (`/laser`, nová položka v hornom menu): nahratie DXF, náhľad dielu s reznou dráhou, geometria jedného kusu (dá sa opraviť ručne alebo zadať bez výkresu), materiál, hrúbka, kusy, ohyby, spotreba plechu. Cena sa prepočíta cez HTMX, s rozpisom, časom na stroji a zoznamom použitých sadzieb so zdrojom. Nápovedy pri každom poli a vysvetlenie vzorca. Výsledok je označený ako návrh. Výkres sa neukladá.
- **Sadzby a zdroje** (`/laser/sadzby`): všeobecné sadzby, materiály a hrúbky, každá hodnota so zdrojom N/L/P/V a odkazom. Ukladá sa do `intake/_eos/laser/sadzby.json` mimo gitu vo formáte `scripts/calc/laser_sadzby.schema.json` (nástrojový formát, nie kontrakt EOS). Hodnota bez zdroja sa do výpočtu nepoužije. Zmena sa zapíše do auditného logu.
- Nové moduly `scripts/calc/dxf.py` (ASCII DXF iba štandardnou knižnicou) a `scripts/calc/laser.py` (čistý výpočet bez hodnôt v kóde), `scripts/web/laser_ui.py`, šablóny `laser.html` a `laser_sadzby.html`, štýly v `eos.css`.
- Nové `tests/test_laser.py` (fiktívna geometria a sadzby).
- Dotazník pre Marca: `docs/handoff/2026-12-05_laser-kalkulacka_otazky.md` (model ceny, spotreba plechu, zľavy, ohyby, zdroje sadzieb). Návod v `docs/manual/UI.md`.

Bez novej závislosti.
## Vyťaženie výkresu a kontroly v kóde (ADR-0034 krok 1 a 2, ADR-0035 Draft) - 2026-12-05

- **Nástroj `scripts/ai/vytazenie_vykresu.py`** (`python -m scripts.ai.vytazenie_vykresu JOB-…`): pošle každý PDF výkres zákazky do Claude API ako dokument, Claude vyplní formulár cez nástroj `zapis_vytazenie` (pozícia, počet, polotovar, akosť, kóty, miesto na výkrese s obdĺžnikom, istota, odkazy na CAD a listy, otázky). Kód výsledok upraví, vynechá neplatné údaje a uloží návrh do `intake/_eos/vytazenia/<zákazka>.json` mimo gitu. Bez `aiProcessingAllowed: true` nič neodošle. Do AI ide iba PDF, nie názov zákazky ani e-mail. Udalosť `drawing.extract` v audite.
- **Pokyny pre Clauda sú skill `eos-vytazenie-vykresu`.** Ten istý text používa Claude Code pri ručnej skúške aj nástroj na serveri (vzor ADR-0033).
- **Formát návrhu** `scripts/ai/vytazenie_vykresu.schema.json` (nástrojový, nie kontrakt EOS).
- **Kontroly `scripts/calc/kontroly.py`** (čistý kód, bez AI): označenie polotovaru ↔ rozmery od AI, kóty na pohľade ↔ polotovar, hotový rozmer ≤ polotovar (prídavok), chýbajúca akosť a počet, istota čítania, chýbajúce listy výkresu, krížová kontrola počtov podzostáv medzi listami, odkaz na CAD bez modelu v zákazke, chýbajúce množstvo zákazky. Na ručnom vyťažení piatich výkresov reálnej zákazky: 34 kót sedí, 3 chyby (chýbajúce listy, CAD, množstvo), 6 otázok.
- **Výrezy `scripts/ai/vyrezy.py`** ([ADR-0035](adr/ADR-0035_PDF_rendering_for_drawing_crops.md), Draft): podľa obdĺžnika od AI vyreže miesto z výkresu a uloží PNG do podkladov zákazky. Nová voliteľná závislosť `.[pdf]` (`pypdfium2`, `Pillow`), doplnená do `tests.yml`, `claude-review.yml`, `eos-deploy.sh` a `SERVER.md`. **Na serveri treba raz doinštalovať `.[pdf]` a obnoviť kópiu `eos-deploy`** (SERVER.md krok 7), inak automatické nasadenie odmietne nový commit pre preskočený test.
- Testy: 407 → 414 (`tests/test_vytazenie_vykresu.py`). Panel návrhu v UI a prevzatie riadkov do kalkulácie sú ďalší krok (ADR-0034 krok 4).

## Parametre a vzorce so zdrojom v UI (ADR-0034, návrh) - 2026-12-05

Šesť funkcií podľa ADR-0034 v UI v0, všetko nástrojové formáty mimo kontraktov EOS:
- **Stránka Parametre** (`/parametre`): hodnoty a vzorce so zdrojom N/L/P/V, alternatívne hodnoty so zdrojom, história (kto, kedy, dôvod). Zmena chce dôvod, hneď prepočíta kalkulácie a ukáže dopad na cenu každej zákazky.
- **Rozpis čísla:** riadok kalkulácie môže mať `vypocet` (vzorec a vstupy z výkresu); pod riadkom sa ukáže vzorec, dosadené čísla, výsledok a zdroje.
- **Oprava s dôvodom:** `oprava` riadku má prednosť pred vzorcom, kým sa nezruší. Po `prahNavrhuVzorca` opravách toho istého vzorca stránka Parametre navrhne zmeniť vzorec.
- **Výkres vedľa údaja:** `dokaz` riadku (výrez výkresu v podkladoch zákazky, kontrola sedí / otázka / chyba).
- **Norma ↔ prax:** súhrn kalkulácie ukáže cenu s každou alternatívou použitého parametra.
- **Odhad oproti skutočnosti:** `skutocnyCasNaKusMin` pri operácii; stránka Parametre ukáže priemernú odchýlku po vzorcoch.

Nové: `scripts/calc/vzorce.py` (bezpečné vyhodnotenie vzorca cez `ast`, iba čísla, premenné, + − × ÷, mocnina, min, max, pi), `scripts/calc/parametre.py` a `parametre.schema.json` (úložisko `intake/_eos/parametre.json`), `scripts/calc/zdrojovy_vypocet.py`, `scripts/web/parametre_ui.py`, šablóna `parametre.html`. `kalkulacia.schema.json` má nové voliteľné polia `vypocet`, `oprava`, `dokaz` a `skutocnyCasNaKusMin`; staré kalkulácie ostávajú platné. V kóde nie sú technické hodnoty, všetky prichádzajú z `parametre.json`. Návod: `docs/manual/UI.md`. Testy: 393 → 407 (12 v `tests/test_zdrojovy_vypocet.py`, 2 v `tests/test_web_ui.py`). Bez novej závislosti.

## Návrh ADR-0034: AI iba číta výkres, kontroly a výpočet robí kód so zdrojmi (Draft) - 2026-12-05

[ADR-0034](adr/ADR-0034_Extraction_checks_and_sourced_calculation.md) delí návrh ponuky z výkresu na štyri kroky podľa overeného pilotu L.E.V.: AI vyťaží rozpisku, pečiatku a kóty do pevného formulára (najprv z CAD, ak je), kód urobí kontroly (polotovar ↔ kóta, prídavok, krížová kontrola listov, úplnosť podkladov), kód vypočíta hmotnosť a časy zo vzorcov so zdrojom a človek potvrdí. Mení ADR-0029 krok 1 bod 3: Claude už neodhaduje časy, iba ako záloha bez vzorca. Nová metodika [MET-001](docs/methodologies/MET-001_Vypocet_polotovaru_a_casov.md) uvádza vzorce hmotnosti a strojných časov so zdrojmi (EN 10029, EN 10210-2, EN 10219-2, ISO 4019, Kocman–Prokop) a rozdiel hustoty 7,85 kg/dm³ (norma) ↔ 8 kg/dm³ (šablóna firmy). Dotazník pre Marca: `docs/handoff/2026-12-05_vzorce-a-zdroje_otazky.md`. Podklad: lokálny test na piatich výkresoch reálnych zákaziek (nič neodišlo do API, nič z nich nie je v gite). Kód a závislosti bez zmien.

## Návrh ADR-0033: návrh ponuky z podkladov zákazky (Draft) - 2026-12-01

[ADR-0033](adr/ADR-0033_Quote_draft_from_job_files.md) navrhuje nástroj, ktorý z podkladov zákazky (výkres PDF, dopyt, tabuľky) vytiahne materiál, nakupované diely a služby, hľadá ich v poradí sklad → záznamy dodávateľov → weby dodávateľov → otvorený web a nejasnosti vráti ako otázky pre Marca. Do kalkulácie ide iba potvrdený riadok. Najprv skúška na starých zákazkách bez UI, panel v detaile zákazky až po vyhodnotení. Odchyľuje sa od ADR-0024 (otvorený web, výkresy). Dočasné pravidlo Software Architecta: Claude smie čítať všetky podklady okrem mena odosielateľa, kým Marco neodpovie. Ďalej dočasne: hľadanie aj na otvorenom webe, Claude sa pýta vždy pri neistote a najprv urobí plán, prídavok na polotovar sa vždy pýta Marca. Postup je v novom skille `eos-navrh-ponuky`, ktorý použije aj budúci nástroj. Dotazník pre Marca: `docs/handoff/2026-12-01_navrh-ponuky-zo-suborov_otazky.md` (otázky 2–4 predvyplnené Robinom). Kód a závislosti bez zmien.

## Návrh ADR-0032: CI, kontrola Claude a automatické nasadenie (Draft) - 2026-11-30

[ADR-0032](adr/ADR-0032_CI_and_automatic_deployment.md) a jeho implementácia na schválenie:
- **Testy na GitHube.** Nový `.github/workflows/tests.yml` spúšťa pri každom PR a pushi do `main` celú sadu `unittest` so všetkými voliteľnými závislosťami na Pythone 3.11 a 3.14, plus `scripts.status kontrola` a `job_intake.py check`. Preskočený test je chyba. Výsledná kontrola `tests` je určená pre ochranu vetvy `main`.
- **Kontrola Claude.** Nový `.github/workflows/claude-review.yml` so zadaním `.github/claude-review-prompt.md` prejde PR podľa `eos-pre-commit-review` krok 1–3 a napíše komentár s nálezmi pre Marca a Robina. Do repozitára nič nezapisuje. Potrebuje secret `ANTHROPIC_API_KEY`, bez neho sa preskočí.
- **Automatické nasadenie.** Nový `ops/deploy/` (`eos-deploy.sh`, `eos-deploy.service`, `eos-deploy.timer`): server každé 2 minúty skontroluje `origin/main`, nový commit otestuje mimo bežiacej aplikácie, posunie iba fast-forward, doinštaluje závislosti, reštartuje `eos-ui` a overí odpoveď. Pri zlyhaní ostane stará verzia a príde správa `blokuje` pre Robina na nástenku. GitHub nepotrebuje prístup k serveru.
- `docs/manual/SERVER.md` krok 7: inštalácia a obsluha automatického nasadenia. Ručný postup teraz inštaluje aj `.[cloudflare]` a používa `git pull --ff-only`.
- `TECH_STACK.md` §7: GitHub Actions a `eos-deploy` ako návrh podľa ADR-0032.

Bez novej závislosti Pythonu a bez zmeny kódu v `scripts/`. Skript nasadenia overený lokálne na siedmich prípadoch (nič nové, dobrý commit, zlyhaný test, opakovaný zlyhaný commit, iba preskočený test, služba neodpovedá, lokálny commit na serveri). Workflowy GitHubu sa overia na prvom PR.

## Rýchlejšia cesta e-mail → zákazka → ponuka - 2026-11-30

- **Prílohy z Gmailu do zákazky:** pri zákazke z objednávky v Gmaile EOS ukáže prílohy so zaškrtnutím a druhom podkladu (predvolene Dopyt) a uloží ich cez `Sklad.uloz_podklad`. Nová metóda `Gmail.attachment_files` (štandardná knižnica) číta iba správu z daného vlákna, prílohy nad 25 MB vynechá. Výpadok Gmailu zákazku nezruší, chýbajúce prílohy sa vypíšu.
- **Ponuka z kalkulácie:** v detaile zákazky panel **Cenová ponuka** s tlačidlom **Vytvoriť ponuku z kalkulácie** (`POST /zakazka/{job}/ponuka`). Koncept ponuky preberie názov zákazky, množstvo a cenu za kus z `K.vypocitaj`, zákazníka a e-mail zo súhrnu objednávky z Gmailu a ďalšie číslo CP. V nástrojovej schéme `scripts/prevadzka/prevadzka.schema.json` má ponuka nové voliteľné pole `jobRef`. Číslovanie ponúk je v `prevadzka_ui.next_quote_number`.
- **Drag & drop:** priečinok so zákazkami v podpriečinkoch sa rozdelí na zákazky; rámček jasne hovorí „jeden priečinok = jedna zákazka“.
- Návod v `docs/manual/UI.md`. Štyri nové testy v `tests/test_prevadzka.py`. Bez novej závislosti.

## Návrhy: ponuka v PDF a Exceli, operácie a časy z výkresu (docs) - 2026-11-29

Dva návrhy ADR v stave Draft. ADR-0028 navrhuje export jednej ponuky z EOS UI: PDF tlačou z prehliadača bez novej závislosti a `.xlsx` cez `openpyxl`, ktorý už je v `.[import]`. Údaje firmy budú v `intake/_eos/prevadzka/firma.json` mimo gitu. ADR-0029 navrhuje návrh operácií a časov z výkresu PDF cez Claude API, odvodený z referenčných zákaziek EOS. Najprv ide skúška na starých zákazkách bez UI, tlačidlo v UI príde až po jej vyhodnotení. Dotazník pre Marca: `docs/handoff/2026-11-29_ponuka-a-odhad-casov_otazky.md`, nadväzuje na dotazník „čo má EOS reálne robiť“ a vypĺňa sa spolu s Claudom. Kód a závislosti bez zmien.

## Zákazky: drag & drop priečinkov a súborov - 2026-11-29

Na stránke Zákazky je rámček na pretiahnutie priečinkov a súborov (aj tlačidlá Vybrať priečinok / súbory). Každý priečinok je jedna nová zákazka s jeho názvom, voľné súbory jedna zákazka. Pred uložením je náhľad: názov zákazky, druh podkladu pri každom súbore (z podpriečinka s menom druhu, inak Výkresy) a upozornenie na existujúci názov. Nový `POST /zakazky/import` (najviac 300 súborov) založí zákazky cez existujúce `Sklad.nova_zakazka` a `uloz_podklad`, takže platia rovnaké pravidlá pre mená súborov a manifest. Skryté súbory (`.DS_Store`, `~$…`) sa vynechajú. Pretiahnuť súbory sa dá aj do formulárov Nová zákazka a Pridať podklady. Nový `scripts/web/static/zakazky-import.js` bez knižníc, návod v `docs/manual/UI.md`. Dva nové testy v `tests/test_web_ui.py`. Bez novej závislosti. Nahrávanie reálnych zákaziek na server čaká na rozhodnutie Marca o údajoch zákazníkov na serveri.

## Návrh ADR-0031: Grafana a Loki na serveri pre logy (Draft) - 2026-11-29

[ADR-0031](adr/ADR-0031_Self_hosted_Grafana_and_Loki_for_EOS_logs.md) navrhuje prehľad a upozornenia nad auditným logom: Grafana Alloy číta journald služby `eos-ui`, Loki ukladá 90 dní na lokálnom disku, Grafana OSS je iba na `127.0.0.1` a v Tailnete cez `tailscale serve` na porte 8443, nikdy cez Cloudflare. Inštalácia z `apt.grafana.com` ako služby systemd bez Dockeru, limity pamäte, konfigurácia bez tajomstiev v budúcom `ops/monitoring/`. Otvorené: kam pôjdu upozornenia. Zápis v `TECH_STACK.md` ako návrh. Iba dokumenty: kód, testy a závislosti bez zmien.

## Chat: výber modelu a spotreba tokenov - 2026-11-29

V paneli Claude si používateľ vyberie model pre ďalšiu odpoveď. Ponuka je iba z `EOS_CLAUDE_MODEL` (predvolený) a nového `EOS_CLAUDE_MODELS`; iný model z formulára EOS odmietne (422). Rozhovor si model pamätá v `model`. Každá odpoveď ukladá do rozhovoru `usage` (model, počet požiadaviek, vstupné a výstupné tokeny, čas) a panel ju ukáže pod odpoveďou s odhadom ceny, súčtom za rozhovor a v sekcii **Spotreba** za dnešok a mesiac. Odhad počíta `MODEL_INFO` v `scripts/ai/chat_client.py` (Haiku, Sonnet, Opus 5.5); presnú sumu ukazuje Claude Console. Staršie odpovede bez údajov majú „Spotreba nezaznamenaná“. Tri nové testy v `tests/test_prevadzka.py` (zlyhajú so starým kódom). Bez novej závislosti.

## Oprava: dôvod odmietnutia Cloudflare Access v logu servera - 2026-11-29

Server spúšťa Uvicorn s `log_level="warning"`, takže odmietnutý token zapísaný na úrovni `info` sa do `journalctl` nedostal a návod v `SERVER.md` to tvrdil nepravdivo. `scripts/web/tailnet_identity.py` teraz zapíše dôvod na úrovni WARNING: iná hlavička `Host`, spojenie mimo loopbacku, chýbajúci token, typ chyby tokenu, e-mail mimo zoznamu (skrátený, raz za beh). Požiadavky bez tokenu Cloudflare na inej adrese (Tailscale, lokálne) sa nehlásia. `SERVER.md` má tabuľku správ a riešení. Dva nové testy v `tests/test_cloudflare_identity.py`, overené aj na skutočnom serveri s `log_level=warning`. Bez novej závislosti.

## Logy, audit a skúška Claude API pred prevádzkou - 2026-11-29

Nový `scripts/audit.py` (štandardná knižnica) zapisuje udalosti do journald ako jeden riadok `udalosť kľúč=hodnota`: odoslanie ponuky (`mail.send` s ID ponuky, odosielateľom, Message-ID a výsledkom), odpoveď chatu (`chat.reply` s loginom, modelom, trvaním a tokenmi), zlyhané pripojenie Gmailu a formulár z cudzej stránky. Chyba Claude API sa zapíše s typom, statusom a `request_id`, predtým sa stratila. Do logu nejde text e-mailu ani rozhovoru, adresa zákazníka, heslo ani kľúč; hodnoty sa čistia, takže vstup nevytvorí falošný riadok. Prístupový log Uvicornu ostáva vypnutý. `scripts/ai/chat_client.py` počíta požiadavky a tokeny jednej odpovede. Hľadanie cien číta kľúč zo systemd credential `anthropic_key` rovnako ako chat. Nový príkaz `python -m scripts.ai.overenie_api [--nastroje] [--ceny]` overí skutočné API pevným skúšobným textom a fiktívnym príkladom. `docs/manual/SERVER.md`: úvod spomína doménu za Cloudflare Access a že jej pravidlo Access je jediná ochrana stránok bez prihlásenia, kontrolný zoznam pravidla, nový krok 9 Logy a audit (journald 90 dní, 500 MB), skúška API na serveri cez `systemd-run`. Bez novej závislosti. Nové `tests/test_audit_log.py` (11 metód), 8 skúšok citlivosti. 371 → 382 úspešných metód.

## Chat a Gmail aj cez doménu za Cloudflare Access (ADR-0030 Draft) - 2026-11-29

`scripts/web/tailnet_identity.py` prijme okrem Tailscale aj identitu z Cloudflare Access. Na adrese `EOS_CF_ORIGIN` z loopbacku overí podpis tokenu `Cf-Access-Jwt-Assertion` kľúčmi tímu `EOS_CF_ACCESS_TEAM` (RS256), `aud` = `EOS_CF_ACCESS_AUD`, vydavateľa a platnosť. E-mail z tokenu prejde rovnakými zoznamami (`EOS_CHAT_USERS`, `EOS_GMAIL_USERS`, `EOS_MAIL_SENDERS`). Hlavičke `Cf-Access-Authenticated-User-Email` sa neverí. Bez nastavenia alebo bez závislosti ostáva iba Tailscale. Nová voliteľná závislosť `.[cloudflare]` (`PyJWT[crypto]`), zápis v `TECH_STACK.md`, návod v `docs/manual/SERVER.md`. `scripts/web/app.py` povolí `Origin` z `EOS_CF_ORIGIN`. Nové `tests/test_cloudflare_identity.py` (5 metód, 15 prípadov), overené aj proti pôvodnému kódu a kódu bez kontroly podpisu.

## Skilly pre Claude Code aj na Windows (agenti) - 2026-11-20

Claude Code hľadá skilly iba v `.claude/skills/`, odkaz na `.agents/skills/` na Windows nefunguje spoľahlivo (rozhodnutie Robina, možnosť C). `scripts/sync_claude_skills.py` (štandardná knižnica) preto skopíruje skilly do `.claude/skills/` a `--check` overí zhodu. `tests/test_claude_skills.py` zlyhá, keď sa kópia rozíde so zdrojom, a toleruje konce riadkov z Windows. Marco tak vidí skilly v Claude Code a môže ich volať lomkou (napr. `/eos-vypytaj-sa`). Zdrojom ostáva `.agents/skills/`. Bez novej závislosti.

## Skilly na rozhovor a odovzdanie (agenti) - 2026-11-20

Štyri nové skilly v `.agents/skills/`, aby s agentmi vedel pracovať aj nevývojár. `eos-vypytaj-sa` vedie rozhovor v kolách s návrhom odpovede, kým nie je jasné, čo sa má urobiť. Doménu nechá Marcovi a techniku Robinovi a pred potvrdením nič neimplementuje. `eos-dotaznik` urobí z otvoreného rozhodnutia dotazník v `docs/handoff/*_otazky.md` a dá o ňom vedieť na nástenke. `eos-vysvetli-inak` povie nepochopenú odpoveď kratšie a bez žargónu. `eos-odovzdanie` zapíše rozbehnutú prácu do `docs/handoff/` bez citlivých údajov. Sú upravené zo skillov `grilling`, `to-questionnaire`, `wait-what` a `handoff` z mattpocock/skills (MIT, `.agents/skills/THIRD_PARTY_NOTICES.md`). Ostatné skilly z toho repozitára sa nepreberajú. Zápis v `CLAUDE.md` a `AGENTS.md`. Kód a závislosti bez zmien.

## Claude chat vidí EOS (ADR-0027 Accepted) - 2026-11-19

Panel Claude má tri nástroje iba na čítanie: hľadanie a čítanie v repozitári EOS (ADR, schémy, dokumenty, kód) a čítanie dodávateľov, skladu, knowledge base a nástenky. Všetko ide cez bránu `scripts/ai/brana.py`; `intake/`, skryté súbory, ponuky, objednávky, zákazky, kalkulácie, Gmail a kategórie KB s údajmi zákaziek sú odmietnuté do rozhodnutí Marca D1–D3. Nový systémový prompt `scripts/ai/system_prompt.md`, najviac 8 krokov s nástrojmi na odpoveď, pod odpoveďou zoznam prečítaných zdrojov. Bez novej závislosti. Nové `tests/test_chat_nastroje.py` (9 metód), 7 skúšok citlivosti. 351 → 360 úspešných metód.

## Oprava chatu: autor návrhu a zaseknutý zámok - 2026-11-19

Návrh z panelu Claude sa na nástenku zapíše s autorom podľa Tailscale identity. Priradenie je v `EOS_NASTENKA_AUTORI` (`login:marco`, `login:robino`). Účet bez priradenia dostane 403. Predtým sa návrh vždy zapísal ako od Marca. Zámok `.request`, ktorý ostane po spadnutom procese, EOS po 5 minútach nahradí, takže používateľ už nie je zablokovaný. `scripts/web/claude_chat.py`, tri nové testy v `tests/test_prevadzka.py` (zlyhajú so starým kódom). Vetva vychádza z `feature/eos-send-and-chat`, preto prináša do `main` aj streamovanie a výber kontextu z PR #18. Bez novej závislosti.

## Spevnenie servera v návode (docs) - 2026-11-19

`docs/manual/SERVER.md`: upozornenie, že väčšina stránok nemá vlastné prihlásenie, a z toho vyplývajúce pravidlá. Každý má vlastný Tailscale účet namiesto jedného spoločného, inak chat a odosielanie nerozlíšia osoby. Nový krok 1a: 2FA u poskytovateľa, automatické aktualizácie, SSH iba kľúčom, `ufw` bez verejných portov a SSH iba cez `tailscale0`, skúška `nmap`. Služba `eos-ui` beží v sandboxe systemd so zápisom iba do `intake/`, `status/` a `~/.config/eos`. Pravidlá prístupu v Tailnete (brat iba `tcp:443`, `tag:eos`), Device approval a zákaz Funnel. Claude API kľúč je zašifrovaný cez `systemd-creds` (`LoadCredentialEncrypted`) a má samostatný workspace s mesačným limitom. Záloha je šifrovaná cez `restic` mimo poskytovateľa a nahrádza nešifrovaný `tar` na tom istom serveri. K tomu skúšobná obnova a upozornenie na heslo aplikácie Gmailu. Plán a bezpečnostný dokument v `docs/handoff/` nesú poznámku, čo nahradilo ADR-0026. Iba dokumentácia, kód a závislosti bez zmien.
## Výber kontextu a streamovanie v paneli Claude - 2026-11-18

Panel Claude zobrazuje text priebežne a umožňuje prerušiť odpoveď. Do API posiela novú správu a najviac päť posledných výmen podľa rozpočtu. Celý uložený rozhovor ostáva dostupný v EOS. Pribudli štyri regresné testy.

## Odoslanie ponúk a Claude rozhovory v EOS (ADR-0026 Draft) - 2026-11-18

Potvrdené SMTP odoslanie so zobrazením adresáta, predmetu a tela správy. Panel Claude s rozhovormi oddelenými podľa Tailscale identity, firemným API a prenosom návrhu do upraviteľného textu e-mailu. Nasadenie popisuje [návod na server](docs/manual/SERVER.md). Panel si pri navigácii v aplikácii zachová stav, dá sa zbaliť a znova otvoriť šípkou a prijíma návrhy na nástenku pre Robina. Osobné schránky sa zapínajú podľa identity. Claude môže pripraviť predvyplnený formulár nového dodávateľa. Nová zákazka sa dá založiť z vybranej objednávky Gmailu s predvyplnením údajov a uložením zdrojového textu. Pribudlo šesť testov v `tests/test_prevadzka.py` s náhradou IMAP, SMTP a Claude API.

## Ponuky, objednávky a Gmail v EOS UI (ADR-0025 Accepted) - 2026-11-18

EOS UI má stránky **Ponuky** (dopyty z Gmailu, ponuka, koncept odpovede v Gmaile, prevod na objednávku), **Objednávky** (výrobky, materiál so stavom a dodávateľom, operácie, kontrola skladu, vstup pre hľadanie cien), **Sklad**, **Dodávatelia**, **Knowledge** a **Gmail**. Záznamy `scripts/prevadzka/` ako JSON v `intake/_eos/prevadzka/` mimo gitu, nástrojová schéma `prevadzka.schema.json`, import z prototypu `python -m scripts.prevadzka import`. Gmail `scripts/gmail/` cez IMAP a heslo aplikácie (štandardná knižnica): hľadanie vlákien, čítanie, koncept s `In-Reply-To`, bez odosielania a bez AI; heslo v `~/.config/eos/gmail.json` (0600). Formuláre prijímajú aj hostiteľov z `--allow-host` / `EOS_ALLOWED_HOSTS` (Tailscale). Návod na server `docs/manual/SERVER.md` (Tailscale, systemd, záloha). ADR-0023 nahradené. Bez novej závislosti. Nové `tests/test_prevadzka.py` (11 metód), 5 skúšok citlivosti.

## Vyhľadanie cien u dodávateľov (ADR-0024 Accepted) - 2026-11-18

`python -m scripts.ai.hladanie_cien vstup.json -o navrh.json`: Claude API s nástrojmi na hľadanie a čítanie webu obmedzenými na domény dodávateľov zo vstupu; výsledok cez nástroj `zapis_navrh`, pokračovanie po `pause_turn`, najviac 12 požiadaviek. Návrh vyradí odkaz mimo domény dodávateľa, neznámeho a opakovaného dodávateľa a „verejnú“ cenu bez čísla, meny alebo odkazu zmení na „na dopyt“ alebo „nenájdené“. Formáty `scripts/ai/cenovy_dopyt.schema.json` a `cenovy_navrh.schema.json` (nástrojové, nie kontrakty EOS), príklad `scripts/ai/priklad_vstup.json` s fiktívnymi doménami. Voliteľná závislosť `.[ai]` (`anthropic>=2.0`), výnimka v TECH_STACK.md. Nové `tests/test_hladanie_cien.py` (6 metód, náhradný klient bez API), 5 skúšok citlivosti. Návod `docs/manual/HLADANIE_CIEN.md`. Proti skutočnému API zatiaľ neoverené.

## Návrhy ADR-0023 a ADR-0024 (ADR-0023 Draft) - 2026-11-18

[ADR-0023](adr/ADR-0023_Web_app_for_quotes_orders_and_stock.md): dodatočne pomenúva prototyp EOS Zákazky na claude.ai (ponuky z Gmailu, objednávky, sklad, dodávatelia, knowledge base, asistent), navrhuje rozdelenie úloh s lokálnym UI (kalkulácia ostáva v lokálnom UI) a predkladá Marcovi tri možnosti pre citlivé údaje zákazníkov (otázka 8, ADR-0019). [ADR-0024](adr/ADR-0024_Supplier_price_search_with_Claude_API.md): návrh nástroja `scripts/ai/hladanie_cien.py` s voliteľnou závislosťou `anthropic` (`.[ai]`) ako úzkej predčasnej časti etapy E. Iba dokumenty: kód, schémy, testy a závislosti bez zmien.

## Zákazka v UI, kalkulácia bez Excelu a stavová nástenka (ADR-0022 Proposed) - 2026-11-17

UI: nová zákazka priamo v aplikácii (ďalšie voľné číslo, nahratie podkladov, manifest cez `job_intake`), náhľad PDF a obrázkov v detaile zákazky (iba súbory z manifestu), kalkulácia bez Excelu (prázdna alebo podľa podobnej zákazky s prepočtom kusov a kg pomerom množstiev a upozornením na overenie), pridanie, úprava a odobratie riadkov operácií, materiálu a nákupu, zmena množstva. Stránka **Stav** so stĺpcami Pre Marca a Pre Robina, odpoveďami a označením „vyriešené“; správy v `status/spravy/` (jeden súbor na správu, formát `scripts/status/sprava.schema.json`, nie kontrakt EOS), príkazový riadok `python -m scripts.status`, odmietnutie správ s názvami zákaziek alebo zákazníkov z lokálneho `intake/`. Nový skill `eos-spustit-ui` (agent stiahne verziu, pripraví Python 3.11+ a knižnice, spustí UI a otvorí prehliadač; strojár nepotrebuje terminál). Nový skill `eos-pre-commit-review` (nálezy pred commitom rozdelí na doménové a technické a zapíše na nástenku), zaradený do `eos-git-publish`, AGENTS.md a CLAUDE.md. Hlavička UI je tmavá aj v svetlom režime systému. Bez novej závislosti. Nové `tests/test_status.py` (7), rozšírené `tests/test_kalkulacia.py` (+2) a `tests/test_web_ui.py` (+5), všetko na fiktívnych dátach. UI odmieta POST z cudzích stránok (Origin, Sec-Fetch-Site). 310 → 324 úspešných metód, 0 failures/errors; bez voliteľných závislostí 15 preskočených. Návod `docs/manual/UI.md`, `status/README.md`.

## UI v0 a pracovná kalkulácia (ADR-0021) - 2026-11-16

Lokálna webová aplikácia `python -m scripts.web` (FastAPI + Jinja + HTMX, iba 127.0.0.1): zoznam zákaziek z `intake/`, import excelovej kalkulačnej šablóny, súhrn ceny oproti ponuke, úprava časov operácií a sadzby s okamžitým prepočtom a históriou zmien, prehľad modelu. `scripts/calc/kalkulacia.py` (čistý výpočet), `scripts/calc/import_sablona.py` (stĺpce podľa hlavičiek; upozornenia na inú sadzbu, nesúlad množstiev, nezapočítané položky, zvyšky šablóny a rozdiel oproti ponuke), formát `scripts/calc/kalkulacia.schema.json` (nie je kontrakt EOS). Kalkulácie sa ukladajú do `intake/_eos/kalkulacie/` mimo gitu. Na troch reálnych kalkuláciách: V949 a CP 289 sedia s ponukou na cent, pri V795 importér našiel 1 897,60 € mimo rozpisu. Voliteľné závislosti `.[ui,import]`; jadro bez zmeny. Nové `tests/test_kalkulacia.py` (9) a `tests/test_web_ui.py` (8) na fiktívnych dátach. 293 → 310 úspešných metód, 0 failures/errors; bez voliteľných závislostí 10 preskočených. Návod `docs/manual/UI.md`. Do `scripts/viewer_sk.json` doplnené preklady Machine a EngineeringItem.

## Príjem podkladov reálnej zákazky (ADR-0019 Draft) - 2026-11-06

Pripravené na nahratie prvej reálnej zákazky. Podklady zostávajú lokálne v `intake/`, ktorý git ignoruje; do gitu ide iba nástroj a návod. `scripts/job_intake.py` (new / scan / check) a schéma manifestu `scripts/job_intake_manifest.schema.json`: súpis súborov s SHA-256, kategóriou, klasifikáciou zdroja N/L/P/V, dôvernosťou a súhlasom na spracovanie AI (predvolene nie). Manifest nie je znalostný záznam ani entita Job. Pravidlo v AGENTS.md a CLAUDE.md. Nové `tests/test_job_intake.py` (6 metód, fiktívne súbory v dočasnom priečinku), 4 skúšky citlivosti. 287 → 293 úspešných metód, 0 failures/errors/skipped. Produkčné schémy, validátor a závislosti bez zmien.

## Stabilný diel a technické vydanie

[CDR-0027](docs/contracts/CDR-0027_EngineeringItem_Entity_Integration_Closure_Review.md): EngineeringItem v1 COMPLETE lokálne, čaká na publikovanie; EIT Active. Dve platné fixtures, 60 negatívnych prípadov, 287 testov, 25 schém a 243 odkazov. Bez novej závislosti.

## Machine Entity v1 - 2026-11-06

Pridaný Machine v1, registrácia v indexe a existujúcich validačných pravidlách. Dve fiktívne fixtures, 107 negatívnych prípadov, 7 nových testovacích metód. Výsledok 277 → 284 úspešných; 24 schém, 230 odkazov. Podrobnosti: [CDR-0023](docs/contracts/CDR-0023_Machine_Entity_Integration_Closure_Review.md). Nižšie sú historické záznamy.

## Diagnostika vnoreného ValueRange - 2026-11-06

Aplikačná chyba vnoreného ValueRange teraz pri svojom vzniku dostane ID vlastníka záznamu. Na baseline `a2bac5b` regresia pre Material zlyhala: pri obrátených hraniciach vznikla jedna chyba na `$.properties[0].valueRange.minValue` s `recordId = None` namiesto `MAT-9001`. Po oprave sa zmenilo iba toto ID. Samostatný rozsah bez vlastníka zostáva bez ID. Pravidlá platnosti dát, schémy, závislosti a katalógové politiky sa nemenia. Testy: 276 → 277 úspešných metód, bez zlyhaní, chýb a preskočení.

## ADR-0017: kontrolované vyradenie testovacích kópií - 2026-11-06

Vyradených 321 presne nahradených neplatných fixtures (131 SUP, 148 TEC, 42 MAT). Odstránených 23 metód vrátane dočasných porovnaní. 299 → 276 úspešných unittest metód; 372 negatívnych prípadov v spoločnom runneri; 10/10 skúšok citlivosti. Bez zmeny produkcie, závislostí alebo začatia Machine. Inventár: [CDR-0022](docs/contracts/CDR-0022_ADR-0017_Shared_Test_Architecture_Closure_Review.md). Nižšie sekcie zachovávajú historický stav.

## ADR-0017: súbežný dôkaz Material - 2026-11-06

42/42 neplatných Material vstupov rekonštruovaných bez rozdielu v JSON aj diagnostike; štyri nové testovacie metódy, 295 → 299 úspešných, bez failures/errors/skipped. Inventár a mapa: tests/README.md. Bez vyradenia fixtures, zmien schém, runtime alebo závislostí.

## ADR-0017: ManufacturingProcess, súbežné overenie - 2026-11-05

Rozšírený spoločný profil a tabuľkové prípady pre TEC. Všetkých 148 pôvodných neplatných JSON vstupov a ich diagnostika majú presný ekvivalent. Pôvodné testy a fixtures ponechané. 294 → 295 úspešných metód, 0 failures/errors/skipped. Mapa, rozlíšenie prípadov a dôkazy sú v tests/README.md. Produkčné kontrakty, validátor a závislosti bez zmien.

## Spoločná testovacia infraštruktúra: pilot Supplier - 2026-11-05

ADR-0017 Accepted. Nové 4 unittest metódy: profil a platné fixtures, 140 jednotlivých negatívnych prípadov, 18 kombinácií root provenance a ekvivalencia 131 pôvodných neplatných vstupov vrátane dvoch zložených prípadov. Baseline 290 → 294 metód, všetky úspešné, 0 failures/errors/skipped. Žiadny starý prípad sa neodstránil. Bez zmien produkcie a bez začatia Machine.

## Návrh spoločnej testovacej architektúry - 2026-11-05

[ADR-0017](adr/ADR-0017_Shared_Entity_Test_Architecture.md): Draft predložený na schválenie. Bez zmeny testov, fixtures, schém a runtime; Machine zostáva blokovaný infraštruktúrou.

## Guardrails pre AI agentov a technologický rámec - 2026-11-04

Status: Proposed (pull request `tools/ai-guardrails`)

Úplný kontext zmeny: `docs/handoff/2026-11-04_ai-guardrails.md`.

### Added

- ADR-0018 - Define target technology stack: etapy A–E, JSON Schema ako jediný zdroj pravdy, roly Chief Engineering Knowledge Architect / Software Architect / AI agent.
- `TECH_STACK.md`, `CLAUDE.md`.
- `.agents/skills/`: `eos-run-tests`, `eos-write-tests`, `eos-schema-change`, `eos-adr`, `eos-governance-check`, `eos-git-publish`.
- `.github/pull_request_template.md`, `docs/manual/GIT_TAHAK.md`, `docs/handoff/`.
- `scripts/export_viewer.py` + `scripts/viewer_sk.json`: HTML prehľad projektu do `exports/viewer/` (iba štandardná knižnica, export nie je autoritatívny).

### Not Changed

- Schémy, validátor, testy, fixtúry, `pyproject.toml` a existujúce Accepted ADR/RFC/CDR.

## 0.2C.3 - 2026-10-15

Status: IMPLEMENTED / READY FOR MANUFACTURINGPROCESS CLOSURE REVIEW

- Pridaný ManufacturingProcess v1 ako tretia Knowledge Entity/Entity/Aggregate Root: centrálne TEC, common metadata, required name/description a optional Classification/notes. Index discovery bez kolekcie.
- Reuse provenance a CLS runtime vetiev bez nového resolvera; zachované SEC-0002/0003 správanie a presné error paths.
- 11 valid a 148 invalid fiktívnych fixtures, 27 nových testov; 290 passed, 0 failures/errors/skipped vrátane pôvodných 263.
- 23 schém a 215 refs, JSON/UTF-8/Python compile PASS. Dependencies, Material/Supplier, identifiers a Accepted architektúra nezmenené.
- CDR-0019 Revision 1 dopĺňa implementation outcome bez odstránenia pre-design histórie. ROADMAP/BACKLOG zosúladené s nasledujúcim closure review.
- Bez parametrov, PropertyRecord, capability, operation/routing, časov/cien, entity vzťahov alebo reálnych dát. Phase 0.2C.3 nie je COMPLETE; nasleduje Phase 0.2C.3-close, nie Machine.

## 0.2C.2-close.1 - 2026-10-14

Status: Completed

### Fixed

- SEC-0001: zosúladený BACKLOG s dokončeným Supplier pre-designom, SI-0001, implementáciou a corrective closure; skutočné deferred Supplier témy zachované a explicitne uvedené.
- SEC-0002: composition guard vynechá druhé root source volanie pri automaticky kontrolovaných kontraktoch (Material, Supplier, Observation a štyri katalógy). Default aj explicitný flag zachovávajú provenance povinnosť; nejde o post-hoc deduplikáciu chýb. Ostatní opt-in consumers a CLI argument sú zachované.
- SEC-0003: existujúci Supplier CLS test rozšírený na 5 stavov × 2 politiky s presnými error/warning cestami, recordId a referencedId. Varianty sú test-local, shared fixture nezmenená.

### Validated

- 263 passed, 0 failures, 0 errors, 0 skipped: pôvodných 260 testov zachovaných, 3 nové corrective metódy. Pred opravou nové entity regresie reprodukovali štyri duplicitné prípady; po oprave prešli.
- 35/35 completion criteria PASS; CDR-0018 Revision 1 uzatvára všetky tri findings a Phase 0.2C.2 označuje COMPLETE.
- 22 schém, 201 vyriešených refs; JSON, UTF-8 a Python compile PASS. Schémy, fixtures, dependencies, governance a Accepted RFC/ADR nezmenené.
- Nasleduje Phase 0.2C.3-prep ManufacturingProcess Entity Pre-design Review, ktorý sa v tomto míľniku nezačal. Bez merge/tag/release a reálnych dát.

## 0.2C.2 - 2026-10-14

Status: IMPLEMENTED / READY FOR SUPPLIER CLOSURE REVIEW

### Added

- Supplier v1 ako druhá Knowledge Entity, Entity a Aggregate Root v `schemas/entities/supplier.schema.json`, s existujúcim centrálnym `SUP-xxxx` pre jednu právne samostatnú organizáciu v dodávateľskej roli.
- Indexová discovery definícia `$defs.supplier` bez novej entity kolekcie, 12 valid a 131 invalid fiktívnych fixtures a 24 unittest metód.

### Changed

- Existujúci runtime komponuje root lifecycle/source helper a CLS context-aware validáciu bez zmeny common kontraktov alebo nového resolvera.
- CDR-0017 Revision 2 zachováva pre-design aj SI-0001 history a dopĺňa implementačný outcome. README a ROADMAP zachytávajú aktuálny stav a hranice v1.

### Validated

- 260 passed, 0 failures, 0 errors, 0 skipped vrátane všetkých 236 pôvodných regresií; 22 schém, 201 vyriešených `$ref`, UTF-8, JSON a Python compile PASS.
- Material, Observation, ostatné schémy okrem indexu, Accepted RFC/ADR, governance a závislosti zostali nezmenené.
- Bez reálnych Supplier dát, deferred modelov, generic entity resolvera, merge alebo tagu.
- Nasleduje `Phase 0.2C.2-close - Supplier Entity Integration Closure Review`; Supplier fáza ešte nie je uzatvorená. ManufacturingProcess nezačal.

## 0.2C.1-close.1 - 2026-10-06

Status: Completed

### Changed

- BACKLOG a ROADMAP zosúladené s dokončeným Material v1 a nasledujúcim, zatiaľ nezačatým Supplier pre-designom.
- CDR-0016 Revision 1 uzatvára MEC-0001 a MEC-0003; MEC-0002 má stav CLOSED – TRANSITION DEFINED s povinným prechodom na Phase 0.2C vetvu pred Supplier prácou.
- Legacy wrong-PRP-prefix fixture používa platné fiktívne `MAT-9001`; existujúci test overuje jedinú pattern chybu na `$.propertyId` a úspech po nahradení platným PRP. Pôvodný výsledok nebol spôsobený iným poľom.

### Validated

- 236/236 testov, 25/25 Material completion criteria a 21 platných schém; schémy, validátor a Accepted architektúra zostali nezmenené.
- Phase 0.2C.1 je COMPLETE. Supplier ani ďalšia entita nezačali; nevznikli reálne Material dáta.
- Staršie changelog a implementačné README sekcie zachovávajú stav svojho míľnika; aktuálny closure stav určuje CDR-0016 Revision 1 a ROADMAP.

## 0.2C.1 - 2026-10-04

Status: Implemented / Ready for closure review

### Added

- `schemas/entities/material.schema.json` ako prvá Knowledge Entity schéma pre condition-neutral Material Aggregate Root so stabilným centrálnym `MAT-xxxx`.
- Registrácia Materialu v schema indexe a 16 platných plus 42 neplatných výhradne fiktívnych entity fixtures.
- 22 unittest metód pre štruktúru, lifecycle provenance, vlastníctvo PropertyRecord a Classification, paralelné a konfliktné claims, context-aware PRP/CND/UNT/CLS validáciu a presné vnorené error paths.

### Changed

- Validačná kompozícia rekurzívne deleguje vnorené Material claims a classifications existujúcim helperom bez nového resolvera alebo duplicitných pravidiel.
- CDR-0015 je Revision 1 s implementačným výsledkom `READY FOR MATERIAL CLOSURE REVIEW`.
- Dokumentácia schém, validátora, testov a roadmap opisuje prvú entity schému a jej hranice.

### Deferred / Not Added

- Nevznikol Designation, root MaterialCondition, chemical composition, structured NormReference relation, StockMaterial, Supplier ani process/machine/tool compatibility model.
- `replaces` a `replacedBy` sú iba štrukturálne MAT odkazy; generic entity resolver, replacement graph integrity a persistence zostávajú deferred.
- Nevznikli reálne Material dáta ani iná 0.2C entita; Accepted RFC a ADR zostali nezmenené.

### Validated

- Kompletných 236 unittest testov prešlo vrátane všetkých pôvodných 214 regresií.
- Phase 0.2C.1 je `IMPLEMENTED`; nasleduje `Phase 0.2C.1-close - Material Entity Integration Closure Review`.

## 0.2B.2-close.1 - 2026-10-04

Status: Completed

### Changed

- `BACKLOG.md` rozlišuje dokončený v1 rozsah Phase 0.2B.2 od odložených katalógových a runtime rozšírení a označuje Material pre-design ako nasledujúci míľnik.
- `schemas/README.md` obsahuje aktuálny prehľad siedmich Knowledge Core kontraktov, štyroch katalógov a hranice medzi JSON Schema, `reference_integrity` a `catalog_validation`.
- CDR-0014 Revision 1 uzatvára KCC-0001 a KCC-0002 s verifikačnými dôkazmi.

### Validated

- Všetkých 17 completion criteria zostáva PASS a kompletných 214 unittest testov prešlo.
- Phase 0.2B.2 je `COMPLETE`; nasleduje `Phase 0.2C.1-prep - Material Entity Pre-design Review`.
- Nezmenili sa JSON schémy, Python implementácia, testy, fixtures ani Accepted RFC a ADR; nevznikli reálne katalógové dáta ani 0.2C entita.

## 0.2B.2.5 - 2026-10-04

Status: Complete / Ready for closure review

### Added

- Immutable in-memory `CatalogRegistry`, `ValidationContext` a explicitná default/authoring lifecycle policy pre UNT, CND, PRP a CLS.
- Context-aware API `validate_with_context(...)` a `validate_json_file_with_context(...)` s reportom vykonaných vrstiev.
- `reference_integrity` kontroly existencie a typu a oddelené `catalog_validation` kontroly lifecycle a katalógovej kompatibility.
- 15 fiktívnych test-only catalog entries a 32 integračných unittest testov.

### Changed

- `ValidationError` podporuje voliteľné `referencedId`; `ValidationResult` rozlišuje warnings a `executedLayers`.
- Quantity, ValueRange a vnorené Quantity zdieľajú UNT lookup; Condition zdieľa CND/value-form/prefix pravidlá; PropertyRecord a Observation zdieľajú PRP/value/unit/condition compatibility.
- CDR-0013 zvýšený na Revision 1 s výsledkom `READY FOR 0.2B.2 CLOSURE`.
- Kompletná sada má 214 úspešných testov vrátane všetkých 182 pôvodných regresií.

### Deferred / Not Added

- Nevznikol generic entity resolver, SourceReference repository, persistence, production loader, conversion, dimension inference, classification applicability ani workflow engine.
- Condition `referenceId` kontroluje iba katalógom povolený prefix; existencia cieľa zostáva pre 0.2C.
- Nevznikli reálne katalógové dáta ani nový 0.2C kontrakt. Phase 0.2B.2 čaká na `0.2B.2-close` review.

## 0.2B.2.4 - 2026-09-24

Status: Implemented / Review

### Added

- `schemas/catalogs/classification-catalog-entry.schema.json` pre samostatný system-neutral Reference Catalog Entry Aggregate Root s centrálnym CLS ID, common metadata, povinným názvom a definíciou a definition provenance.
- Registrácia `classificationCatalogEntry` a `classificationCatalogEntries` v schema indexe.
- 9 platných a 34 neplatných fiktívnych fixtures a 14 unittest testov pre Classification Catalog v1.

### Changed

- CDR-0012 zvýšený na Revision 1 a doplnený o skutočný implementačný, validačný a testovací výsledok.
- Existujúca validačná kompozícia aplikuje lifecycle/source pravidlo na Classification Catalog Entry priamo aj cez schema index.
- Dokumentácia schém, testov, validátora a roadmap opisuje Reference Catalog rolu, CLS identitu a hranicu definition/assignment provenance.

### Deferred / Not Added

- Nevznikol Classification System model, external-code binding, hierarchy, alias, equivalence, target-entity restriction ani catalog-aware/reference-integrity validácia embedded Classification.
- Nevznikla žiadna reálna CLS položka a Accepted architektúra zostala nezmenená.
- Celá Phase 0.2B.2 nie je dokončená. Nasleduje `Phase 0.2B.2.5-prep - Catalog-aware / Reference-integrity Integration Review`, ktorá nebola začatá.

## 0.2B.2.3 - 2026-09-24

Status: Implemented / Review

### Added

- `schemas/catalogs/property-catalog-entry.schema.json` pre samostatný Knowledge Catalog Entry Aggregate Root s centrálnym PRP ID, common metadata, povinným významovým opisom, riadenými value types, presným UNT allow-listom, voliteľným CND allow-listom a provenance.
- Registrácia `propertyCatalogEntry` a `propertyCatalogEntries` v schema indexe.
- 11 platných a 44 neplatných fiktívnych fixtures a 16 unittest testov pre Property Catalog v1.

### Changed

- CDR-0011 zvýšený na Revision 1 a doplnený o skutočný implementačný, validačný a testovací výsledok.
- Existujúca validačná kompozícia aplikuje lifecycle/source pravidlo na Property Catalog Entry priamo aj cez schema index.
- Dokumentácia schém, testov, validátora a roadmap opisuje Knowledge Catalog rolu, PRP identitu a value-type/unit/condition policy.

### Deferred / Not Added

- Nevznikla catalog-aware validácia PropertyRecord alebo Observation, reference-integrity resolver, canonical unit, required Conditions, multiplicita, MeasurementQuality policy, classification väzba, alias, equivalence, quantity-kind, dimension ani conversion model.
- Nevznikla žiadna reálna PRP položka ani Classification Catalog.
- Celá Phase 0.2B.2 nie je dokončená. Nasleduje `Phase 0.2B.2.4-prep - Classification Catalog Pre-design Review`, ktorá nebola začatá.

## 0.2B.2.2 - 2026-09-24

Status: Implemented / Review

### Added

- `schemas/catalogs/condition-type-catalog-entry.schema.json` pre samostatný Knowledge Catalog Entry Aggregate Root s centrálnym CND ID, common metadata, riadenými hodnotovými formami, podmienenou reference-prefix policy a provenance.
- Registrácia `conditionTypeCatalogEntry` a `conditionTypeCatalogEntries` v schema indexe.
- 8 platných a 38 neplatných fiktívnych fixtures a 15 unittest testov pre Condition Type Catalog v1.

### Changed

- CDR-0010 zvýšený na Revision 1 a doplnený o skutočný implementačný, validačný a testovací výsledok.
- Existujúca validačná kompozícia aplikuje lifecycle/source pravidlo na Condition Type Catalog Entry priamo aj cez schema index.
- Dokumentácia schém, testov, validátora a roadmap opisuje Knowledge Catalog rolu, CND identitu, value-form/reference policy a hranicu voči Property Catalogu.

### Deferred / Not Added

- Nevznikla catalog-aware validácia Condition, reference-integrity resolver, evaluation-mode policy, unit restriction, quantity-kind, dimension, multiplicity, logický výraz ani rule engine.
- Nevznikla žiadna reálna CND položka, Property Catalog ani Classification Catalog.
- Celá Phase 0.2B.2 nie je dokončená. Nasleduje `Phase 0.2B.2.3-prep - Property Catalog Pre-design Review`, ktorá nebola začatá.

## 0.2B.2.1 - 2026-09-10

Status: Implemented / Review

### Added

- `schemas/catalogs/unit-catalog-entry.schema.json` pre samostatný Unit Catalog Entry Aggregate Root s centrálnym UNT ID, common metadata, name, symbol, provenance a voliteľnými replacement referenciami.
- Registrácia `unitCatalogEntry` a `unitCatalogEntries` v schema indexe.
- 8 platných a 31 neplatných fiktívnych fixtures a 15 unittest testov pre Unit Catalog v1.

### Changed

- CDR-0009 zvýšený na Revision 1 a doplnený o skutočný implementačný, validačný a testovací výsledok.
- Existujúca validačná kompozícia aplikuje lifecycle/source pravidlo na Unit Catalog Entry priamo aj cez schema index.
- Dokumentácia schém, testov, validátora a roadmap opisuje identitu, lifecycle, symbolovú neunikátnosť, provenance a replacement hranice.

### Deferred / Not Added

- Nevznikol quantity-kind, dimension, unit-system, alias, equivalence ani conversion model alebo engine.
- Nevznikla žiadna reálna jednotka ani autoritatívna Unit Catalog populácia.
- Celá Phase 0.2B.2 nie je dokončená. Nasleduje Phase 0.2B.2.2 - Condition Type Catalog, ktorá nebola začatá.

## 0.2B.1-close.1 - 2026-09-09

Status: Completed

### Changed

- Testovacia bootstrap kontrola teraz pri chýbajúcom `jsonschema` alebo `referencing` zlyhá s nenulovým návratovým kódom a jasným inštalačným postupom namiesto výsledku `OK` so všetkými testami preskočenými.
- Odstránená duplicitná ručná regex kontrola `sourceReferenceId`; formát kontroluje centrálna JSON Schema a kategória `reference_integrity` zostáva vyhradená pre skutočnú existenciu, stav a kompatibilitu referencie.
- `BACKLOG.md` je zosúladený s dokončenými siedmimi Knowledge Core kontraktmi a obsahuje konkrétne pokračovanie pre 0.2B.2.
- CDR-0008 Revision 1 uzatvára blokery KCI-0001, KCI-0002 a KCI-0004; opravuje sa aj zastaraný popis validačného runtime v dokumentácii.

### Validated

- Kompletných 122 unittest testov prešlo; simulácie chýbajúceho `jsonschema` aj `referencing` skončili nenulovo.
- Phase 0.2B.1 je `COMPLETE`. Nasleduje Phase 0.2B.2 - Knowledge Catalogs, ktorá nebola začatá.
- Schémy, katalógy, Accepted RFC a ADR sa v korektívnom uzatvorení nemenili.

## 0.2B.1.7 - 2026-09-08

Status: Implemented / Review

### Added

- `schemas/knowledge-core/observation.schema.json` pre first-class Property Measurement Observation Aggregate Root s jedným subjektom a jedným Quantity alebo ValueRange výsledkom.
- Centrálny OBS formát, Observation discovery v schema indexe, 10 platných a 45 neplatných fixtures.
- 15 unittest testov pre identitu, subject rodiny, GLOBAL/JOB scope, typed result, vnorené pravidlá, zdroje a indexovú kompozíciu.

### Changed

- CDR-0007 Revision 2 zaznamenáva implementačný výsledok; verdict zostáva `READY FOR IMPLEMENTATION` a Status Review.
- Validačná kompozícia rekurzívne používa existujúce ValueRange a MeasurementQuality pravidlá a existujúcu source lifecycle kontrolu.
- Dokumentácia schém, testov, validátora a roadmap opisuje úzky profil a deferred hranice.

### Deferred / Not Added

- Nevznikol PropertyRecord embedding, arbitrary payload, generic ObservationResult, nečíselný výsledok, PROJECT/EXPERIMENT binding, actor, attachment, evidence verification ani correction model.
- Referenčná existencia subject/JOB/PRP, katalógová kompatibilita, persistence immutability a Decision workflow zostávajú aplikačné alebo budúce pravidlá.
- Phase 0.2B.2 ani 0.2C nezačala; nevznikol nový RFC, ADR, katalóg, databáza, API ani UI.

## 0.2B.1.6 - 2026-09-08

Status: Implemented / Review

### Added

- `schemas/knowledge-core/property-record.schema.json` pre embedded claim-like Value Object s povinným `propertyId`, `valueType`, `verificationStatus`, `sourceLinks` a presne jednou vetvou `quantity` alebo `valueRange`.
- Centrálny PRP formát a discovery PropertyRecord v schema indexe.
- 10 platných a 40 neplatných fiktívnych fixtures a 13 unittest testov pre štruktúru, `$ref`, discriminator, odmietnuté polia, vnorené aplikačné pravidlá a regresie.

### Changed

- CDR-0006 Revision 1 zaznamenáva finálny implementačný výsledok; Status zostáva Review a verdikt `READY WITH CONDITIONS` je zachovaný.
- Validačná orchestrácia rekurzívne aplikuje existujúce ValueRange a MeasurementQuality pravidlá aj vo vnorených kontraktoch bez duplikácie ich implementácie.
- Dokumentácia schém, testov a validátora opisuje claim boundary, zdroje, verifikáciu a odložené katalógové kontroly.

### Deferred / Not Added

- Do 0.2B.2 zostáva existencia a stav PRP, povolený valueType, kompatibilita jednotiek a dimenzií, povinné podmienky, doménové rozsahy a property classification.
- Kontextová povinnosť neprázdnych `sourceLinks` a Decision workflow zostávajú odložené; samostatný kontrakt nepredstiera lifecycle rodiča.
- Nevznikol Property Catalog, Observation, Decision, reálne PRP položky, nové RFC, ADR ani governance dokumenty.
- Dokončený je iba rozsah 0.2B.1.6; Phase 0.2B.2 nezačala.

## 0.2B.1.5 - 2026-09-07

Status: Implemented / Review

### Added

- `schemas/knowledge-core/classification.schema.json` pre embedded reference Value Object s povinným `classificationId` a štrukturálne nepovinnými `sourceLinks` cez existujúci SourceLink `$ref`.
- Centrálny CLS formát a discovery v schema indexe.
- 4 platné a 26 neplatných fiktívnych fixtures; 12 nových unittest testov vrátane presných príčin a ciest chýb, multiplicity SourceLink a regresnej kontroly indexu.
- Konkrétna backlog úloha pre katalógové vynucovanie pôvodu a povinnosti sourceLinks v `0.2B.2`.

### Changed

- CDR-0005 Revision 1 dopĺňa finálny implementačný výsledok; Status zostáva Review.
- Dokumentácia schém a testov opisuje význam CLS, zdrojové pravidlá a limity validácie.
- Namiesto pre-design odporúčania neprázdneho sourceLinks sa zachováva existujúca EOS multiplicita: prázdne pole je štrukturálne platné a unikátnosť sa nevyžaduje. Ide o explicitné implementačné spresnenie podľa zadania, nie zrušenie zdrojovej povinnosti.

### Deferred / Not Added

- Povinnosť sourceLinks pre externé klasifikácie podľa RFC-0001 §4.6 zostáva platná; kontrola katalógového pôvodu, existencie, aktívneho stavu, kompatibility a hierarchie je odložená do `0.2B.2`.
- Validačný kód, závislosti a predchádzajúce Knowledge Core kontrakty sa nemenili.
- Nevznikol Classification Catalog, reálne CLS položky, nové RFC, ADR ani governance zmeny.
- Dokončený je iba implementačný rozsah `0.2B.1.5`; celý `0.2B.1` zostáva rozpracovaný a `0.2B.2` nezačala.

## 0.2B.1.4 - 2026-08-01

Status: Review

### Added

- `CDR-0004_Condition_Contract.md` ako contract review dokument pre štvrtý Knowledge Core Contract.
- `schemas/knowledge-core/condition.schema.json` pre value object `Condition`.
- Centrálny identifikátor `CND-xxxxxx` v `schemas/common/identifiers.schema.json`.
- Discovery záznam pre `Condition` v `schemas/index.schema.json`.
- Platné a neplatné fixture záznamy pre `Condition`.
- `unittest` pokrytie pre `CND` identifikátor, `evaluationMode`, presne jednu hodnotovú formu, vnorené `Quantity`/`ValueRange` `$ref`, notes-only rozhodnutie, zákaz metadata/source/verification polí a regresie `Quantity`/`ValueRange`/`MeasurementQuality`.

### Changed

- Dokumentácia schém, testov a skriptov opisuje počiatočný scope `Condition`, rozdiel medzi kontextovou podmienkou a výrobnou toleranciou, schema-only validáciu a odložené aplikačné pravidlá.

### Not Added

- Nevznikol Condition Type Catalog, Classification, PropertyRecord ani Observation kontrakt.
- Nevznikol tolerance schema, MeasurementMethod, Instrument, Unit Catalog ani Property Catalog.
- Nevznikli konkrétne strojárske hodnoty, reálne jednotky, konverzné faktory, kalkulačky, API, databázový server ani UI.
- Nevznikol nový ADR ani RFC.

## 0.2B.1.3 - 2026-08-01

Status: Review

### Added

- `CDR-0003_MeasurementQuality_Contract.md` ako contract review dokument pre tretí Knowledge Core Contract.
- `schemas/knowledge-core/measurement-quality.schema.json` pre value object `MeasurementQuality`.
- Discovery záznam pre `MeasurementQuality` v `schemas/index.schema.json`.
- Platné a neplatné fixture záznamy pre `MeasurementQuality`.
- `unittest` pokrytie pre vnorený `Quantity` `$ref`, notes-only rozhodnutie, `confidenceLevel`, aplikačné pravidlá pre neistotu a rozlíšenie, zákaz tolerancií a regresie `Quantity`/`ValueRange`.

### Changed

- EOS aplikačná validačná vrstva doplnená o pravidlá `MeasurementQuality`: `uncertainty.value >= 0` a `resolution.value > 0`.
- Dokumentácia schém, testov a skriptov opisuje počiatočný scope `MeasurementQuality`, rozdiel voči tolerancii, confidenceLevel reprezentáciu a odložené koncepty.

### Not Added

- Nevznikol tolerance, requirement, Condition, Classification, PropertyRecord ani Observation kontrakt.
- Nevznikol MeasurementMethod, Instrument, CalibrationRecord, Unit Catalog ani Property Catalog.
- Nevznikli konkrétne strojárske hodnoty, reálne jednotky, konverzné faktory, kalkulačky, API, databázový server ani UI.
- Nevznikol nový ADR ani RFC.

## 0.2B.1.3-prep - 2026-08-01

Status: Completed / Approved

### Changed

- RFC-0001 zvýšené na Revision 4 a cez zaznamenaný `Accepted -> Review -> Accepted` lifecycle opravená hranica `MeasurementQuality`.
- RFC-0003 zvýšené na Revision 3 a zosúladené so slovníkovým významom `MeasurementQuality`.
- Výrobná, konštrukčná, rozmerová, geometrická a akceptačná tolerancia odstránená z `MeasurementQuality`.
- `MeasurementQuality` ponechané pre metrologické charakteristiky ako neistota merania, rozlíšenie, deklarovaná chybová charakteristika meracieho systému, repeatability, reproducibility a confidence informácia.
- Budúci requirement/tolerance model explicitne odložený do backlogu.
- Implementácia `MeasurementQuality` zostáva ďalším kontraktom po tejto korekcii.

### Not Added

- Nevznikla žiadna JSON schéma.
- Nevznikol tolerance, requirement, MeasurementQuality, Condition, Classification, PropertyRecord ani Observation kontrakt.
- Nevznikol nový ADR ani RFC.

## 0.2B.1.2 - 2026-08-01

Status: Review

### Added

- `CDR-0002_ValueRange_Contract.md` ako contract review dokument pre druhý Knowledge Core Contract.
- `schemas/knowledge-core/value-range.schema.json` pre value object `ValueRange`.
- Discovery záznam pre `ValueRange` v `schemas/index.schema.json`.
- Platné a neplatné fixture záznamy pre `ValueRange`.
- `unittest` pokrytie pre štrukturálne pravidlá, aplikačné pravidlá, centrálny `UNT` `$ref`, schema index a regresiu `Quantity`.

### Changed

- EOS aplikačná validačná vrstva doplnená o pravidlá `ValueRange`: obrátené hranice a inkluzivita bez príslušnej hranice.
- Dokumentácia schém, testov a skriptov opisuje `ValueRange`, jeho vzťah ku `Quantity`, štrukturálnu a aplikačnú validáciu a sémantickú predvolenú inkluzivitu.

### Not Added

- Nevznikol Unit Catalog ani konkrétne jednotky.
- Nevznikli `MeasurementQuality`, `Condition`, `Classification`, `PropertyRecord` ani `Observation`.
- Nevznikli konkrétne strojárske hodnoty, konverzné faktory, kalkulačky, API, databázový server ani UI.
- Nevznikol nový ADR ani RFC.

## 0.2B.1.1 - 2026-08-01

Status: Review

### Added

- `CDR-0001_Quantity_Contract.md` ako prvý contract review dokument pre Knowledge Core Contract.
- `schemas/knowledge-core/quantity.schema.json` pre value object `Quantity`.
- Centrálny identifikátor `UNT-xxxxxx` v `schemas/common/identifiers.schema.json`.
- Discovery záznam pre `Quantity` v `schemas/index.schema.json`.
- Platné a neplatné fixture záznamy pre `Quantity`.
- `unittest` pokrytie pre validáciu `Quantity`, centrálny `UNT` `$ref`, viac chýb naraz, presné cesty k poliam a zákaz entity metadát vo value objecte.

### Changed

- Validačná vrstva genericky odmieta nefinite numerické hodnoty `NaN` a `Infinity`.
- Mapovanie `additionalProperties` chýb teraz ukazuje konkrétne neočakávané pole.
- Dokumentácia schém, testov a skriptov opisuje kontrakt `Quantity` a jeho limity.

### Not Added

- Nevznikol Unit Catalog ani konkrétne jednotky.
- Nevznikli `ValueRange`, `MeasurementQuality`, `Condition`, `PropertyRecord` ani `Observation`.
- Nevznikli konkrétne strojárske hodnoty, konverzné faktory, kalkulačky, API, databázový server ani UI.
- Nevznikol nový ADR ani RFC.

Všetky významné zmeny projektu EOS sa zaznamenávajú v tomto súbore.

## 0.2B.0 - 2026-08-01

Status: Completed / Approved

### Added

- Architecture Phase Complete záznam pre uzavretie architektonickej fázy.
- Architecture Freeze pravidlo: nové veľké architektonické dokumenty nevznikajú bez nového architektonického problému.

### Changed

- `EOS-003` doplnený o prefix governance pre `RFC`, `OBS`, `PRP`, `UNT`, `CLS`, `CND`, `DEC`, `REL` a `EVT`.
- `DEC-xxxxxx` označený ako `Candidate`.
- `REL-xxxxxx` a `EVT-xxxxxx` označené ako `Deferred`.
- RFC-0001, RFC-0002 a RFC-0003 prijaté ako `Accepted`.
- `EOS-009` aktualizovaný na closure stav po splnení governance podmienok.
- `EOS-010` aktualizovaný na Architecture Readiness Verdict `READY`.
- `ROADMAP.md` a `BACKLOG.md` nastavené na ďalší míľnik `Phase 0.2B.1 - Knowledge Core Contracts`.

### Not Added

- Nevznikli nové JSON schémy.
- Nevznikli nové ADR.
- Nevznikli nové RFC.
- Nebola začatá implementácia Knowledge Core Contracts.
- Nebol pridaný API, databázový server, calculation engine ani UI.

## 0.2A.2 - 2026-07-14

Status: Completed / Approved

### Added

- Minimalistický `pyproject.toml` s riadenou závislosťou `jsonschema>=4.18.0`.
- Jednotný validačný chybový model s kategóriami `json_syntax`, `schema_definition`, `schema_validation`, `application_validation` a `reference_integrity`.
- Testy pripravené pre `allOf`, `oneOf`, `if/then/else`, `uniqueItems`, `maximum`, format checkery a cross-file `$ref`.

### Changed

- ADR-0013 zmenené zo `Proposed` na `Accepted`.
- Štrukturálna JSON Schema validácia migrovaná na `jsonschema.validators.Draft202012Validator`.
- Interná validačná vrstva ponechaná pre EOS aplikačné pravidlá.
- EOS-006 a EOS-007 aktualizované po integrácii štandardného validátora.
- Dokumentácia doplnená o postup vytvorenia virtuálneho prostredia, inštalácie projektu a spustenia `unittest`.
- `pyproject.toml` doplnený o explicitné package discovery pre `scripts*`, aby editable inštalácia nezahŕňala dokumentačné a dátové priečinky ako Python packages.
- Regresne opravené mapovanie `required` chýb na konkrétne pole a explicitné format checkery pre `date`, `date-time` a `uri`.

### Not Added

- Nebol pridaný `pytest`.
- Nebola začatá fáza 0.2B.
- Neboli pridané nové technické entity ani strojárske dáta.

## 0.2A.1 - 2026-07-14

Status: Draft

### Added

- `EOS-007_Validation_Capability_Matrix.md`.
- `ADR-0013_Use_a_standards_compliant_JSON_Schema_validator.md` so statusom `Proposed`.
- Auditné testy pre lokálne `$ref`, nepodporované schema keywordy, viac chýb a presné cesty k poliam.

### Changed

- Validačná vrstva teraz fail-closed hlási nepodporované alebo neznáme JSON Schema kľúčové slová.
- Dokumentácia validácie jasne uvádza, že aktuálny validátor nie je plná implementácia JSON Schema Draft 2020-12.

### Not Added

- Nebola pridaná externá validačná závislosť.
- Nebola začatá fáza 0.2B.

## 0.2A.0 - 2026-07-13

Status: Draft

### Added

- Modulárne JSON Schema kontrakty pre spoločné metadáta, identifikátory, `SourceLink`, `SourceReference`, `NormReference` a `DocumentRecord`.
- Centrálny schema index `schemas/index.schema.json`.
- Kompatibilitný vstup `schemas/core_entities.schema.json`.
- Minimálna Python validačná vrstva v `scripts/validation/`.
- Netechnické testovacie fixtures a `unittest` testy.
- Governance dokument `EOS-006_Data_Validation_Standard.md`.
- ADR-0009 až ADR-0012.

### Not Added

- Neboli pridané materiálové, technologické, strojové, nástrojové, dodávateľské ani zákazkové entity.
- Neboli pridané kalkulačky, UI, databázový server ani konkrétne strojárske dáta.

## 0.1.1 - 2026-07-13

Status: Completed / Approved

### Changed

- Normalizovaný `EOS-000` do slovenčiny s plnou diakritikou bez zmeny významu.
- Zvýšená revízia governance dokumentov `EOS-001` až `EOS-005` na `Revision 1` a doplnená `Change History`.
- Oddelený governance pôvod dokumentu od technickej zdrojovej klasifikácie `N`, `L`, `P`, `V`.
- Rozlíšené interné technické štandardy `STD-xxx` a externé normatívne referencie `NRM-xxxx`.
- Potvrdený `SourceReference` ako samostatná autoritatívna entita.
- Zavedený koncept `SourceLink` pre väzbu technického tvrdenia na zdroj.
- Spresnené spoločné metadáta entít: `schemaVersion`, `recordVersion`, `revision`, `sourceLinks` a `changeSummary`.
- Spresnené pravidlo, že `sourceLinks` môže byť prázdne v stave `Draft`, ale pri `Review` alebo `Approved` musí pokrývať overiteľné technické, výrobné, dodávateľské alebo obchodné tvrdenia.
- Spresnené oddelenie verzie riadeného dokumentu od verzie registračného záznamu `DocumentRecord`.
- Doplnené hierarchické ID pre entity vlastnené zákazkou.

### Added

- `ADR-0005` až `ADR-0008`.

### Not Added

- Neboli pridané detailné technické schémy jednotlivých entít.
- Neboli pridané kalkulačky, UI, databázový server ani konkrétne strojárske dáta.

## 0.1.0 - 2026-07-13

### Added

- Založená základná štruktúra repozitára.
- Pridaný manifest `EOS-000`.
- Pridané governance dokumenty `EOS-001` až `EOS-005`.
- Pridané prvé architektonické rozhodnutia `ADR-0001` až `ADR-0004`.
- Pridané pravidlá práce v `AGENTS.md`.

### Not Added

- Neboli pridané kalkulačky.
- Nebolo pridané používateľské rozhranie.
- Neboli pridané konkrétne strojárske hodnoty.
