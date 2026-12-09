# Otázky: údaje, AI a oprávnenia

**Prečo:** Tieto rozhodnutia sú o prevádzke EOS, nie o dielni, preto ich zodpovedá Robino a Marco sa nimi nemusí zaoberať. Podľa odpovedí sa doplnia ADR-0019, ADR-0024, ADR-0025, ADR-0027, ADR-0033, ADR-0034 a ADR-0037.
**Od:** agent (Claude) · **Pre:** Robino · **Čo sa s odpoveďami stane:** zapíšu sa do príslušných ADR a nastavení EOS
**Dátum:** 2026-12-06

## Súvislosti

Otázky boli pôvodne v dotazníkoch pre Marca (časť „Údaje a čo smie vidieť Claude“ a „Parametre a oprávnenia“ spoločného dotazníka). Ak sa niektorá týka toho, čo dovolia konkrétni zákazníci, a nevieš to, napíš „opýtať sa Marca“.

„Neviem“ je platná odpoveď. Mená zákazníkov a ceny nepíš, súbor ide do gitu.

### 1. Smú byť ponuky a objednávky (zákazník, položky, ceny) na vašom serveri?

Server je váš, údaje sú mimo gitu, záloha je šifrovaná. Cez firemnú doménu (Cloudflare) prechádzajú otvorené stránky cez Cloudflare. Cez Tailscale ide všetko iba medzi vašimi zariadeniami.

- A: áno, všetko
- B: áno, ale bez cien (ceny ostanú iba v kalkulácii na tvojom počítači)
- C: niečo iné, napíš čo nesmie byť na serveri

> Robino 2026-12-06: A: áno, všetko (prototyp sa prenesie celý).

### 2. Ktoré údaje nesmú ísť do žiadnej AI ani na GitHub?

Napríklad mená zákazníkov, kontakty, ceny, výkresy, celé zákazky určitých zákazníkov. Konkrétnych zákazníkov sem nemenuj.

>

### 3. Smú výkresy zákazníkov (PDF) ísť do Claude (Anthropic)?

Na tom stojí čítanie výkresu aj návrh kalkulácie. Dnes sa výkres pošle iba pri zákazke s povoleným AI v manifeste. Text a výkresy, ktoré Claude číta, odchádzajú na servery Anthropicu; pri firemnom kľúči sa podľa ich podmienok nepoužijú na trénovanie.

- A: áno, pri všetkých zákazkách okrem tých, ktoré označíš ako dôverné
- B: iba keď to pri konkrétnej zákazke povolíš
- C: iba pri vybraných zákazníkoch (mená sem nepíš)
- D: nie

> Robino 2026-12-06: A: áno, pri všetkých zákazkách okrem tých, ktoré sa označia ako dôverné.

### 4. Smie Claude vidieť rohovú pečiatku výkresu (názov firmy zákazníka, meno konštruktéra)?

EOS ju z PDF spoľahlivo odstrániť nevie. Meno a e-mail odosielateľa dopytu Claude nevidí nikdy.

- A: áno
- B: nie, výkresy takých zákazníkov do Claude neposielať (mená sem nepíš)
- C: iné

> Robino 2026-12-06: A: áno, pečiatku Claude vidieť smie.
>
> **Zrušené 2026-12-09 (Robino):** platí Marcova odpoveď v spoločnom dotazníku (otázka 11).

### 5. Kto a kedy povolí AI pri zákazke?

Dnes je na serveri nastavené, že nová zákazka má AI povolené a dá sa vypnúť prepínačom pri zákazke.

- A: tak je to dobre (predvolene áno, vypne sa pri dôverných)
- B: predvolene nie, zapínaš ho ty pri každej zákazke
- C: iné

> Robino 2026-12-06: A: predvolene zapnuté (dnešný stav), pri dôverných zákazkách sa vypne prepínačom. (Spočiatku odpovedal „predvolene nie“, po upozornení na rozpor s otázkou 3 potvrdil „predvolene zapnuté“.)

### 6. Smie Claude čítať zákazky s najvyšším stupňom dôvernosti („restricted“)?

- A: nie, nikdy
- B: áno, ak to pri konkrétnej zákazke výslovne povolíš

> Robino 2026-12-06: A: nie, nikdy.
>
> **Zrušené 2026-12-09 (Robino):** platí Marcova odpoveď v spoločnom dotazníku (otázka 13).

### 7. Smie Claude v paneli čítať ponuky a objednávky?

- A: nie (pomáha s textom, dodávateľmi a skladom)
- B: áno, ale bez mien a kontaktov zákazníkov
- C: áno, všetko, ale iba pri zákazkách s povoleným AI

> Robino 2026-12-06: B: áno, ale bez mien a kontaktov zákazníkov (EOS ich pred odoslaním skryje).

### 8. Môže Claude navrhovať zmeny kalkulácie, ktoré potvrdí Marco?

Napríklad „zvýš čas operácie 20 na 12 min/ks“. Nič sa nezmení bez tvojho potvrdenia.

- A: áno, s potvrdením
- B: nie, Claude iba odpovedá

> Robino 2026-12-06: A: áno, s potvrdením.

### 9. Platia tvoje dočasné rozhodnutia o hľadaní materiálu z 2026-12-01?

Rozhodol si 2026-12-01 dočasne:

- Claude smie hľadať materiál aj na webe mimo vašich dodávateľov, bez obmedzenia krajiny (iba keď nič nenájde v sklade a u dodávateľov). Do hľadania ide iba opis položky, nie zákazník ani výkres.
- Claude sa pýta vždy, keď si nie je istý; najprv urobí plán, ktorý potvrdíš.

Napíš „platí“, alebo čo zmeniť (napr. iba Slovensko a Česko, iba vaši dodávatelia, čo sa má pýtať vždy).

> Robino 2026-12-06: Platí (web bez obmedzenia krajiny, iba keď nič nenájde v sklade a u dodávateľov; pýta sa vždy pri neistote).

### 10. Kto smie meniť hodnoty, vzorce a sadzby v EOS a schvaľovať diely na výrobu?

Týka sa stránky Parametre aj Laser → Sadzby a schvaľovania laserových dielov. Dnes smie každý s prístupom k EOS, každá zmena sa zapíše s menom a dôvodom.

- A: iba Marco
- B: Marco aj Robino (prípadne ďalší, napíš koho)
- C: ktokoľvek z firmy, Marco zmeny kontroluje v histórii
- D: rôzne pre rôzne veci (napíš)

> Robino 2026-12-06: A: iba Marco (hodnoty, vzorce, sadzby aj schvaľovanie dielov).

### 11. Po koľkých ručných opravách toho istého vzorca má EOS navrhnúť zmenu vzorca?

Teraz je nastavené 3.

> Robino 2026-12-06: 3 (nechať).

### 12. Smie EOS prepisovať celé tabuľky z kníh, alebo iba hodnoty, ktoré naozaj používate?

Knihy sú chránené autorským právom. Jednotlivé hodnoty s odkazom na stranu sú v poriadku, celé tabuľky radšej nie.

- A: iba hodnoty, ktoré používame, s odkazom na stranu
- B: neviem, rozhodne Robino

> Robino 2026-12-06: A: iba hodnoty, ktoré používame, s odkazom na knihu, vydanie a stranu.

## Ešte niečo?

>
