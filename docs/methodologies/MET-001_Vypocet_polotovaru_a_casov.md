# MET-001 - Výpočet hmotnosti polotovaru a strojných časov: vzorce a zdroje

**Project:** EOS - Engineering Operating System  
**Document ID:** MET-001  
**Version:** 0.1  
**Revision:** 1  
**Status:** Draft  
**Author:** Claude (návrh) pre Software Architecta; platnosť vzorcov a zdrojov potvrdí Chief Engineering Knowledge Architect  
**Last update:** 2026-12-09  
**Document basis:** ADR-0034 (Draft), EOS-002 §4 (triedy zdrojov N/L/P/V)  

---

## 1. Účel

Tento dokument uvádza vzorce, ktoré má EOS používať pri výpočte z vyťaženého výkresu (ADR-0034, krok 3), a **zdroj ku každému vzorcu a konštante**. Je to návrh. Žiadna hodnota tu nie je overená pre EOS, kým ju neschváli Marco. Kód ich bude čítať zo záznamov so zdrojom, nie z tohto textu.

Triedy zdrojov (EOS-002 §4): **N** norma, **L** literatúra, **P** prax firmy, **V** overené na reálnej výrobe.

Texty noriem sa sem neprepisujú (sú chránené). Uvádza sa číslo, vydanie a vzorec vlastnými slovami.

## 2. Hmotnosť polotovaru

Spoločná premenná: ρ je hustota materiálu (kapitola 3). Rozmery v mm, hmotnosť v kg: výsledok objemu v mm³ sa delí 10⁶ pri ρ v kg/dm³.

| ID (návrh) | Polotovar | Vzorec | Zdroj vzorca | Platnosť a poznámka |
| --- | --- | --- | --- | --- |
| F-M-01 | plech / plochá tyč `PL t×š×d` | m = t · š · d · ρ | geometria hranola (L, ktorákoľvek učebnica) | presné pre obdĺžnikový prírez; výpalky a odpad rieši osobitný údaj |
| F-M-02 | kruhová tyč `KR d×l` | m = π/4 · d² · l · ρ | geometria valca (L) | menovitý priemer; tolerancia priemeru podľa normy tyče sa zanedbáva |
| F-M-03 | rúra kruhová `TRKR D×t–l` | m = π · t · (D − t) · l · ρ | geometria medzikružia (L); tvar zhodný s výpočtom hmotností v EN 10210-2 a ISO 4019 pre kruhové profily (N) | rovnaké ako vzorec v šablóne V949 (π/4·(D² − (D−2t)²)) |
| F-M-04 | jakel `TROBD a×b×t–l` | **nepočítať vzorcom bez rádiusov.** Hmotnosť na meter vziať z tabuľky normy alebo katalógu dodávateľa podľa druhu profilu | EN 10210-2 (za tepla), EN 10219-2 (za studena), tabuľky hmotností; rádiusy rohov definuje norma (N) | vzorec bez rádiusov hmotnosť **nadhodnocuje**. Za tepla a za studena majú rovnaké menovité rozmery inú hmotnosť (iné rádiusy). Druh profilu na výkrese F58 uvedený nie je → otázka |

**Jakle (otázky 23–24, Marco 2026-12-09):** hmotnosť jaklu sa počíta **vzorcom so zaoblenými rohmi odvodeným z normy**, nie z tabuľky ani z katalógu. Plocha prierezu je A = 2t(a + b − 2t) − (4 − π)(r_o² − r_i²), hmotnosť m = A · l · ρ. Výpočtové polomery rohov určuje norma: pre EN 10210-2 (za tepla) návrh r_o = 1,5·t a r_i = 1,0·t. Tieto hodnoty uvádza agent z pamäti a **treba ich overiť v norme**. Pre EN 10219-2 (za studena) závisí polomer od hrúbky steny a vzorec zatiaľ nie je pripravený. Kým vzorec nemá zapísané overenie proti tabuľke hmotností normy, EOS hmotnosť jaklu označí ako **odhad**. Predvolene sa jakel počíta ako za tepla (EN 10210-2). Pri zákazke sa dá prepnúť na za studena (EN 10219-2) a každý druh má vlastné priradenie vzorca.

## 3. Hustota ocele

| Hodnota | Zdroj | Trieda | Poznámka |
| --- | --- | --- | --- |
| 7,85 kg/dm³ | EN 10029:1991 (plechy valcované za tepla ≥ 3 mm, hmotnosť sa počíta s 7,85 kg/dm³ pre uhlíkové ocele; pre legované a nehrdzavejúce platí norma akosti). **Vydanie 2010 (DIN EN 10029:2011) má v názve iba rozmery a tvar, platnosť údaja treba overiť v aktuálnom vydaní.** | N | |
| 7,85 kg/dm³ | ISO 4019:1982 a EN 10210-2: hmotnosti v tabuľkách profilov sú počítané s touto hustotou | N | pre duté profily |
| 8 kg/dm³ | firemná kalkulačná šablóna (V949.xls, hárok Nesortovaný, stĺpec W: vzorce hmotnosti `…*8`) | P | o 1,9 % vyššie než norma. **Nie je známe, či je to zámer** (rezerva na odpad, opal, zaokrúhlenie). Otázka pre Marca |

