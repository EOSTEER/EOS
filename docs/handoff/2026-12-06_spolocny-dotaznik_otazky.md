# Otázky: spoločný dotazník pre Marca

**Prečo:** Otázky pre Marca boli v siedmich dotazníkoch a niektoré sa opakovali. Tu sú všetky na jednom mieste, každá iba raz. Podľa odpovedí sa doplnia rozhodnutia (ADR-0024 až ADR-0037), metodika MET-001, stránka Parametre a poradie práce v `ROADMAP.md`.
**Od:** agent (Claude) pre Robina · **Pre:** Marco · **Čo sa s odpoveďami stane:** agent ich roztriedi do príslušných ADR a metodík a pošle Robinovi správu na nástenke; nič z nich sám neimplementuje
**Dátum:** 2026-12-06

## Súvislosti

EOS dnes vie založiť zákazku, prečítať výkres cez Claude, skontrolovať rozpisku, navrhnúť kalkuláciu so vzorcami so zdrojom a ukázať ju na potvrdenie. Má aj ponuky z Gmailu, objednávky, sklad, dodávateľov, laserovú kalkulačku a stránku Parametre. Väčšina hodnôt a pravidiel však stále čaká na tvoje rozhodnutie. Kým neodpovieš, EOS používa najopatrnejšie nastavenie a pri každej neistote sa pýta.

Tento dotazník nahrádza dotazníky z 2026-11-29 až 2026-12-06 (zoznam je na konci). Tie ostávajú v repozitári iba ako história. Odpovede, ktoré tam už sú (Robinove dočasné rozhodnutia), sú prenesené sem.

## Ako odpovedať

Nemusíš všetko naraz. **Otázky označené ★ sú najdôležitejšie** (15 otázok), bez nich sa ponuka z výkresu nepohne. Ostatné môžeš prejsť po častiach, kedykoľvek. Časť J (laser) preskoč, ak laser zatiaľ neriešite.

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
- Čísla zapisuj iba tak, ako ich Marco povie, aj so zdrojom („z katalógu …“, „odhad“, „z výkazu“). Mená zákazníkov, ceny, sadzby a údaje zo zákaziek do súboru nezapisuj. Zo `intake/` smieš čítať iba rozbor pri otázke 83 (ADR-0019) a odpovede na ňu zapisuj tam, nie sem.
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

## B. Údaje a čo smie vidieť Claude

### 8. ★ Smú byť ponuky a objednávky (zákazník, položky, ceny) na vašom serveri?

Server je váš, údaje sú mimo gitu, záloha je šifrovaná. Cez firemnú doménu (Cloudflare) prechádzajú otvorené stránky cez Cloudflare. Cez Tailscale ide všetko iba medzi vašimi zariadeniami.

- A: áno, všetko
- B: áno, ale bez cien (ceny ostanú iba v kalkulácii na tvojom počítači)
- C: niečo iné, napíš čo nesmie byť na serveri

>

### 9. ★ Ktoré údaje nesmú ísť do žiadnej AI ani na GitHub?

Napríklad mená zákazníkov, kontakty, ceny, výkresy, celé zákazky určitých zákazníkov. Ak ide o konkrétnych zákazníkov, mená povedz Robinovi, nie sem.

>

### 10. ★ Smú výkresy zákazníkov (PDF) ísť do Claude (Anthropic)?

Na tom stojí čítanie výkresu aj návrh kalkulácie. Dnes sa výkres pošle iba pri zákazke s povoleným AI v manifeste. Text a výkresy, ktoré Claude číta, odchádzajú na servery Anthropicu; pri firemnom kľúči sa podľa ich podmienok nepoužijú na trénovanie.

- A: áno, pri všetkých zákazkách okrem tých, ktoré označíš ako dôverné
- B: iba keď to pri konkrétnej zákazke povolíš
- C: iba pri vybraných zákazníkoch (mená povedz Robinovi)
- D: nie

>

### 11. Smie Claude vidieť rohovú pečiatku výkresu (názov firmy zákazníka, meno konštruktéra)?

EOS ju z PDF spoľahlivo odstrániť nevie. Meno a e-mail odosielateľa dopytu Claude nevidí nikdy.

