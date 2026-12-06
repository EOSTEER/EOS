# Otázky: čo má EOS reálne robiť

> **Nahradené 2026-12-06:** otázky z tohto dotazníka sú bez duplicít v spoločnom dotazníku `docs/handoff/2026-12-06_spolocny-dotaznik_otazky.md`. Odpovedaj tam. Tento súbor ostáva ako história.

**Prečo:** EOS už vie veľa vecí, ale nemáme od teba zapísané, ktorá z nich je hlavná, kto ju bude používať a čo musí fungovať, aby si prestal používať Excel. Bez toho Robino nevie, čo dokončiť, čo zjednodušiť a čo odložiť.
**Od:** agent (Claude) pre Robina · **Pre:** Marco · **Čo sa s odpoveďami stane:** Robino podľa nich spíše cieľ produktu a poradie práce do `ROADMAP.md` a `BACKLOG.md`. Časti, ktoré nepotrebuješ, navrhne odložiť (cez ADR, nič sa nezmaže bez tvojho súhlasu).
**Dátum:** 2026-11-29

## Súvislosti

EOS dnes vie: zákazky s podkladmi a náhľadom výkresov, kalkuláciu (z Excelu, podľa podobnej zákazky alebo ručne), ponuky z dopytov v Gmaile, objednávky s materiálom a operáciami, sklad, dodávateľov, knowledge base, Claude v paneli, hľadanie cien u dodávateľov a nástenku Stav. Popri tom vzniká znalostný model (materiál, dodávateľ, výrobný proces, stroj, diel) s podrobnými posudkami.

Väčšina z toho vznikla postupne podľa toho, čo bolo práve treba. Otázky z 2026-11-04 (cieľ, prvé použitie, úspech) zatiaľ nemajú zapísanú odpoveď, preto sú tu znova a konkrétnejšie.

**Čo ukázalo tvojich 7 zákaziek v EOS** (`intake/`, rozbor `intake/ROZBOR_2026-11-15.md`):

- Plnú kalkuláciu s operáciami a časmi majú iba dve zákazky, obe hydraulické valce (JOB-2025-0321 a JOB-2025-0289). EOS ich vie naimportovať z Excelu a cena vyjde rovnako ako v Exceli. Pri importe sám nájde chyby šablóny (iná sadzba v dvoch riadkoch, nezapočítaná položka, zvyšky starých kalkulácií).
- Púzdra (JOB-2025-0268) majú iba cenu za kus bez operácií. Pretesnenie a vyváženie sú služby. Prípravok F58 a Haken majú iba výkresy, a to neúplné.
- **Žiadna zákazka nemá skutočné časy z dielne**, iba časy z kalkulácie.
- Kalkulácia a ponuka znalostný model zatiaľ nepoužívajú. Skúška na JOB-2025-0321 ukázala, že model chýbajúce veci (zákazka, operácia, polotovar) neunesie, rieši ich pracovná kalkulácia.
- Na otázky z rozboru (sadzba, ložisko, púzdra, označenie materiálu) zatiaľ nie je odpoveď.

Tento dotazník **musíš zodpovedať ty**. Nikto iný nevie, ako vaša dielňa naozaj pracuje. Ak máš čas iba na jeden dotazník, sprav tento ako prvý. Dotazník o údajoch na serveri (`2026-11-29_udaje-pre-prevadzku_otazky.md`) a o ponuke v PDF (`2026-11-29_ponuka-a-odhad-casov_otazky.md`) nadväzujú naň.

## Čo od teba očakávame

Prejdi otázky spolu s Claudom, rovnako ako dotazník o údajoch na serveri.

1. Otvor Claude Code v priečinku EOS a napíš:

   ```text
   Prejdime spolu dotazník docs/handoff/2026-11-29_co-ma-eos-robit_otazky.md. Pýtaj sa ma po jednej otázke.
   ```

2. Claude ti otázku vysvetlí a pri možnostiach povie, čo ktorá znamená pre ďalšiu prácu. **Rozhoduješ ty.**
3. Odpovedaj vlastnými slovami, kľudne dlhšie a s príkladom z dielne. Claude odpoveď skráti, zopakuje ti ju a až po tvojom „áno“ ju zapíše pod otázku (riadok `>`).
4. „Neviem“ je v poriadku. Povedz radšej to, než aby si si niečo vymyslel.
5. Na konci Claude súbor uloží a dá vedieť Robinovi na nástenke.

Najdôležitejšie sú otázky 1 až 7. Ak sa nestihneš dostať ďalej, stačí to.

**Mená zákazníkov a ceny nepíš a nehovor ich Claudovi.** Pri príkladoch hovor „zákazník A“, „bežný hydraulický valec“ alebo číslo `JOB-…`. Súbor ide do gitu. Ceny a sadzby patria iba do rozboru v `intake/` (otázka 18).

### Pokyny pre Clauda

