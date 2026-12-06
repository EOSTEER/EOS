# Otázky: spoločný dotazník pre Marca

**Prečo:** Otázky pre Marca boli v siedmich dotazníkoch a niektoré sa opakovali. Tu sú všetky na jednom mieste, každá iba raz. Podľa odpovedí sa doplnia rozhodnutia (ADR-0024 až ADR-0037), metodika MET-001, stránka Parametre a poradie práce v `ROADMAP.md`.
**Od:** agent (Claude) pre Robina · **Pre:** Marco · **Čo sa s odpoveďami stane:** agent ich roztriedi do príslušných ADR a metodík a pošle Robinovi správu na nástenke; nič z nich sám neimplementuje
**Dátum:** 2026-12-06

## Súvislosti

EOS dnes vie založiť zákazku, prečítať výkres cez Claude, skontrolovať rozpisku, navrhnúť kalkuláciu so vzorcami so zdrojom a ukázať ju na potvrdenie. Má aj ponuky z Gmailu, objednávky, sklad, dodávateľov, laserovú kalkulačku a stránku Parametre. Väčšina hodnôt a pravidiel však stále čaká na tvoje rozhodnutie. Kým neodpovieš, EOS používa najopatrnejšie nastavenie a pri každej neistote sa pýta.

Tento dotazník nahrádza dotazníky z 2026-11-29 až 2026-12-06 (zoznam je na konci). Otázky o údajoch na serveri, AI a oprávneniach už zodpovedal Robino (`2026-12-06_udaje-ai-opravnenia_otazky.md`), nemusíš ich riešiť. Pre prehľad, čo z nich platí:

- ponuky a objednávky smú byť na serveri EOS celé,
- výkresy zákazníkov smú ísť do Claude, AI je pri novej zákazke zapnuté a pri dôvernej zákazke sa vypne prepínačom; zákazky „restricted“ nikdy,
- Claude smie vidieť rohovú pečiatku výkresu, meno a e-mail odosielateľa dopytu nikdy,
- Claude v paneli smie čítať ponuky a objednávky bez mien a kontaktov zákazníkov a smie navrhovať zmeny kalkulácie, ktoré potvrdíš ty,
- **hodnoty, vzorce a sadzby meníš a diely na výrobu schvaľuješ iba ty**,
- z kníh sa do EOS prepisujú iba hodnoty, ktoré naozaj používate, s odkazom na stranu.

Ak s niečím nesúhlasíš, napíš to na koniec do časti „Ešte niečo?“. Tie ostávajú v repozitári iba ako história. Odpovede, ktoré tam už sú (Robinove dočasné rozhodnutia), sú prenesené sem.

## Ako odpovedať

Nemusíš všetko naraz. **Otázky označené ★ sú najdôležitejšie** (12 otázok), bez nich sa ponuka z výkresu nepohne. Ostatné môžeš prejsť po častiach, kedykoľvek. Časť J (laser) preskoč, ak laser zatiaľ neriešite.

V priečinku EOS napíš Claudovi:

```text
Prejdime spolu dotazník docs/handoff/2026-12-06_spolocny-dotaznik_otazky.md. Najprv otázky s hviezdičkou, pýtaj sa ma po jednej.
```

Claude ti otázku vysvetlí, rozhoduješ ty. Odpoveď zapíše pod otázku (riadok `>`) až po tvojom „áno“. „Neviem“ alebo „nie som si istý“ je v poriadku, povedz to radšej, než otázku preskočiť. Môžeš odpovede napísať aj priamo do súboru.

**Mená zákazníkov a ceny nepíš a nehovor ich Claudovi.** Súbor ide do gitu. Konkrétne sadzby a ceny zadávaš priamo v EOS (Parametre, Laser → Sadzby a zdroje), nie sem.

### Pokyny pre Clauda