- A: áno
- B: nie, výkresy takých zákazníkov do Claude neposielať (mená povedz Robinovi)
- C: iné

>

### 12. Kto a kedy povolí AI pri zákazke?

Dnes je na serveri nastavené, že nová zákazka má AI povolené a dá sa vypnúť prepínačom pri zákazke.

- A: tak je to dobre (predvolene áno, vypne sa pri dôverných)
- B: predvolene nie, zapínaš ho ty pri každej zákazke
- C: iné

>

### 13. Smie Claude čítať zákazky s najvyšším stupňom dôvernosti („restricted“)?

- A: nie, nikdy
- B: áno, ak to pri konkrétnej zákazke výslovne povolíš

>

### 14. Smie Claude v paneli čítať ponuky a objednávky?

- A: nie (pomáha s textom, dodávateľmi a skladom)
- B: áno, ale bez mien a kontaktov zákazníkov
- C: áno, všetko, ale iba pri zákazkách s povoleným AI

>

### 15. Môže Claude navrhovať zmeny kalkulácie, ktoré ty potvrdíš?

Napríklad „zvýš čas operácie 20 na 12 min/ks“. Nič sa nezmení bez tvojho potvrdenia.

- A: áno, s potvrdením
- B: nie, Claude iba odpovedá

>

### 16. Potvrdzuješ Robinove dočasné rozhodnutia o hľadaní materiálu?

Robino 2026-12-01 rozhodol dočasne:

- Claude smie hľadať materiál aj na webe mimo vašich dodávateľov, bez obmedzenia krajiny (iba keď nič nenájde v sklade a u dodávateľov). Do hľadania ide iba opis položky, nie zákazník ani výkres.
- Claude sa pýta vždy, keď si nie je istý; najprv urobí plán, ktorý potvrdíš.

Napíš „platí“, alebo čo zmeniť (napr. iba Slovensko a Česko, iba vaši dodávatelia, čo sa má pýtať vždy).

>

## C. Čítanie výkresu

### 17. ★ Platia tieto skratky polotovarov z rozpisky?

Pri prvom čítaní výkresu F58 sa AI pýtala, čo znamená „TRKR“.

- PL = plech (hrúbka × šírka × dĺžka)
- KR = kruhová tyč (priemer × dĺžka)
- TRKR = trubka kruhová (vonkajší priemer × hrúbka steny – dĺžka)
- TROBD = trubka obdĺžniková, jakel (výška × šírka × stena – dĺžka)

Napíš, či platia, a doplň ďalšie, ktoré používate alebo dostávate od zákazníkov (aj nemecké, napr. Bl., Rd., Rohr).

>

### 18. ★ Je číslo v krúžku pri pečiatke („3ks“) vždy celkový počet kusov dielu na zákazku?

Pri F58 je pri KOTVA „3ks“, pri ROHOVÁ MATICA „7ks“. EOS ním teraz násobí kusy z rozpisky.

- A: áno, vždy celkový počet na zákazku
- B: počet na jednu zostavu vyššej úrovne
- C: iné

>

### 19. ★ Prídavok na polotovar: platí to, čo napíše konštruktér do rozpisky, a čo keď tam nie je?

Pri skúške mali niektoré diely v rozpiske polotovar väčší než hotový rozmer (napr. PL 65×80×340 pre hotový diel 60×76×333). Robino dočasne rozhodol: vždy sa pýtať Marca.

- A: rozpiska platí; keď prídavok chýba, EOS sa opýta
- B: rozpiska platí; keď chýba, použiť pravidlo (napíš pravidlo **aj zdroj**: prax dielne, norma, dodávateľ)
- C: vždy sa pýtať, aj keď je v rozpiske

>

### 20. Čo má EOS urobiť, keď výkres odkazuje na CAD model pre chýbajúce kóty a model v zákazke nie je?

- A: zastaviť návrh a vypýtať model od zákazníka
- B: pokračovať s tým, čo je na výkrese, a chýbajúce kóty označiť ako otázku

>

### 21. Čo na výkrese najčastejšie rozhoduje o čase, a na prvý pohľad to nevidno?

Napríklad tesné tolerancie, drsnosť, tepelné spracovanie, materiál, dĺžka vŕtania. Pomôže to Claudovi vedieť, na čo sa pozerať.

