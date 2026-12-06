# Otázky: návrh ponuky z podkladov zákazky

> **Nahradené 2026-12-06:** otázky z tohto dotazníka sú bez duplicít v spoločnom dotazníku `docs/handoff/2026-12-06_spolocny-dotaznik_otazky.md`. Odpovedaj tam. Tento súbor ostáva ako história.

**Prečo:** Podľa odpovedí sa doplní ADR-0033 (Claude prečíta podklady zákazky, nájde materiál a diely u dodávateľov a na webe a opýta sa ťa na nejasnosti).
**Od:** agent (Claude) pre Robina · **Pre:** Marco · **Čo sa s odpoveďami stane:** zapíšu sa do ADR-0033 a podľa nich sa naprogramuje prvá skúška na starých zákazkách
**Dátum:** 2026-12-01

## Súvislosti

Navrhol si, aby EOS z podkladov, ktoré k zákazke nahráš, pripravil návrh ponuky: Claude prečíta výkres a dopyt, nájde materiál a nakupované diely najprv v sklade a u vašich dodávateľov, potom na webe, a čo nenájde alebo pri čom váha, sa ťa opýta. Nič sa nezapíše do kalkulácie ani neodošle bez tvojho potvrdenia.

Robino zatiaľ rozhodol (otázky 2–4 má predvyplnené, môžeš ich zmeniť): **Claude smie čítať všetky podklady zákazky okrem mena odosielateľa** (meno a e-mail kontaktnej osoby zákazníka). Ak chceš inak, napíš to v otázke 1 alebo v dotazníku o údajoch (`2026-11-29_udaje-pre-prevadzku_otazky.md`), tvoja odpoveď platí.

## Ako odpovedať

Prejdi otázky spolu s Claudom. V priečinku EOS mu napíš:

```text
Prejdime spolu dotazník docs/handoff/2026-12-01_navrh-ponuky-zo-suborov_otazky.md. Pýtaj sa ma po jednej otázke.
```

Claude ti otázku vysvetlí, rozhoduješ ty. Odpoveď zapíše pod otázku (riadok `>`) až po tvojom „áno“. „Neviem“ je v poriadku. Môžeš odpovede napísať aj priamo do súboru.

**Mená zákazníkov a ceny nepíš a nehovor ich Claudovi.** Súbor ide do gitu.

_Pre Clauda: rovnaké pravidlá ako v časti „Pokyny pre Clauda“ v `2026-11-29_co-ma-eos-robit_otazky.md`. Nevyberaj za Marca, citlivé údaje nezapisuj, `intake/` neotváraj, na konci ulož cez `eos-git-publish` a pošli správu pre Robina._

## Údaje

### 1. Platí Robinovo pravidlo „všetko okrem mena odosielateľa“ aj pre rohovú pečiatku výkresu?

Na výkrese býva v rohu názov firmy zákazníka alebo meno konštruktéra. EOS ho z PDF spoľahlivo odstrániť nevie.

- A: áno, pečiatku Claude vidieť smie
- B: nie, výkresy takých zákazníkov do Clauda neposielať (napíš, či všetkých, alebo iba niektorých; mená povedz Robinovi)
- C: iné

>

## Hľadanie

### 2. Smie Claude hľadať materiál aj na webe mimo vašich dodávateľov?

Hľadá tam iba vtedy, keď v sklade a u vašich dodávateľov nič nenájde. Do vyhľadávania ide iba opis položky (napr. „kruhová tyč 42CrMo4 Ø60“), nie zákazník ani výkres.

- A: áno, kdekoľvek
- B: áno, ale iba na Slovensku a v Česku
- C: nie, iba vaši dodávatelia; čo nenájde, sa ťa opýta

> Robino 2026-12-01 (dočasne): A, u dodávateľov aj na otvorenom webe, bez obmedzenia krajiny. Ak chceš inak, napíš sem.

### 3. Kedy sa ťa má Claude radšej opýtať, než niečo navrhnúť?

Napríklad: akosť materiálu nie je na výkrese, dve možné náhrady, cena je staršia než mesiac, polotovar je iba „na dopyt“. Napíš, čo z toho je pre teba dôležité a čo môže navrhnúť sám.

> Robino 2026-12-01 (dočasne): vždy, keď si nie je istý; najprv urobí plán, ktorý potvrdíš (skill `eos-navrh-ponuky`). Doplň, čo sa má pýtať vždy.

### 4. Aký prídavok na polotovar má Claude rátať, ak ho výkres neurčuje?

Napríklad +5 mm na priemere a +10 mm na dĺžke. Napíš hodnotu **aj odkiaľ je** (prax v dielni, norma, dodávateľ). Ak to závisí od materiálu alebo stroja, stačí napísať „opýtaj sa ma vždy“.

> Robino 2026-12-01: vždy sa opýtať Marca. Ak chceš dať pravidlo so zdrojom, napíš ho sem.

## Rozsah

### 5. Najprv iba materiál a diely, alebo spolu s operáciami a časmi?

Návrh operácií a časov z výkresu je samostatný návrh (ADR-0029). Pri obrábaní býva čas strojov väčšia časť ceny než materiál.

- A: najprv iba materiál a diely, časy neskôr
- B: oboje naraz (dlhšie do prvej skúšky)
- C: najprv časy, materiál neskôr

>

### 6. Smieme na skúšku použiť tie isté staré zákazky ako pri odhade časov?

Claude by na 10 až 20 hotových zákazkách navrhol materiál bez toho, aby videl, čo si vtedy kúpil, a porovnali by sme to.

- A: áno, tie isté
- B: vyberiem iné (stačí napísať koľko, čísla povedz Robinovi)

>

## Ešte niečo?

Je niečo, na čo sme sa nespýtali? Napríklad dodávateľ, u ktorého nikdy nekupujete, alebo materiál, ktorý vždy objednávate inak.

>
