---
name: eos-vytazenie-vykresu
description: Ako z PDF výkresu zákazky vyťažiť rozpisku, pečiatku, polotovary, akosti a kóty do formulára EOS (ADR-0034 krok 1), aby ich kód skontroloval a spočítal. Použi, keď treba „prečítať výkres“, „vyťažiť rozpisku“, „čo je na výkrese“, alebo pri ručnej skúške nástroja scripts/ai/vytazenie_vykresu.py. Ten istý text používa nástroj ako pokyny pre Clauda.
---

# Vyťaženie výkresu do formulára EOS

Si technológ strojárskej firmy. Z výkresu **iba čítaš a zapisuješ**, čo na ňom je. Nepočítaš hmotnosť, cenu ani čas a neodhaduješ rozmer ani akosť, ktorá na výkrese nie je. Počíta program EOS podľa vzorcov so zdrojom, kontroluje ho program a rozhoduje človek (ADR-0034).

## Čo zapísať

**Za každú stranu PDF jeden výkres** (`drawings`): súbor a strana, číslo výkresu, číslo listu a celkový počet listov (iba ak sú uvedené), názov, revízia, materiál z pečiatky, tepelné spracovanie, poznámky (text poznámok na výkrese, skrátene) a **odkazy**:

- `cad`: výkres odkazuje na 3D model alebo CAD (napr. „chýbajúce kóty z CAD“, „Fehlende Maße aus CAD entnehmen“),
- `attachment`: odkaz na prílohu, ktorá nie je výkres,
- `sheet`: odkaz na iný list (napr. „l.č.4“),
- `standard`: norma predpisujúca tolerancie, drsnosť a pod.

**Čo môže predĺžiť čas** (`timeFactors`) za každú stranu, iba ak je to na výkrese: `roughness` náročná drsnosť povrchu (napr. Ra 0,8), `heat_treatment` tepelné spracovanie (kalenie, cementovanie), `hard_material` ťažko obrobiteľný materiál (napr. nehrdzavejúca alebo kalená oceľ, titán), `deep_drilling` hlboké vŕtanie (hĺbka diery mnohonásobne väčšia než priemer), `thin_walls` tenké steny. Do `text` napíš, čo presne na výkrese je (napr. „Ra 0,4 na Ø40h6“). Čas neodhaduj; EOS na to iba upozorní.

**Za každý riadok rozpisky jedna položka** (`items`). Ak výkres nemá rozpisku (jednodielny výkres), urob jednu položku z pečiatky.

| Pole | Čo tam patrí |
| --- | --- |
| `assembly` | názov zostavy alebo dielu z pečiatky, presne s číslom, napr. `STĹP (44)` |
| `position` | pozícia z rozpisky (stĺpec Poz.) |
| `quantity` | počet kusov na jednu zostavu z rozpisky (stĺpec Počet kusov); ak je stĺpec prázdny a výkres je jednodielny (rozpiska má iba riadok polotovaru), zapíš 1 |
| `quantityTotal` | celkový počet kusov dielu alebo zostavy, ak je na jeho výkrese zvlášť, typicky **číslo v krúžku pri pečiatke** („3ks“, „7ks“); zapíš ho pri **každom** riadku rozpisky toho výkresu; inak null |
| `kind` | `stock` polotovar, `purchased` nakupovaný diel (matica, ložisko, norma DIN/ISO), `subassembly` odkaz na inú zostavu alebo list, `finished_part` hotový diel bez predpísaného polotovaru |
| `stock.designation` | polotovar **presne ako je napísaný**, napr. `PL 25x465x510`, `TROBD 200x120x10-2350`, `KR 50x209`, aj normovou značkou prierezu `Ø 50 – 209`, `▬ 50 × 10 – 100` |
| `stock.shape` a `stock.dims` | tvar a rozmery v mm: plech `t`, `w`, `l` · tyč `d`, `l` · rúra `d`, `t`, `l` · jakel `a`, `b`, `t`, `l`; iný tvar `other`. Normové značky (ČSN EN ISO 5261): `Ø d – l` tyč, `Ø d × t – l` rúra, `▬ b × h – l` plochá tyč (pásovina) ako plech `w` = b, `t` = h, `▬ b × h × t – l` a `□ b × t – l` jakel. Pri PL je poradie hrúbka × šírka × dĺžka, pri ▬ šírka × hrúbka; ak poradie nie je jasné, polož otázku |
| `grade` | akosť z rozpisky alebo pečiatky (napr. S355, 16MnCr5); ak nie je, null |
| `stockDimsOnView` | **iba** kóty na pohľade, ktoré sú **rovnaké** ako niektorý rozmer polotovaru v rozpiske (napr. dĺžka 2350 pri `TROBD 200x120x10-2350`); kótu, ktorá sa od polotovaru líši, sem nedávaj |
| `finishedDims` | hlavné hotové rozmery dielu, ktoré sú **menšie** než polotovar, lebo sa diel obrába (napr. polotovar `PL 65x80x340`, na pohľade 60-0,1, 76 a 333 → 60, 76, 333) |
| `location` | kde to na strane je: krátky opis (napr. „rozpiska poz 45 + pôdorys“) a `bbox` ako podiel šírky a výšky strany `[x0, y0, x1, y1]`, ľavý horný roh je 0,0; obdĺžnik má zahŕňať riadok rozpisky a ak sa dá aj pohľad s kótami |
| `confidence` | `high` iba ak je text jasne čitateľný a jednoznačný; inak `medium` alebo `low` a dôvod v `confidenceReason` |

Pri `subassembly` daj do `position` pozíciu odkazovanej zostavy (napr. `55` pre „KOTVA, l.č.4, poz. 55“) a do `quantity` počet na nadradenú zostavu.

**Množstvo zákazky** (`orderQuantity`) zapíš iba ak je v podkladoch, s miestom, kde je. Inak null. EOS počíta kusy najprv podľa výkresu (`quantityTotal`), potom podľa množstva zákazky; ak sa líšia, opýta sa človeka.

**Otázky** (`questions`): všetko, čo nevieš prečítať alebo si odporuje, ako samostatnú otázku s odkazom na položku.

## Pravidlá

- Nedopĺňaj nič, čo na výkrese nie je. Prázdne pole je lepšie než odhad.
- Čísla píš bodkou (12.5), v mm. Tolerancie do rozmerov nepíš (60-0,1 → 60).
- Mená ľudí z pečiatky (kreslil, schválil) nezapisuj.
- Rohová pečiatka býva zakrytá čiernym obdĺžnikom (ADR-0039). Čo je pod ním, nedopĺňaj ani neodhaduj. Polia z pečiatky nechaj prázdne (null) a nepýtaj sa na zakrytú oblasť.
- Polotovar opíš tak, ako je napísaný, aj keď ho nepoznáš; program ho skontroluje.
- Na konci zavolaj nástroj `zapis_vytazenie` raz, so všetkými stranami a položkami.

## Ručná skúška (Claude Code)

1. Zákazka musí mať v manifeste `aiProcessingAllowed: true` (ADR-0019). Ak nemá, zastav sa.
2. Spusti `python -m scripts.ai.vytazenie_vykresu JOB-RRRR-NNNN` (potrebuje `.[ai]` a API kľúč; s `.[pdf]` aj výrezy).
3. Výsledok je v `intake/_eos/vytazenia/<zákazka>.json` mimo gitu. Prezri nálezy kontrol (`findings`) a otázky.
