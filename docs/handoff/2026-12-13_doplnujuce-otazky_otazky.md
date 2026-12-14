# Otázky: doplnenie k tvojim odpovediam z 12. 12.

**Prečo:** pri implementácii tvojich odpovedí ostali veci, ktoré nejdú spraviť bez tvojho rozhodnutia. Nie je to technický problém, ide o to, ako to má fungovať v praxi.
**Od:** agent (Claude) · **Pre:** Marco · **Čo sa s odpoveďami stane:** podľa nich sa doplní výpočet v kalkulácii, laseri a ponuke; kde treba, vznikne ADR.
**Dátum:** 2026-12-13

## Súvislosti

Väčšinu tvojich odpovedí zo spoločného dotazníka sme už dali do EOS (PR #52 a #54): čas nastavenia stroja raz za zákazku, výrobná a predajná cena s koeficientom, spôsob nákupu tyče, laser s prípravou raz za zákazku a netto plochou, dôvernosť zákazky a ďalšie. Pri niektorých veciach však chýba rozhodnutie, ako presne to má počítať. Tie sú nižšie, najdôležitejšie prvé (otázky 18 a 19 pribudli neskôr v ten istý deň). Zo spoločného dotazníka ostávajú otvorené ešte otázky **51–53** (oprávnenia) a **83**.

## Ako odpovedať

Stačí napísať odpoveď pod otázku (riadok `>`), alebo ju povedať agentovi. „Neviem“ alebo „nie som si istý“ je v poriadku, napíš to radšej, než otázku preskočiť.

## A. Cena a ponuka

### 1. Čo si má firma vedieť prispôsobiť v zložení výrobnej ceny (otázka 36)?

Napísal si, že výrobná cena = materiál + práca + spojovací a nakupovaný materiál + prípadne kooperácie a že „zloženie si má firma vedieť prispôsobiť“. Dnes EOS sčíta všetko a celé to vynásobí koeficientom.

- **A:** stačí zapnúť alebo vypnúť jednotlivé časti (napr. kooperácie nezarátať do výrobnej ceny),
- **B:** niektoré časti s iným koeficientom (napr. nakupované diely s menšou prirážkou ako vlastná práca),
- **C:** pridať vlastné položky firmy (napr. réžia, balenie) ako percento alebo sumu,
- **D:** tak, ako je to dnes, stačí.

>

### 2. Na čom má platiť presnosť ± 10 % (otázka 37)?

- **A:** na čase každej operácie,
- **B:** na čase celej zákazky (jednotlivé operácie môžu byť ďalej),
- **C:** na cene ponuky.

_Prečo na tom záleží: podľa toho EOS vyhodnotí, či odhad času „sedí“, a ukáže, kde sa mýli._

>

### 3. Ako zapracovať prípravu a doplatok do minima pri laseri do ceny dielov (otázky 61, 71)?

Dnes ich EOS rozloží do cien dielov podľa toho, akú časť ceny zákazky diel tvorí (drahší diel nesie viac).

- **A:** podľa podielu na cene (tak je to dnes),
- **B:** rovnomerne na všetky kusy zákazky,
- **C:** ako samostatný riadok v ponuke („príprava zákazky“), cena dielu bez nej.

>

### 4. Keď majú diely jednej zákazky rôzne laserové profily s inou prípravou alebo minimom, ktorú hodnotu brať?

- **A:** najvyššiu (tak je to dnes),
- **B:** prípravu z každého profilu raz (napr. dva stroje = dve prípravy),
- **C:** iné.

>

### 5. Pevná cena za kg pri laseri (otázka 59): z akej hmotnosti sa počíta?

- **A:** z hmotnosti hotového dielu (netto),
- **B:** zo spotrebovaného plechu (netto × koeficient odpadu),
- **C:** z hmotnosti, ktorú uvedie dodávateľ v ponuke.

>

### 6. Zahŕňa pevná cena za kg aj rezanie, alebo iba materiál?

- **A:** materiál aj rezanie spolu,
- **B:** iba materiál, rezanie zvlášť,
- **C:** iné.

>

### 7. Ako sa má počítať doprava (otázka 73)?

- **A:** paušál za zákazku,
- **B:** podľa hmotnosti (kg),
- **C:** podľa vzdialenosti a hmotnosti,
- **D:** cena dopravcu z jeho cenníka (napíš, ktorého),

a vozíte vlastným autom, alebo cez dopravcu?

>

## B. Materiál

### 8. Kedy kupovať celú dĺžku tyče a kedy presnú dĺžku (otázka 26)?

- **A:** podľa toho, aký dlhý zvyšok ostane (hranicu zadá firma),
- **B:** podľa materiálu (bežný, čo sa drží na sklade → celá dĺžka; neštandardný → presná),
- **C:** rozhodne kalkulant pri každej zákazke (tak je to dnes).

>

### 9. Kto platí zvyšok z celej dĺžky?

- **A:** zákazník (v cene je celá tyč),
- **B:** firma (v cene je iba spotrebovaná časť, zvyšok ide na sklad),
- **C:** podľa toho, či sa zvyšok dá použiť inde.

>

### 10. Aká je rezerva (otázka 25) a z čoho sa počíta?

Napíš výšku, z čoho sa počíta (napr. z materiálu, z času, z celej ceny) a odkiaľ hodnota je (prax firmy, kniha…).

>

### 11. Odpad pri zvarencoch: zapísať 10 % ako odhad firmy?

V odpovedi na otázku 25 si spomenul približne 10 %, ktoré nemusí platiť vždy.

- **A:** áno, ako odhad firmy (zdroj P), kalkulant ho môže zmeniť pri zákazke,
- **B:** nie, zatiaľ bez hodnoty, kalkulant zadá pri každej zákazke,
- **C:** iná hodnota (napíš aj zdroj).

>

## C. Zváranie, časy a stroje

### 12. Aký ochranný plyn a metóda zvárania idú s drôtom G3Si1 Ø 1,2 mm (otázka 35)?

Stačí typ, nie číslo (napr. MAG so zmesou Ar + CO₂, alebo čisté CO₂).

>

### 13. Vieš ukázať program TPV výpočty Lite (otázky 31, 33, 34)?

Chceš, aby EOS počítalo rezné podmienky a čas zvárania ako tento program. Aby sme nevymýšľali vzorce, potrebujeme vidieť, z čoho program vychádza.

- **A:** áno, môžem poslať snímky obrazovky (vstupy, výsledok, prípadne odkaz na zdroj v programe),
- **B:** pošlem návod alebo dokumentáciu programu,
- **C:** Robino sa môže pozrieť priamo u mňa,
- **D:** iné.

>

### 14. Ktoré stroje má vaša dielňa a aké majú limity (otázka 38)?

Stačí pre každý stroj: názov, druh (sústruh, frézka, píla…), hlavný limit (napr. najväčší priemer × dĺžka) a odkiaľ ho máš (návod stroja, štítok, prax). Formulár na zadanie pripravíme (ADR-0042).

>

## D. Oprávnenia a staré kalkulácie

### 15. Kto smie meniť dôvernosť zákazky a koeficient pri zákazke?

Dnes to smie každý prihlásený. Kto zníži dôvernosť z najvyššej, môže potom zapnúť AI bez výslovného povolenia (zmena sa zapíše). Súvisí s otázkami 51–53.

- **A:** nechať tak, kým nebudú roly (otázky 51–53),
- **B:** iba ľudia, ktorých firma určí (rovnako ako pri cenách materiálu),
- **C:** znížiť najvyššiu dôvernosť smie iba ten, kto smie povoliť AI pri takej zákazke.

>

### 16. Staré kalkulácie nemajú čas nastavenia stroja oddelený (otázka 40). Čo s nimi?

Pri kópii s iným množstvom sa u nich nastavenie prepočíta s kusmi (EOS na to upozorní).

- **A:** nechať tak, kalkulant pri kópii rozdelí čas ručne (tak je to dnes),
- **B:** pri kópii sa EOS pri každej operácii opýta na čas nastavenia,
- **C:** iné.

>

## E. Laser (nižšia priorita, vlastný laser zatiaľ nemáte)

### 17. Čo zahŕňa skutočný čas z laseru, podľa ktorého EOS po 10 meraniach navrhne novú rýchlosť rezu (otázka 75)?

- **A:** iba čas rezu,
- **B:** celý čas na kus vrátane prepichov, presunov a manipulácie,
- **C:** neviem, rozhodne firma s laserom.

>

## F. Doplnené 2026-12-13 (pri implementácii nastavení firmy)

### 18. Ktoré limity strojov má EOS kontrolovať automaticky (otázka 38)?

Stroje a ich limity sa dajú zapísať v Nastaveniach firmy, zatiaľ ako text. Aby EOS vedel sám upozorniť, že diel sa na žiadny stroj nezmestí, potrebuje vedieť, ktoré limity porovnávať. Môžeš vybrať viac.

- **A:** sústruh: najväčší priemer a dĺžka obrobku (napr. váš sústruh na 7 500 mm),
- **B:** frézka: rozmer stola a zdvihy (X, Y, Z),
- **C:** hmotnosť obrobku (žeriav, upnutie),
- **D:** zatiaľ netreba, stačí text pri stroji.

>

### 19. Ide prirážka aj na nastavenie ohraňovačky (otázka 63)?

Napísal si: prirážka na všetko (laser, materiál, ohyby), príprava a minimum bez prirážky. Nastavenie ohraňovačky (raz za zákazku) dnes prirážku nemá.

- **A:** nie, nastavenie ohraňovačky je ako príprava, bez prirážky (tak je to dnes),
- **B:** áno, patrí k ohybom, s prirážkou.

>

## Ešte niečo?

Je niečo, na čo sme sa nespýtali a mali by sme o tom vedieť?

>
