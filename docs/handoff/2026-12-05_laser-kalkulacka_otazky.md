# Otázky: kalkulačka laserového rezania

> **Nahradené 2026-12-06:** otázky z tohto dotazníka sú bez duplicít v spoločnom dotazníku `docs/handoff/2026-12-06_spolocny-dotaznik_otazky.md`. Odpovedaj tam. Tento súbor ostáva ako história.

**Prečo:** Podľa odpovedí sa potvrdí alebo upraví model ceny (ADR-0036) a pravidlá modulu EOS Laser (ADR-0037): diely zákazky, schválenie, výrobný balík, dodávatelia, AI a CAM.
**Od:** agent (Claude) · **Pre:** Marco · **Čo sa s odpoveďami stane:** zapíšu sa do ADR-0036 a ADR-0037; predvoľby v kóde sa podľa nich upravia a testy doplnia
**Dátum:** 2026-12-05

## Súvislosti

V EOS pribudla stránka **Laser** (horné menu). Nahráte DXF, vyberiete materiál, hrúbku, počet kusov a ohyby a EOS ukáže orientačnú cenu s rozpisom. Vzorom bola verejná kalkulačka itkap.sk. Z výkresu sa spočíta dĺžka rezu, počet prepichov (jedna kontúra = jeden prepich), rozmery a plocha. V kóde nie je žiadne číslo: všetky sadzby zadáte na stránke **Laser → Sadzby a zdroje** a pri každej uvediete zdroj (N/L/P/V). Kým tam nič nie je, stránka ukáže iba geometriu.

Dnešný výpočet:

- čas na kus = dĺžka rezu ÷ rýchlosť rezu + prepichy × čas prepichu + kontúry × presun a nábeh + manipulácia,
- cena = čas × sadzba stroja + plech (plocha × hrúbka × hustota × €/kg) + ohyby, celé × (1 + prirážka),
- za zákazku raz: príprava, pri ohyboch nastavenie ohraňovačky, doplatok do minimálnej objednávky.

## Ako odpovedať

1. Stiahni najnovšiu verziu EOS. V priečinku EOS napíš Claudovi „aktualizuj aplikáciu“ (skill `eos-spustit-ui`), alebo v Termináli spusti `git pull`.
2. Pozri si stránky, o ktorých sa pýtame: v EOS horné menu **Laser** a v detaile ľubovoľnej zákazky tlačidlo **Laser – diely**. Netreba nič vyplniť, stačí sa pozrieť.
3. Potom v priečinku EOS napíš Claudovi:

```text
Prejdime spolu dotazník docs/handoff/2026-12-05_laser-kalkulacka_otazky.md. Pýtaj sa ma po jednej otázke.
```

Claude ti každú otázku vysvetlí, rozhoduješ ty. Odpoveď zapíše pod otázku (riadok `>`) až po tvojom „áno“. „Neviem“ alebo „nie som si istý“ je v poriadku, napíš to radšej, než otázku preskočiť. Môžeš odpovede napísať aj priamo do súboru.

**Mená zákazníkov a ceny nepíš.** Súbor ide do gitu. Konkrétne sadzby (rýchlosti rezu, ceny plechu) zadaj priamo v EOS na stránke **Laser → Sadzby a zdroje**, nie sem.

### Pokyny pre Clauda

- Pýtaj sa po jednej otázke v poradí 1–21. Pri každej povedz jednou vetou, čo dnes EOS robí (predvoľba z ADR-0036 a ADR-0037), a ak to pomôže, ukáž, kde to Marco v EOS nájde.
- Nevyberaj za Marca, neodporúčaj možnosť a neobhajuj predvoľby. „Neviem“ zapíš bez presviedčania.
- Čísla zapisuj iba tak, ako ich Marco povie, aj so zdrojom („z tabuľky stroja“, „odhad“). Mená zákazníkov, ceny a údaje zo zákaziek do súboru nezapisuj; `intake/` neotváraj.
- Na konci ukáž Marcovi vyplnené odpovede. Po súhlase ulož cez `eos-git-publish` a pošli správu pre Robina (`python -m scripts.status nova --autor agent --pre robino --typ info --tema "Dotazník laser vyplnený" --subor docs/handoff/2026-12-05_laser-kalkulacka_otazky.md`). Nič z odpovedí neimplementuj, to je ďalší krok s Robinom (ADR-0036, ADR-0037).

