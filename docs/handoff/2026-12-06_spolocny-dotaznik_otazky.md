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

> **A – cenová ponuka**: rýchlejšie a s menej chybami od výkresu po cenu. Poradie B a C Marco neurčil. (Marco, 2026-12-06)

### 2. Na aký druh zákaziek sa má EOS zamerať najprv?

- A: zostavy podľa vašej šablóny, napríklad hydraulické valce
- B: diely a zvarence podľa výkresu zákazníka, napríklad F58 alebo Haken
- C: služby, napríklad pretesnenie alebo vyváženie
- D: laserové diely
- E: iné

Napíš aj, ktorý druh je u vás najčastejší.

> **B – diely a zvarence podľa výkresu zákazníka** (napr. F58). Ktorý druh je najčastejší, Marco neuviedol. (Marco, 2026-12-06)

### 3. Ktoré časti EOS potrebuješ?

Pri každej napíš A (teraz), B (možno neskôr) alebo C (nepotrebujem).

| Časť EOS | Čo robí | A / B / C |
| --- | --- | --- |
| Zákazky a podklady | založenie zákazky, výkresy, náhľad PDF | **A** |
| Čítanie výkresu cez Claude | rozpiska, polotovary, kóty, kontrola, návrh kalkulácie | **A** |
| Kalkulácia | operácie, časy, materiál, nákup, cena | **A** |
| Parametre | hodnoty a vzorce so zdrojom, ktoré meníš ty | **A** |
| Ponuky z Gmailu | dopyt → ponuka → koncept odpovede | **B** |
| Ponuka v PDF / Exceli | dokument pre zákazníka | **A** |
| Objednávky | prijatá ponuka → materiál, operácie, stroje | **A** |
| Sklad | čo je na sklade | **A** |
| Dodávatelia a hľadanie cien | zoznam dodávateľov, Claude hľadá ceny na webe | **B** |
| Knowledge base a znalostný model | hodnoty z praxe, materiály, stroje, procesy | **A** |
| Laser | kalkulačka laseru, diely, výrobný balík | **B** |
| Claude v paneli | otázky a pomoc s textom, dodávateľmi, skladom | **B** |
| Stav (nástenka) | správy medzi tebou, Robinom a agentom | **B** |

> Vyplnené v tabuľke vyššie: **A (teraz)** zákazky, čítanie výkresu, kalkulácia, parametre, ponuka v PDF/Exceli, objednávky, sklad, znalostný model; **B (možno neskôr)** ponuky z Gmailu, dodávatelia a hľadanie cien, laser, Claude v paneli, nástenka. Žiadna časť nie je C. (Marco, 2026-12-06)

### 4. ★ Čo musí EOS vedieť, aby si prestal používať Excel na kalkuláciu a ponuky?

Napíš veci, bez ktorých to nejde. Napríklad „rovnaký výsledok ako môj Excel“, „vytlačiť ponuku“, „rýchlejšie zadávanie operácií“.

> Excel nahradí EOS, keď sa splní **kritérium zhody**:
> - Porovnáva sa návrh ceny z EOS s cenou ponuky, ktorú zadal alebo upravil človek (Marco alebo iný kalkulant). Tá platí ako správna.
> - **Aspoň 95 % ponúk** má cenu z EOS **v rozmedzí ±5 %** od schválenej ceny.
> - Overuje sa na **všetkých ponukách za 3 mesiace**, EOS a Excel počas toho bežia súbežne.
> - Pre Robina: EOS musí ukladať pôvodný návrh aj schválenú cenu, aby sa zhoda dala vyhodnotiť.
> (Marco, 2026-12-06)

### 5. Pokračovať v znalostnom modeli (materiál, dodávateľ, proces, stroj, diel) teraz, alebo až keď ho bude potrebovať kalkulácia?

- A: pokračovať teraz
- B: pozastaviť a rozširovať iba vtedy, keď ho potrebuje kalkulácia alebo ponuka (ušetrí najviac práce, nič sa nestratí)
- C: neviem

> **A – pokračovať v znalostnom modeli teraz** (materiál, dodávateľ, proces, stroj, diel). (Marco, 2026-12-06)

### 6. Je EOS iba pre vašu dielňu, alebo ho raz chcete ponúkať aj iným firmám?

- A: iba pre nás (jednoduchšie, nastavené na vašu prax)
- B: neskôr aj pre iné firmy (treba od začiatku myslieť na oddelenie údajov, väčšia práca)
- C: neviem

> **B – neskôr aj pre iné firmy.** Pre Robina: od začiatku myslieť na oddelenie údajov jednotlivých firiem; parametre ako sadzby a koeficient sú nastavenia firmy (otázka 36). (Marco, 2026-12-06)

### 7. Kto bude EOS používať a na čo?

Pri každom napíš, čo by robil. Kto ho používať nebude, vynechaj: ty, technológ / kalkulant, obchodník, majster / dielňa, nákup / sklad, účtovníctvo, niekto iný.

> **Zatiaľ určite:**
> - **technológ / kalkulant**,
> - **obchodník / predajca**,
> - **majster / dielňa**.
>
> **V najlepšom prípade, keď bude EOS raz komplexný systém, všetci** zo zoznamu (aj Marco, nákup / sklad, účtovníctvo). Čo presne bude ktorá rola robiť, Marco zatiaľ neuviedol (súvisí s oprávneniami, časť H, a so zapisovaním skutočných časov, otázka 41). (Marco, 2026-12-06)

## B. Údaje a čo smie vidieť Claude

### 8. ★ Smú byť ponuky a objednávky (zákazník, položky, ceny) na vašom serveri?

Server je váš, údaje sú mimo gitu, záloha je šifrovaná. Cez firemnú doménu (Cloudflare) prechádzajú otvorené stránky cez Cloudflare. Cez Tailscale ide všetko iba medzi vašimi zariadeniami.

- A: áno, všetko
- B: áno, ale bez cien (ceny ostanú iba v kalkulácii na tvojom počítači)
- C: niečo iné, napíš čo nesmie byť na serveri

> **A – áno, všetko.** Ponuky a objednávky (zákazník, položky, ceny) smú byť na firemnom serveri, mimo gitu, so šifrovanou zálohou. (Marco, 2026-12-06)

### 9. ★ Ktoré údaje nesmú ísť do žiadnej AI ani na GitHub?

Napríklad mená zákazníkov, kontakty, ceny, výkresy, celé zákazky určitých zákazníkov. Ak ide o konkrétnych zákazníkov, mená povedz Robinovi, nie sem.

> Do žiadnej AI ani na GitHub nesmú ísť:
> - **mená zákazníkov**,
> - **kontakty** (e-maily, telefóny).
>
> Smú ísť:
> - **ceny** (z ponúk, kalkulácií aj od dodávateľov),
> - **výkresy, ale iba bez rohovej pečiatky a titulného bloku** (názov firmy, meno autora či konštruktéra). Pozri otázky 10 a 11.
>
> Rovnaké pravidlo platí aj mimo AI: **dopyty na kooperáciu výroby sa posielajú s výkresom bez pečiatky.** Pre Robina: odstránenie pečiatky je spoločná funkcia pre AI aj pre dopyty na kooperáciu. (Marco, 2026-12-06)

### 10. ★ Smú výkresy zákazníkov (PDF) ísť do Claude (Anthropic)?