>

## D. Materiál a hmotnosť

### 22. ★ Akú hustotu ocele má EOS používať pri hmotnosti polotovaru?

Vaša šablóna počíta s 8 kg/dm³, normy pre plechy a profily so 7,85 kg/dm³.

- A: 7,85 podľa noriem (hmotnosť vyjde asi o 2 % nižšia než doteraz)
- B: 8 ako v šablóne (napíš prečo: rezerva, opal, zvyk…; zapíše sa ako prax firmy)
- C: 7,85 a rezerva zvlášť ako percento so zdrojom

>

### 23. Odkiaľ brať hmotnosť jaklov a profilov?

Jednoduchý vzorec bez zaoblených rohov hmotnosť nadhodnocuje.

- A: z tabuľky normy (EN 10210-2 za tepla, EN 10219-2 za studena)
- B: z katalógu dodávateľa, od ktorého kupujete (napíš ktorého)
- C: zjednodušený vzorec stačí

>

### 24. Kupujete jakle (TROBD) zvyčajne za tepla, alebo za studena?

Na výkresoch to nebýva. Od toho závisí tabuľka v otázke 23.

>

### 25. Je prirážka na odpad materiálu rovnaká pre všetko, alebo iná pre plech, tyč a rúru?

Ak iná, napíš percentá a odkiaľ sú.

>

### 26. Kupuje sa tyč a rúra v celých dĺžkach (napr. 6 m) a počítajú sa zvyšky do ceny?

>

### 27. ★ Odkiaľ brať cenu materiálu za kg (plech, jakle, tyče, rúry) a má sa ukladať s dátumom a dodávateľom?

V šablóne cena plechu ani jaklu nie je. Tá istá guľatina má v dvoch kalkuláciách rôznu cenu.

- A: cenník alebo posledná faktúra dodávateľa, uložená s dátumom a dodávateľom v EOS (napíš ktorého dodávateľa)
- B: priemer z posledných nákupov
- C: zakaždým dopyt pri zákazke, cena ostane iba v kalkulácii

>

### 28. Ako často sa majú ceny materiálu aktualizovať a kto to robí?

>

### 29. Ako zaradiť cenu, ktorú Claude nájde na webe dodávateľa?

Každá hodnota v EOS má zdroj: N (norma), L (literatúra, katalóg), P (prax firmy), V (vlastné meranie).

- A: P s dátumom zistenia
- B: nová trieda „W“ (web, orientačná)
- C: nezaraďovať, iba ako pomôcka pri dopyte u dodávateľa

>

## E. Časy a sadzby

### 30. ★ Pre ktoré operácie má EOS počítať čas najskôr?

Zoraď od najdôležitejšej: rezanie, sústruženie, frézovanie, vŕtanie, brúsenie, zváranie, ohýbanie plechu, pálenie / laser, honovanie, montáž, iné. Začne sa tam, kde je najviac zákaziek alebo kde strácaš najviac času.

>

### 31. ★ Odkiaľ sú vzorce časov v šablóne (napr. rezanie 1 + 0,1·D, sústruženie 15 + 1,1·D)?

- A: vlastná skúsenosť dielne (kto ich nastavil, približne kedy)
- B: z knihy alebo normatívov (napíš názov)
- C: neviem

>

### 32. Smie ich EOS používať ako „prax firmy“ a na aké diely platia?

Napíš rozsah, napríklad priemery, materiály alebo stroje. Bez rozsahu ich EOS použije iba ako návrh s upozornením.

>

### 33. Podľa čoho brať reznú rýchlosť a posuv, ak sa má strojný čas počítať?

Strojný čas = dráha / (otáčky × posuv) podľa učebníc obrábania (Kocman, Prokop) a voľnej príručky Sandvik Coromant. Reznú rýchlosť a posuv dáva katalóg nástrojov.

- A: katalóg výrobcu nástrojov, ktoré používate (napíš ktorého: Sandvik, Pramet, Iscar…)
- B: Strojnické tabulky alebo iná kniha (napíš ktorá)
- C: zatiaľ nepočítať, ostať pri vzorcoch zo šablóny

>

### 34. Ako dnes odhadujete čas zvárania?