- Pýtaj sa po jednej otázke. Ak Marco nepovie inak, najprv ★ v poradí čísel, potom ostatné po častiach.
- Pri každej otázke povedz jednou vetou, čo dnes EOS robí, a ak to pomôže, kde to Marco v EOS nájde. Pojmy vysvetli bez programátorského žargónu (pri nepochopení `eos-vysvetli-inak`).
- Nevyberaj za Marca, neodporúčaj možnosť a neobhajuj existujúce časti EOS. „Neviem“ zapíš bez presviedčania.
- Čísla zapisuj iba tak, ako ich Marco povie, aj so zdrojom („z katalógu …“, „odhad“, „z výkazu“). Mená zákazníkov, ceny, sadzby a údaje zo zákaziek do súboru nezapisuj. Zo `intake/` smieš čítať iba rozbor pri otázke 71 (ADR-0019) a odpovede na ňu zapisuj tam, nie sem.
- Na konci ukáž Marcovi vyplnené odpovede, po súhlase ulož cez `eos-git-publish` a pošli správu pre Robina (`python -m scripts.status nova --autor agent --pre robino --typ info --tema "Spoločný dotazník: odpovede" --subor docs/handoff/2026-12-06_spolocny-dotaznik_otazky.md`). Nič z odpovedí neimplementuj.

## A. Na čo je EOS

### 1. ★ Ktorú jednu vec má EOS robiť lepšie, než ju robíš dnes?

- A: **cenová ponuka**: rýchlejšie a s menej chybami od výkresu po cenu
- B: **zákazka po objednávke**: prehľad o materiáli, operáciách, strojoch a termínoch
- C: **znalosti firmy**: materiály, stroje, postupy a dodávatelia na jednom mieste
- D: niečo iné, napíš čo

Vyber jednu ako hlavnú, ostatné môžeš zoradiť za ňou.

>

### 2. Na aký druh zákaziek sa má EOS zamerať najprv?

- A: zostavy podľa vašej šablóny, napríklad hydraulické valce
- B: diely a zvarence podľa výkresu zákazníka, napríklad F58 alebo Haken
- C: služby, napríklad pretesnenie alebo vyváženie
- D: laserové diely
- E: iné

Napíš aj, ktorý druh je u vás najčastejší.

>

### 3. Ktoré časti EOS potrebuješ?

Pri každej napíš A (teraz), B (možno neskôr) alebo C (nepotrebujem).

| Časť EOS | Čo robí | A / B / C |
| --- | --- | --- |
| Zákazky a podklady | založenie zákazky, výkresy, náhľad PDF | |
| Čítanie výkresu cez Claude | rozpiska, polotovary, kóty, kontrola, návrh kalkulácie | |
| Kalkulácia | operácie, časy, materiál, nákup, cena | |
| Parametre | hodnoty a vzorce so zdrojom, ktoré meníš ty | |
| Ponuky z Gmailu | dopyt → ponuka → koncept odpovede | |
| Ponuka v PDF / Exceli | dokument pre zákazníka | |
| Objednávky | prijatá ponuka → materiál, operácie, stroje | |
| Sklad | čo je na sklade | |
| Dodávatelia a hľadanie cien | zoznam dodávateľov, Claude hľadá ceny na webe | |
| Knowledge base a znalostný model | hodnoty z praxe, materiály, stroje, procesy | |
| Laser | kalkulačka laseru, diely, výrobný balík | |
| Claude v paneli | otázky a pomoc s textom, dodávateľmi, skladom | |
| Stav (nástenka) | správy medzi tebou, Robinom a agentom | |

>

### 4. ★ Čo musí EOS vedieť, aby si prestal používať Excel na kalkuláciu a ponuky?

Napíš veci, bez ktorých to nejde. Napríklad „rovnaký výsledok ako môj Excel“, „vytlačiť ponuku“, „rýchlejšie zadávanie operácií“.

>