Na tom stojí čítanie výkresu aj návrh kalkulácie. Dnes sa výkres pošle iba pri zákazke s povoleným AI v manifeste. Text a výkresy, ktoré Claude číta, odchádzajú na servery Anthropicu; pri firemnom kľúči sa podľa ich podmienok nepoužijú na trénovanie.

- A: áno, pri všetkých zákazkách okrem tých, ktoré označíš ako dôverné
- B: iba keď to pri konkrétnej zákazke povolíš
- C: iba pri vybraných zákazníkoch (mená povedz Robinovi)
- D: nie

> **A – áno, pri všetkých zákazkách okrem tých, ktoré Marco označí ako dôverné** (AI pri zákazke vypne, otázka 12). Výkres ide do Claude vždy **bez rohovej pečiatky a titulného bloku** (otázka 11). (Marco, 2026-12-06)

### 11. Smie Claude vidieť rohovú pečiatku výkresu (názov firmy zákazníka, meno konštruktéra)?

EOS ju z PDF spoľahlivo odstrániť nevie. Meno a e-mail odosielateľa dopytu Claude nevidí nikdy.

- A: áno
- B: nie, výkresy takých zákazníkov do Claude neposielať (mená povedz Robinovi)
- C: iné

> **Nie.** Claude nesmie vidieť rohovú pečiatku ani titulný blok (názov firmy, meno autora). **EOS ich má odstrániť automaticky** pred odoslaním do AI a pred dopytom na kooperáciu.
>
> **Kým to EOS nevie spoľahlivo:** EOS pečiatku zakryje, ukáže náhľad a **človek pred odoslaním skontroluje a potvrdí**. Bez potvrdenia sa výkres neodošle. (Marco, 2026-12-06)
>
> **Rozhodnutie Robina 2026-12-09:** platí Marcova odpoveď (Robinova odpoveď „áno“ v dotazníku `2026-12-06_udaje-ai-opravnenia_otazky.md`, otázka 4, sa ruší). Postup navrhuje ADR-0039.

### 12. Kto a kedy povolí AI pri zákazke?

Dnes je na serveri nastavené, že nová zákazka má AI povolené a dá sa vypnúť prepínačom pri zákazke.

- A: tak je to dobre (predvolene áno, vypne sa pri dôverných)
- B: predvolene nie, zapínaš ho ty pri každej zákazke
- C: iné

> **A – tak je to dobre.** Nová zákazka má AI predvolene zapnuté, Marco ho vypne prepínačom pri dôverných zákazkách. (Marco, 2026-12-06)

### 13. Smie Claude čítať zákazky s najvyšším stupňom dôvernosti („restricted“)?

- A: nie, nikdy
- B: áno, ak to pri konkrétnej zákazke výslovne povolíš

> **B – áno, ak to Marco pri konkrétnej zákazke výslovne povolí.** Platia aj pravidlá z otázok 9–11 (bez mien, kontaktov a pečiatky). (Marco, 2026-12-06)
>
> **Rozhodnutie Robina 2026-12-09:** platí Marcova odpoveď (Robinova odpoveď „nie, nikdy“ v dotazníku `2026-12-06_udaje-ai-opravnenia_otazky.md`, otázka 6, sa ruší).

### 14. Smie Claude v paneli čítať ponuky a objednávky?

- A: nie (pomáha s textom, dodávateľmi a skladom)
- B: áno, ale bez mien a kontaktov zákazníkov
- C: áno, všetko, ale iba pri zákazkách s povoleným AI

> **B – áno, ale bez mien a kontaktov zákazníkov.** Položky a ceny Claude v paneli vidieť smie (otázka 9). (Marco, 2026-12-06)

### 15. Môže Claude navrhovať zmeny kalkulácie, ktoré ty potvrdíš?

Napríklad „zvýš čas operácie 20 na 12 min/ks“. Nič sa nezmení bez tvojho potvrdenia.

- A: áno, s potvrdením
- B: nie, Claude iba odpovedá

> **A – áno, s potvrdením.** Claude smie navrhovať zmeny kalkulácie; bez Marcovho potvrdenia sa nič nezmení. (Marco, 2026-12-06)

### 16. Potvrdzuješ Robinove dočasné rozhodnutia o hľadaní materiálu?

Robino 2026-12-01 rozhodol dočasne:

- Claude smie hľadať materiál aj na webe mimo vašich dodávateľov, bez obmedzenia krajiny (iba keď nič nenájde v sklade a u dodávateľov). Do hľadania ide iba opis položky, nie zákazník ani výkres.
- Claude sa pýta vždy, keď si nie je istý; najprv urobí plán, ktorý potvrdíš.

Napíš „platí“, alebo čo zmeniť (napr. iba Slovensko a Česko, iba vaši dodávatelia, čo sa má pýtať vždy).

> **Platí.** Marco potvrdzuje Robinove dočasné rozhodnutia z 2026-12-01 ako trvalé: hľadanie materiálu aj na webe mimo dodávateľov, bez obmedzenia krajiny, iba keď nič nie je v sklade a u dodávateľov, posiela sa iba opis položky; pri neistote sa Claude pýta a najprv urobí plán. (Marco, 2026-12-06)

## C. Čítanie výkresu

### 17. ★ Platia tieto skratky polotovarov z rozpisky?

Pri prvom čítaní výkresu F58 sa AI pýtala, čo znamená „TRKR“.

- PL = plech (hrúbka × šírka × dĺžka)
- KR = kruhová tyč (priemer × dĺžka)
- TRKR = trubka kruhová (vonkajší priemer × hrúbka steny – dĺžka)
- TROBD = trubka obdĺžniková, jakel (výška × šírka × stena – dĺžka)

Napíš, či platia, a doplň ďalšie, ktoré používate alebo dostávate od zákazníkov (aj nemecké, napr. Bl., Rd., Rohr).

> Potvrdené Marcom:
> - **PL** = plech (hrúbka × šírka × dĺžka)
> - **KR** = kruhová tyč (priemer × dĺžka)
>
> **TRKR a TROBD Marco ako pevné skratky nepotvrdil** (nemusia sa tak označovať). Názvy, ktoré používa: **pásovina** = plochá tyč, **rúra**, **tyč dutá**.
>
> **Podľa Strojníckych tabuliek** (Leinveber, Vávra; Albra 2003, ISBN 80-86490-74-2, s. 135–137: ČSN EN ISO 5261 (01 3142) Zjednodušené označovanie tyčí a profilov) norma **písmenové skratky pre tyče a rúry nemá**. Používa grafickú značku prierezu, za ňou povinné rozmery a za pomlčkou dĺžku, napr. plochá tyč 50 × 10, dĺžka 100: „▬ 50 × 10 – 100“.
>
> | Polotovar | Značka | Povinné rozmery |
> | --- | --- | --- |
> | tyč kruhová / rúra kruhová | Ø | d / d × t |
> | tyč štvorcová / rúra štvorcová | □ | b / b × t |
> | tyč plochá (pásovina) / rúra obdĺžniková (jakel) | ▬ | b × h / b × h × t |
> | tyč šesťhranná / rúra šesťhranná | ⬡ | s / s × t |
>
> Písmenové skratky má norma iba pre **profily L, T, I, H, U, Z** (napr. „L 80 × 60 × 7 – 500“). **Plech** v tejto tabuľke nie je.
>
> Pre Robina / agenta:
> - PL, KR (a TRKR, TROBD na výkresoch zákazníkov) sú skratky z praxe, nie z normy. EOS má rozpoznať **normové značky aj tieto skratky**.
> - Pozor na poradie rozmerov plochej tyče: norma b × h (šírka × hrúbka), pri PL v dielni hrúbka × šírka × dĺžka. Pri nejasnom poradí sa EOS pýta.
> - Pri neznámej skratke alebo názve polotovaru sa EOS pýta. (Marco, 2026-12-06; zdroj normy overil agent v knihe od Marca)

