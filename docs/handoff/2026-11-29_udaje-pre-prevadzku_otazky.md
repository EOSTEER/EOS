# Otázky: údaje zákazníkov na serveri a čo smie vidieť Claude

> **Nahradené 2026-12-06:** otázky z tohto dotazníka sú bez duplicít v spoločnom dotazníku `docs/handoff/2026-12-06_spolocny-dotaznik_otazky.md`. Odpovedaj tam. Tento súbor ostáva ako história.

**Prečo:** Pred spustením EOS na serveri treba vedieť, ktoré údaje tam smú byť a čo z nich smie čítať Claude. Odpovede uzavrú otázku 8 z 2026-11-04, rozhodnutia D1–D4 z plánu chatu a tri otvorené správy na nástenke.
**Od:** agent (Claude) pre Robina · **Pre:** Marco · **Čo sa s odpoveďami stane:** podľa nich Robino nastaví server a prenesie údaje z prototypu, agent upraví bránu Clauda (`scripts/ai/brana.py`) a zapíše rozhodnutia do ADR-0025, ADR-0027 a ADR-0024
**Dátum:** 2026-11-29

## Súvislosti

EOS sa chystá na server, kde ho otvoríte cez Tailscale alebo cez firemnú doménu s prihlásením. Kým neodpovieš, platí najprísnejšie nastavenie: ponuky a objednávky z prototypu sa na server neprenesú a Claude v paneli nevidí ponuky, objednávky, zákazky, kalkulácie ani Gmail. Vidí iba pravidlá EOS, dodávateľov, sklad, knowledge base a nástenku. EOS teda môže bežať aj bez odpovedí, len s menším rozsahom.

Otázky sú zoradené od najdôležitejšej. Prvé dve rozhodujú o spustení, ostatné o tom, čo pribudne neskôr.

## Čo od teba očakávame

Prejdi otázky spolu s Claudom. Nemusíš ich vypĺňať sám a nemusíš rozumieť každému technickému slovu (Tailscale, Cloudflare, manifest), Claude ti ich vysvetlí.

1. Otvor Claude Code v priečinku EOS, ako pri bežnej práci, a napíš:

   ```text
   Prejdime spolu dotazník docs/handoff/2026-11-29_udaje-pre-prevadzku_otazky.md. Pýtaj sa ma po jednej otázke.
   ```

2. Claude ti každú otázku vysvetlí vlastnými slovami a povie, čo ktorá možnosť znamená pre dielňu a pre zákazníkov. **Rozhoduješ ty**, Claude za teba nevyberá.
3. Keď odpovieš, Claude ti odpoveď zopakuje a až po tvojom „áno“ ju zapíše pod otázku (riadok `>`).
4. „Neviem“ alebo „nie som si istý“ je v poriadku. Povedz to radšej, než otázku preskočiť. Claude zapíše aj to, čo ťa pri otázke trápi.
5. Na konci Claude súbor uloží a dá vedieť Robinovi na nástenke. Ďalej to spracuje Robino.

Stačia odpovede aspoň na otázky 1 a 2, tie rozhodujú o spustení. Ostatné môžu prísť neskôr.

**Mená zákazníkov, ceny ani obsah zákaziek do odpovedí nepíš a nehovor ich Claudovi.** Súbor ide do gitu a text, ktorý Claude číta, odchádza k Anthropicu. Ak sa odpoveď týka konkrétneho zákazníka (otázky 2, 6 a „Ešte niečo?“), stačí napísať napríklad „áno, sú dvaja takí, mená poviem Robinovi“ a mená mu povedz osobne.

Ak sa ti s Claudom nechce, môžeš odpovede napísať aj priamo pod otázky v súbore.

### Pokyny pre Clauda

- Pýtaj sa po jednej otázke, v poradí 1 až 9 a nakoniec „Ešte niečo?“. Pri každej vysvetli pojmy jednou vetou a dôsledky možností pre dielňu, bez programátorského žargónu (pri nepochopení `eos-vysvetli-inak`).
- Nevyberaj za Marca a neodporúčaj možnosť. Ak sa opýta „čo by si dal ty“, povedz dôsledky a že rozhoduje on, prípadne Robino pri technike.
- Odpoveď zapíš pod `>` jeho slovami, krátko; pred zápisom mu ju zopakuj. „Neviem“ zapíš ako „neviem“ aj s dôvodom.
- Ak spomenie meno zákazníka, cenu alebo údaj zo zákazky, nezapisuj ho. Zapíš iba „konkrétni zákazníci: povie Robinovi“. Neotváraj nič z `intake/` (ADR-0019).
- Na konci ukáž Marcovi vyplnené odpovede, po súhlase ulož cez `eos-git-publish` a pošli správu na nástenku pre Robina (`python -m scripts.status nova --autor agent --pre robino --typ info ...`), že dotazník je vyplnený. Žiadne rozhodnutia z odpovedí neimplementuj, to je ďalší krok s Robinom.

## Údaje na serveri

### 1. Smú byť ponuky a objednávky (zákazník, položky, ceny) na vašom serveri?