### 5. Pokračovať v znalostnom modeli (materiál, dodávateľ, proces, stroj, diel) teraz, alebo až keď ho bude potrebovať kalkulácia?

- A: pokračovať teraz
- B: pozastaviť a rozširovať iba vtedy, keď ho potrebuje kalkulácia alebo ponuka (ušetrí najviac práce, nič sa nestratí)
- C: neviem

>

### 6. Je EOS iba pre vašu dielňu, alebo ho raz chcete ponúkať aj iným firmám?

- A: iba pre nás (jednoduchšie, nastavené na vašu prax)
- B: neskôr aj pre iné firmy (treba od začiatku myslieť na oddelenie údajov, väčšia práca)
- C: neviem

>

### 7. Kto bude EOS používať a na čo?

Pri každom napíš, čo by robil. Kto ho používať nebude, vynechaj: ty, technológ / kalkulant, obchodník, majster / dielňa, nákup / sklad, účtovníctvo, niekto iný.

>

## B. Čítanie výkresu

### 8. ★ Platia tieto skratky polotovarov z rozpisky?

Pri prvom čítaní výkresu F58 sa AI pýtala, čo znamená „TRKR“.

- PL = plech (hrúbka × šírka × dĺžka)
- KR = kruhová tyč (priemer × dĺžka)
- TRKR = trubka kruhová (vonkajší priemer × hrúbka steny – dĺžka)
- TROBD = trubka obdĺžniková, jakel (výška × šírka × stena – dĺžka)

Napíš, či platia, a doplň ďalšie, ktoré používate alebo dostávate od zákazníkov (aj nemecké, napr. Bl., Rd., Rohr).

>

### 9. ★ Je číslo v krúžku pri pečiatke („3ks“) vždy celkový počet kusov dielu na zákazku?

Pri F58 je pri KOTVA „3ks“, pri ROHOVÁ MATICA „7ks“. EOS ním teraz násobí kusy z rozpisky.

- A: áno, vždy celkový počet na zákazku
- B: počet na jednu zostavu vyššej úrovne
- C: iné

>

### 10. ★ Prídavok na polotovar: platí to, čo napíše konštruktér do rozpisky, a čo keď tam nie je?

Pri skúške mali niektoré diely v rozpiske polotovar väčší než hotový rozmer (napr. PL 65×80×340 pre hotový diel 60×76×333). Robino dočasne rozhodol: vždy sa pýtať Marca.

- A: rozpiska platí; keď prídavok chýba, EOS sa opýta
- B: rozpiska platí; keď chýba, použiť pravidlo (napíš pravidlo **aj zdroj**: prax dielne, norma, dodávateľ)
- C: vždy sa pýtať, aj keď je v rozpiske

>

### 11. Čo má EOS urobiť, keď výkres odkazuje na CAD model pre chýbajúce kóty a model v zákazke nie je?

- A: zastaviť návrh a vypýtať model od zákazníka
- B: pokračovať s tým, čo je na výkrese, a chýbajúce kóty označiť ako otázku

>

### 12. Čo na výkrese najčastejšie rozhoduje o čase, a na prvý pohľad to nevidno?

Napríklad tesné tolerancie, drsnosť, tepelné spracovanie, materiál, dĺžka vŕtania. Pomôže to Claudovi vedieť, na čo sa pozerať.

>

## C. Materiál a hmotnosť

### 13. ★ Akú hustotu ocele má EOS používať pri hmotnosti polotovaru?

Vaša šablóna počíta s 8 kg/dm³, normy pre plechy a profily so 7,85 kg/dm³.

- A: 7,85 podľa noriem (hmotnosť vyjde asi o 2 % nižšia než doteraz)
- B: 8 ako v šablóne (napíš prečo: rezerva, opal, zvyk…; zapíše sa ako prax firmy)
- C: 7,85 a rezerva zvlášť ako percento so zdrojom

>

### 14. Odkiaľ brať hmotnosť jaklov a profilov?