### 18. ★ Je číslo v krúžku pri pečiatke („3ks“) vždy celkový počet kusov dielu na zákazku?

Pri F58 je pri KOTVA „3ks“, pri ROHOVÁ MATICA „7ks“. EOS ním teraz násobí kusy z rozpisky.

- A: áno, vždy celkový počet na zákazku
- B: počet na jednu zostavu vyššej úrovne
- C: iné

> **Odkiaľ EOS berie počet kusov** (v tomto poradí):
> 1. z **výkresu**,
> 2. z **textu e-mailu** (dopytu),
> 3. ak ho nenájde ani na jednom mieste, **zadá ho človek ručne**.
>
> **Čo znamená počet na výkrese:**
> - **Výkres dielu:** počet platí pre tento jeden diel (výkres).
> - **Výkres zostavy:** počet platí pre zostavu. Rozpiska zostavy uvádza konkrétne počty dielov na celú zostavu. Pre Robina: počet dielu = počet zostáv × počet dielu v rozpiske zostavy.
>
> **Rozpor medzi výkresom a e-mailom:** Marco na otázku neodpovedal. Dočasne (predpoklad agenta, Marco potvrdí): EOS ukáže oba počty a **opýta sa človeka**, nič nevyberie sám. (Marco, 2026-12-06)

### 19. ★ Prídavok na polotovar: platí to, čo napíše konštruktér do rozpisky, a čo keď tam nie je?

Pri skúške mali niektoré diely v rozpiske polotovar väčší než hotový rozmer (napr. PL 65×80×340 pre hotový diel 60×76×333). Robino dočasne rozhodol: vždy sa pýtať Marca.

- A: rozpiska platí; keď prídavok chýba, EOS sa opýta
- B: rozpiska platí; keď chýba, použiť pravidlo (napíš pravidlo **aj zdroj**: prax dielne, norma, dodávateľ)
- C: vždy sa pýtať, aj keď je v rozpiske

> **A – rozpiska platí.** Keď konštruktér v rozpiske uvedie polotovar s prídavkom, EOS ho použije. **Keď prídavok (polotovar) chýba, EOS sa opýta.** Pravidlo na dopočítanie prídavku zatiaľ nie je. (Marco, 2026-12-06)

### 20. Čo má EOS urobiť, keď výkres odkazuje na CAD model pre chýbajúce kóty a model v zákazke nie je?

- A: zastaviť návrh a vypýtať model od zákazníka
- B: pokračovať s tým, čo je na výkrese, a chýbajúce kóty označiť ako otázku

> **A – zastaviť návrh a vypýtať CAD model od zákazníka.** Návrh ponuky sa nepohne, kým model nepríde. (Marco, 2026-12-06)

### 21. Čo na výkrese najčastejšie rozhoduje o čase, a na prvý pohľad to nevidno?

Napríklad tesné tolerancie, drsnosť, tepelné spracovanie, materiál, dĺžka vŕtania. Pomôže to Claudovi vedieť, na čo sa pozerať.

> O čase najčastejšie rozhoduje (a na prvý pohľad to nevidno):
> - **drsnosť** povrchu,
> - **tepelné spracovanie**,
> - **ťažko obrobiteľný materiál**,
> - **hlboké vŕtanie**,
> - **tenké steny**.
>
> Pre Robina / agenta: pri čítaní výkresu ich Claude vyhľadá a pri každom náleze upozorní v kontrole kalkulácie (že môže predĺžiť čas); čas sám neupravuje, rozhodne človek. (Marco, 2026-12-06)

## D. Materiál a hmotnosť

### 22. ★ Akú hustotu ocele má EOS používať pri hmotnosti polotovaru?

Vaša šablóna počíta s 8 kg/dm³, normy pre plechy a profily so 7,85 kg/dm³.

- A: 7,85 podľa noriem (hmotnosť vyjde asi o 2 % nižšia než doteraz)
- B: 8 ako v šablóne (napíš prečo: rezerva, opal, zvyk…; zapíše sa ako prax firmy)
- C: 7,85 a rezerva zvlášť ako percento so zdrojom

> **C – hustota ocele 7,85 kg/dm³ podľa noriem ako pevná konštanta.** Rezerva sa do hustoty ani do hmotnosti polotovaru nezapočítava, **pridáva sa inde** (kde a koľko, Marco zatiaľ neurčil; súvisí s otázkou 25 – prirážka na odpad). (Marco, 2026-12-06)

### 23. Odkiaľ brať hmotnosť jaklov a profilov?

Jednoduchý vzorec bez zaoblených rohov hmotnosť nadhodnocuje.

- A: z tabuľky normy (EN 10210-2 za tepla, EN 10219-2 za studena)
- B: z katalógu dodávateľa, od ktorého kupujete (napíš ktorého)
- C: zjednodušený vzorec stačí

> **Vzorec treba vymyslieť.** Marco nechce brať hmotnosť jaklov a profilov ani z tabuľky, ani z katalógu; chce výpočet vzorcom, ktorý zohľadní skutočný tvar.
>
> Pre Robina / agenta: vzorec si nevymýšľať. Odvodiť ho z normy (EN 10210-2 za tepla, EN 10219-2 za studena), ktorá uvádza výpočet prierezu vrátane zaoblených rohov (polomery podľa hrúbky steny), a overiť ho na niekoľkých rozmeroch proti tabuľkovej hmotnosti z tej istej normy. Kým nie je overený, EOS hmotnosť jaklu označí ako odhad. Druh jaklu (za tepla / za studena) zatiaľ nie je určený (otázka 24). (Marco, 2026-12-06)

### 24. Kupujete jakle (TROBD) zvyčajne za tepla, alebo za studena?

Na výkresoch to nebýva. Od toho závisí tabuľka v otázke 23.

> **Väčšinou za tepla (EN 10210), ale závisí od zákazky.** Pre Robina: predvolene počítať jakel ako valcovaný za tepla (EN 10210-2); pri zákazke sa dá zmeniť na za studena (EN 10219-2) a druh sa zobrazí pri kontrole kalkulácie. (Marco, 2026-12-06)

### 25. Je prirážka na odpad materiálu rovnaká pre všetko, alebo iná pre plech, tyč a rúru?

Ak iná, napíš percentá a odkiaľ sú.