- Pýtaj sa po jednej otázke v poradí. Pri otázke 5 prejdi tabuľku riadok po riadku a ku každej časti povedz jednou vetou, čo v EOS robí.
- Nevyberaj za Marca, neodporúčaj možnosť a neobhajuj existujúce časti EOS. Ak povie „nepotrebujem“, zapíš to bez presviedčania.
- Pri voľných odpovediach sa raz dopýtaj na konkrétny príklad z dielne, ak je odpoveď všeobecná („aby to bolo rýchlejšie“). Čísla (časy, počty) zapisuj iba tak, ako ich povie, aj so zdrojom („odhad“, „z výkazu“).
- Mená zákazníkov, ceny, sadzby a údaje zo zákaziek do tohto súboru nezapisuj. Zo `intake/` smieš čítať iba `ROZBOR_2026-11-15.md` a iba pri otázke 18, lebo zákazky majú `aiProcessingAllowed: true` (ADR-0019). Odpovede na otázku 18 zapisuj do rozboru, nie sem.
- Na konci ukáž Marcovi vyplnené odpovede, po súhlase ulož cez `eos-git-publish` a pošli správu pre Robina (`python -m scripts.status nova --autor agent --pre robino --typ info ...`). Nič z odpovedí neimplementuj a nemeň ROADMAP ani BACKLOG, to je ďalší krok s Robinom.

## Na čo je EOS

### 1. Ktorú jednu vec má EOS robiť lepšie, než ju robíš dnes?

- A: **cenová ponuka**: rýchlejšie a s menej chybami od výkresu po cenu
- B: **zákazka po objednávke**: prehľad o materiáli, operáciách, strojoch a termínoch
- C: **znalosti firmy**: materiály, stroje, postupy a dodávatelia na jednom mieste, aby nezostali iba v hlave
- D: niečo iné, napíš čo

Vyber jednu ako hlavnú. Ostatné môžeš zoradiť za ňou.

_Prečo na tom záleží: podľa toho sa rozhodne, čo sa dokončí ako prvé a čo počká._

>

### 2. Na aký druh zákaziek sa má EOS zamerať najprv?

- A: **zostavy podľa vašej šablóny**, napríklad hydraulické valce (dve z troch kalkulácií, import z Excelu už funguje)
- B: **diely podľa výkresu zákazníka**, napríklad púzdra alebo Haken (treba čítať výkres, ťažšie)
- C: **služby**, napríklad pretesnenie alebo vyváženie (jednoduchá kalkulácia: práca a materiál)
- D: iné, napíš aké

Napíš aj, ktorý druh je u vás najčastejší.

>

### 3. Je EOS iba pre vašu dielňu, alebo ho raz chcete ponúkať aj iným firmám?

- A: iba pre nás (stačí jednoduchšie riešenie, nastavené na vašu prax)
- B: najprv pre nás, neskôr aj pre iné firmy (od začiatku treba myslieť na viac firiem, oddelenie ich údajov a nastavenia, väčšia práca)
- C: neviem

>

### 4. Kto bude EOS používať a na čo?

Pri každom napíš, čo by v EOS robil. Kto ho používať nebude, vynechaj.

- ty:
- technológ / kalkulant:
- obchodník:
- majster alebo dielňa:
- nákup / sklad:
- účtovníctvo:
- niekto iný:

>

### 5. Ktoré časti EOS potrebuješ?

Pri každej časti napíš A, B alebo C. A: potrebujem teraz. B: možno neskôr. C: nepotrebujem.

| Časť EOS | Čo robí | A / B / C |
| --- | --- | --- |
| Zákazky a podklady | založenie zákazky, výkresy, náhľad PDF | |
| Kalkulácia | operácie, časy, materiál, nákup, cena; aj podľa podobnej zákazky | |
| Ponuky | dopyt z Gmailu → ponuka → koncept odpovede v Gmaile | |
| Objednávky | prijatá ponuka → materiál, operácie, stroje | |
| Sklad | čo je na sklade, kontrola materiálu k objednávke | |
| Dodávatelia | zoznam dodávateľov | |
| Knowledge base | hodnoty z praxe so zdrojom (norma, katalóg, skúsenosť) | |
| Gmail v EOS | čítanie dopytov a koncept odpovede priamo z EOS | |
| Claude v paneli | otázky a pomoc s textom, dodávateľmi, skladom | |
| Hľadanie cien | Claude hľadá ceny materiálu na webe dodávateľov | |
| Ponuka v PDF / Exceli | dokument pre zákazníka (zatiaľ iba návrh) | |
| Odhad časov z výkresu | návrh operácií a časov (zatiaľ iba návrh) | |
| Znalostný model | materiál, dodávateľ, proces, stroj, diel s posudkami | |
| Stav (nástenka) | správy medzi tebou, Robinom a agentom | |

>

### 6. Čo musí EOS vedieť, aby si prestal používať Excel na kalkuláciu a ponuky?

Napíš veci, bez ktorých to nejde. Napríklad „rovnaký výsledok ako môj Excel“, „vytlačiť ponuku“, „rýchlejšie zadávanie operácií“.

>

