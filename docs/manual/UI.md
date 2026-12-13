# EOS UI v0 – návod

Lokálna aplikácia v prehliadači (ADR-0021, ADR-0022). Založíš v nej zákazku, nahráš a pozrieš si podklady, vytvoríš kalkuláciu (z Excelu, podľa podobnej zákazky alebo ručne) a hneď vidíš cenu. Na stránke **Stav** si s Robinom a agentom vymieňate spätnú väzbu. Beží iba na tvojom počítači a nič neposiela von.

## Spustenie

**Najjednoduchšie:** povedz svojmu agentovi (Claude alebo Codex) v priečinku EOS „spusti EOS“. Podľa skillu `eos-spustit-ui` stiahne najnovšiu verziu, pripraví prostredie a otvorí aplikáciu v prehliadači.

Ručne:

Raz nainštaluj voliteľné závislosti (z priečinka EOS):

```bash
python3 -m venv .venv                       # ak ešte nemáš
.venv/bin/python -m pip install -e ".[ui,import]"
```

Windows (PowerShell):

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[ui,import]"
```

Spusti aplikáciu:

```bash
.venv/bin/python -m scripts.web             # Windows: .\.venv\Scripts\python -m scripts.web
```

Otvor **http://127.0.0.1:8000**. Ukončíš ju klávesmi Ctrl+C v termináli.

## Čo vie

| Stránka | Čo tam nájdeš |
| --- | --- |
| **Zákazky** | Všetky zákazky z `intake/`, počet podkladov, cena z kalkulácie a z ponuky, počet upozornení. Červený štítok „nesedí s ponukou“, keď výpočet z riadkov nedáva cenu ponuky. Tlačidlo **+ Nová zákazka**. |
| **Detail zákazky** | Podklady s náhľadom PDF a obrázkov, nahratie ďalších podkladov, vytvorenie kalkulácie, súhrn ceny (EOS oproti Excelu), sadzba, množstvo a scenáre, upozornenia, operácie, materiál, nákup a história ručných zmien. |
| **Stav** | Správy pre Marca a pre Robina: výsledky kontroly agenta pred commitom, otázky, feedback, rozhodnutia. Odpoveď a „vyriešené“. |
| **Model** | Čo model EOS ešte nevie (z vertical slice) a prehľad všetkých schém. |

### Nová zákazka

1. Na stránke Zákazky klikni na **+ Nová zákazka**.
2. Vyplň názov (napr. „Hydraulický valec 4 ks – V950“), vyber, kto ju zakladá, a pridaj podklady (výkresy PDF, dopyt). Vyber, kam patria (Výkresy, Dopyt…).
3. Klikni na **Založiť zákazku**. Dostane ďalšie voľné číslo `JOB-<rok>-<nnnn>` a podklady sa uložia do `intake/<číslo>/`. Do gitu nič nejde.

Ďalšie podklady pridáš v detaile zákazky (Pridať podklady). Excelovú kalkuláciu daj do „Ponuka / kalkulácia“.

### Viac zákaziek naraz (drag & drop)

1. Na stránke **Zákazky** pretiahni priečinky so zákazkami do rámčeka „Pretiahni sem priečinky alebo súbory zákaziek“ (alebo klikni na **Vybrať priečinok** / **Vybrať súbory**).
2. **Každý priečinok je jedna zákazka**, názov priečinka je jej názov. Voľné súbory (mimo priečinka) budú jedna nová zákazka. Skryté súbory (`.DS_Store`, `~$…`) sa vynechajú.
   - Priečinok, v ktorom sú zákazky ako podpriečinky (napr. `Zákazky/V795/…`, `Zákazky/V868/…`), sa rozdelí: každý podpriečinok je zákazka.
   - Priečinok, v ktorom sú súbory rôznych zákaziek **priamo** (bez podpriečinkov), by bol jedna zmiešaná zákazka. Súbory najprv roztrieď do podpriečinkov.
3. Pod rámčekom sa ukáže náhľad. Ak má priečinok podpriečinky s menom druhu (`vykresy`, `ponuka`, `dopyt`…), súbory dostanú ten druh, ostatné „Výkresy“. Druh zmeníš pri každom súbore alebo naraz cez **Nastaviť druh všetkým**. Názov zákazky prepíšeš priamo v poli. Ak už zákazka s rovnakým názvom existuje, EOS na to upozorní.
4. Vyber, kto zakladá, a klikni na **Založiť zákazky**. Pred týmto kliknutím sa nič neuloží. Najviac 300 súborov naraz.

Do formulára **Nová zákazka** aj **Pridať podklady** v detaile zákazky môžeš súbory tiež pretiahnuť myšou.

### Zákazka z objednávky v Gmaile s prílohami

Pri zakladaní zákazky z objednávky v Gmaile (Nová zákazka → Načítať objednávky) EOS ukáže **Prílohy z Gmailu**. Zaškrtnuté prílohy uloží priamo do zákazky, pri každej vyberieš druh (predvolene Dopyt). Nič netreba sťahovať a nahrávať ručne. Ak sa príloha nedá uložiť alebo Gmail neodpovie, zákazka sa založí a EOS vypíše, čo chýba.

### Ponuka z kalkulácie

V detaile zákazky s kalkuláciou je panel **Cenová ponuka** s tlačidlom **Vytvoriť ponuku z kalkulácie**. Vznikne koncept ponuky: položka = názov zákazky, množstvo a cena za kus z kalkulácie, zákazník a e-mail z objednávky v Gmaile (ak ju zákazka má). Ponuka je prepojená so zákazkou a v paneli sa zobrazí. Cena v ponuke je **odporúčaná predajná cena** = výrobná cena × interný koeficient (spoločný dotazník, otázka 36). Keď koeficient nie je nastavený, ide do ponuky výrobná cena a poznámka ponuky na to upozorní. **Cenu pred odoslaním skontroluj.**

### Výrobná a predajná cena (otázka 36)

V súhrne kalkulácie (panel **Sadzba a scenáre**) je **výrobná cena** (materiál, práca podľa sadzieb, nakupované diely, kooperácie a ďalšie položky), počet hodín a **odporúčaná predajná cena**. Interný koeficient firmy pridáš na stránke **Parametre** ako parameter so skratkou `koeficient_predaja` a so zdrojom (napr. P, rozhodnutie firmy). Pri zákazke môžeš zadať **koeficient len pre túto zákazku** s dôvodom (zákazník, zákazka, počet kusov); prázdne pole vráti koeficient firmy. Sadzbu stroja alebo pracoviska zadáš pri operácii.

### Náhľad podkladov

V detaile zákazky klikni na podklad vľavo. PDF a obrázky sa zobrazia vpravo v paneli **Náhľad**. Iné súbory (Excel, 3D model) otvor v ich programe.

### Kalkulácia bez Excelu

V paneli **Vytvoriť kalkuláciu**:

- **Podľa podobnej zákazky:** vyber vzor (zákazku, ktorá už kalkuláciu má), zadaj množstvo a klikni na **Vytvoriť**. Prevezmú sa diely, operácie s časmi na kus, materiál a nákup. Kusy operácií, kg materiálu a kusy nákupu sa prepočítajú pomerom množstiev. Je to iba štart: kalkulácia dostane upozornenie a všetko treba overiť podľa výkresov tejto zákazky.
- **Prázdna:** nechaj „– prázdna kalkulácia –“, zadaj množstvo a sadzbu €/h.

Potom pod každou tabuľkou pridáš riadok (operácia, materiál, nákup), čísla prepíšeš priamo v tabuľke a krížikom × riadok odstrániš.

### Import kalkulácie

V detaile zákazky vyber súbor šablóny (`.xls` alebo `.xlsx` zo zákazky) a klikni na **Importovať kalkuláciu**. Importér:

- načíta diely, polotovary, časy operácií, sadu tesnení, nakupované diely a dokumentáciu,
- porovná výpočet s ponukou v hárku KALKULAČNÍ,
- upozorní na chyby šablóny: iná sadzba v riadku, nesúlad množstiev, nezapočítané položky, zvyšky starých kalkulácií, chýbajúci zákazník, rozdiel oproti ponuke.

Kalkulácia sa uloží do `intake/_eos/kalkulacie/<zákazka>.json` (mimo gitu).

### Úpravy

- **Čas na kus, kusy, kg, €/kg, €/ks:** prepíš hodnotu v tabuľke a opusti pole. Cena sa hneď prepočíta a uloží.
- **Množstvo:** zmeň ho v paneli „Sadzba a scenáre“. Mení cenu za kus; kusy v operáciách uprav v tabuľke.
- **Sadzba práce:** zmeň ju v paneli „Sadzba a scenáre“.
- **Riadok s inou sadzbou:** pri ňom je červený štítok so sadzbou a odkaz „zjednotiť“.
- **Nákup:** tlačidlom v stĺpci „V cene“ položku pridáš do ceny alebo ju z ceny vyradíš.

Každá zmena sa zapíše do histórie (čas, pole, pôvodná a nová hodnota). **Opätovný import zo šablóny ručné zmeny prepíše.**

### Stav a feedback

Stránka **Stav** má dva stĺpce: **Pre Marca** (doména: entity, hodnoty, zdroje, rozsah fázy) a **Pre Robina** (technika: kód, testy, závislosti). Číslo pri odkaze Stav v hornej lište ukazuje otvorené správy.

- Agent tam pred každým commitom zapíše, čo našiel (skill `eos-pre-commit-review`).
- Novú správu napíšeš dole vo formulári. Pri správe môžeš odpovedať alebo ju označiť ako vyriešenú.
- Správy sa ukladajú do `status/spravy/` a idú s commitom do gitu. Druhý ich uvidí, keď si stiahne zmeny. **Nepíš do nich mená zákazníkov ani ceny**; aplikácia správu s názvom zákazky alebo zákazníka odmietne.

### Ponuky, objednávky, sklad, dodávatelia, knowledge base (ADR-0025)

- **Ponuky:** Pripoj Gmail (heslo aplikácie), klikni **Načítať dopyty z Gmailu** a pri dopyte **Vytvoriť ponuku**. Doplň položky a ceny, potom **Uložiť a vytvoriť koncept v Gmaile**: koncept je v Gmaile ako odpoveď vo vlákne, odošleš ho tam. Prijatú ponuku zmeníš na objednávku.
- **Objednávky:** výrobky, materiál so stavom a dodávateľom, operácie so strojom. **Skontrolovať sklad** porovná materiál so skladom podľa názvu. **Vstup pre hľadanie cien** stiahne JSON pre `scripts/ai/hladanie_cien.py`.
- **Sklad, Dodávatelia, Knowledge:** zoznamy s filtrom a úpravou. Hodnoty v knowledge base zapisuj so zdrojom N/L/P/V.
- Všetko sa ukladá do `intake/_eos/prevadzka/` mimo gitu. Spustenie na serveri: [SERVER.md](SERVER.md).

**Zhoda s Excelom** (Ponuky → Zhoda s Excelom, ADR-0040): pri ponuke z kalkulácie si EOS uloží pôvodný návrh ceny. Prehľad ho porovná s cenou odoslanej ponuky za posledných 90 dní. Kritérium Marca je, že aspoň 95 % ponúk musí byť v rozmedzí ±5 %. Ponuka bez návrhu EOS sa počíta ako mimo rozmedzia.

### Ceny materiálu

Stránka **Ceny** je cenník materiálu za kg. Každá cena má dátum, dodávateľa alebo zdroj a druh zdroja v poradí, ako ich EOS skúša: skladová karta, cenník dodávateľa alebo posledná faktúra, web, dopyt. Cena z webu má triedu **W** a povinný odkaz. Cena staršia ako 60 dní má označenie **stará**. Pri ponuke ju treba overiť. Lehotu mení správca servera (`EOS_CENA_PLATNOST_DNI`). Kto smie ceny meniť, nastaví správca servera (`EOS_MATERIAL_PRICES`, otázka 28).

### Parametre a vzorce so zdrojom (ADR-0034, návrh)

Stránka **Parametre** ukazuje hodnoty (napr. hustota ocele) a vzorce (napr. hmotnosť plechu, čas rezania). Pri každej je zdroj: **N** norma, **L** literatúra, **P** prax firmy, **V** overené na výrobe, pri cenách aj **W** web (orientačná cena). Prehľad vzorcov a zdrojov je v [MET-001](../methodologies/MET-001_Vypocet_polotovaru_a_casov.md).

- **Zmena hodnoty alebo vzorca** chce meno a dôvod. EOS hneď prepočíta všetky kalkulácie, ktoré ju používajú, a ukáže, o koľko sa zmenila cena každej zákazky. Zmena je v **Histórii** pri hodnote.
- **Iné hodnoty so zdrojom:** pri hodnote môže byť viac možností (napr. 7,85 podľa normy a 8 zo šablóny). **Použiť túto** ich prehodí; obe ostanú viditeľné.
- **V kalkulácii** má riadok zo vzorca značku **ƒ** a triedu zdroja. Pod riadkom sa rozbalí vzorec, dosadené čísla, zdroje a **výrez výkresu** s výsledkom kontroly (sedí, otázka, chyba).
- **Opraviť iba tento riadok** prepíše hodnotu zo vzorca, ale chce dôvod. Oprava platí, kým ju nevrátiš na vzorec. Keď sa ten istý vzorec opraví aspoň trikrát, stránka Parametre navrhne zmeniť vzorec.
- **Norma ↔ prax** v súhrne kalkulácie ukáže cenu s každou hodnotou parametra, ktorý má alternatívu.
- **Skutočne min/ks** pri operácii zapíš po dokončení zákazky. Stránka Parametre ukáže, o koľko sa každý vzorec v priemere mýli.

Parametre sa ukladajú do `intake/_eos/parametre.json` mimo gitu. Formát: `scripts/calc/parametre.schema.json` (nástrojový, nie kontrakt EOS).
- **Návrhy hodnôt a vzorcov so zdrojom:** pripravené podľa MET-001 a odpovedí Marca (napr. hustota ocele 7,85, vzorec hmotnosti jaklu za tepla). Tlačidlo **Prevziať** ich pridá aj so zdrojom a s menom. Zdroj s textom „NEOVERENÉ“ treba pred použitím overiť.
- **Overenie vzorca:** pri vzorci zapíš, ako bol overený proti tabuľke normy alebo katalógu. Bez toho je vzorec označený **odhad** a riadky jaklu v kalkulácii majú otázku.
- **Jakle za tepla / za studena:** v kalkulácii zákazky je prepínač **Jakle**. Predvolene sa počítajú za tepla (EN 10210-2). Na stránke Parametre má každý druh vlastné priradenie vzorca.

### Laserové rezanie (ADR-0036, návrh)

- V hornom menu **Laser**. Nahraj DXF (2D, mm, iba rezné obrysy, rozložené bloky, ASCII DXF). EOS ukáže náhľad dielu, dĺžku rezu, počet prepichov (jedna kontúra = jeden prepich), rozmery a plochu. Neuzavreté kontúry sú v náhľade žlté prerušované.
- Vyber materiál, hrúbku, počet kusov, ohyby a spôsob spotreby plechu. Cena sa prepočíta hneď a pod ňou je rozpis (laser, materiál, ohyby, príprava) a zoznam použitých sadzieb so zdrojom. Pole **Ako kalkulačka počíta** vysvetľuje vzorec.
- Bez výkresu vyplň geometriu ručne. Hodnoty z výkresu sa dajú opraviť zaškrtnutím **Upraviť hodnoty z výkresu ručne**.
- Čísla sa zadávajú na stránke **Sadzby a zdroje**: sadzba stroja, presuny, manipulácia, ohyby, príprava, minimum, prirážka, DPH a pre každý materiál hustota, cena za kg a hrúbky s rýchlosťou rezu a časom prepichu. **Každá hodnota potrebuje zdroj N/L/P/V**, inak sa do ceny nepoužije. Ukladá sa do `intake/_eos/laser/sadzby.json` mimo gitu.
- Výkres sa neukladá. Cena je návrh, pred ponukou ju skontroluje technológ. Nesting (rozloženie na tabuľu) kalkulačka nerobí.
- **Sadzby a zdroje** sú rozdelené do profilov (vlastný stroj alebo dodávateľ). Každé uloženie je nová verzia, staré sa dajú prezrieť. Pri cene sa dá vybrať **prirážka** (z nákladu) alebo **cieľová marža** (z predajnej ceny).

### Laser – diely zákazky (ADR-0037, návrh)

Podrobný návod so snímkami je priamo v aplikácii: **Laser → Návod** (`/laser/navod`).


- V detaile zákazky tlačidlo **Laser – diely**. Nahraj jeden alebo viac DXF (aj PDF). Originály sa uložia do `vykresy/` zákazky a nikdy sa neprepíšu.
- Každý výkres je **diel** so stavom: čaká na analýzu, analýza hotová, treba CAD, kontrola zlyhala, čaká na schválenie, schválené, exportované. Rovnaké číslo dielu s inou revíziou = **nová revízia** (stará ostane v histórii, schválenie sa zruší). Rovnaká revízia s iným súborom sa odmietne.
- **Kontrola geometrie**: otvorené kontúry, duplicity, samoprienik, prienik kontúr, nulové kontúry, nerozložené bloky, chýbajúce jednotky, malé diery (podľa profilu).
- **Údaje dielu** majú pôvod (z DXF, ručne, návrh AI) a istotu. Zmena vyplneného údaja potrebuje **dôvod**; zapíše sa do histórie.
- **Cena**: vlastná výroba (profil stroja) alebo **dodávateľ** – jeho ponuku zapíšeš na stránke dielov zákazky a vyberieš v detaile dielu. Ponuky sa porovnajú; história cien je na stránke **Laser → Ceny dodávateľov**.
- **Pridať do ponuky** zapíše diely s cenou do konceptu ponuky zákazky.
- **Schválenie** technológom (iba plochý diel bez chýb s cenou), potom **Výrobný balík** ZIP: interný alebo pre dodávateľa, na výrobu alebo na nacenenie. Balík pre dodávateľa neobsahuje ceny, maržu, zákazníka ani mená.
- **Dopyt dodávateľom** pripraví balík a v Gmaile koncept e-mailu s prílohou pre každého vybraného dodávateľa. Nič sa neodošle samo.
- **Údaje z PDF**: ak je pre zákazku vyťaženie výkresov (ADR-0034, iba s povoleným AI v manifeste), tlačidlo v detaile dielu z neho navrhne hrúbku, rozmery, počet a názov; prevezmeš iba to, čo potvrdíš.
- **Skutočné časy** z CAM alebo stroja načítaš z CSV (`partNumber;revision;cutTimeMinPerPiece`); detail dielu ukáže odchýlku od odhadu.
- Ohýbaný diel sa schváli na výrobu, keď technológ zaškrtne, že DXF je rozvin a ohybové čiary nie sú v reze. Diel bez revízie dostane dnešný dátum (dá sa prepísať napr. číslom dopytu). Vrstvy DXF na rez a ohyb sa nastavujú v **Nastaveniach → Moduly**.
- Príprava zákazky a doplatok do minima sa počítajú **raz za celú zákazku** a sú rozložené v cene každého dielu (otázka 71). Spotreba plechu je predvolene netto plocha × koeficient odpadu, ak je plocha známa (otázka 60).
- Na serveri: `EOS_LASER_APPROVERS` a `EOS_LASER_RATES` (zoznam e-mailov oddelený čiarkou) obmedzia schválenie a zmenu sadzieb; `EOS_LASER_CAM_DIR` je priečinok, kam sa rozbalí interný výrobný balík. Prehľad všetkých oprávnení je v `docs/manual/SERVER.md` (Oprávnenia).

### Pečiatka pred odoslaním do AI (ADR-0039, návrh)

Claude nesmie vidieť rohovú pečiatku ani titulný blok výkresu. Pri zákazke s povoleným AI ukáže panel **Pečiatka pred odoslaním do AI** každú stranu PDF tak, ako pôjde do Claude, teda so zakrytým pravým dolným rohom. Oblasť uprav v percentách strany, prípadne pridaj ďalšiu (napr. logo v hlavičke), a klikni **Pečiatka je zakrytá – potvrdiť**. Výkresy sa prečítajú až po potvrdení všetkých. Do Claude ide iba obrázok, nie PDF. Pri novej verzii súboru alebo zmene oblastí treba potvrdiť znova.

### Návrh z výkresu (ADR-0034, návrh)

- Nová zákazka má **AI povolené**. Vypínač je v paneli **Návrh z výkresu** v detaile zákazky; vypni ho pri zákazníkoch, ktorých výkresy nesmú ísť do Claude API.
- Keď do **Výkresov** pribudne PDF (nahratím, presunutím alebo z prílohy v Gmaile), EOS výkresy sám prečíta. Panel ukazuje „Číta sa výkres…“ a potom „Návrh pripravený“, počet položiek, chyby a otázky (chýbajúce listy, CAD, množstvo, nejasné pozície).
- Do kalkulácie pribudnú riadky **návrh AI**: polotovar s hmotnosťou zo vzorca podľa tvaru (priradenie je na stránke **Parametre**), výrez výkresu a výsledok kontroly; nakupované diely v nákupe. Ceny za kg a kus doplníš.
- **potvrdiť** pri riadku alebo **Potvrdiť riadky, kde kontrola sedí** v paneli. **Prečítať výkresy znova** nahradí iba nepotvrdené riadky.
- **Chýba CAD model** (výkres naň odkazuje pre chýbajúce kóty, otázka 20): návrh sa zastaví („Návrh zastavený: chýba CAD model“) a do kalkulácie nič nepribudne. Vypýtaj model od zákazníka a nahraj ho do **Modely**; EOS potom zopakuje kontroly bez nového čítania výkresov a návrh dokončí.
- **Spôsob nákupu** tyče a rúry vyberieš pri riadku materiálu: celá dĺžka (zvyšok zapíš do skladu) alebo presná dĺžka (nareže dodávateľ), otázka 26.

### Nastavenia firmy (ADR-0042)

Stránka **Nastavenia** (v navigácii vpravo). Každá časť má vlastné tlačidlo Uložiť a pýta sa, kto zmenu robí.

- **Údaje firmy a logo** (PNG alebo JPG do 1 MB) pre hlavičku a pätu ponuky.
- **DPH:** platca áno/nie a pri platcovi sadzba so zdrojom (zákon a jeho znenie). EOS sadzbu nemá v sebe.
- **Cenová ponuka:** platnosť v dňoch a podmienky pod položkami. Kým podmienky nie sú vyplnené, stránka ukáže návrh podľa bežnej praxe na skopírovanie a úpravu.
- **Operácie vždy v kooperácii:** jedna na riadok. V kalkulácii sa pri takej operácii ukáže „firma: kooperácia“, ak nie je v riadku Kooperácia.
- **Normy a knihy firmy:** čo firma naozaj má. Hodnota so zdrojom N, ktorej normu firma nemá, má na stránke Parametre poznámku **potrebná norma**.
- **Stroje dielne:** stroj, druh, limity a zdroj limitov.
- **Moduly:** vypnutý Laser zmizne z navigácie.

### Kniha alebo norma a prax firmy (otázky 47, 50)

- Predvolená je hodnota firmy z knihy alebo normy. V kalkulácii v časti **Norma ↔ prax** môžeš pri zákazke zvoliť inú hodnotu (napr. prax firmy) tlačidlom **Použiť pre túto zákazku** s menom a dôvodom. Platí iba pre túto zákazku; **Vrátiť predvolenú** ju zruší.
- Hodnota so zdrojom N alebo L je **návrh**, kým ju technológ alebo kalkulant neporovná s knihou alebo normou (**Zapísať porovnanie so zdrojom** pri parametri). Zmena hodnoty porovnanie zruší.

### Ponuka na tlač a do PDF (ADR-0043, návrh)

V detaile ponuky je tlačidlo **Tlač / PDF**. Otvorí ponuku vo formáte A4 s logom a údajmi firmy, položkami (množstvo, cena za jednotku, spolu), súčtami s DPH podľa nastavení, platnosťou a podmienkami. **Tlačiť / uložiť ako PDF** otvorí tlač prehliadača; vyber „Uložiť ako PDF“ a vypni „Hlavičky a päty“. Keď v nastaveniach chýba názov, IČO alebo DPH, horná lišta (netlačí sa) na to upozorní.

### Čas nastavenia stroja (otázka 40)

Pri operácii je stĺpec **Nastavenie (min)**: čas nastavenia stroja raz za zákazku, nezávisle od počtu kusov. Prázdne pole znamená, že nastavenie nie je oddelené a je v čase na kus. Pri kalkulácii **podľa podobnej zákazky** s iným množstvom sa prepočíta iba čas na kus; nastavenie ostane.

### Dôvernosť zákazky (otázka 13)

V hlavičke zákazky vyber dôvernosť: interná, dôverná (predvolené) alebo **najvyššia**. Prechod na najvyššiu dôvernosť vypne AI. Zapnúť ho potom ide iba so zaškrtnutím **Výslovne povoľujem AI pri tejto zákazke**; povolenie sa zapíše do auditného logu.

## Čo zatiaľ nevie

- Prečítať výkres sám. Riadky so vzorcom a výrezom výkresu dnes pripraví agent alebo človek; nástroj na vyťaženie (ADR-0034 krok 1) ešte nie je.
- Ponuku v PDF ani v Exceli.
- Prácu viacerých ľudí naraz alebo cez sieť.
- Záznamy EOS (materiály, procesy, diely) v databáze. To príde s entitou Job a etapou B.