- A: podľa dĺžky a veľkosti zvaru (napíš ako)
- B: odhadom podľa skúsenosti
- C: iné

>

### 35. Aký drôt alebo elektródy používate pri zváraní (výrobca, typ, priemer)?

Čas zvárania sa dá počítať z hmotnosti zvaru a výkonu odtavenia (kg za hodinu, uvádza výrobca drôtu) podľa postupu britského inštitútu TWI. K tomu treba ešte podiel času, keď zvárač naozaj zvára.

>

### 36. ★ Ktorá sadzba práce platí kedy?

V šablóne je viac sadzieb (Nesortovaný, Prípravky, „doporučený predaj“). Napíš, pre ktoré práce platí ktorá a odkiaľ sú čísla (kalkulácia nákladov, rozhodnutie vedenia…). Samotné sumy zadaj v EOS na stránke Parametre, nie sem.

>

### 37. Aká presnosť odhadu času by ti stačila, aby ti návrh šetril čas?

Napríklad „čas na kus ± 20 % pri sústružení“. „Neviem“ je v poriadku, zistíme to na skúške.

>

### 38. Ktoré stroje máte a aké majú limity?

Napríklad najväčší priemer na píle, najväčšia hrúbka pri pálení, dĺžka na sústruhu. Podľa toho EOS navrhne stroj pre operáciu.

>

### 39. Ktoré operácie idú vždy do kooperácie?

Napríklad nitridácia, farbenie, pálenie plechu.

>

### 40. Ako prepočítať kalkuláciu skopírovanú z podobnej zákazky s iným množstvom?

Dnes EOS prepočíta kusy a kg pomerom množstiev, časy na kus nechá a upozorní „over podľa výkresov“. Čas nastavenia stroja je v šablóne rozpočítaný do času na kus.

- A: nechať pomer a upozornenie (dnešný stav)
- B: neprepočítavať nič, kusy upravíš ručne
- C: oddeliť čas nastavenia od času na kus (väčšia práca)

>

## F. Skutočné časy a staré zákazky

### 41. ★ Máte niekde skutočné časy zo zákaziek, a chceš ich po dokončení zákazky zapisovať do EOS?

Žiadna zákazka v EOS nemá skutočné časy z dielne. Bez nich sa nedá overiť, či vzorce a kalkulácia sedia. V kalkulácii je na to pripravený stĺpec „Skutočne min/ks“.

- A: áno, sú v … (výkaz, dochádzka na zákazku, ERP, papier), a do EOS ich bude zapisovať (kto?)
- B: nie sú, ale vieme ich začať zapisovať (kto?)
- C: zatiaľ nie

>

### 42. Môžeš dodať 10 až 20 hotových zákaziek s excelovou kalkuláciou, ideálne aj so skutočnými časmi?

Na nich vyskúšame čítanie výkresu, návrh materiálu aj časov skôr, než sa použijú naostro. Claude nebude vidieť, čo ste vtedy kúpili, a porovnáme to. Čísla zákaziek povedz Robinovi.

- A: áno, koľko a kedy
- B: áno, iba niektoré druhy (napíš ktoré)
- C: nie, lebo …

>

### 43. Čo s excelovou šablónou kalkulácie?

Kalkulácie vznikajú kopírovaním starých, preto v nich ostávajú zvyšky a rôzne sadzby.

- A: opravíš šablónu a Excel sa ešte nejaký čas používa popri EOS
- B: Excel prestaneš používať a kalkuluješ iba v EOS
- C: nechať ako je, EOS chyby pri importe ukáže

>

## G. Knihy, normy a katalógy

Vzorce sú v knihách a voľných príručkách, hodnoty do nich dávajú katalógy a vaša dielňa. EOS pri každom vzorci uvedie zdroj, a ak je to kniha, aj vydanie a stranu.

### 44. ★ Aké knihy, tabuľky alebo normatívy reálne používate? Máte Strojnické tabulky (Leinveber, Vávra, Albra) a ktoré vydanie?

Rok vydania je na prvej strane. Rôzne vydania majú iné strany a niekde iné hodnoty. Posledné vydanie, ktoré sme našli, je z roku 2021 (ISBN 978-80-7361-124-8). Kniha sa nedá legálne stiahnuť, iba kúpiť.

