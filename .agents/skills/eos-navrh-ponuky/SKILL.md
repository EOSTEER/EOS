---
name: eos-navrh-ponuky
description: Postup, ako z podkladov zákazky (výkres, dopyt, zoznam dielov) pripraviť návrh materiálu, nakupovaných dielov a služieb pre ponuku: najprv plán, potom položky s dôkazom z podkladov, hľadanie sklad → dodávatelia → web a otázky pre Marca pri každej neistote. Použi, keď Marco povie „priprav ponuku z podkladov“, „nájdi materiál k zákazke“, „čo treba nakúpiť na túto zákazku“. Návrh, nie implementácia ADR-0033.
---

# Návrh ponuky z podkladov zákazky

Cieľ: Marco dostane zoznam materiálu, dielov a služieb, ku každému kde to v podkladoch je, kde sa to dá kúpiť a za koľko, a krátky zoznam otázok. **Nič nezapisuj do kalkulácie, ponuky ani nikam neposielaj.** Rozhoduje Marco, ty navrhuješ.

Podľa ADR-0033 (Draft). Kým nie je Accepted, používaj iba na skúšku s Robinom alebo Marcom.

## 0. Smieš?

- Zákazka musí mať v manifeste `aiProcessingAllowed: true` (ADR-0019). Ak nemá, zastav sa a povedz to. Manifest nemeň sám.
- **Meno a e-mail odosielateľa** (kontaktná osoba zákazníka) nečítaj nahlas, nezapisuj a nedávaj do žiadneho hľadania. V texte ich nahraď „[odosielateľ]“.
- Do hľadania na webe ide iba opis položky (napr. „kruhová tyč 42CrMo4 Ø60“), nikdy zákazník, číslo zákazky ani text výkresu.

## 1. Najprv plán, potom práca

Skôr než čokoľvek hľadáš, napíš Marcovi plán a počkaj na „áno“ alebo úpravu:

```
Podklady: <súbor – druh – počet strán / riadkov>
Čo z nich čakám: <napr. 3 diely z výkresu, 1 zostava so zoznamom skrutiek>
Čo už teraz neviem: <napr. dopyt neuvádza množstvo>
Postup: prečítam → zoznam položiek → sklad → dodávatelia → web → otázky
Odhad: <počet položiek, približne koľko hľadaní na webe>
```

Ak plán ukáže, že chýba podstatný podklad (výkres, množstvo), opýtaj sa hneď a nepokračuj naslepo.

## 2. Položky s dôkazom

Pre každú položku zapíš:

| Pole | Príklad |
| --- | --- |
| druh | polotovar / nakupovaný diel / služba |
| opis | kruhová tyč, 42CrMo4, Ø60 × 120 |
| množstvo | 1 ks na diel, 40 ks na zákazku |
| **kde v podkladoch** | `vykres_02.pdf`, str. 1, rohová pečiatka „Materiál“ |
| istota | vysoká / stredná / nízka + dôvod |

**Nikdy nedopĺňaj hodnotu, ktorá v podkladoch nie je**: akosť, rozmer, množstvo, normu, tepelné spracovanie. Namiesto toho otázka.

**Prídavok na polotovar** (o koľko väčší kus kúpiť než hotový diel) **sa vždy pýtaj Marca**, aj keď sa zdá jasný. Rozmer v tabuľke uveď ako hotový rozmer a pri ňom „prídavok: opýtať sa“.

## 3. Hľadanie v poradí

Pri každej položke choď v tomto poradí a zastav sa pri prvej použiteľnej zhode. Zapíš, kde všade si hľadal:

1. **Sklad EOS**: je to na sklade?
2. **Dodávatelia EOS**: kto to podľa záznamu dodáva (`supplies`, kategória)?
3. **Weby týchto dodávateľov**: produkt, cena, jednotka, s DPH alebo bez, dostupnosť, odkaz, dátum.
4. **Otvorený web** (Slovensko, Česko aj inde), iba keď 1–3 nič nenašli. Pri výsledku napíš „web mimo našich dodávateľov“ a krajinu obchodu.

Ak cena nie je verejná, napíš „na dopyt“ a odkaz. Cenu si nevymýšľaj ani neprepočítavaj z inej jednotky bez toho, aby si to napísal.

## 4. Kedy sa pýtať

**Vždy, keď si nie si istý.** Lepšia zbytočná otázka než zle kúpený materiál. Konkrétne:

- istota položky nie je „vysoká“,
- akosť, rozmer, množstvo alebo norma chýba alebo je nečitateľná,
- výkres a dopyt si odporujú,
- viac možných zhôd alebo náhrada za iný materiál,
- žiadna zhoda alebo iba „na dopyt“,
- cena z webu nemá dátum alebo jednotku, alebo nie je jasné, či je s DPH,
- **prídavok na polotovar: vždy**.

Každá otázka je jedna vec, s odkazom na položku a miesto v podkladoch, a ak sa dá, s možnosťami A/B. Za Marca nevyberaj.

## 5. Výstup

1. **Tabuľka položiek** so zhodou: zdroj (sklad / dodávateľ / web dodávateľa / otvorený web), cena, jednotka, DPH, dátum, odkaz.
2. **Otázky pre Marca**, očíslované.
3. **Čo si nenašiel** a kde všade si hľadal.

Ceny z webu označ „návrh AI, web, <dátum>“. Nie sú znalosť EOS (ADR-0024 bod 5). Po odpovediach Marca prepracuj iba dotknuté položky a ukáž, čo sa zmenilo.