**Rozhodnutie Marca 2026-12-09 (spoločný dotazník, otázka 22):** EOS používa **7,85 kg/dm³ podľa noriem ako pevnú konštantu**. Hodnotu 8 zo šablóny nepoužíva. Rezerva sa nepridáva do hustoty ani do hmotnosti polotovaru, ale osobitne (kapitola 6). Návrh `hustota_ocel` sa dá prevziať na stránke Parametre.

## 4. Strojné časy obrábania

Strojný čas je čas, keď nástroj reže. Celkový čas operácie k nemu pridáva upnutie, meranie a vedľajšie časy, ktoré sa určujú osobitne (normatívy alebo prax).

| ID (návrh) | Veličina | Vzorec | Zdroj | Poznámka |
| --- | --- | --- | --- | --- |
| F-T-01 | otáčky vretena n [min⁻¹] | n = 1000 · v_c / (π · D) | KOCMAN, K., PROKOP, J. *Technologie obrábění*. 1. vyd. Brno: CERM, 2001. ISBN 80-214-1996-2 (L); príklady TU Košice, SjF, „Príklady obrábanie“ (L) | v_c rezná rýchlosť [m/min], D priemer obrobku alebo nástroja [mm] |
| F-T-02 | strojný čas t_AS [min] | t_AS = L / (n · f) · i | tie isté zdroje (L) | L = l + nábeh + výbeh [mm], f posuv [mm/ot], i počet prechodov |
| F-T-03 | rezná rýchlosť v_c, posuv f | **nie vzorec, ale tabuľková hodnota** podľa materiálu obrobku, nástroja a operácie | katalóg výrobcu nástrojov, ktorého firma používa (L, `manufacturerDocumentation`) alebo vlastné overené hodnoty (V) | bez zvoleného katalógu EOS strojný čas nepočíta |

## 5. Vzorce zo šablóny bez zdroja

Firemná šablóna (V949.xls, hárok Nesortovaný) počíta časy empirickými vzťahmi, napríklad:

| Operácia v šablóne | Vzťah v šablóne (min na kus) | Stav |
| --- | --- | --- |
| rezanie, guľatina a rúra | 1 + 0,1 · D, resp. 1 + 0,07 · D | trieda P, pôvod neznámy |
| sústruženie | 15 + 1,1 · D, 30 + 0,95 · D, 15 + 1,2 · D (rôzne riadky) | trieda P, pôvod neznámy |
| ďalšie operácie | pevné časy (napr. 27, 30 min) | trieda P |

Tieto vzťahy môžu byť dobrou praxou firmy, ale nemajú zdroj ani rozsah platnosti a pri rovnakej operácii sa líšia. **Do EOS ich možno prevziať ako triedu P iba po potvrdení Marcom**, s rozsahom (pre aké priemery, materiály a stroje platia). Po porovnaní so skutočnými časmi zo zákaziek môžu prejsť do triedy V.

**Rozhodnutie Marca 2026-12-09 (spoločný dotazník, otázky 31–32):** pôvod vzťahov nie je známy. EOS ich **nepoužíva ako prax firmy (P)**, iba ako návrh s upozornením (import šablóny dáva upozornenie `casy_zo_sablony`), kým ich nenahradia vzorce z kníh a noriem (kapitola 4 a otázka 44). Marco dnes časy overuje ručne v programe TPV výpočty Lite (riadenievyroby.sk). Z akých zdrojov program počíta, treba ešte zistiť.

## 6. Čo ešte chýba

- normatívy vedľajších časov (upnutie, meranie): vybrať literatúru alebo vlastné merania,
- zváranie (čas podľa objemu zvaru a výkonu odtavenia): zdroj zatiaľ nevybraný,
- delenie plechu (pálenie, píla): podľa strojov firmy, zdroj zatiaľ nevybraný,
- prídavky na opracovanie: podľa ADR-0033 sa vždy pýtajú Marca. Platí rozpiska; keď prídavok chýba, EOS sa opýta (otázka 19).
- **odpad a rezerva (otázka 25):** nie je to jedno percento. Pri sústružení a frézovaní je prídavok súčasťou rozmeru polotovaru (na priemer a na upnutie). Pri zvarencoch sa dá použiť plošná hodnota okolo 10 % ako odhad Marca (P, nemusí platiť). Pri pálení a laseri odpad určí nárezový plán alebo modul EOS Laser. Rezerva pri každej výrobe je samostatný parameter firmy a jej výška zatiaľ nie je určená.
- **celé dĺžky (otázka 26):** niekedy sa kupuje celá tyč so zvyškom na sklad, niekedy presná dĺžka. Voľba je pri riadku materiálu v kalkulácii (`sposobNakupu`, 2026-12-12). Zvyšok do skladu zatiaľ zapisuje človek; od čoho voľba závisí a či zvyšok platí zákazník, Marco ešte neurčil.

## 7. Change History

| Date | Version | Revision | Author | Change |
| --- | --- | --- | --- | --- |
| 2026-12-09 | 0.1 | 1 | Claude (návrh) | Rozhodnutia Marca: hustota 7,85 (ot. 22), jakle vzorcom s rádiusmi a druh pri zákazke (ot. 23–24), odpad a rezerva (ot. 25), celé dĺžky (ot. 26), časy zo šablóny ako návrh (ot. 31–32) |
| 2026-12-05 | 0.1 | 0 | Claude (návrh) | Prvý zoznam vzorcov hmotnosti a strojných časov so zdrojmi; rozdiel hustoty norma ↔ šablóna |