- A: máme, vydanie z roku …, ďalej používame …
- B: nemáme, treba kúpiť
- C: máme inú knihu tabuliek (napíš akú)

>

### 45. Máme kúpiť aj druhý diel (Řasa: Strojnické tabulky 2 – materiály, polotovary, technológie)?

- A: áno
- B: nie, stačí prvý diel
- C: neviem, najprv chcem vidieť obsah

>

### 46. Hodí sa vám nemecká kniha Tabellenbuch Metall?

Časť výkresov je nemecká. Kniha používa normy DIN a nemecké názvy.

- A: áno
- B: nie
- C: neviem

>

### 47. Kto vo firme bude knihy a normy „vlastniť“ a kontrolovať hodnoty prepísané do EOS?

Kým hodnotu niekto neporovná s knihou, ostane v EOS ako „návrh“.

>

### 48. Máte prístup k normám STN / EN / DIN?

- A: predplatné (napíš kde)
- B: iba niektoré normy na papieri alebo v PDF (napíš ktoré)
- C: kupujeme jednotlivo, keď treba
- D: nemáme

>

### 49. Ktoré normy kúpiť ako prvé?

Vyber, doplň alebo škrtni:

- DIN 6935 + doplnok Beiblatt 1: rozvinutá dĺžka ohnutého plechu
- EN 10210-2: rozmery a hmotnosti jaklov za tepla
- EN 10219-2: rozmery a hmotnosti jaklov za studena
- EN ISO 13920: všeobecné tolerancie zváraných konštrukcií
- iná: …

>

### 50. Keď sa kniha a vaša prax líšia, čo má EOS ukázať ako predvolené?

- A: knihu (prax ako alternatíva)
- B: prax firmy (kniha ako alternatíva na porovnanie)
- C: obe vedľa seba a vyberám zakaždým

>

### 51. Smie EOS prepisovať celé tabuľky z kníh, alebo iba hodnoty, ktoré naozaj používate?

Knihy sú chránené autorským právom. Jednotlivé hodnoty s odkazom na stranu sú v poriadku, celé tabuľky radšej nie.

- A: iba hodnoty, ktoré používame, s odkazom na stranu
- B: neviem, rozhodne Robino

>

## H. Parametre a oprávnenia

### 52. Kto smie meniť hodnoty, vzorce a sadzby v EOS a schvaľovať diely na výrobu?

Týka sa stránky Parametre aj Laser → Sadzby a schvaľovania laserových dielov. Dnes smie každý s prístupom k EOS, každá zmena sa zapíše s menom a dôvodom.

- A: iba Marco
- B: Marco aj Robino (prípadne ďalší, napíš koho)
- C: ktokoľvek z firmy, Marco zmeny kontroluje v histórii
- D: rôzne pre rôzne veci (napíš)

>

### 53. Po koľkých ručných opravách toho istého vzorca má EOS navrhnúť zmenu vzorca?

Teraz je nastavené 3.

>

## I. Ponuka pre zákazníka (PDF a Excel)

### 54. Máš ponuku, ktorú už zákazníkom posielaš a ktorá sa ti páči?

Ak áno, priprav jednu bez mena zákazníka a cien (stačí aj fotka). EOS sa jej prispôsobí.

>

### 55. Má byť v ponuke DPH?

- A: iba ceny bez DPH
- B: bez DPH, DPH a spolu s DPH

>

### 56. Aké podmienky majú byť pod položkami?

Napríklad platnosť ponuky, splatnosť, dodacia podmienka (napr. EXW dielňa), záruka. Napíš texty, ktoré používaš, alebo „žiadne“.

>

### 57. Má byť pri položke aj cena za kus, alebo iba cena spolu?

- A: množstvo, cena za kus a spolu
- B: iba množstvo a spolu

>

### 58. Kto doplní údaje firmy (IČO, DIČ, banka, kontakt, logo) do EOS?

Ukladajú sa iba na serveri EOS, nie do gitu.

>

## J. Laser (preskoč, ak laser zatiaľ neriešite)

