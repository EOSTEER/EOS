# Otázky: vzorce a zdroje pre výpočet z výkresu

**Prečo:** Podľa odpovedí sa doplní ADR-0034 a metodika MET-001. EOS bude počítať hmotnosť a časy kódom, ale iba so vzorcami a hodnotami, ktoré majú zdroj a ktoré si potvrdil.
**Od:** agent (Claude) pre Robina · **Pre:** Marco · **Čo sa s odpoveďami stane:** zapíšu sa do MET-001 ako zdroje (norma, kniha, prax firmy) a podľa nich sa naprogramuje výpočet hmotnosti
**Dátum:** 2026-12-05

## Súvislosti

Robino chce, aby EOS pri návrhu ponuky z výkresu robil to, čo opisuje pilot firmy L.E.V.: Claude iba prečíta výkres (rozpisku, pečiatku, kóty), program skontroluje, či údaje sedia, a **výpočet urobí program podľa vzorcov so zdrojom**. Napríklad hmotnosť plechu podľa normy, nie podľa odhadu AI. Ty potvrdíš výsledok.

Pri skúške na výkresoch sa ukázalo, že vaša kalkulačná šablóna počíta hmotnosť ocele s hustotou 8 kg/dm³, normy pre plechy a profily so 7,85 kg/dm³. Vzorce časov v šablóne (napr. rezanie 1 + 0,1·D minút) nemajú uvedený pôvod. Návrh vzorcov a zdrojov je v `docs/methodologies/MET-001_Vypocet_polotovaru_a_casov.md`.

„Neviem“ je platná odpoveď.

## Ako odpovedať

V priečinku EOS napíš Claudovi:

```text
Prejdime spolu dotazník docs/handoff/2026-12-05_vzorce-a-zdroje_otazky.md. Pýtaj sa ma po jednej otázke.
```

Odpoveď sa zapíše pod otázku (riadok `>`) až po tvojom „áno“. **Mená zákazníkov a ceny nepíš.** Súbor ide do gitu.

## Hustota a hmotnosť

### 1. Akú hustotu ocele má EOS používať pri hmotnosti polotovaru?

- A: 7,85 kg/dm³ podľa noriem (EN 10029, EN 10210-2). Hmotnosť vyjde asi o 2 % nižšia než doteraz v šablóne.
- B: 8 kg/dm³ ako v šablóne. Napíš prečo (rezerva na odpad, opal, zvyk…), zapíše sa to ako prax firmy.
- C: 7,85 kg/dm³ a odpad alebo rezervu zvlášť ako percento so zdrojom. Tak je vidieť, koľko je materiál a koľko rezerva.

>

### 2. Odkiaľ brať hmotnosť jaklov (uzavretých obdĺžnikových profilov)?

Jednoduchý vzorec bez zaoblených rohov hmotnosť nadhodnocuje. Profily za tepla a za studena majú pri rovnakých rozmeroch inú hmotnosť.

- A: z tabuľky normy (EN 10210-2 za tepla, EN 10219-2 za studena)
- B: z katalógu dodávateľa, od ktorého kupujete (napíš ktorého)
- C: zjednodušený vzorec stačí, rozdiel nevadí

>

### 3. Kupujete jakle ako TROBD zvyčajne za tepla, alebo za studena?

Na výkresoch to nebýva napísané. Od toho závisí tabuľka v otázke 2.

>

## Časy

### 4. Odkiaľ sú vzorce časov v šablóne (napr. rezanie 1 + 0,1·D, sústruženie 15 + 1,1·D)?

- A: vlastná skúsenosť dielne (kto ich nastavil, približne kedy)
- B: prevzaté z knihy alebo normatívov (napíš názov)
- C: neviem

>

### 5. Smie ich EOS používať ako „prax firmy“ a na aké diely platia?

Napíš rozsah, napríklad priemery, materiály alebo stroje. Bez rozsahu ich EOS použije iba ako návrh s upozornením.

>

### 6. Podľa ktorého katalógu alebo knihy brať reznú rýchlosť a posuv, ak sa má strojný čas počítať?

Strojný čas sa počíta ako dráha / (otáčky × posuv) podľa učebníc obrábania (napr. Kocman, Prokop: Technologie obrábění). Rezná rýchlosť a posuv sú však hodnoty z katalógu nástrojov.

- A: katalóg výrobcu nástrojov, ktoré používate (napíš ktorého)
- B: Strojnícke tabuľky alebo iná kniha (napíš ktorá)
- C: zatiaľ nepočítať, ostať pri vzorcoch zo šablóny (otázka 5)

>

### 7. Pre ktoré operácie chceš vzorec najskôr?

Napríklad rezanie, sústruženie, frézovanie, vŕtanie, zváranie, pálenie plechu, montáž. Začne sa tými, kde je najviac zákaziek.

>

## Prídavky a podklady

### 8. Platí prídavok na polotovar, ktorý konštruktér napíše do rozpisky, alebo ho chceš vždy určiť sám?

Pri skúške mali niektoré diely v rozpiske polotovar väčší než hotový rozmer (napr. PL 65×80×340 pre hotový diel 60×76×333).

- A: rozpiska platí, EOS sa pýta iba keď prídavok chýba
- B: vždy sa pýtať (ako teraz v ADR-0033)

>

### 9. Čo má EOS urobiť, keď výkres odkazuje na CAD model pre chýbajúce kóty a model v zákazke nie je?

- A: zastaviť návrh a vypýtať model od zákazníka
- B: pokračovať s tým, čo je na výkrese, a chýbajúce kóty označiť ako otázku

>