## Model ceny

### 1. Sedí vzorec vyššie s tým, ako dnes počítate laser?

- A: áno
- B: áno, ale niečo chýba alebo prebýva (napíšte čo, napr. plyn zvlášť, odhrotovanie, rovnanie)
- C: počítame úplne inak (opíšte stručne)

>

### 2. Ako počítať spotrebu plechu?

Kalkulačka nevie rozložiť diely na tabuľu (nesting). Dnes ponúka dve možnosti a vyberá sa pri každom výpočte.

- A: obdĺžnik okolo dielu + medzera (opatrnejšie, vyššia cena pri malých sériách)
- B: netto plocha × koeficient odpadu (bližšie pri veľkých sériách)
- C: celé tabule – cena sa ráta za počet spotrebovaných tabúľ (treba doplniť rozmery tabúľ a nový výpočet)
- D: iné

>

### 3. Dávate zľavu za množstvo?

- A: nie, stačí, že príprava zákazky sa rozloží do viac kusov
- B: áno, pásma podľa počtu kusov (napíšte pásma a odkiaľ sú, nie konkrétne ceny zákazníkov)
- C: áno, inak (opíšte)

>

### 4. Ako počítať ohyby?

Dnes: cena za ohyb × ohyby × kusy + jedno nastavenie ohraňovačky za zákazku.

- A: tak je to dobre
- B: cena ohybu závisí od dĺžky ohybu alebo hrúbky (napíšte ako)
- C: iné

>

### 5. Na čo sa počíta prirážka alebo marža?

- A: na všetko (laser, materiál, ohyby) – tak je to dnes; príprava a minimum bez prirážky
- B: prirážka iba na prácu (laser, ohyby), materiál v nákupnej cene
- C: iná prirážka na materiál a iná na prácu

>

## Sadzby a zdroje

### 6. Odkiaľ zoberiete rýchlosti rezu a časy prepichu?

- A: technologické tabuľky výrobcu stroja (zdroj L)
- B: vlastné merania na stroji (zdroj V)
- C: odhad technológa (zdroj P), neskôr overíme meraním
- D: z CAM programu (napíšte ktorého)

>

### 7. Ktoré materiály a hrúbky má kalkulačka ponúkať?

Stačí zoznam, napr. „oceľ S235 1–20 mm, nerez 1–10 mm, hliník 1–8 mm“. Hodnoty potom zadáte v EOS.

>

### 8. Kto smie meniť sadzby?

Dnes ich môže zmeniť každý, kto má prístup k EOS. Zmena sa zapíše do logu aj s menom.

- A: tak je to v poriadku
- B: iba Marco (treba doplniť povolenie, ako pri Gmaile)
- C: iné

>

### 9. Počítate cenu s prirážkou, alebo s cieľovou maržou?

Prirážka 25 % z nákladu = marža 20 % z predajnej ceny. EOS vie oboje, dnes je predvolená prirážka.

- A: prirážka (predvolene)
- B: cieľová marža
- C: podľa zákazníka alebo zákazky (napíšte podľa čoho)

>

## Diely zákazky a schválenie (fáza 1b a 2)

V detaile zákazky je tlačidlo **Laser – diely**. Každý výkres je diel so stavom, revíziou a históriou zmien.

### 10. Ako označujete revízie, keď ich zákazník nemá?

- A: nechať prázdne („–“)
- B: začať „A“, ďalšia „B“…
- C: dátumom alebo číslom dopytu
- D: inak

>

### 11. Čo z DXF sa nemá rezať?

Zákazníci posielajú v DXF aj kóty, texty, rámik alebo ohybové čiary. Dnes EOS rozlišuje iba druh entity (texty a kóty preskočí), nie vrstvy.

- A: dohodnúť názvy vrstiev (napr. CUT = rez, BEND = ohyb, ostatné ignorovať) – napíšte, aké používate
- B: farby čiar
- C: vždy čistiť v CAD pred nahratím, EOS nemusí rozlišovať
- D: iné

>

### 12. Ktoré diely sa smú schváliť na výrobu?

Dnes iba **plochý diel (iba rez)** bez chýb. Ohýbaný diel sa dá naceniť, ale nie schváliť do výrobného balíka.