Stránka **Laser** z DXF spočíta dĺžku rezu, prepichy a plochu. Čas na kus = dĺžka rezu ÷ rýchlosť rezu + prepichy × čas prepichu + kontúry × presun + manipulácia. Cena = čas × sadzba stroja + plech + ohyby, celé × (1 + prirážka); za zákazku raz príprava, nastavenie ohraňovačky a doplatok do minima.

### 59. Sedí tento výpočet s tým, ako dnes počítate laser?

- A: áno
- B: áno, ale niečo chýba alebo prebýva (napr. plyn, odhrotovanie, rovnanie)
- C: počítame inak (opíš)

>

### 60. Ako počítať spotrebu plechu?

- A: obdĺžnik okolo dielu + medzera
- B: netto plocha × koeficient odpadu
- C: celé tabule (treba doplniť rozmery tabúľ)
- D: iné

>

### 61. Dávate zľavu za množstvo?

- A: nie, stačí, že sa príprava rozloží do viac kusov
- B: áno, pásma podľa počtu kusov (napíš pásma a odkiaľ sú)
- C: inak

>

### 62. Ako počítať ohyby?

Dnes: cena za ohyb × ohyby × kusy + jedno nastavenie ohraňovačky za zákazku.

- A: tak je to dobre
- B: cena ohybu závisí od dĺžky ohybu alebo hrúbky (napíš ako)
- C: iné

>

### 63. Na čo sa počíta prirážka?

- A: na všetko (laser, materiál, ohyby); príprava a minimum bez prirážky (dnešný stav)
- B: iba na prácu, materiál v nákupnej cene
- C: iná na materiál a iná na prácu

>

### 64. Počítate cenu s prirážkou, alebo s cieľovou maržou?

Prirážka 25 % z nákladu = marža 20 % z predajnej ceny.

- A: prirážka (dnes predvolené)
- B: cieľová marža
- C: podľa zákazníka alebo zákazky

>

### 65. Odkiaľ zoberiete rýchlosti rezu a časy prepichu?

- A: technologické tabuľky výrobcu stroja
- B: vlastné merania na stroji
- C: odhad technológa, neskôr overíme meraním
- D: z CAM programu (napíš ktorého)

>

### 66. Ktoré materiály a hrúbky má kalkulačka ponúkať?

Napr. „oceľ S235 1–20 mm, nerez 1–10 mm, hliník 1–8 mm“.

>

### 67. Ako označujete revízie dielu, keď ich zákazník nemá?

- A: prázdne („–“)
- B: „A“, „B“…
- C: dátumom alebo číslom dopytu
- D: inak

>

### 68. Čo z DXF sa nemá rezať a ako to rozlíšiť?

Dnes EOS preskočí texty a kóty, vrstvy nerozlišuje.

- A: podľa názvov vrstiev (napíš aké používate)
- B: podľa farieb čiar
- C: vždy čistiť v CAD pred nahratím
- D: iné

>

### 69. Ktoré diely sa smú schváliť na výrobu?

Dnes iba plochý diel bez chýb.

- A: tak je to dobre
- B: aj ohýbané diely, ak technológ potvrdí rozvin
- C: iné

>

### 70. Najmenšia diera alebo výrez, ktorý viete rezať

- A: stačí jedno číslo na profil materiálu
- B: podľa hrúbky (napíš pravidlo a zdroj)
- C: nekontrolovať

>

### 71. Príprava a minimum pri viacerých dieloch v zákazke

Dnes má každý diel vlastnú prípravu aj minimum.

- A: príprava aj minimum raz za zákazku
- B: príprava za každý diel, minimum za zákazku
- C: tak je to dobre

>

### 72. Ktorí dodávatelia laseru a aký formát od nás chcú?

EOS pripraví ZIP (DXF + zoznam dielov) a koncept e-mailu. Dodávateľov doplň aj v EOS → Dodávatelia.

>

### 73. Čo pripočítať k cene dodávateľa laseru?

Dnes: jeho cena × kusy + jednorazový poplatok + naše ohyby + prirážka + príprava + minimum.

- A: tak je to dobre
- B: aj dopravu alebo manipuláciu (napíš ako)
- C: iné

>

### 74. Ako sa majú dostať diely do CAM a späť skutočné časy?