> **Nie je rovnaká pre všetko**; časom sa dá doladiť. Podľa druhu výroby:
>
> - **Sústruženie:** prídavok **nepatrí do odpadu, ale do rozmeru potrebného polotovaru**. Polotovar musí byť dosť veľký **na priemer**, aby sa dal pohodlne obrobiť, a **na dĺžku**, aby sa dal upnúť (upínacia dĺžka). Súvisí s otázkou 19 (prídavok z rozpisky, inak sa EOS pýta).
> - **Frézovanie:** podobne ako sústruženie, prídavok je súčasť rozmeru polotovaru.
> - **Zvarence:** dá sa použiť plošná hodnota, napr. **okolo 10 %**, ale je to **odhad, nemusí platiť** (zdroj: odhad Marca).
> - **Pálenie / laser:** ak má firma vlastný stroj, rieši to **samostatný modul** (EOS Laser). Ak nemá, odpad určí **nárezový plán** dodávateľa. Plošné percento sa povedať nedá.
> - **Vždy treba rátať s nejakou rezervou pri každej výrobe.** Výšku Marco zatiaľ neurčil.
>
> Pre Robina: odpad nie je jedno percento. Pri sústružení a frézovaní sa rieši rozmerom polotovaru (prídavok na priemer a upínacia dĺžka), pri zvarencoch parametrom firmy s označením „odhad“, pri pálení nárezovým plánom alebo laserovým modulom. Rezerva je samostatný parameter firmy (otázka 22), jej výška je otvorená. (Marco, 2026-12-06)

### 26. Kupuje sa tyč a rúra v celých dĺžkach (napr. 6 m) a počítajú sa zvyšky do ceny?

> **D – ako kedy.** Niekedy sa kupujú celé dĺžky a zvyšok ide **na sklad**, niekedy sa kupuje **na presnú dĺžku** (dodávateľ nareže). Od čoho to závisí, Marco neurčil. Pre Robina: spôsob nákupu je voľba pri riadku materiálu v kalkulácii (celá dĺžka so zvyškom na sklad / presná dĺžka); pri celej dĺžke zvyšok pribudne do skladu. Či zvyšok platí zákazník, Marco neuviedol. (Marco, 2026-12-06)

### 27. ★ Odkiaľ brať cenu materiálu za kg (plech, jakle, tyče, rúry) a má sa ukladať s dátumom a dodávateľom?

V šablóne cena plechu ani jaklu nie je. Tá istá guľatina má v dvoch kalkuláciách rôznu cenu.

- A: cenník alebo posledná faktúra dodávateľa, uložená s dátumom a dodávateľom v EOS (napíš ktorého dodávateľa)
- B: priemer z posledných nákupov
- C: zakaždým dopyt pri zákazke, cena ostane iba v kalkulácii

> **A + ďalšie zdroje.** Cena materiálu za kg sa ukladá v EOS **vždy s dátumom a dodávateľom (zdrojom)**. Zdroje:
> 1. **skladová karta**: keď existuje, je tam zapísaný nákup (cena, dátum, dodávateľ),
> 2. **cenník alebo posledná faktúra dodávateľa** (konkrétneho dodávateľa Marco neuviedol),
> 3. **internet**: nejaká priemerná cena (označená ako cena z webu, pozri otázku 29),
> 4. **dopyt** u dodávateľa.
>
> EOS skúša zdroje v tomto poradí (navrhol agent, Marco potvrdil). (Marco, 2026-12-06)

### 28. Ako často sa majú ceny materiálu aktualizovať a kto to robí?

> **Kedy sa cena materiálu aktualizuje:**
> - pri **ponuke** (pri tvorbe ponuky sa cena overí),
> - keď **príde nový materiál** (nákup zapísaný na skladovej karte),
> - keď je cena **staršia ako napr. 2 mesiace** (EOS upozorní).
>
> **Kto:** väčšinou **nákupca**, ale je to vec **oprávnení v EOS**. Každá firma, ktorá bude EOS používať, si to nastaví sama.
>
> Pre Robina: lehota platnosti ceny (predvolene 2 mesiace) a rola, ktorá smie ceny meniť, sú **nastavenia firmy**, nie pevné hodnoty (súvisí s otázkami 6 a 41). (Marco, 2026-12-06)

### 29. Ako zaradiť cenu, ktorú Claude nájde na webe dodávateľa?

Každá hodnota v EOS má zdroj: N (norma), L (literatúra, katalóg), P (prax firmy), V (vlastné meranie).

- A: P s dátumom zistenia
- B: nová trieda „W“ (web, orientačná)
- C: nezaraďovať, iba ako pomôcka pri dopyte u dodávateľa

> **B – nová trieda zdroja „W“ (web, orientačná cena).** Cena z webu sa uloží s dátumom zistenia a odkazom na stránku a je v EOS jasne označená ako orientačná (pozri aj otázku 27, zdroj 3). (Marco, 2026-12-06)

## E. Časy a sadzby

### 30. ★ Pre ktoré operácie má EOS počítať čas najskôr?

Zoraď od najdôležitejšej: rezanie, sústruženie, frézovanie, vŕtanie, brúsenie, zváranie, ohýbanie plechu, pálenie / laser, honovanie, montáž, iné. Začne sa tam, kde je najviac zákaziek alebo kde strácaš najviac času.

> Poradie od najdôležitejšej:
> 1. **rezanie**
> 2. **sústruženie**
> 3. **frézovanie**
> 4. **vŕtanie**
> 5. **brúsenie**
> 6. **zváranie**
>
> Ostatné operácie (ohýbanie plechu, pálenie / laser, honovanie, montáž) Marco nezaradil. (Marco, 2026-12-06)

### 31. ★ Odkiaľ sú vzorce časov v šablóne (napr. rezanie 1 + 0,1·D, sústruženie 15 + 1,1·D)?

- A: vlastná skúsenosť dielne (kto ich nastavil, približne kedy)
- B: z knihy alebo normatívov (napíš názov)
- C: neviem