Jednoduchý vzorec bez zaoblených rohov hmotnosť nadhodnocuje.

- A: z tabuľky normy (EN 10210-2 za tepla, EN 10219-2 za studena)
- B: z katalógu dodávateľa, od ktorého kupujete (napíš ktorého)
- C: zjednodušený vzorec stačí

>

### 15. Kupujete jakle (TROBD) zvyčajne za tepla, alebo za studena?

Na výkresoch to nebýva. Od toho závisí tabuľka v otázke 23.

>

### 16. Je prirážka na odpad materiálu rovnaká pre všetko, alebo iná pre plech, tyč a rúru?

Ak iná, napíš percentá a odkiaľ sú.

>

### 17. Kupuje sa tyč a rúra v celých dĺžkach (napr. 6 m) a počítajú sa zvyšky do ceny?

>

### 18. ★ Odkiaľ brať cenu materiálu za kg (plech, jakle, tyče, rúry) a má sa ukladať s dátumom a dodávateľom?

V šablóne cena plechu ani jaklu nie je. Tá istá guľatina má v dvoch kalkuláciách rôznu cenu.

- A: cenník alebo posledná faktúra dodávateľa, uložená s dátumom a dodávateľom v EOS (napíš ktorého dodávateľa)
- B: priemer z posledných nákupov
- C: zakaždým dopyt pri zákazke, cena ostane iba v kalkulácii

>

### 19. Ako často sa majú ceny materiálu aktualizovať a kto to robí?

>

### 20. Ako zaradiť cenu, ktorú Claude nájde na webe dodávateľa?

Každá hodnota v EOS má zdroj: N (norma), L (literatúra, katalóg), P (prax firmy), V (vlastné meranie).

- A: P s dátumom zistenia
- B: nová trieda „W“ (web, orientačná)
- C: nezaraďovať, iba ako pomôcka pri dopyte u dodávateľa

>

## D. Časy a sadzby

### 21. ★ Pre ktoré operácie má EOS počítať čas najskôr?

Zoraď od najdôležitejšej: rezanie, sústruženie, frézovanie, vŕtanie, brúsenie, zváranie, ohýbanie plechu, pálenie / laser, honovanie, montáž, iné. Začne sa tam, kde je najviac zákaziek alebo kde strácaš najviac času.

>

### 22. ★ Odkiaľ sú vzorce časov v šablóne (napr. rezanie 1 + 0,1·D, sústruženie 15 + 1,1·D)?

- A: vlastná skúsenosť dielne (kto ich nastavil, približne kedy)
- B: z knihy alebo normatívov (napíš názov)
- C: neviem

>

### 23. Smie ich EOS používať ako „prax firmy“ a na aké diely platia?

Napíš rozsah, napríklad priemery, materiály alebo stroje. Bez rozsahu ich EOS použije iba ako návrh s upozornením.

>

### 24. Podľa čoho brať reznú rýchlosť a posuv, ak sa má strojný čas počítať?

Strojný čas = dráha / (otáčky × posuv) podľa učebníc obrábania (Kocman, Prokop) a voľnej príručky Sandvik Coromant. Reznú rýchlosť a posuv dáva katalóg nástrojov.

- A: katalóg výrobcu nástrojov, ktoré používate (napíš ktorého: Sandvik, Pramet, Iscar…)
- B: Strojnické tabulky alebo iná kniha (napíš ktorá)
- C: zatiaľ nepočítať, ostať pri vzorcoch zo šablóny

>

### 25. Ako dnes odhadujete čas zvárania?

- A: podľa dĺžky a veľkosti zvaru (napíš ako)
- B: odhadom podľa skúsenosti
- C: iné

>

### 26. Aký drôt alebo elektródy používate pri zváraní (výrobca, typ, priemer)?

