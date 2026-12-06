# Otázky: ponuka v PDF a Exceli, návrh časov z výkresu

> **Nahradené 2026-12-06:** otázky z tohto dotazníka sú bez duplicít v spoločnom dotazníku `docs/handoff/2026-12-06_spolocny-dotaznik_otazky.md`. Odpovedaj tam. Tento súbor ostáva ako história.

**Prečo:** Podľa odpovedí sa doplní ADR-0028 (čo bude v dokumente pre zákazníka) a ADR-0029 (či a ako EOS navrhne operácie a časy z výkresu).
**Od:** agent (Claude) pre Robina · **Pre:** Marco · **Čo sa s odpoveďami stane:** zapíšu sa do ADR-0028 a ADR-0029 a podľa nich sa naprogramuje export a prvá skúška odhadu
**Dátum:** 2026-11-29

## Súvislosti

V EOS sa dá ponuka zostaviť, ale zákazníkovi ju zatiaľ neodovzdáš ako dokument. Navrhujeme tlačidlá **PDF** a **Excel** priamo na ponuke. Druhá vec: EOS by z výkresu PDF navrhol postup operácií a časy na kus podľa tvojich starších zákaziek. Návrh by si vždy potvrdil ty, nič by sa nezapísalo samo.

Dotazník nadväzuje na dotazník **„čo má EOS reálne robiť“** (`2026-11-29_co-ma-eos-robit_otazky.md`), sprav najprv ten. Ak si tam pri „Ponuka v PDF / Exceli“ alebo „Odhad časov z výkresu“ dal C (nepotrebujem), príslušnú časť tu preskoč.

## Ako odpovedať

Prejdi otázky spolu s Claudom. V priečinku EOS mu napíš:

```text
Prejdime spolu dotazník docs/handoff/2026-11-29_ponuka-a-odhad-casov_otazky.md. Pýtaj sa ma po jednej otázke.
```

Claude ti otázku vysvetlí, rozhoduješ ty. Odpoveď zapíše pod otázku (riadok `>`) až po tvojom „áno“. „Neviem“ alebo „nie som si istý“ je v poriadku, povedz to radšej, než otázku preskočiť. Môžeš odpovede napísať aj priamo do súboru.

**Mená zákazníkov a ceny nepíš a nehovor ich Claudovi.** Súbor ide do gitu. Údaje firmy (otázka 5) sem nepíš, iba kto ich doplní.

_Pre Clauda: rovnaké pravidlá ako v časti „Pokyny pre Clauda“ v `2026-11-29_co-ma-eos-robit_otazky.md`. Nevyberaj za Marca, citlivé údaje nezapisuj, `intake/` neotváraj, na konci ulož cez `eos-git-publish` a pošli správu pre Robina._

## Ponuka ako dokument

### 1. Máš ponuku, ktorú už zákazníkom posielaš a ktorá sa ti páči?

Ak áno, priprav jednu bez mena zákazníka a cien (stačí aj fotka alebo opis). EOS sa jej prispôsobí. Ak nie, navrhneme jednoduchú.

>

### 2. Má byť v ponuke DPH?

- A: iba ceny bez DPH (bežné medzi firmami, menej čísel)
- B: bez DPH, DPH a spolu s DPH (zákazník vidí konečnú sumu)

>

### 3. Aké podmienky majú byť pod položkami?

Napríklad platnosť ponuky (koľko dní), splatnosť faktúry, dodacia podmienka (napr. EXW dielňa), záruka. Napíš texty, ktoré používaš, alebo „žiadne“.

>

### 4. Má byť pri položke aj cena za kus, alebo iba cena spolu?

- A: množstvo, cena za kus a spolu (zákazník vidí cenu kusa)
- B: iba množstvo a spolu

>

### 5. Kto doplní údaje firmy (IČO, DIČ, banka, kontakt, logo) do EOS?

Ukladajú sa iba na počítači alebo serveri EOS, nie do gitu.

>

## Návrh operácií a časov z výkresu

### 6. Smú výkresy zákazníkov ísť do služby Claude (Anthropic) mimo firmy?

Je to tá istá otázka ako otázka 5 v dotazníku o údajoch na serveri (`2026-11-29_udaje-pre-prevadzku_otazky.md`). Ak si ju už zodpovedal tam, stačí napísať „ako tam“. Bez súhlasu sa odhad z výkresu robiť nedá.

- A: áno, všetky, okrem zákaziek označených ako dôverné
- B: iba po súhlase pri každej zákazke
- C: nie

>

### 7. Ktoré operácie má EOS navrhovať ako prvé?

Napríklad sústruženie, frézovanie, vŕtanie, brúsenie, zváranie, honovanie, montáž. Stačí poradie podľa toho, kde najviac času strácaš pri kalkulácii.

>

### 8. Aká presnosť odhadu by ti stačila, aby ti návrh šetril čas?

Napríklad „čas na kus ± 20 % pri sústružení“. Ak nevieš, napíš „neviem“, zistíme to na skúške.

>

### 9. Vieš vybrať 10 až 20 hotových zákaziek, pri ktorých poznáš skutočné časy operácií?

Na nich odhad vyskúšame skôr, než ho uvidíš v EOS. Stačí napísať čísla zákaziek (`JOB-…`) a odkiaľ sú skutočné časy (výkaz z dielne, kalkulácia, odhad). Žiadna zo 7 zákaziek, ktoré sú dnes v EOS, skutočné časy nemá. Súvisí to s otázkami 11 a 12 v dotazníku „čo má EOS reálne robiť“; ak si odpovedal tam, stačí „ako tam“.

>

### 10. Čo na výkrese najčastejšie rozhoduje o čase, a na prvý pohľad to nevidno?

Napríklad tesné tolerancie, drsnosť, tepelné spracovanie, materiál, dĺžka vŕtania. Pomôže to Claudovi vedieť, na čo sa pozerať.

>
