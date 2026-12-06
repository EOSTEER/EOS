# Otázky: knihy, normy a katalógy ako zdroje vzorcov

**Prečo:** EOS smie počítať iba podľa vzorcov a hodnôt so zdrojom (MET-001, ADR-0034). Podľa odpovedí sa rozhodne, ktoré knihy a normy firma kúpi, ako sa na ne bude EOS odvolávať a ktoré vzorce doplníme ako prvé.
**Od:** agent (Claude) pre Robina · **Pre:** Marco · **Čo sa s odpoveďami stane:** zapíše sa zoznam zdrojov firmy do MET-001 (trieda L = literatúra, N = norma), podľa neho sa doplnia vzorce na stránku Parametre ako návrhy na tvoje schválenie
**Dátum:** 2026-12-06

## Súvislosti

Doteraz má EOS vzorce pre hmotnosť polotovaru (podľa noriem) a strojný čas (podľa učebnice Kocman, Prokop). Chceme ich viac: obrábanie, zváranie, ohýbanie, hmotnosti profilov. Vzorce sú v knihách a voľných príručkách (napr. Sandvik Coromant pre obrábanie, britský inštitút TWI pre zváranie). Hodnoty, ktoré sa do nich dosadzujú, však pochádzajú z katalógov nástrojov, drôtov a z vašej dielne.

Najčastejšie používaná kniha v Česku a na Slovensku sú **Strojnické tabulky** (Leinveber, Vávra, vydavateľstvo Albra). Nie sú voľne na stiahnutie, dajú sa iba kúpiť. Posledné vydanie, ktoré sme našli, je z roku 2021 (ISBN 978-80-7361-124-8, asi 940 strán). Existuje aj druhý diel o materiáloch, polotovaroch a technológiách (Řasa a kol., 2007).

Niektoré veci sa už pýtame v dotazníku `2026-12-05_vzorce-a-zdroje_otazky.md` (otázky 6, 16 a 21). Ak si ich už vyplnil, tu ich preskoč.

„Neviem“ je platná odpoveď.

## Ako odpovedať

V priečinku EOS napíš Claudovi:

```text
Prejdime spolu dotazník docs/handoff/2026-12-06_zdroje-a-kniznica_otazky.md. Pýtaj sa ma po jednej otázke.
```

Odpoveď sa zapíše pod otázku (riadok `>`) až po tvojom „áno“. **Mená zákazníkov a ceny zo zákaziek nepíš.** Súbor ide do gitu.

## Knihy

### 1. Máte vo firme Strojnické tabulky? Ak áno, ktoré vydanie (rok na prvej strane)?

_Prečo na tom záleží: EOS pri každom vzorci uvedie knihu, vydanie a stranu. Rôzne vydania majú iné strany a niekde aj iné hodnoty._

- A: áno, vydanie z roku …
- B: nie, treba kúpiť
- C: máme inú knihu tabuliek (napíš akú)

>

### 2. Máme kúpiť aj druhý diel (Řasa: Strojnické tabulky 2 – materiály, polotovary, technológie)?

- A: áno, hodí sa na polotovary a technológie
- B: nie, stačí prvý diel
- C: neviem, najprv chcem vidieť obsah

>

### 3. Hodí sa vám aj nemecká kniha Tabellenbuch Metall?

_Prečo na tom záleží: časť výkresov je nemecká (napr. „Verriegelung Haken“). Kniha používa rovnaké normy DIN a nemecké názvy._

- A: áno
- B: nie, stačí česká
- C: neviem

>

### 4. Kto vo firme bude knihy „vlastniť“ a kontrolovať prepis hodnôt do EOS?

_Prečo na tom záleží: keď sa hodnota z tabuľky prepíše do EOS, musí ju niekto porovnať s knihou, inak to ostane „návrh“._

>

## Normy

### 5. Máte prístup k normám STN / EN / DIN (predplatné, papierové normy, nič)?

- A: máme predplatné (napíš kde, napr. ÚNMS SR)
- B: máme iba niektoré normy na papieri alebo v PDF (napíš ktoré)
- C: nemáme, kupujeme jednotlivo, keď treba
- D: nemáme vôbec

>

### 6. Ktoré normy chceš kúpiť ako prvé?

Návrh, ktoré by EOS hneď využil (vyber, doplň alebo škrtni):

- DIN 6935 + doplnok Beiblatt 1 – rozvinutá dĺžka ohnutého plechu
- EN 10210-2 – rozmery a hmotnosti jaklov za tepla
- EN 10219-2 – rozmery a hmotnosti jaklov za studena
- EN ISO 13920 – všeobecné tolerancie zváraných konštrukcií
- iná: …

>

## Katalógy výrobcov

### 7. Nástroje ktorých výrobcov používate na sústruženie, frézovanie a vŕtanie?

_Prečo na tom záleží: rezná rýchlosť a posuv sa berú z katalógu výrobcu nástroja. Bez neho EOS strojný čas nespočíta, iba ho odhadne podľa šablóny._

>

### 8. Aký drôt alebo elektródy používate pri zváraní (výrobca, typ, priemer)?

_Prečo na tom záleží: čas zvárania sa počíta z hmotnosti zvaru a výkonu odtavenia (kg za hodinu). Ten uvádza výrobca drôtu pri danom prúde._

>

### 9. Ktorý dodávateľ plechov a profilov má katalóg s hmotnosťami, ktorému veríte?

- A: dodávateľ … (katalóg na webe alebo v PDF)
- B: berieme hmotnosti z noriem
- C: neviem

>

## Ako EOS so zdrojmi zaobchádza

### 10. Keď sa kniha a vaša prax líšia, čo má EOS ukázať ako predvolené?

- A: knihu (prax ako alternatíva, ktorú môžeš zvoliť)
- B: prax firmy (kniha ako alternatíva pre porovnanie)
- C: obe vedľa seba a zakaždým vyberám ja

>

### 11. Smie EOS prepisovať celé tabuľky z kníh (napr. reznej rýchlosti pre všetky materiály), alebo iba hodnoty, ktoré naozaj používate?

_Prečo na tom záleží: knihy sú chránené autorským právom. Jednotlivé hodnoty s odkazom na stranu sú v poriadku, prepis celých tabuliek do EOS radšej nie._

- A: iba hodnoty, ktoré používame, s odkazom na stranu
- B: neviem, rozhodne Robino

>

### 12. Ktoré vzorce chceš doplniť ako prvé?

Vyber poradie (1 = najskôr):

- strojný čas sústruženia, vŕtania, frézovania (Sandvik, Kocman–Prokop)
- čas zvárania z hmotnosti zvaru (TWI)
- rozvinutá dĺžka ohybu plechu (DIN 6935)
- hmotnosť jaklov a profilov z tabuliek noriem
- iné: …

>

## Ešte niečo?

Používate ešte nejakú knihu, tabuľku, Excel alebo pravidlo „od starého majstra“, ktoré by mal EOS poznať?

>