Čas zvárania sa dá počítať z hmotnosti zvaru a výkonu odtavenia (kg za hodinu, uvádza výrobca drôtu) podľa postupu britského inštitútu TWI. K tomu treba ešte podiel času, keď zvárač naozaj zvára.

>

### 27. ★ Ktorá sadzba práce platí kedy?

V šablóne je viac sadzieb (Nesortovaný, Prípravky, „doporučený predaj“). Napíš, pre ktoré práce platí ktorá a odkiaľ sú čísla (kalkulácia nákladov, rozhodnutie vedenia…). Samotné sumy zadaj v EOS na stránke Parametre, nie sem.

>

### 28. Aká presnosť odhadu času by ti stačila, aby ti návrh šetril čas?

Napríklad „čas na kus ± 20 % pri sústružení“. „Neviem“ je v poriadku, zistíme to na skúške.

>

### 29. Ktoré stroje máte a aké majú limity?

Napríklad najväčší priemer na píle, najväčšia hrúbka pri pálení, dĺžka na sústruhu. Podľa toho EOS navrhne stroj pre operáciu.

>

### 30. Ktoré operácie idú vždy do kooperácie?

Napríklad nitridácia, farbenie, pálenie plechu.

>

### 31. Ako prepočítať kalkuláciu skopírovanú z podobnej zákazky s iným množstvom?

Dnes EOS prepočíta kusy a kg pomerom množstiev, časy na kus nechá a upozorní „over podľa výkresov“. Čas nastavenia stroja je v šablóne rozpočítaný do času na kus.

- A: nechať pomer a upozornenie (dnešný stav)
- B: neprepočítavať nič, kusy upravíš ručne
- C: oddeliť čas nastavenia od času na kus (väčšia práca)

>

## E. Skutočné časy a staré zákazky

### 32. ★ Máte niekde skutočné časy zo zákaziek, a chceš ich po dokončení zákazky zapisovať do EOS?

Žiadna zákazka v EOS nemá skutočné časy z dielne. Bez nich sa nedá overiť, či vzorce a kalkulácia sedia. V kalkulácii je na to pripravený stĺpec „Skutočne min/ks“.

- A: áno, sú v … (výkaz, dochádzka na zákazku, ERP, papier), a do EOS ich bude zapisovať (kto?)
- B: nie sú, ale vieme ich začať zapisovať (kto?)
- C: zatiaľ nie

>

### 33. Môžeš dodať 10 až 20 hotových zákaziek s excelovou kalkuláciou, ideálne aj so skutočnými časmi?

Na nich vyskúšame čítanie výkresu, návrh materiálu aj časov skôr, než sa použijú naostro. Claude nebude vidieť, čo ste vtedy kúpili, a porovnáme to. Čísla zákaziek povedz Robinovi.

- A: áno, koľko a kedy
- B: áno, iba niektoré druhy (napíš ktoré)
- C: nie, lebo …

>

### 34. Čo s excelovou šablónou kalkulácie?

Kalkulácie vznikajú kopírovaním starých, preto v nich ostávajú zvyšky a rôzne sadzby.

- A: opravíš šablónu a Excel sa ešte nejaký čas používa popri EOS
- B: Excel prestaneš používať a kalkuluješ iba v EOS
- C: nechať ako je, EOS chyby pri importe ukáže

>

## F. Knihy, normy a katalógy

Vzorce sú v knihách a voľných príručkách, hodnoty do nich dávajú katalógy a vaša dielňa. EOS pri každom vzorci uvedie zdroj, a ak je to kniha, aj vydanie a stranu.

### 35. ★ Aké knihy, tabuľky alebo normatívy reálne používate? Máte Strojnické tabulky (Leinveber, Vávra, Albra) a ktoré vydanie?

Rok vydania je na prvej strane. Rôzne vydania majú iné strany a niekde iné hodnoty. Posledné vydanie, ktoré sme našli, je z roku 2021 (ISBN 978-80-7361-124-8). Kniha sa nedá legálne stiahnuť, iba kúpiť.