### 7. Pokračovať v znalostnom modeli teraz, alebo až keď ho bude potrebovať kalkulácia?

K modelu (materiál, dodávateľ, proces, stroj, diel) vznikajú podrobné posudky. Kalkulácia a ponuky ho zatiaľ nepoužívajú (pozri Súvislosti).

- A: pokračovať teraz (ďalšie entity a posudky popri používaní EOS)
- B: pozastaviť a rozširovať ho iba vtedy, keď ho bude potrebovať kalkulácia alebo ponuka (ušetrí najviac práce, model sa nestratí)
- C: neviem

>

## Ako vyzerá bežná práca

### 8. Opíš jednu bežnú zákazku od dopytu po odovzdanie.

Kroky v poradí: kto čo robí, v akom programe (e-mail, Excel, papier, ERP) a koľko to zhruba trvá. Bez mena zákazníka.

>

### 9. Kde dnes strácaš najviac času alebo kde vznikajú chyby?

Jeden až tri konkrétne príklady.

>

### 10. S čím iným musí EOS spolupracovať?

Napíš programy, ktoré používate (fakturácia, účtovníctvo, ERP, CAD, Excel, e-mail) a pri každom, či si má s EOS vymieňať údaje, alebo stačí, že budú vedľa seba.

>

## Údaje zo zákaziek

### 11. Môžeš dodať ďalšie uzavreté zákazky s excelovou kalkuláciou?

Dnes sú v EOS iba dve plné kalkulácie. Na overenie prepočtu a neskôr na odhad časov z výkresu ich treba viac, ideálne 10 až 20 rôznych. Import z Excelu je hotový, takže pre teba je to iba nakopírovanie súborov.

- A: áno, koľko a kedy:
- B: áno, ale iba niektoré (napíš, ktoré druhy zákaziek)
- C: nie, lebo …

>

### 12. Chceš po dokončení zákazky zapisovať skutočné časy operácií?

Žiadna zo zákaziek nemá skutočné časy z dielne. Bez nich sa nedá zistiť, či kalkulácia sedí, ani naučiť EOS odhadovať časy.

- A: áno, zapíše ich (kto?) do EOS po dokončení zákazky
- B: áno, ale máme ich inde (výkaz, papier, ERP), napíš kde
- C: zatiaľ nie

>

### 13. Čo s excelovou šablónou kalkulácie?

Kalkulácie vznikajú kopírovaním starých, preto v nich ostávajú zvyšky a rôzne sadzby.

- A: opravíš šablónu (jedna sadzba, jeden stĺpec množstva, bez zvyškov) a Excel sa ešte nejaký čas používa popri EOS
- B: Excel prestaneš používať a kalkuluješ iba v EOS
- C: nechať ako je, EOS chyby pri importe ukáže

>

### 14. Majú sa ceny materiálu ukladať s dátumom a dodávateľom?

Tá istá guľatina má v dvoch tvojich kalkuláciách rôznu cenu za kg. Môže to byť iný dátum alebo iný dodávateľ.

- A: áno, sklad a dodávatelia budú držať cenu s dátumom a zdrojom, kalkulácia si ju vezme odtiaľ
- B: nie, cena ostane iba v kalkulácii konkrétnej zákazky
- C: neviem

>

## Prvé reálne použitie a úspech

### 15. Na ktorej zákazke EOS prvýkrát použiješ naostro, od dopytu po ponuku?

Stačí číslo `JOB-…`, alebo „najbližší nový dopyt“, alebo „zatiaľ žiadnej, lebo …“.

>

### 16. Čo budeš chcieť o 3 mesiace vedieť ukázať, aby si povedal, že EOS sa oplatil?

Napríklad „ponuku robím rýchlejšie“, „viem, kde je každá zákazka“. Ak vieš, napíš aj, ako by sa to dalo zmerať (a odkiaľ by bolo číslo).

>

### 17. Čo by EOS urobilo horším než dnešný stav?

Napríklad príliš veľa klikania, pomalé zadávanie, nedôvera k cene, potreba internetu v dielni.

>

## Otvorené otázky z rozboru zákaziek

### 18. Zodpovieš otázky z rozboru zákaziek?

V `intake/ROZBOR_2026-11-15.md` (časť 7) a vo `intake/_analyzy/vertical-slice-V949/VERTICAL_SLICE_V949.md` je 12 otázok: hlavne aká sadzba platí do ponúk, či ložisko patrí do dodávky valca, odkiaľ je cena púzdier a aký je materiál rúry. Obsahujú ceny, preto sú mimo gitu. Bez odpovedí sa ponuka nedá postaviť na pravidlách.

Ak chceš, Claude ich s tebou prejde hneď po tomto dotazníku a odpovede zapíše **do rozboru**, nie sem. Sem stačí napísať „áno, hneď“, „neskôr“ alebo „nie“.

>

## Ešte niečo?

Je niečo, čo by EOS mal robiť a na čo sme sa nespýtali? Alebo niečo, čo v EOS je a prekáža ti?

>