- A: výrobný balík do priečinka, časy z CSV (napíš aký CAM a čo vie vypísať)
- B: zatiaľ netreba, stroj ešte nemáme
- C: iné

>

### 75. Majú skutočné časy z laseru meniť sadzby automaticky?

- A: nie, iba ukázať odchýlku (dnešný stav)
- B: navrhnúť novú rýchlosť rezu po N meraniach (napíš N)

>

### 76. Čo má pri laseri prísť ako ďalšie?

- A: súhrn výrobného balíka a ponuky v PDF
- B: zoznam dielov od zákazníka z Excelu / CSV
- C: kalkulačka na webe pre zákazníkov (samostatné rozhodnutie)
- D: nič, najprv vyskúšať na reálnych zákazkách

>

## K. Bežná práca a úspech

### 77. Opíš jednu bežnú zákazku od dopytu po odovzdanie.

Kroky v poradí: kto čo robí, v akom programe a koľko to zhruba trvá. Bez mena zákazníka.

>

### 78. Kde dnes strácaš najviac času alebo kde vznikajú chyby?

Jeden až tri konkrétne príklady.

>

### 79. S čím iným musí EOS spolupracovať?

Fakturácia, účtovníctvo, ERP, CAD, Excel, e-mail. Pri každom: vymieňať údaje, alebo stačí, že budú vedľa seba.

>

### 80. Na ktorej zákazke EOS prvýkrát použiješ naostro, od dopytu po ponuku?

Stačí číslo `JOB-…` alebo „najbližší nový dopyt“.

>

### 81. Čo budeš chcieť o 3 mesiace vedieť ukázať, aby si povedal, že EOS sa oplatil?

Ak vieš, napíš aj, ako by sa to dalo zmerať.

>

### 82. Čo by EOS urobilo horším než dnešný stav?

Napríklad veľa klikania, pomalé zadávanie, nedôvera k cene, potreba internetu v dielni.

>

### 83. Zodpovieš otázky z rozboru zákaziek (sadzba do ponúk, ložisko vo valci, cena púzdier, materiál rúry)?

Obsahujú ceny, preto sú mimo gitu (`intake/ROZBOR_2026-11-15.md`). Claude ich s tebou prejde a odpovede zapíše do rozboru, nie sem. Stačí napísať „áno, hneď“, „neskôr“ alebo „nie“.

>

## Ešte niečo?

Je niečo, na čo sme sa nespýtali, alebo niečo, čo v EOS je a prekáža ti? Napríklad kniha alebo pravidlo „od starého majstra“, ktoré by mal EOS poznať, alebo zákazník, ktorý zakazuje cloud.

>

## Odkiaľ otázky pochádzajú (pre Robina)

Pôvodné dotazníky ostávajú v `docs/handoff/` ako história. Čísla v zátvorke sú pôvodné čísla otázok.

| Pôvodný dotazník | Kam sa otázky presunuli |
| --- | --- |
| `2026-11-29_co-ma-eos-robit` (1–18) | 1, 2, 6, 7, 3, 4, 5, 77–79, 42, 41, 43, 27, 80–83 |
| `2026-11-29_udaje-pre-prevadzku` (1–9) | 8, 9, 14, 13, 10, 12, 15, 29, 40 |
| `2026-11-29_ponuka-a-odhad-casov` (1–10) | 54–58, 10, 30, 37, 42, 21 |
| `2026-12-01_navrh-ponuky-zo-suborov` (1–6) | 11, 16 (2 a 3), 19 (4), 42 (6); otázka 5 (najprv materiál, alebo časy) odpadla, EOS už navrhuje oboje naraz (ADR-0034) |
| `2026-12-05_laser-kalkulacka` (1–21) | 59–64 (1–5, 9), 65, 66, 52 (8, 13), 67–71, 72, 73, 10 (18), 74–76 |
| `2026-12-05_vzorce-a-zdroje` (1–23) | 22–24, 31, 32, 33, 30, 19, 20, 52, 53, 27, 28, 36, 25, 44 (16), 41 (17), 38, 39, 26, 34, 17, 18 |
| `2026-12-06_zdroje-a-kniznica` (1–12, neodoslaný) | 44–51, 33 (7), 35, 23 (9), 30 (12) |