- A: máme, vydanie z roku …, ďalej používame …
- B: nemáme, treba kúpiť
- C: máme inú knihu tabuliek (napíš akú)

>

### 36. Máme kúpiť aj druhý diel (Řasa: Strojnické tabulky 2 – materiály, polotovary, technológie)?

- A: áno
- B: nie, stačí prvý diel
- C: neviem, najprv chcem vidieť obsah

>

### 37. Hodí sa vám nemecká kniha Tabellenbuch Metall?

Časť výkresov je nemecká. Kniha používa normy DIN a nemecké názvy.

- A: áno
- B: nie
- C: neviem

>

### 38. Kto vo firme bude knihy a normy „vlastniť“ a kontrolovať hodnoty prepísané do EOS?

Kým hodnotu niekto neporovná s knihou, ostane v EOS ako „návrh“.

>

### 39. Máte prístup k normám STN / EN / DIN?

- A: predplatné (napíš kde)
- B: iba niektoré normy na papieri alebo v PDF (napíš ktoré)
- C: kupujeme jednotlivo, keď treba
- D: nemáme

>

### 40. Ktoré normy kúpiť ako prvé?

Vyber, doplň alebo škrtni:

- DIN 6935 + doplnok Beiblatt 1: rozvinutá dĺžka ohnutého plechu
- EN 10210-2: rozmery a hmotnosti jaklov za tepla
- EN 10219-2: rozmery a hmotnosti jaklov za studena
- EN ISO 13920: všeobecné tolerancie zváraných konštrukcií
- iná: …

>

### 41. Keď sa kniha a vaša prax líšia, čo má EOS ukázať ako predvolené?

- A: knihu (prax ako alternatíva)
- B: prax firmy (kniha ako alternatíva na porovnanie)
- C: obe vedľa seba a vyberám zakaždým

>

## G. Ponuka pre zákazníka (PDF a Excel)

### 42. Máš ponuku, ktorú už zákazníkom posielaš a ktorá sa ti páči?

Ak áno, priprav jednu bez mena zákazníka a cien (stačí aj fotka). EOS sa jej prispôsobí.

>

### 43. Má byť v ponuke DPH?

- A: iba ceny bez DPH
- B: bez DPH, DPH a spolu s DPH

>

### 44. Aké podmienky majú byť pod položkami?

Napríklad platnosť ponuky, splatnosť, dodacia podmienka (napr. EXW dielňa), záruka. Napíš texty, ktoré používaš, alebo „žiadne“.

>

### 45. Má byť pri položke aj cena za kus, alebo iba cena spolu?

- A: množstvo, cena za kus a spolu
- B: iba množstvo a spolu

>

### 46. Kto doplní údaje firmy (IČO, DIČ, banka, kontakt, logo) do EOS?

Ukladajú sa iba na serveri EOS, nie do gitu.

>

## H. Laser (preskoč, ak laser zatiaľ neriešite)

Stránka **Laser** z DXF spočíta dĺžku rezu, prepichy a plochu. Čas na kus = dĺžka rezu ÷ rýchlosť rezu + prepichy × čas prepichu + kontúry × presun + manipulácia. Cena = čas × sadzba stroja + plech + ohyby, celé × (1 + prirážka); za zákazku raz príprava, nastavenie ohraňovačky a doplatok do minima.

### 47. Sedí tento výpočet s tým, ako dnes počítate laser?

- A: áno
- B: áno, ale niečo chýba alebo prebýva (napr. plyn, odhrotovanie, rovnanie)
- C: počítame inak (opíš)

>

### 48. Ako počítať spotrebu plechu?

- A: obdĺžnik okolo dielu + medzera
- B: netto plocha × koeficient odpadu
- C: celé tabule (treba doplniť rozmery tabúľ)
- D: iné

>

### 49. Dávate zľavu za množstvo?