- A: tak je to dobre
- B: aj ohýbané diely (rozvin), ak technológ potvrdí, že ohybové čiary nie sú v reze
- C: iné

>

### 13. Kto smie schvaľovať diely a meniť sadzby?

Dá sa obmedziť na mená (prihlásenie cez Tailscale alebo Cloudflare). Bez obmedzenia smie každý s prístupom.

- A: schvaľuje iba Marco, sadzby iba Marco
- B: schvaľuje Marco a (napíšte koho), sadzby iba Marco
- C: bez obmedzenia

>

### 14. Najmenšia diera alebo výrez, ktorý viete rezať

EOS označí menšie diery, keď v profile zadáte „Najmenší rezateľný prvok“ (so zdrojom). Závisí to od hrúbky – zatiaľ je jedno číslo na profil.

- A: stačí jedno číslo na profil (zadám ho v sadzbách)
- B: treba podľa hrúbky (napr. diera ≥ hrúbka plechu) – napíšte pravidlo a zdroj
- C: nekontrolovať

>

### 15. Príprava a minimum pri viacerých dieloch v zákazke

Dnes má každý diel vlastnú prípravu zákazky a minimum. Pri 5 dieloch je príprava v cene 5×.

- A: príprava a minimum raz za celú zákazku (treba upraviť výpočet)
- B: príprava za každý diel (programovanie), minimum za zákazku
- C: tak je to dobre

>

## Dodávatelia (fáza 2)

### 16. Ktorí dodávatelia laseru a čo od nás potrebujú?

EOS pripraví ZIP (DXF + zoznam dielov CSV) a koncept e-mailu v Gmaile. Napíšte dodávateľov (doplníte ich aj v EOS → Dodávatelia s e-mailom) a či chcú iný formát (napr. Excel, STEP, PDF výkres).

>

### 17. Čo pripočítať k cene dodávateľa?

Pri výrobe u dodávateľa EOS ráta: jeho cena × kusy + jednorazový poplatok + naše ohyby + prirážka + príprava + minimum.

- A: tak je to dobre
- B: pripočítať aj dopravu alebo manipuláciu (napíšte ako)
- C: iné

>

## Výkresy cez AI (fáza 3)

PDF výkresy zákazky číta jedno spoločné vyťaženie (ADR-0034, rovnaké ako pre kalkuláciu a dotazník „vzorce a zdroje“). Tlačidlo v detaile dielu laseru z neho vezme výkres s číslom dielu a navrhne hrúbku, rozmery, počet a názov, každé s istotou a miestom na výkrese, plus otázky na chýbajúce údaje. Do dielu sa prevezme iba to, čo potvrdíte. Funguje iba pri zákazke s povoleným AI v manifeste.

### 18. Smú sa výkresy zákazníkov posielať do Claude?

- A: áno, pri zákazkách, kde to v manifeste povolíme (tak je to dnes)
- B: iba pri vybraných zákazníkoch (mená povedzte Robinovi, nie sem)
- C: nie, AI na výkresy zatiaľ nepoužívať

>

## Vlastný stroj a CAM (fáza 4)

### 19. Ako sa majú dostať diely do CAM a späť skutočné časy?

Dnes: interný výrobný balík sa rozbalí do nastaveného priečinka (CAM si ho vezme), skutočné časy sa načítajú z CSV.

- A: tak je to dobre – napíšte, aký CAM (CypCut/CypNest, Lantek, TRUMPF…) a v akom formáte vie vypísať časy
- B: zatiaľ netreba, stroj ešte nemáme
- C: iné

>

### 20. Majú skutočné časy meniť sadzby automaticky?

- A: nie, iba ukázať odchýlku, sadzby mení technológ (tak je to dnes)
- B: navrhnúť novú rýchlosť rezu po N meraniach (napíšte N)

>

## Ďalší krok

### 21. Čo má prísť ako ďalšie?

- A: súhrn výrobného balíka a ponuky v PDF (ADR-0028)
- B: zoznam dielov od zákazníka z Excelu/CSV (čísla, kusy, materiál)
- C: kalkulačka na webe pre zákazníkov (ako na itkap.sk) – samostatné rozhodnutie, EOS je dnes iba interný
- D: nič, najprv vyskúšať na reálnych zákazkách

>

## Ešte niečo?

Je niečo, na čo sme sa nespýtali a mali by sme o tom vedieť?

>