> **C – neviem.** Odkiaľ sú vzorce časov v šablóne, Marco nevie.
>
> Smer do budúcna: **začať pracovať s knihami alebo normami** (otázka 44). Časy dnes Marco **overuje ručne v programe TPV výpočty Lite** (https://www.riadenievyroby.sk/tpv-vypocty-lite).
>
> Pre Robina: zistiť, z akých zdrojov TPV výpočty Lite počíta, či vie výsledky exportovať a či sa dá použiť ako porovnávací zdroj pre časy v EOS. Agent stránku 2026-12-06 nevedel otvoriť. Kým zdroj vzorcov zo šablóny nie je známy, EOS ich nesmie brať ako overené. (Marco, 2026-12-06)

### 32. Smie ich EOS používať ako „prax firmy“ a na aké diely platia?

Napíš rozsah, napríklad priemery, materiály alebo stroje. Bez rozsahu ich EOS použije iba ako návrh s upozornením.

> **B – iba ako návrh s upozornením**, kým ich nenahradia vzorce z kníh a noriem (otázky 31 a 44). Ako „prax firmy“ ich EOS nepoužíva. (Marco, 2026-12-06)

### 33. Podľa čoho brať reznú rýchlosť a posuv, ak sa má strojný čas počítať?

Strojný čas = dráha / (otáčky × posuv) podľa učebníc obrábania (Kocman, Prokop) a voľnej príručky Sandvik Coromant. Reznú rýchlosť a posuv dáva katalóg nástrojov.

- A: katalóg výrobcu nástrojov, ktoré používate (napíš ktorého: Sandvik, Pramet, Iscar…)
- B: Strojnické tabulky alebo iná kniha (napíš ktorá)
- C: zatiaľ nepočítať, ostať pri vzorcoch zo šablóny

> **TPV výpočty Lite** – rezná rýchlosť a posuv podľa programu, v ktorom Marco dnes časy overuje.
>
> Pre Robina: zistiť, z akých zdrojov TPV výpočty Lite berie rezné podmienky (nadväzuje na otázku 31); kým to nie je známe, hodnoty z neho sú v EOS zdroj P s poznámkou „TPV výpočty Lite“. (Marco, 2026-12-12)

### 34. Ako dnes odhadujete čas zvárania?

- A: podľa dĺžky a veľkosti zvaru (napíš ako)
- B: odhadom podľa skúsenosti
- C: iné

> **Dnes podľa toho, čo povie zvárač.** Dnes však existujú dosť presné vzorce aj na čas zvárania: keď je na výkrese správne zakótovaný typ zvaru a vieme (alebo EOS určí) metódu, vieme veľkosť zvaru, počet vrstiev (koreň, výplň) atď. Výpočtov na zváranie je na internete dosť, sú aj napríklad v TPV výpočty Lite.
>
> Pre Robina: čas zvárania počítať vzorcom z typu a veľkosti zvaru, metódy a počtu vrstiev so zdrojom (napr. TWI, TPV výpočty Lite – zdroj overiť); kým vzorec nie je schválený, ostáva odhad zvárača ako zdroj P. (Marco, 2026-12-12)

### 35. Aký drôt alebo elektródy používate pri zváraní (výrobca, typ, priemer)?

Čas zvárania sa dá počítať z hmotnosti zvaru a výkonu odtavenia (kg za hodinu, uvádza výrobca drôtu) podľa postupu britského inštitútu TWI. K tomu treba ešte podiel času, keď zvárač naozaj zvára.

> **Mení sa od zákazky k zákazke.** Pri bežnom zváraní ocele sa používa drôt **G3Si1, Ø 1,2 mm** (doplnené 2026-12-12; ochranný plyn neuvedený).
>
> Pre Robina: drôt a metóda sú parametre zákazky alebo operácie, nie jedna hodnota pre firmu; výkon odtavenia brať z katalógu zvoleného drôtu. (Marco, 2026-12-12)

### 36. ★ Ktorá sadzba práce platí kedy?

V šablóne je viac sadzieb (Nesortovaný, Prípravky, „doporučený predaj“). Napíš, pre ktoré práce platí ktorá a odkiaľ sú čísla (kalkulácia nákladov, rozhodnutie vedenia…). Samotné sumy zadaj v EOS na stránke Parametre, nie sem.

> V podstate sú iba **dve ceny**:
>
> 1. **Výrobná cena** = cena materiálu + cena práce + spojovací a nakupovaný materiál + prípadne kooperácie. Zloženie si má firma vedieť prispôsobiť.
> 2. **Odporúčaná predajná cena** = výrobná cena × **interný koeficient firmy** (koľko firma pridá pre zákazníka).
>
> Najdôležitejšie je, aby firma, ktorá EOS používa, vedela:
> - **koľko ju bude stáť výroba** daného kusu,
> - **koľko hodín** výroba zaberie,
> - podľa svojho interného koeficientu, **koľko pridať pre zákazníka**.
>
> **Sadzba práce je podľa stroja / pracoviska** (napr. CNC fréza iná než píla).
>
> **Interný koeficient sa mení** podľa viacerých okolností, napríklad:
> - zákazníka,
> - zákazky,
> - kusovej alebo sériovej výroby,
> - toho, či je diel celý v kooperácii, alebo ho vyrába firma sama,
> - a ďalších.
>
> Pre Robina: koeficient nie je jedno číslo. Pri ponuke ho kalkulant musí vedieť nastaviť alebo upraviť; z akých pravidiel sa navrhne predvolená hodnota, Marco zatiaľ neurčil.
>
> Sadzby „Nesortovaný“ a „Prípravky“ zo šablóny Marco ako samostatné pravidlá neuviedol. Pre Robina: koeficient a sadzba práce sú parametre firmy (stránka Parametre), nie pevné čísla v kóde. Marco hovorí o „firme, ktorá bude EOS používať“, pozri aj otázku 6. (Marco, 2026-12-06)

### 37. Aká presnosť odhadu času by ti stačila, aby ti návrh šetril čas?

Napríklad „čas na kus ± 20 % pri sústružení“. „Neviem“ je v poriadku, zistíme to na skúške.

> **± 10 %** na čase. (Marco, 2026-12-12)

### 38. Ktoré stroje máte a aké majú limity?

Napríklad najväčší priemer na píle, najväčšia hrúbka pri pálení, dĺžka na sústruhu. Podľa toho EOS navrhne stroj pre operáciu.

> **EOS nemá byť softvér iba pre našu firmu, ale špecializovaný komerčný softvér pre strojárske firmy.** Každá firma si musí vedieť nakonfigurovať svoju dielňu: stroje a ich parametre.
>
> Príklad z našej dielne: okrem iných strojov máme sústruh na **7 500 mm**, čo v dielňach nie je zvykom, preto máme veľa zákaziek na dlhé obrábanie (hriadele atď.).
>
> Pre Robina: stroje a ich limity (najväčší priemer, dĺžka, hrúbka…) sú nastavenie dielne konkrétnej firmy na stránke Parametre, nie pevné hodnoty v EOS; súvisí s otázkou 6. Zoznam strojov našej dielne Marco zatiaľ nevymenoval. (Marco, 2026-12-12)

### 39. Ktoré operácie idú vždy do kooperácie?

Napríklad nitridácia, farbenie, pálenie plechu.

> **U nás vždy do kooperácie:** nitridácia, kalenie, zinkovanie, žíhanie (tepelné spracovanie vo všeobecnosti), brúsenie dlhých kusov, dierové brúsenie.
>
> Rovnako ako pri otázke 38: to platí pre nás. Firma, ktorá bude raz za EOS platiť, môže mať iné možnosti vo vlastnej dielni.
>
> Pre Robina: zoznam operácií „vždy kooperácia“ je nastavenie firmy, nie pevný zoznam v EOS. (Marco, 2026-12-12)

### 40. Ako prepočítať kalkuláciu skopírovanú z podobnej zákazky s iným množstvom?

Dnes EOS prepočíta kusy a kg pomerom množstiev, časy na kus nechá a upozorní „over podľa výkresov“. Čas nastavenia stroja je v šablóne rozpočítaný do času na kus.

- A: nechať pomer a upozornenie (dnešný stav)
- B: neprepočítavať nič, kusy upravíš ručne
- C: oddeliť čas nastavenia od času na kus (väčšia práca)

> **C – oddeliť čas nastavenia stroja od času na kus.** Pri inom počte kusov sa prepočíta iba čas na kus, nastavenie ostane raz za zákazku. Pre Robina: zmena modelu kalkulácie (väčšia práca), samostatná úloha. (Marco, 2026-12-12)

## F. Skutočné časy a staré zákazky

### 41. ★ Máte niekde skutočné časy zo zákaziek, a chceš ich po dokončení zákazky zapisovať do EOS?

Žiadna zákazka v EOS nemá skutočné časy z dielne. Bez nich sa nedá overiť, či vzorce a kalkulácia sedia. V kalkulácii je na to pripravený stĺpec „Skutočne min/ks“.

- A: áno, sú v … (výkaz, dochádzka na zákazku, ERP, papier), a do EOS ich bude zapisovať (kto?)
- B: nie sú, ale vieme ich začať zapisovať (kto?)
- C: zatiaľ nie

> **A – áno.** Skutočné časy zo zákaziek existujú a budú sa po dokončení zákazky zapisovať do EOS (stĺpec „Skutočne min/ks“).
>
> **Kto zapisuje:** ten, kto to bude mať na starosti a **bude mať na to práva**, napríklad **predajca alebo majster**.
>
> Pre Robina: zapisovanie skutočných časov je **samostatné oprávnenie** priradené role (predajca, majster…), nie konkrétnemu menu (pozri časť H – Parametre a oprávnenia). Kde sú skutočné časy dnes vedené (výkaz, dochádzka, ERP, papier), Marco zatiaľ neuviedol. (Marco, 2026-12-06)

### 42. Môžeš dodať 10 až 20 hotových zákaziek s excelovou kalkuláciou, ideálne aj so skutočnými časmi?

Na nich vyskúšame čítanie výkresu, návrh materiálu aj časov skôr, než sa použijú naostro. Claude nebude vidieť, čo ste vtedy kúpili, a porovnáme to. Čísla zákaziek povedz Robinovi.

- A: áno, koľko a kedy
- B: áno, iba niektoré druhy (napíš ktoré)
- C: nie, lebo …

> **A – áno.** Počet a termín Marco neuviedol; čísla zákaziek povie Robinovi. (Marco, 2026-12-12)

### 43. Čo s excelovou šablónou kalkulácie?

Kalkulácie vznikajú kopírovaním starých, preto v nich ostávajú zvyšky a rôzne sadzby.

- A: opravíš šablónu a Excel sa ešte nejaký čas používa popri EOS
- B: Excel prestaneš používať a kalkuluješ iba v EOS
- C: nechať ako je, EOS chyby pri importe ukáže

> **B – Excel prestane používať, kalkuluje sa iba v EOS.** (Marco, 2026-12-12)

## G. Knihy, normy a katalógy

Vzorce sú v knihách a voľných príručkách, hodnoty do nich dávajú katalógy a vaša dielňa. EOS pri každom vzorci uvedie zdroj, a ak je to kniha, aj vydanie a stranu.

### 44. ★ Aké knihy, tabuľky alebo normatívy reálne používate? Máte Strojnické tabulky (Leinveber, Vávra, Albra) a ktoré vydanie?

Rok vydania je na prvej strane. Rôzne vydania majú iné strany a niekde iné hodnoty. Posledné vydanie, ktoré sme našli, je z roku 2021 (ISBN 978-80-7361-124-8). Kniha sa nedá legálne stiahnuť, iba kúpiť.

- A: máme, vydanie z roku …, ďalej používame …
- B: nemáme, treba kúpiť
- C: máme inú knihu tabuliek (napíš akú)

> Marco: používať **Strojnícke tabuľky, normy (európske EN, ISO) a označenia ako AISI**; agent mal urobiť prehľad, čo má strojár používať. Firma dnes má k dispozícii PDF Leinveber–Vávra, Albra 2003 (1. vyd., ISBN 80-86490-74-2); vlastný kúpený výtlačok zatiaľ neuviedol.
>
> **Návrh zdrojov pre EOS (prehľad agenta 2026-12-06, Marco potvrdí pri kontrole):**
>
> | Na čo | Zdroj | Poznámka |
> | --- | --- | --- |
> | Tabuľky (rozmery, tolerancie, polotovary, označovanie) | **Leinveber, Vávra: Strojnické tabulky, Albra, 2021**, ISBN 978-80-7361-124-8 | posledné nájdené vydanie; každé vydanie sa aktualizuje podľa noriem. Kúpiť, v EOS uvádzať vydanie a stranu. |
> | To isté po slovensky (voliteľne) | Vávra, Leinveber, Veselovský: Strojnícke tabuľky pre SPŠ strojnícke, Alfa-press 2006, 5. vyd., ISBN 80-89223-07-9 | staršie; iba ak firma chce slovenskú verziu |
> | Materiály, polotovary, technológie (voliteľne) | Řasa a kol.: Strojnické tabulky 2 (otázka 45) | |
> | Označovanie ocelí | **STN EN 10027-1** (značky) a **STN EN 10027-2** (čísla ocelí, napr. 1.0570) | kupuje sa na normy.normoff.gov.sk |
> | Prevod EN ↔ DIN ↔ AISI/SAE ↔ JIS | prevodné tabuľky výrobcov nástrojov (napr. Mitsubishi, Misumi) | iba orientačne, nie norma; ekvivalent nemusí byť zhodný |
> | Rozmery a hmotnosti polotovarov | EN 10058 (plochá), EN 10059 (štvorcová), EN 10060 (kruhová), EN 10210-2 / 10219-2 (jakle), EN 10029 (plech) | už v MET-001 |
> | Zjednodušené označovanie tyčí a profilov | ČSN/STN EN ISO 5261 | otázka 17 |
> | Rezné podmienky a strojné časy | **Sandvik Coromant: Příručka obrábění – kniha pro praktiky** (Scientia 1997) a online kalkulačky / CoroPlus ToolGuide; Kocman, Prokop: Technologie obrábění (CERM 2002) | Kocman–Prokop už v MET-001 |
> | Overenie časov v praxi | TPV výpočty Lite (otázka 31) | zdroj vzorcov programu treba zistiť |
>
> Pre Robina: každý vzorec a hodnota v EOS uvádza zdroj s vydaním a stranou; pirátske kópie kníh a noriem sa ako zdroj v repozitári neukladajú. (Marco, 2026-12-06; prehľad zdrojov agent)

### 45. Máme kúpiť aj druhý diel (Řasa: Strojnické tabulky 2 – materiály, polotovary, technológie)?

- A: áno
- B: nie, stačí prvý diel
- C: neviem, najprv chcem vidieť obsah

> **A – áno, kúpiť** aj druhý diel (Řasa: Strojnické tabulky 2). (Marco, 2026-12-12)

### 46. Hodí sa vám nemecká kniha Tabellenbuch Metall?

Časť výkresov je nemecká. Kniha používa normy DIN a nemecké názvy.

- A: áno
- B: nie
- C: neviem

> **A – áno**, Tabellenbuch Metall sa hodí (nemecké výkresy, normy DIN). (Marco, 2026-12-12)

### 47. Kto vo firme bude knihy a normy „vlastniť“ a kontrolovať hodnoty prepísané do EOS?

Kým hodnotu niekto neporovná s knihou, ostane v EOS ako „návrh“.

> **Technológ / kalkulant.** Kým hodnotu z knihy neporovná s knihou, ostáva v EOS ako návrh. (Marco, 2026-12-12)

### 48. Máte prístup k normám STN / EN / DIN?

- A: predplatné (napíš kde)
- B: iba niektoré normy na papieri alebo v PDF (napíš ktoré)
- C: kupujeme jednotlivo, keď treba
- D: nemáme

> **B – niektoré normy máme na papieri.** Dajú sa nájsť aj na internete, aj keď nie v celom rozsahu.
>
> Pre Robina: ako zdroj v EOS (trieda N) uvádzať iba normu, ktorú firma má (papier alebo kúpené PDF), s číslom a rokom vydania; útržky noriem z internetu iba ako orientácia, kým sa norma nekúpi (pozri otázku 44). (Marco, 2026-12-12)

### 49. Ktoré normy kúpiť ako prvé?

Vyber, doplň alebo škrtni:

- DIN 6935 + doplnok Beiblatt 1: rozvinutá dĺžka ohnutého plechu
- EN 10210-2: rozmery a hmotnosti jaklov za tepla
- EN 10219-2: rozmery a hmotnosti jaklov za studena
- EN ISO 13920: všeobecné tolerancie zváraných konštrukcií
- iná: …

> **Žiadne normy zatiaľ nekupovať.** Nájsť, čo sa dá nájsť na internete. Keď EOS vyhodnotí, že potrebuje nejakú normu, napíše poznámku.
>
> Pre Robina: EOS pri hodnote, ktorá by mala zdroj v norme, ktorú firma nemá, zobrazí poznámku „potrebná norma …“ (číslo normy) a hodnotu nechá ako návrh. Z internetu brať iba legálne voľne dostupné zdroje (výťahy výrobcov, katalógy dodávateľov, verejné tabuľky); pirátske kópie noriem sa ako zdroj nepoužívajú (otázka 44). (Marco, 2026-12-12)

### 50. Keď sa kniha a vaša prax líšia, čo má EOS ukázať ako predvolené?

- A: knihu (prax ako alternatíva)
- B: prax firmy (kniha ako alternatíva na porovnanie)
- C: obe vedľa seba a vyberám zakaždým

> **A – predvolene kniha alebo norma**, prax firmy ako alternatíva, ktorú môže kalkulant zvoliť. (Marco, 2026-12-12)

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

> **Nie, navrhnite.** Vlastný vzor ponuky nemáme. (Marco, 2026-12-12)

### 55. Má byť v ponuke DPH?

- A: iba ceny bez DPH
- B: bez DPH, DPH a spolu s DPH

> **Závisí od toho, ako firma funguje** – nevytvárame úplne nový svet. Väčšinou sa do ponúk dáva cena **bez DPH aj s DPH**; treba si overiť bežnú prax.
>
> Pre Robina: predvolene bez DPH, DPH a spolu s DPH; zobrazenie DPH je nastavenie firmy (platca / neplatca, sadzba podľa platného zákona, nie pevné číslo v kóde). (Marco, 2026-12-12)

### 56. Aké podmienky majú byť pod položkami?

Napríklad platnosť ponuky, splatnosť, dodacia podmienka (napr. EXW dielňa), záruka. Napíš texty, ktoré používaš, alebo „žiadne“.

> **Nájsť bežnú prax.** Klasicky sa dávajú právnické formulácie: koľko dní je ponuka platná, že pri zmene požiadavky sa môže zmeniť cena a podobne.
>
> Pre Robina: podmienky ponuky sú texty v nastavení firmy; agent navrhne predvolené znenie podľa bežnej praxe, firma ho upraví. (Marco, 2026-12-12)

### 57. Má byť pri položke aj cena za kus, alebo iba cena spolu?

- A: množstvo, cena za kus a spolu
- B: iba množstvo a spolu

> **A – množstvo, cena za kus a spolu.** (Marco, 2026-12-12)

### 58. Kto doplní údaje firmy (IČO, DIČ, banka, kontakt, logo) do EOS?

Ukladajú sa iba na serveri EOS, nie do gitu.

> **Každá firma sama** v nastaveniach firmy v EOS. (Marco, 2026-12-12)

## J. Laser (preskoč, ak laser zatiaľ neriešite)

Stránka **Laser** z DXF spočíta dĺžku rezu, prepichy a plochu. Čas na kus = dĺžka rezu ÷ rýchlosť rezu + prepichy × čas prepichu + kontúry × presun + manipulácia. Cena = čas × sadzba stroja + plech + ohyby, celé × (1 + prirážka); za zákazku raz príprava, nastavenie ohraňovačky a doplatok do minima.

### 59. Sedí tento výpočet s tým, ako dnes počítate laser?

- A: áno
- B: áno, ale niečo chýba alebo prebýva (napr. plyn, odhrotovanie, rovnanie)
- C: počítame inak (opíš)

> **C – počítame inak.** Dnes väčšinou počítame **pevnú cenu za kg**. Laser je skôr doplnok pre firmy, ktoré budú laserom disponovať.
>
> Pre Robina: modul Laser je voliteľný doplnok pre firmy s laserom (nastavenie firmy); pre firmy bez laseru treba spôsob „pevná cena za kg“ (cena za kg je parameter firmy so zdrojom). (Marco, 2026-12-12)

### 60. Ako počítať spotrebu plechu?

- A: obdĺžnik okolo dielu + medzera
- B: netto plocha × koeficient odpadu
- C: celé tabule (treba doplniť rozmery tabúľ)
- D: iné

> **B – netto plocha × koeficient odpadu.** (Marco, 2026-12-12)

### 61. Dávate zľavu za množstvo?

- A: nie, stačí, že sa príprava rozloží do viac kusov
- B: áno, pásma podľa počtu kusov (napíš pásma a odkiaľ sú)
- C: inak

> **A – nie**, stačí, že sa príprava rozloží do viac kusov. (Marco, 2026-12-12)

### 62. Ako počítať ohyby?

Dnes: cena za ohyb × ohyby × kusy + jedno nastavenie ohraňovačky za zákazku.

- A: tak je to dobre
- B: cena ohybu závisí od dĺžky ohybu alebo hrúbky (napíš ako)
- C: iné

> **A – tak je to dobre.** (Marco, 2026-12-12)

### 63. Na čo sa počíta prirážka?

- A: na všetko (laser, materiál, ohyby); príprava a minimum bez prirážky (dnešný stav)
- B: iba na prácu, materiál v nákupnej cene
- C: iná na materiál a iná na prácu

> **A – na všetko** (laser, materiál, ohyby); príprava a minimum bez prirážky. (Marco, 2026-12-12)

### 64. Počítate cenu s prirážkou, alebo s cieľovou maržou?

Prirážka 25 % z nákladu = marža 20 % z predajnej ceny.

- A: prirážka (dnes predvolené)
- B: cieľová marža
- C: podľa zákazníka alebo zákazky

> **A – prirážka z nákladu.** (Marco, 2026-12-12)

### 65. Odkiaľ zoberiete rýchlosti rezu a časy prepichu?

- A: technologické tabuľky výrobcu stroja
- B: vlastné merania na stroji
- C: odhad technológa, neskôr overíme meraním
- D: z CAM programu (napíš ktorého)

> **A – technologické tabuľky výrobcu stroja** (zdroj L). (Marco, 2026-12-12)

### 66. Ktoré materiály a hrúbky má kalkulačka ponúkať?

Napr. „oceľ S235 1–20 mm, nerez 1–10 mm, hliník 1–8 mm“.

> Napríklad **oceľ S235 1–20 mm**, ďalej hliník, nerez, oceľový plech; oceľ môže byť aj **S355**, niektoré hrúbky až **100 mm**. Ale **nech si to nastaví každá firma**.
>
> Pre Robina: ponúkané materiály a rozsahy hrúbok sú nastavenie firmy (profil materiálu v Laser → Sadzby a zdroje). (Marco, 2026-12-12)

### 67. Ako označujete revízie dielu, keď ich zákazník nemá?

- A: prázdne („–“)
- B: „A“, „B“…
- C: dátumom alebo číslom dopytu
- D: inak

> **C – dátumom alebo číslom dopytu.** (Marco, 2026-12-12)

### 68. Čo z DXF sa nemá rezať a ako to rozlíšiť?

Dnes EOS preskočí texty a kóty, vrstvy nerozlišuje.

- A: podľa názvov vrstiev (napíš aké používate)
- B: podľa farieb čiar
- C: vždy čistiť v CAD pred nahratím
- D: iné

> **A – podľa názvov vrstiev** (napr. CUT = rez, BEND = ohyb, ostatné ignorovať). Konkrétne názvy vrstiev Marco zatiaľ neuviedol; pre Robina: názvy vrstiev sú nastavenie firmy. (Marco, 2026-12-12)

### 69. Ktoré diely sa smú schváliť na výrobu?

Dnes iba plochý diel bez chýb.

- A: tak je to dobre
- B: aj ohýbané diely, ak technológ potvrdí rozvin
- C: iné

> **B – aj ohýbané diely**, ak technológ potvrdí rozvin (ohybové čiary nie sú v reze). (Marco, 2026-12-12)

### 70. Najmenšia diera alebo výrez, ktorý viete rezať

- A: stačí jedno číslo na profil materiálu
- B: podľa hrúbky (napíš pravidlo a zdroj)
- C: nekontrolovať

> **A – jedno číslo na profil materiálu** (zadá sa v sadzbách so zdrojom). (Marco, 2026-12-12)

### 71. Príprava a minimum pri viacerých dieloch v zákazke

Dnes má každý diel vlastnú prípravu aj minimum.

- A: príprava aj minimum raz za zákazku
- B: príprava za každý diel, minimum za zákazku
- C: tak je to dobre

> **A – príprava aj minimum raz za celú zákazku** (treba upraviť výpočet). (Marco, 2026-12-12)

### 72. Ktorí dodávatelia laseru a aký formát od nás chcú?

EOS pripraví ZIP (DXF + zoznam dielov) a koncept e-mailu. Dodávateľov doplň aj v EOS → Dodávatelia.

> **Ntec Zvolen** alebo **Ares Zvolen**, formát **DXF**. Pre Robina: doplniť ich v EOS → Dodávatelia (kontakty overiť). (Marco, 2026-12-12)

### 73. Čo pripočítať k cene dodávateľa laseru?

Dnes: jeho cena × kusy + jednorazový poplatok + naše ohyby + prirážka + príprava + minimum.

- A: tak je to dobre
- B: aj dopravu alebo manipuláciu (napíš ako)
- C: iné

> **B – pripočítať aj dopravu alebo manipuláciu.** Sadzby treba **nájsť na webe podľa rozmeru a hmotnosti (kg)** a dopracovať. Pre Robina: agent nájde verejné sadzby dopravy podľa rozmeru a kg (zdroj s dátumom), cena dopravy bude parameter firmy. (Marco, 2026-12-12)

### 74. Ako sa majú dostať diely do CAM a späť skutočné časy?

- A: výrobný balík do priečinka, časy z CSV (napíš aký CAM a čo vie vypísať)
- B: zatiaľ netreba, stroj ešte nemáme
- C: iné

> **B – zatiaľ netreba**, vlastný laser nemáme; riešiť pri firmách s laserom. (Marco, 2026-12-12)

### 75. Majú skutočné časy z laseru meniť sadzby automaticky?

- A: nie, iba ukázať odchýlku (dnešný stav)
- B: navrhnúť novú rýchlosť rezu po N meraniach (napíš N)

> **B – navrhnúť novú rýchlosť rezu po N meraniach**; sadzbu potvrdí človek. **N = 10** meraní. (Marco, 2026-12-12)

### 76. Čo má pri laseri prísť ako ďalšie?

- A: súhrn výrobného balíka a ponuky v PDF
- B: zoznam dielov od zákazníka z Excelu / CSV
- C: kalkulačka na webe pre zákazníkov (samostatné rozhodnutie)
- D: nič, najprv vyskúšať na reálnych zákazkách

> **C – kalkulačka na webe pre zákazníkov** (ako na itkap.sk). Pre Robina: samostatné rozhodnutie cez ADR, EOS je dnes iba interný (verejný prístup, bezpečnosť). (Marco, 2026-12-12)

## K. Bežná práca a úspech

### 77. Opíš jednu bežnú zákazku od dopytu po odovzdanie.

Kroky v poradí: kto čo robí, v akom programe a koľko to zhruba trvá. Bez mena zákazníka.

> 1. Príde **dopyt od firmy**: s výkresom, so skicou alebo iba slovne (napr. pri hydraulickom valci). Tak je to u nás, inde to môže byť inak.
> 2. **Predajcovia** komunikujú s klientom a materiály prepošlú nám, **konštruktérom a technológom**.
> 3. Pozrieme výkres, **navrhneme výrobný postup, načasujeme**, nájdeme materiál (sklad, alebo dopyt cez **nákupcov**).
> 4. Hotovú **cenovú ponuku** pošleme predajcom, tí ju pošlú klientovi.
> 5. Keď klient **akceptuje**, zákazka sa vráti k nám: zaradíme ju do výroby, dáme **odpísať a narezať materiál**, založíme **pracovný list** k zákazke s presným postupom, vytlačíme výkres.
> 6. Ideme na **prvé pracovisko**, kde sa robí prvý úkon, a vysvetlíme, čo a ako.
> 7. Hotový diel ide na **bránu na expedíciu**.
> 8. Zoberieme zákazkový list a v **MRP** zadáme reálne časy výroby, náklady na materiál a podobne, aby sme vedeli, koľko nás zákazka stála, a zmeníme stav na **vybavené**.
>
> Pre Robina: skutočné časy sa dnes zapisujú do MRP (doplnenie k otázke 41); systém sa volá MRP (Marco, 2026-12-12). Pracovný list s postupom a zmena stavu zákazky sú kroky, ktoré EOS môže prevziať. (Marco, 2026-12-12)

### 78. Kde dnes strácaš najviac času alebo kde vznikajú chyby?

Jeden až tri konkrétne príklady.

> **Čakanie na materiál, zlý postup, kooperácie.** (Marco, 2026-12-12)

### 79. S čím iným musí EOS spolupracovať?

Fakturácia, účtovníctvo, ERP, CAD, Excel, e-mail. Pri každom: vymieňať údaje, alebo stačí, že budú vedľa seba.

> - **MRP**: áno (výmena údajov, napr. reálne časy a náklady – otázka 77).
> - **CAD**: možno v ďalšej fáze, napríklad tvorba výkresov hydrauliky iba z textového zadania.
> - **E-mail**: asi v poriadku tak, ako je.
>
> (Marco, 2026-12-12)

### 80. Na ktorej zákazke EOS prvýkrát použiješ naostro, od dopytu po ponuku?

Stačí číslo `JOB-…` alebo „najbližší nový dopyt“.

> **Najbližší nový dopyt.** (Marco, 2026-12-12)

### 81. Čo budeš chcieť o 3 mesiace vedieť ukázať, aby si povedal, že EOS sa oplatil?

Ak vieš, napíš aj, ako by sa to dalo zmerať.

> - **dobrá cenová ponuka do pár minút**,
> - **dobre analyzované výkresy**,
> - **technologický postup**.
>
> (Marco, 2026-12-12)

### 82. Čo by EOS urobilo horším než dnešný stav?

Napríklad veľa klikania, pomalé zadávanie, nedôvera k cene, potreba internetu v dielni.

> **Neviem.** (Marco, 2026-12-12)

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