- A: nie, stačí, že sa príprava rozloží do viac kusov
- B: áno, pásma podľa počtu kusov (napíš pásma a odkiaľ sú)
- C: inak

>

### 50. Ako počítať ohyby?

Dnes: cena za ohyb × ohyby × kusy + jedno nastavenie ohraňovačky za zákazku.

- A: tak je to dobre
- B: cena ohybu závisí od dĺžky ohybu alebo hrúbky (napíš ako)
- C: iné

>

### 51. Na čo sa počíta prirážka?

- A: na všetko (laser, materiál, ohyby); príprava a minimum bez prirážky (dnešný stav)
- B: iba na prácu, materiál v nákupnej cene
- C: iná na materiál a iná na prácu

>

### 52. Počítate cenu s prirážkou, alebo s cieľovou maržou?

Prirážka 25 % z nákladu = marža 20 % z predajnej ceny.

- A: prirážka (dnes predvolené)
- B: cieľová marža
- C: podľa zákazníka alebo zákazky

>

### 53. Odkiaľ zoberiete rýchlosti rezu a časy prepichu?

- A: technologické tabuľky výrobcu stroja
- B: vlastné merania na stroji
- C: odhad technológa, neskôr overíme meraním
- D: z CAM programu (napíš ktorého)

>

### 54. Ktoré materiály a hrúbky má kalkulačka ponúkať?

Napr. „oceľ S235 1–20 mm, nerez 1–10 mm, hliník 1–8 mm“.

>

### 55. Ako označujete revízie dielu, keď ich zákazník nemá?

- A: prázdne („–“)
- B: „A“, „B“…
- C: dátumom alebo číslom dopytu
- D: inak

>

### 56. Čo z DXF sa nemá rezať a ako to rozlíšiť?

Dnes EOS preskočí texty a kóty, vrstvy nerozlišuje.

- A: podľa názvov vrstiev (napíš aké používate)
- B: podľa farieb čiar
- C: vždy čistiť v CAD pred nahratím
- D: iné

>

### 57. Ktoré diely sa smú schváliť na výrobu?

Dnes iba plochý diel bez chýb.

- A: tak je to dobre
- B: aj ohýbané diely, ak technológ potvrdí rozvin
- C: iné

>

### 58. Najmenšia diera alebo výrez, ktorý viete rezať

- A: stačí jedno číslo na profil materiálu
- B: podľa hrúbky (napíš pravidlo a zdroj)
- C: nekontrolovať

>

### 59. Príprava a minimum pri viacerých dieloch v zákazke

Dnes má každý diel vlastnú prípravu aj minimum.

- A: príprava aj minimum raz za zákazku
- B: príprava za každý diel, minimum za zákazku
- C: tak je to dobre

>

### 60. Ktorí dodávatelia laseru a aký formát od nás chcú?

EOS pripraví ZIP (DXF + zoznam dielov) a koncept e-mailu. Dodávateľov doplň aj v EOS → Dodávatelia.

>

### 61. Čo pripočítať k cene dodávateľa laseru?

Dnes: jeho cena × kusy + jednorazový poplatok + naše ohyby + prirážka + príprava + minimum.

- A: tak je to dobre
- B: aj dopravu alebo manipuláciu (napíš ako)
- C: iné

>

### 62. Ako sa majú dostať diely do CAM a späť skutočné časy?

- A: výrobný balík do priečinka, časy z CSV (napíš aký CAM a čo vie vypísať)
- B: zatiaľ netreba, stroj ešte nemáme
- C: iné

>

### 63. Majú skutočné časy z laseru meniť sadzby automaticky?

- A: nie, iba ukázať odchýlku (dnešný stav)
- B: navrhnúť novú rýchlosť rezu po N meraniach (napíš N)

>

### 64. Čo má pri laseri prísť ako ďalšie?