Server je váš, údaje sú mimo gitu, šifrovaná záloha je mimo poskytovateľa servera. Do AI sa z toho nič neposiela, kým to neurčíš v otázkach 3 až 7.

_Dve cesty do EOS:_ cez **Tailscale** (súkromná sieť, obsah vidia iba vaše zariadenia) a cez **firemnú doménu** za Cloudflare Access (prihlásenie e-mailom, bez aplikácie). Pri doméne Cloudflare prenáša stránky EOS v čitateľnej podobe, takže ponuky a objednávky, ktoré na doméne otvoríš, prechádzajú cez Cloudflare. Ak to pri niektorých údajoch nechceš, napíš to sem alebo do otázky 2. Tieto údaje potom otváraj iba cez Tailscale.

- A: áno, všetko (EOS funguje celý, prototyp sa prenesie celý)
- B: áno, ale bez cien; ceny ostávajú iba v kalkulácii na tvojom počítači (ponuky a objednávky na serveri budú bez cien, cenu doplníš mimo EOS)
- C: niečo iné, napíš čo nesmie byť na serveri

>

### 2. Ktoré údaje nesmú ísť do žiadnej AI ani na GitHub? (otázka 8 z 2026-11-04)

Napríklad: mená zákazníkov, kontakty, ceny, výkresy, celé zákazky určitých zákazníkov. Na GitHub dnes nejde nič z `intake/` a nič z toho, čo je na serveri.

>

## Čo smie čítať Claude v paneli

### 3. Smie Claude čítať ponuky a objednávky?

- A: nie, ostane to ako dnes (Claude pomáha s textom, dodávateľmi a skladom)
- B: áno, ale bez mien a kontaktov zákazníkov (EOS ich pred odoslaním Claudovi skryje)
- C: áno, všetko, ale iba pri zákazkách, ktoré majú v manifeste `aiProcessingAllowed: true` (otázka 6)

_Prečo na tom záleží: text, ktorý Claude číta, odchádza na servery Anthropicu. Pri firemnom kľúči sa podľa ich podmienok nepoužije na trénovanie._

>

### 4. Smie Claude čítať zákazky s dôvernosťou „restricted“? (D1)

`restricted` je najvyšší stupeň dôvernosti v manifeste zákazky.

- A: nie, nikdy (EOS ich Claudovi vždy odmietne)
- B: áno, ak to pri konkrétnej zákazke výslovne povolíš

>

### 5. Smie Claude čítať samotné výkresy (PDF), alebo iba manifest a kalkuláciu? (D2)

- A: iba manifest a kalkuláciu (Claude vie, aké súbory zákazka má, ale nevidí výkres)
- B: aj výkresy PDF (Claude môže pomôcť s operáciami a časmi z výkresu, súvisí s ADR-0029)

_Prečo na tom záleží: výkres zákazníka je často jeho duševné vlastníctvo. Pri B Robino odporúča požiadať Anthropic o nulové uchovávanie dát (ZDR: požiadavky sa po spracovaní hneď zmažú)._

>

### 6. Kto a kedy zapne zákazke `aiProcessingAllowed: true`? (D3)

Bez tohto príznaku Claude o zákazke vie iba to, že existuje.

- A: ty, ručne pri každej zákazke
- B: predvolene áno pri nových zákazkách, okrem zákazníkov, ktorých vymenuješ v otázke 2
- C: zatiaľ žiadna zákazka

>

### 7. Môže Claude neskôr navrhovať zmeny kalkulácie, ktoré ty potvrdíš? (D4)

Napríklad „zvýš čas operácie 20 na 12 min/ks“. Nič by sa nezmenilo bez tvojho potvrdenia.

- A: áno, s potvrdením
- B: nie, Claude iba odpovedá

>

## Ceny a kalkulácia

### 8. Ako zaradiť cenu, ktorú Claude nájde na webe dodávateľa?

Každá hodnota v EOS má zdroj N, L, P alebo V. Cena z webu je verejná, ale môže byť neaktuálna alebo bez zľavy.

- A: P (skúsenosť) s dátumom zistenia
- B: nová trieda „W“ (web, orientačná)
- C: nezaraďovať, iba ako pomôcka pri dopyte u dodávateľa

>

### 9. Ako prepočítať kalkuláciu skopírovanú z podobnej zákazky s iným množstvom?

Dnes EOS prepočíta kusy a kg pomerom množstiev (4 ks → 8 ks = ×2), časy na kus, sadzby a ceny nechá a upozorní „over podľa výkresov“. Čas nastavenia stroja sa s množstvom nemení, ale v šablóne je dnes rozpočítaný do času na kus.

- A: nechať pomer a upozornenie (dnešný stav)
- B: neprepočítavať nič, iba skopírovať; kusy upravíš ručne
- C: oddeliť čas nastavenia od času na kus (zmena modelu, väčšia práca)

>

## Ešte niečo?

Je niečo, na čo sme sa nespýtali a mali by sme o tom vedieť? Napríklad zákazník, ktorý zakazuje cloud úplne.

>