- A: súhrn výrobného balíka a ponuky v PDF
- B: zoznam dielov od zákazníka z Excelu / CSV
- C: kalkulačka na webe pre zákazníkov (samostatné rozhodnutie)
- D: nič, najprv vyskúšať na reálnych zákazkách

>

## I. Bežná práca a úspech

### 65. Opíš jednu bežnú zákazku od dopytu po odovzdanie.

Kroky v poradí: kto čo robí, v akom programe a koľko to zhruba trvá. Bez mena zákazníka.

>

### 66. Kde dnes strácaš najviac času alebo kde vznikajú chyby?

Jeden až tri konkrétne príklady.

>

### 67. S čím iným musí EOS spolupracovať?

Fakturácia, účtovníctvo, ERP, CAD, Excel, e-mail. Pri každom: vymieňať údaje, alebo stačí, že budú vedľa seba.

>

### 68. Na ktorej zákazke EOS prvýkrát použiješ naostro, od dopytu po ponuku?

Stačí číslo `JOB-…` alebo „najbližší nový dopyt“.

>

### 69. Čo budeš chcieť o 3 mesiace vedieť ukázať, aby si povedal, že EOS sa oplatil?

Ak vieš, napíš aj, ako by sa to dalo zmerať.

>

### 70. Čo by EOS urobilo horším než dnešný stav?

Napríklad veľa klikania, pomalé zadávanie, nedôvera k cene, potreba internetu v dielni.

>

### 71. Zodpovieš otázky z rozboru zákaziek (sadzba do ponúk, ložisko vo valci, cena púzdier, materiál rúry)?

Obsahujú ceny, preto sú mimo gitu (`intake/ROZBOR_2026-11-15.md`). Claude ich s tebou prejde a odpovede zapíše do rozboru, nie sem. Stačí napísať „áno, hneď“, „neskôr“ alebo „nie“.

>

## Ešte niečo?

Je niečo, na čo sme sa nespýtali, alebo niečo, čo v EOS je a prekáža ti? Napríklad kniha alebo pravidlo „od starého majstra“, ktoré by mal EOS poznať, alebo zákazník, ktorý zakazuje cloud.

>

## Odkiaľ otázky pochádzajú (pre Robina)

Pôvodné dotazníky ostávajú v `docs/handoff/` ako história. Čísla v zátvorke sú pôvodné čísla otázok. „R“ = otázka presunutá do dotazníka pre Robina (`2026-12-06_udaje-ai-opravnenia_otazky.md`).

| Pôvodný dotazník | Kam sa otázky presunuli |
| --- | --- |
| `2026-11-29_co-ma-eos-robit` (1–18) | 1, 2, 6, 7, 3, 4, 5, 65–67, 33, 32, 34, 18, 68–71 |
| `2026-11-29_udaje-pre-prevadzku` (1–9) | R1, R2, R7, R6, R3, R5, R8, 20, 31 |
| `2026-11-29_ponuka-a-odhad-casov` (1–10) | 42–46, R3, 21, 28, 33, 12 |
| `2026-12-01_navrh-ponuky-zo-suborov` (1–6) | R4, R9 (2 a 3), 10 (4), 33 (6); otázka 5 (najprv materiál, alebo časy) odpadla, EOS už navrhuje oboje naraz (ADR-0034) |
| `2026-12-05_laser-kalkulacka` (1–21) | 47–52 (1–5, 9), 53, 54, R10 (8, 13), 55–59, 60, 61, R3 (18), 62–64 |
| `2026-12-05_vzorce-a-zdroje` (1–23) | 13–15, 22, 23, 24, 21, 10, 11, R10, R11, 18, 19, 27, 16, 35 (16), 32 (17), 29, 30, 17, 25, 8, 9 |
| `2026-12-06_zdroje-a-kniznica` (1–12, neodoslaný) | 35, 36, 37, 38, 39, 40, 41, R12, 24 (7), 26, 14 (9), 21 (12) |
