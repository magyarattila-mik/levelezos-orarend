<!-- kezikonyv-verzio: v0.13.0 -->
# Levelezős órarend – felhasználói kézikönyv

A Levelezős órarend program a Pannon Egyetem Műszaki Informatikai Kar levelező tagozatos órarendjét készíti el, ellenőrzi és teszi közzé egy Windowsos gépen, internetes szolgáltatás nélkül. Ez a kézikönyv a tanulmányi referensnek szól: a telepítéstől a félév adatainak bevitelén és az órarend igazításán át a közzétételig vezet végig, a v0.13.0 kiadás szerint.

## Áttekintés

A program két részből áll, és mindkettő a `helyi_optimalizalo` mappában van.

| Rész | Mi ez | Mire használod |
| --- | --- | --- |
| Órarend-böngésző | Egyetlen HTML-fájl, amely a böngészőben nyílik meg (Chrome vagy Edge) | Az órarend megnézése, szűrése, kézi igazítása, ellenőrzése, gyors újratervezés, értesítők |
| Indítófájlok (`.bat`) | Dupla kattintással induló programok, fekete ablakban futnak | Telepítés, frissítés, a félév betöltése, alapos optimalizálás, közzétételi csomag, oktatói igénybekérés |

Az órarend mindig a saját gépeden marad. A program a GitHubról csak a frissítést tölti le, adatot nem küld sehová.

### Egy félév menete

A v0.12.0 óta a félév lépései a böngészőből, a **Műveletek** nézet gombjaival indíthatók; a program mappájában lévő indítófájlokra (`.bat`) a mindennapi munkához nincs szükség. Csak a telepítés és a frissítés maradt indítófájl.

1. **Telepítés vagy frissítés.** Új gépen `telepit.bat`, meglévőn `frissit.bat`. Részletek: Telepítés, indítás, frissítés.
2. **A félév adatai.** A `felev_adatok.xlsx` munkafüzet öt lapja: naptár, évfolyamok, termek, oktatók, tárgyak. A Műveletek nézetből nyitható meg.
3. **Oktatói igények bekérése.** A Műveletek nézet űrlapot készít az oktatóknak, majd a válaszokat beírja a munkafüzetbe.
4. **Betöltés és első órarend.** A Műveletek nézet „Félév betöltése a munkafüzetből” gombja ellenőrzi a munkafüzetet, és elkészíti az első órarendet.
5. **Finomítás.** Ellenőrzés, kézi áthelyezés, rögzítés, majd gyors rendrakás vagy teljes optimalizálás.
6. **Közzététel.** A Műveletek nézet egy kattintással elkészíti a képzésenkénti Excel- és PDF-órarendet, az oktatói órarendet és a Neptun-rögzítési listát.
7. **Változások a félév közben.** Eseti korlátozás és újratervezés, utána kész hallgatói és oktatói értesítők, Neptun-lista.

### A Műveletek nézet

A Műveletek nézet sorban mutatja a félév lépéseit. Minden lépésnél látszik, hol tart (megvan-e a munkafüzet, mikor készült utoljára az űrlap, hány válasz érkezett, mikor volt a betöltés és a legutóbbi közzététel), és a lépés innen indítható.

| Lépés | Gomb | Mi történik |
| --- | --- | --- |
| 1. A félév adatai | Munkafüzet megnyitása | A `felev_adatok.xlsx` megnyílik az Excelben. Ha még nincs munkafüzet: „Munkafüzet létrehozása a mintából”. |
| 2. Oktatói igények bekérése | Igényűrlap készítése | A megadott határidővel és visszaküldési címmel elkészül az űrlap; a mappája megnyitható. |
| 3. A válaszok begyűjtése | Igények begyűjtése a munkafüzetbe | A válaszok mappájának fájljai bekerülnek a munkafüzetbe; a jelentés a gomb alatt olvasható. |
| 4. A félév betöltése | Félév betöltése a munkafüzetből | Ellenőrzés; ha kész órarendet érint, előbb megmutatja, mi fog változni, és megerősítést kér; utána elkészül az órarend, és megnyitható. |
| 5. Az órarend alakítása | (hivatkozások) | Az Ellenőrzés, az Igények és a Beállítások nézetre mutat. |
| 6. Közzététel | Közzétételi csomag készítése | A megnyitott órarendből, a kézi módosításokkal együtt készül a csomag; a mappája megnyitható. |

A gombok a saját gépen futó programmal dolgoznak, ezért az órarendet az asztali parancsikonnal (`orarend.bat`) nyisd meg; a program utána a háttérben fut. Kapcsolat nélkül a nézet ezt jelzi, és a gombok nem nyomhatók. Egyszerre egy feladat futhat; a futó feladat a „Megszakítás” gombbal leállítható. Ha egy lépés hibát talál (például hibás a munkafüzet, vagy nyitva van az Excelben), a program üzenete a gomb alatt jelenik meg, és semmi sem változik.

A program frissítése nem innen történik: arra továbbra is a `frissit.bat` való.

### Hol találsz segítséget a programban

| Hol | Mit tartalmaz |
| --- | --- |
| A böngésző **Súgó** nézete | A felület leírása, a négy indítógomb, az optimalizáló működése, gyakori kérdések |
| `OLVASSEL.txt` a program mappájában | Az indítófájlok és a mappák részletes leírása |
| `MI_VALTOZOTT.txt` | Az aktuális kiadás újdonságai és a kipróbálandó lépések; frissítés után magától megnyílik |
| `VERZIO.txt` | A telepített változat száma. Ugyanez látszik a böngészőben a fejlécben és a Súgó tetején. |

## Telepítés, indítás, frissítés

A program Windows 10 vagy újabb gépen fut, rendszergazdai jog nélkül; internet csak a telepítéshez és a frissítéshez kell.

### Telepítés új gépre

1. Töltsd le a telepítőt: [telepit.bat](https://github.com/magyarattila-mik/levelezos-orarend/releases/latest/download/telepit.bat).
2. Kattints rá duplán. Ha a Windows figyelmeztet („A Windows megvédte a számítógépet”), válaszd a „További információ”, majd a „Futtatás mindenképpen” gombot.
3. A telepítő megkérdezi, hová kerüljön a program. Az Enter az alapértelmezett helyet választja: `Dokumentumok\levelezos_orarend\helyi_optimalizalo`.
4. A telepítő letölti a legújabb kiadást, és ha a gépen nincs Python, saját példányt tesz fel hozzá. Ez 3–5 perc.
5. A végén megnyílik a program mappája, és az asztalra „Levelezos orarend” parancsikon kerül.

Meglévő telepítést és adatot a telepítő nem ír felül, és megszakadás után újraindítható. Eltávolításhoz töröld a program mappáját és a `%LOCALAPPDATA%\levelezos_orarend` mappát.

### Indítás

Kattints duplán az asztali „Levelezos orarend” parancsikonra vagy a program mappájában az `orarend.bat` fájlra. Megnyílik a böngészőben a legutóbbi órarend. Az indító fekete ablaka egy pillanatra megjelenik, majd bezárul: a program a háttérben, külön ablak nélkül fut tovább.

A háttérben futó programon keresztül indulnak a böngészőből a Műveletek nézet lépései, az alapos újratervezés és a teljes optimalizálás.

| Kérdés | Válasz |
| --- | --- |
| Hogyan állítom le? | A Beállítások vagy a Műveletek nézet tetején: **A program leállítása**. Futó feladat közben nem állítható le. |
| Leáll magától? | Igen, ha fél órán át egyetlen megnyitott órarend sem volt a böngészőben. Futó feladat közben soha. |
| Mi történik, ha leállt? | Az órarend továbbra is nézhető és szerkeszthető, csak a saját gépen futó gombok nem működnek („Nincs kapcsolat”). Az asztali ikon újra elindítja. |
| Mi van, ha újra az ikonra kattintok? | Nem indul második példány: a már futó program nyitja meg az órarendet. Frissítés után az ikon a régi változatot leállítja, és az újat indítja. |
| Hol a napló? | `%LOCALAPPDATA%\levelezos_orarend\indito_naplo.txt`; hibajelentéshez ezt érdemes elküldeni. |

Vadonatúj telepítésen, amikor még nincs órarend, a kitalált minta-órarend nyílik meg a Műveletek nézeten: innen hozható létre a munkafüzet, és innen tölthető be a saját félév.

### Frissítés

Kattints duplán a `frissit.bat` fájlra. A program megnézi, van-e újabb kiadás, letölti és telepíti; GitHub-fiók, bejelentkezés és kicsomagolás nem kell hozzá.

| Mi történik frissítéskor |  |
| --- | --- |
| Lecserélődik | a program, az indítófájlok, a felület sablonja, a `minta` mappa |
| Változatlan marad | a félév adatai és órarendje (`adatok`), a munkafüzet, a beállítások, az eredmények, a közzétételi csomagok, az igények |
| Mentés készül | az előző programváltozatról az `elozo_verzio` mappába |
| A végén megnyílik | a `MI_VALTOZOTT.txt` az újdonságokkal |

A kész órarendfájl a felületet is magában hordja. Frissítés után ezért az `orarend.bat` a megnyitáskor a legutóbbi órarend felületét is a program új változatára cseréli; az órarend és a kézi módosítások változatlanok. Ha az órarend közben nyitva volt a böngészőben, töltsd újra a lapot (F5).

Ha már a legfrissebb változat van a gépen, a program ezt kiírja, és semmihez sem nyúl. Az alapos futások végén egy sor jelzi, ha újabb kiadás jelent meg.

Internet nélküli gépen kérd el a legújabb `helyi_optimalizalo-vX.Y.Z.zip` fájlt, tedd a Letöltések mappába kicsomagolás nélkül, és indítsd el a `frissit.bat` fájlt. A zip rá is húzható a `frissit.bat` fájlra.

### A program mappája

| Fájl vagy mappa | Mire való |
| --- | --- |
| `orarend.bat` | Az órarend megnyitása a böngészőben; a mindennapi indító |
| `felev_adatok.xlsx` | A félév munkafüzete |
| `betolt.bat` | A félév betöltése böngészős gomb nélkül (ugyanaz, mint a Műveletek nézet 4. lépése) |
| `igeny_urlap.bat`, `igeny_begyujt.bat` | Oktatói igénybekérő űrlap készítése, a válaszok betöltése a munkafüzetbe, böngészős gomb nélkül |
| `kozzetesz.bat` | Közzétételi csomag készítése böngészős gomb nélkül |
| `futtat.bat`, `ujratervez.bat` | Teljes optimalizálás és alapos újratervezés böngészős gomb nélkül |
| `minta_futtat.bat` | Kipróbálás kitalált adatokkal |
| `telepit.bat`, `frissit.bat` | Telepítés, a futtatási környezet rendbetétele, frissítés |
| `adatok\` | A félév adatkészlete és órarendje; az `archiv` almappában a korábbi állapotok |
| `eredmeny\` | Alapos futásonként egy mappa (`ÉÉÉÉ-HH-NN_ÓÓPP`) az új órarenddel és az Excel-táblákkal |
| `kozzetetel\` | Az elkészült közzétételi csomagok |
| `igenyek\` | `kikuldes` (az űrlap), `valaszok` (a visszakapott fájlok), `mentes`, jelentések |
| `beallitasok\` | A böngészőből mentett beállításfájlok és a közzététel feliratai |
| `minta\` | Kitalált adatkészlet és példa munkafüzet (`felev_adatok_minta.xlsx`) |
| `elozo_verzio\` | Frissítés előtti programváltozatok |
| `hibanaplo.txt` | Csak váratlan hiba után jön létre; ezt küldd el a karbantartónak |

### Kipróbálás kitalált adatokkal

A `minta_futtat.bat` a `minta` mappa kitalált oktatóival, tárgyaival és termeivel készít órarendet. A saját adataidhoz nem nyúl, az eredmény az `eredmeny\MINTA_...` mappába kerül, a böngészőben pedig kék sáv jelzi: MINTA-ADATOK. Új funkciót érdemes először itt kipróbálni.

## A félév adatai

A félév minden adata egyetlen Excel-munkafüzetben, a program mappájában lévő `felev_adatok.xlsx` fájlban van. Ha még nincs ilyened, másold oda a `minta\felev_adatok_minta.xlsx` fájlt `felev_adatok.xlsx` néven, és írd át.

### A munkafüzet öt lapja

Minden lapon az első sor melletti megjegyzés leírja a formátumot.

| Lap | Oszlopok | Tudnivaló |
| --- | --- | --- |
| Naptár | Dátum, Nap | A tanítási napok időrendben, hétvégénként egy péntek és az utána következő szombat. A kieső hétvégék kimaradnak. A regisztrációs hét is felvehető. |
| Évfolyamok | Évfolyam, Létszám, Telephely, Napszabály, Szakfelelős, Szaktájékoztató | Telephely: Veszprém (üresen is az), Zalaegerszeg vagy Nagykanizsa. Napszabály: „kötelező: szombat” (MSc), „csak péntek” (tanárképzés), egyébként nincs. |
| Termek | Terem, Férőhely, Típus, Telephely | Típus: előadó, gépterem vagy speciális. Összenyitható terem külön sorban, + jellel (`A227+A228`), az együttes férőhellyel; a részei is maradjanak külön sorban. |
| Oktatók | Monogram, Név, Nem ér rá | A tiltott napok `ÉÉÉÉ-HH-NN` alakban, vesszővel elválasztva. |
| Tárgyak | Kód, Tárgy, Rövid név, Oktató, Évfolyamok, Órabontás, Forma, Terem, Napigény, Rögzített napok, Legkorábbi kezdés, további tájékoztató oszlopok, Létszámkeret | Egy sor egy tárgy egy oktatóval. |

A Tárgyak lap legfontosabb oszlopai:

| Oszlop | Példa | Jelentés |
| --- | --- | --- |
| Évfolyamok | `MI BSc 2:K; PI BSc 2:KV` | Kinek szól a tárgy; K kötelező, KV kötelezően választható. Az Évfolyamok lap neveit kell használni. |
| Órabontás | `6+6+4ZH` | Az alkalmak hossza tanórában, sorrendben; a ZH jelöli a zárthelyit. |
| Forma | mindegy, személyes, online, e-learning | A ZH-s alkalom mindig személyes. Az e-learning időpont nélküli tárgyat jelent. |
| Terem | előadó, gépterem vagy egy terem neve | Speciális labort csak a név szerint kérő tárgy kap. |
| Napigény | bármelyik, péntek, szombat | Az oktató kérése. |
| Rögzített napok | `2027-02-19; ; 2027-04-09` | Alkalmanként, pontosvesszővel; az üres hely szabadon tervezhető. |
| Létszámkeret | 24 | Nem kötelező: a meghirdetett kurzus maximális létszáma. Ha kisebb az évfolyamok együttes létszámánál, a teremválasztás és a férőhely-ellenőrzés ezzel számol. Régi munkafüzetben az O oszlop fejlécébe írd be. |

**Időpont nélküli (e-learning) tárgy.** Írd a Forma oszlopba, hogy „e-learning”, az Órabontásba pedig az összes óraszámot (például 18). A tárgy nem kap órarendi alkalmat, de szerepel a közzétett Excel- és PDF-órarend tárgylistájában és a hallgatói HTML-órarendben. Az oktatói igényűrlapra nem kerül rá. Ha a munkafüzetben csak ilyen tárgy változott, a betöltés a kész órarendhez nem nyúl.

**Szaktájékoztató.** Az Évfolyamok lapon az induló évfolyamnál írd a Szaktájékoztató oszlopba, hogy „igen” (vagy kötött formával „online”, „személyes”), a Szakfelelős oszlopba pedig a szakfelelős monogramját. A program ebből maga vesz fel egy 1 tanórás szaktájékoztatót az első hétvégére. Tavasszal csak az induló mesterszakoknál, ősszel minden induló évfolyamnál kell.

### Oktatói igények bekérése

Az oktatók egy internet nélkül is megnyitható űrlapon adják meg az igényeiket, a válaszokat a program írja be a munkafüzetbe.

1. A Tárgyak lapon legyen ott minden tárgy az oktatójával és az évfolyamaival; az Órabontás oszlopba elég az összóraszám (például 16). Az Évfolyamok lapon állítsd be a telephelyet és a napszabályt.
2. A Műveletek nézet 2. lépésénél írd be a határidőt és a visszaküldési címet, majd nyomd meg az **Igényűrlap készítése** gombot (vagy indítsd el az `igeny_urlap.bat` fájlt). Elkészül az `igenyek\kikuldes\igenyurlap.html`: ezt az egy fájlt küldd el az oktatóknak e-mailben. Az oktató kiválasztja benne a nevét.
3. Az űrlap kitöltés közben ellenőrzi a szabályokat, és hibásan nem menthető. Az oktató egy `igeny_MONOGRAM.json` fájlt kap, ezt küldi vissza.
4. A visszakapott fájlokat tedd az `igenyek\valaszok` mappába (a Műveletek nézetből megnyitható), és nyomd meg az **Igények begyűjtése a munkafüzetbe** gombot (vagy indítsd el az `igeny_begyujt.bat` fájlt).
5. A program újra ellenőrzi a válaszokat, beírja őket a Tárgyak és az Oktatók lapra, és jelentést ír: ki válaszolt, ki hiányzik, mely „csak személyes” igényekről kell dönteni, milyen megjegyzések érkeztek.

A begyűjtés többször is futtatható; egy oktatótól a legutóbbi válasz számít, a munkafüzet előző állapota az `igenyek\mentes` mappába kerül. Határidő és visszaküldési cím az űrlapra írható, indítófájlból így: `igeny_urlap.bat "2027. augusztus 30. 9:00" "cím"`.

Az űrlap által ellenőrzött szabályok: legfeljebb 3 elfoglalt nap; az órabontás összege az óraszám; a ZH személyes; csak személyes forma indoklással kérhető; MSc kötelező tárgy szombaton; tanárképzés pénteken; terem csak a tárgy telephelyéről.

### Betöltés

A Műveletek nézet **Félév betöltése a munkafüzetből** gombja (vagy a `betolt.bat`) a munkafüzetből elkészíti az adatkészletet és az órarendet. A böngészőből indítva a megerősítést a nézet kéri, a végén pedig „Az új órarend megnyitása” gomb jelenik meg; az utána induló futás időkerete a Beállítások nézetben megadott érték.

| Helyzet | Mit tesz a program |
| --- | --- |
| Hibás a munkafüzet (ismeretlen oktató vagy évfolyam, hibás órabontás, el nem férő óraszám) | Felsorolja a javítandókat, és semmit sem változtat. Egy elírás egy hibát ad. |
| Új félév, még nincs órarend | Megerősítést kér, a régi adatkészletet és órarendet az `adatok\archiv` mappába teszi, elkészíti az első órarendet. |
| Kész órarend mellett kisebb javítás (új tárgy, új tiltott nap, más terem vagy létszám) | Megtartja az órarendet: ami nem változott, a helyén marad. Csak az új és a megváltozott alkalmak kapnak helyet, és az mozdul, ami az új feltételek miatt nem maradhat. Előre kiírja, hány alkalom marad a helyén. |
| Az alkalmak több mint fele megváltozott | Új órarend készül. |
| Csak a szaktájékoztató jelölése változott | A tájékoztatót a meglévő órarendbe illeszti be. |

A betöltés előtt zárd be a munkafüzetet az Excelben, különben a program nem tud dolgozni vele.

A kész órarend megtartása a program mappájában lévő legutóbbi órarendből indul. A böngészőben kézzel áthelyezett alkalmak csak akkor részei ennek, ha utána volt alapos újratervezés vagy teljes optimalizálás. Ha egy tárgy órabontása változik, a megváltozott hosszúságú alkalmai új helyet kapnak; ha a naptárból kikerül egy nap, az aznapi alkalmak is.

Év közben a kisebb változás (új tárgy, új oktató, új évfolyam, oktatócsere, órabontás, tárgy törlése) a böngésző Igények nézetében is felvihető. Új terem csak a munkafüzetben vehető fel.

## Az órarend-böngésző

Az órarend-böngésző az a lap, amely az `orarend.bat` indításakor megnyílik: itt nézed, szűröd, ellenőrzöd és igazítod az órarendet.

### A felület részei

| Rész | Hol van | Mire való |
| --- | --- | --- |
| Fejléc | Felül | A félév neve, mellette a programváltozat száma, a **Szerkesztés** kapcsoló és az **Új ablak** gomb. Ha az órarendhez tartozik eredeti (kézi) változat is, itt válthatsz a kettő között. |
| Menü | A fejléc alatt | Tizenkét nézet három csoportban, elválasztóval, a végén a Súgó. |
| Szerkesztősáv | A menü alatt, ha a Szerkesztés be van kapcsolva | A fő mutatók (kemény ütközés, évfolyam-nap, lyukasóra), Visszavonás, mentés és betöltés, Közzétételi csomag. |
| Bal oldali sáv | Balra | Az évfolyamok, oktatók vagy termek listája, alatta a Szűrők. |
| Részletpanel | Jobbra, ha egy órára kattintasz | Az alkalom minden adata; szerkesztéskor itt állítható a nap, az időpont, a forma és a terem. |

![Évfolyam nézet bekapcsolt szerkesztéssel, kitalált minta-adatokkal](abrak/szerkesztes.jpg)

A képen az Évfolyam nézet látszik bekapcsolt szerkesztéssel, a kitalált minta-adatokkal: felül a menü három csoportja, alatta a szerkesztősáv, balra az évfolyamlista és a szűrők, középen a féléves rács.

### A nézetek

| Csoport | Nézet | Mit mutat |
| --- | --- | --- |
| Az órarend nézetei | Áttekintés | A fő mutatók és a féléves terhelési térkép. Egy cella az aznapi tanórák száma; kattintásra megnyílik az adott órarend. |
|  | Évfolyam, Oktató, Terem | Féléves rács: az oszlopok a hétvégék, felül a péntekek, alul a szombatok, a sorok a tanórák 8:00-tól 18:30-ig. Alatta a tárgyak táblázata. |
|  | Hétvége | Egy hétvége két napja, egymás mellett az összes évfolyam, oktató vagy terem. Megmutatja, mi fut párhuzamosan. |
|  | Lista | Minden alkalom táblázatban. A fejlécre kattintva rendezhető, a „Másolás táblázatként” gombbal Excelbe illeszthető. |
| Munka az órarenden | Ellenőrzés | Az ütközések és figyelmeztetések listája. Egy sorra kattintva megnyílik az érintett alkalom. |
|  | Igények | Tárgyanként az oktató kérése, és hogy az órarend teljesíti-e. Itt vehető fel új tárgy, és itt szerkeszthető az igény. |
|  | Kézi módosítások | Az áthelyezett alkalmak, egyenként visszaállíthatók. |
|  | Beállítások | Eseti korlátozások, a négy indítógomb, az optimalizáló súlyai. |
| A félév lépései és a közzététel | Műveletek | A félév lépései sorban, gombbal indítva: munkafüzet, igényűrlap, begyűjtés, betöltés, közzétételi csomag. |
|  | Közzététel óta változott | Eltérés a közzétett órarendtől, kész értesítők, Neptun-lista. |
| Súgó | Súgó | Beépített leírás és gyakori kérdések. |

A v0.10.0-ban két nézet új nevet kapott: a korábbi „Módosítások” neve „Kézi módosítások”, a „Változások” neve „Közzététel óta változott”. A tartalmuk ugyanaz.

### Kinek az órarendjét látod

Az Évfolyam, Oktató és Terem nézetben három módon választhatsz: a cím melletti legördülő listából, a ‹ › gombokkal, vagy a bal oldali listából, amely név szerint szűkíthető. A részletpanel kék, aláhúzott neveire kattintva átugorhatsz az oktató, az évfolyam vagy a terem órarendjére.

### Szűrés és keresés

A bal oldali Szűrők az Áttekintés, Évfolyam, Oktató, Terem, Hétvége, Lista és Igények nézetre hatnak; a többi nézetben nem látszanak.

| Szűrő | Mire szűr |
| --- | --- |
| Keresés | Tárgynév, tárgykód, oktató neve vagy monogramja, terem, évfolyam. Több szó esetén mindnek szerepelnie kell. |
| Képzés | Egy vagy több képzés. |
| Forma | Személyes vagy online. |
| Tárgytípus | Kötelező vagy választható. |
| Nap | Péntek vagy szombat. |
| Csak ZH-alkalmak | A zárthelyik kiemelése. |
| Színezés | Forma szerint vagy tárgyanként eltérő árnyalattal. |

A rácsokban a szűrőn kívüli órák nem tűnnek el, csak elhalványulnak. A listában és a terhelési térképen csak a szűrőnek megfelelők számítanak. A „Szűrők törlése” mindent visszaállít.

### Jelmagyarázat

| Jel | Jelentés |
| --- | --- |
| Sötétkék blokk | Személyes óra, a teremmel |
| Világos türkiz blokk | Online óra |
| Szürkéskék blokk | Az eredeti változat órája, forma nélkül |
| ZH címke | Zárthelyi |
| „i” és szaggatott keret | Szaktájékoztató; csak az első hétvégén lehet, és a Neptun-listába nem kerül be |
| Zöld pötty a sarokban | Kézzel vagy újratervezéssel áthelyezett alkalom |
| Pontozott keret | Rögzített alkalom, az optimalizáló nem mozdítja |
| Pirosan csíkozott sáv | Eseti korlátozás miatt tiltott időszak |
| „online” vagy „személyes” a nap fejlécében | Az évfolyam aznapi formája; a „kevert” hibát jelez |

Az óra rövid neve mellett évfolyamrácsban az oktató monogramja és a terem, oktatói rácsban az évfolyamok állnak. A teljes név az egérmutatót fölé tartva és a részletpanelben látszik.

### Egy óra részletei

Bármelyik órára kattintva jobbra megnyílik a részletpanel: időpont, oktató, évfolyamok, forma, terem és férőhely, becsült létszám, az oktató napigénye és kizárt napjai, a kapcsolódó ütközések, végül a tárgy összes alkalma. Bezárás: ✕ vagy Esc. Széles képernyőn a panel nem takar, a lap összehúzódik mellette.

### Több ablak, több monitor

Az **Új ablak** gomb második ablakot nyit, amely áthúzható a másik monitorra. A két ablakban más-más nézet lehet, és összehangoltan működnek: amit az egyikben áthelyezel, a másikban azonnal megjelenik. Egy óra részletei csak abban az ablakban nyílnak meg, ahol rákattintottál; a többi ablak nézete közben nem változik. Az összehangolás ugyanazon a gépen, ugyanabban a böngészőben működik.

### Ellenőrzés

Az Ellenőrzés nézet a teljes órarendet vizsgálja, a szűrőktől függetlenül, három súlyossági szinten.

| Szint | Mit jelent | Teendő |
| --- | --- | --- |
| Kemény hiba | Szabályt sért: oktató vagy évfolyam ütközése, tiltott nap, kevert formájú nap, nem személyes ZH, hiányzó vagy foglalt terem | Közzététel előtt nullának kell lennie. |
| Figyelmeztetés | Puha szempont sérül, például 10 tanóránál hosszabb nap vagy választható tárgyak ütközése | Mérlegelés kérdése. |
| Tájékoztató | Például lyukasóra | Nem hiba. |

A nézet alján a „Feltevések az optimalizálásnál” táblázat felsorolja, hol tért el a program a kéréstől, például ha egy géptermi tárgy a létszám miatt online lett.

## Az órarend kézi igazítása

Kézzel bármelyik alkalom áthelyezhető; a felület minden lépésnél megmutatja, mi ütközne, de a döntés a tiéd.

### Áthelyezés

1. Kapcsold be a fejlécben a **Szerkesztés** gombot. Megjelenik a szerkesztősáv.
2. Húzd az órát új helyre az Évfolyam, Oktató, Terem vagy Hétvége nézetben. Húzás közben minden lehetséges kezdőhely színt kap.
3. Vagy kattints az órára: a részletpanelben listából választhatsz napot, időpontot, formát és termet. A „Legközelebbi szabad helyek” egy kattintással áthelyez.

| Szín húzás közben | Jelentés |
| --- | --- |
| Zöld | Ütközés nélkül elfér |
| Türkiz csíkos | Puha jelzés, például választható tárgy ütközik, vagy nem az oktató által kért nap |
| Piros csíkos | Kemény ütközés; a szaggatott keret kiírja az okot |

A felület a kemény ütközést okozó helyre is engedi az áthelyezést, csak jelzi. Ha az új időpontban a terem foglalt, magától másik megfelelő termet választ.

### Rögzítés

Ha egy órát semmiképp nem szeretnél elmozdítani, szerkesztés módban kattints rá, és válaszd a **Rögzítés ezen a helyen** gombot. A rögzített órát pontozott keret jelzi, és sem az újratervezés, sem az optimalizálás nem mozdítja el.

### Visszavonás

| Mit szeretnél | Hogyan |
| --- | --- |
| Az utolsó lépést visszavonni | Ctrl+Z vagy a **Visszavonás** gomb, lépésenként |
| Egy alkalmat visszatenni az eredeti helyére | Kézi módosítások nézet, az adott sor visszaállítása |
| Minden áthelyezést visszavonni | Kézi módosítások nézet, **Összes visszaállítása**. Az eseti korlátozások, a rögzítések és a szerkesztett igények megmaradnak, és a lépés Ctrl+Z-vel visszavonható. |

### Mentés

A módosítások maguktól mentődnek a böngészőbe, órarendenként külön: a minta vagy egy másik futás eredményének szerkesztése nem írja felül a valódi órarend módosításait.

| Gomb a szerkesztősávon | Mit tesz |
| --- | --- |
| Módosítások fájlba | A változtatásokat fájlba menti. Biztonsági másolatnak és másik gépre vitelhez való; olvasható formában is tartalmazza, mi honnan hová került. |
| Betöltés | Egy mentett módosításfájlt tölt vissza. Kérdés nélkül lecseréli a mostani módosításokat, ezért előtte mentsd el őket. |
| Órarend CSV-be | A teljes, módosított órarend Excelben megnyitható táblázatként. |
| Közzétételi csomag | A mostani órarendet a `kozzetesz.bat` számára menti; lásd a Közzététel fejezetet. |

Mivel a módosítások a böngészőben tárolódnak, másik gépen vagy másik böngészőben nem látszanak: oda a „Módosítások fájlba” és a „Betöltés” gombbal vihetők át.

### Igények megtekintése és szerkesztése

Az Igények nézet tárgyanként mutatja az oktató kérését: órabontás (a sötét blokk a ZH), forma, terem, napigény, tiltott és rögzített napok, és hogy az órarend teljesíti-e.

| Feladat | Hol |
| --- | --- |
| Oktatócsere, órabontás, forma, terem, napigény, tiltott nap módosítása | A tárgy sorának végén a **Szerkesztés** gomb |
| Új tárgy, új oktató, új évfolyam | **+ Új tárgy** gomb |
| Tárgy törlése | A tárgy szerkesztőűrlapján |
| Az eredeti igény visszaállítása | Soronként |

Mentés után az órarend rögtön ellenőrzi az új igényt, az új alkalom az első szabad, szabályos helyre kerül. Ha kemény hiba keletkezik, a Gyors újratervezés a legkevesebb mozgatással rendbe teszi. Sok változásnál egyszerűbb a munkafüzetet átírni és újra betölteni.

## Újratervezés és optimalizálás

A Beállítások nézetben négy indítógomb van, és két kérdés dönti el, melyik kell: mit szeretnél, és mennyire alaposan.

|  | Gyors: a böngészőben, másodpercek | Alapos: a saját gépen, percek |
| --- | --- | --- |
| **Közbejött valami**, a kész órarendből a lehető legkevesebb változzon | **Gyors újratervezés**. Azonnal megvan, a legtöbb esetre elég. | **Alapos újratervezés**, kb. 3 perc. Akkor érdemes, ha a gyors nem talált megoldást, vagy túl sok órát mozdított el. |
| **Jobb órarendet szeretnék**, bármelyik nem rögzített óra elmozdulhat | **Gyors rendrakás**, kb. 20 másodperc. Kézi igazítás utáni rendrakásra és a súlyok kipróbálására. | **Teljes optimalizálás**, kb. 10 perc. Új félévnél, nagyobb változás után, vagy amikor a lehető legjobb órarend kell. |
| **Mi lesz az eredménnyel?** | A megnyitott órarend módosul. A változás a Kézi módosítások nézetben látszik, és egy lépésben visszavonható. | Új órarend készül külön mappába, Excel-táblákkal. A megnyitott órarend megmarad, az új a végén egy kattintással megnyitható. |

![A Beállítások nézet teteje a „Melyiket válasszam?” táblázattal](abrak/beallitasok.jpg)

Ugyanez a táblázat a Beállítások nézet tetején is ott van, alatta a kapcsolat jelzésével és az eseti korlátozások felvételével.

A két alapos gombhoz a saját gépen futó programnak futnia kell (asztali ikon, `orarend.bat`). A Beállítások nézet tetején zöld „Kapcsolódva” jelzi, ha a program elérhető; „Nincs kapcsolat” esetén indítsd el újra az `orarend.bat` fájlt. A gomb mindent magával visz, amit a felületen beállítottál, fájlt menteni nem kell.

### Ha közbejön valami: eseti korlátozás és újratervezés

1. A Beállítások nézet „Újratervezés: közbejött valami” részében vedd fel az akadályt: mire vonatkozik (terem nem használható, oktató nem ér rá, évfolyam nem ér rá, senkinek nem tartható óra), melyik nap, mettől meddig, és megjegyzés.
2. Nyomd meg a **Korlátozás felvétele** gombot. A táblázat megmutatja, hány órát érint; ezek az Ellenőrzésben hibaként szerepelnek, a rácsokon a tiltott sáv pirosan csíkozott.
3. Nyomd meg a **Gyors újratervezés indítása** gombot. A program a legkevesebb órát mozdítja el; ha elég termet cserélni, csak azt teszi.
4. Az eredmény alatt felsorolja, mi honnan hová került. Ha nem jó, egy lépésben visszavonható.
5. Ha az órarend már közzé volt téve, folytasd a „Közzététel óta változott” nézetben az értesítőkkel.

Ha egy oktató esik ki egy vagy több napra, gyorsabb az alábbi „Kiesett egy oktató” rész.

A „Mennyire maradjon a mostani órarend?” választó azt szabályozza, mennyire ragaszkodik a program a mostani órarendhez. „Kiegyensúlyozott” (alapérték): csak akkor mozdít el egy órát, ha ezzel legalább három tanítási napot megtakarít. „Szabadon átrendezheti”: már egy napnyi nyereségért is mozdít. „Ragaszkodjon a mostani órarendhez”: csak azt mozdítja el, ami a korlátozások miatt nem maradhat. A mögötte álló szám (az egy áthelyezés ára: 100, 300, 1000) a Haladó részben átírható.

### Kiesett egy oktató

Ha egy oktató megbetegszik, elutazik, vagy mégsem ér rá egy-két napon, nem kell egyenként korlátozást felvenned és próbálgatnod: a Beállítások nézet „Kiesett egy oktató” része megoldásokat ajánl.

1. Válaszd ki az oktatót.
2. A „Legkorábbi nap, ahová óra kerülhet” választó alapból a mai napot követő első tanítási napon áll. Az ennél korábbi napok órái a helyükön maradnak, és korábbra semmi sem kerül.
3. Jelöld be, mely napokon esik ki. A lista az oktató tanítási napjait mutatja, az aznapi órákkal.
4. Nyomd meg a **Megoldások keresése** gombot. Néhány másodperc alatt három megoldás készül; a megnyitott órarend közben nem változik.
5. A táblázatban hasonlítsd össze őket, a **Mi mozdul?** hivatkozás felsorolja az áthelyezéseket. Az **Ezt választom** gomb lépteti életbe a megoldást.
6. A választás után megjelenő gombok egyenesen a hallgatói és az oktatói értesítőkhöz, illetve a Neptun-listához visznek.

| Megoldás | Mit jelent |
| --- | --- |
| Csak a kiesett órák mozdulnak | Minden más óra a helyén marad; a kiesett órák a szabad helyekre kerülnek. Ha így nem fér el minden, a sor ezt kiírja. |
| A lehető legkevesebb áthelyezés | Más óra is elmozdulhat, de csak akkor, ha enélkül a kiesett órának nem jut hely. |
| Jobb beosztás, több áthelyezéssel | Néhány további óra is elmozdulhat, ha így kevesebb tanítási nap vagy rövidebb nap adódik. |

A pótlásnál az oktató péntek/szombat igényét a program igyekszik betartani, de nem köti: ha a pótlás csak a másik napra fér el, azt a „Figyelmeztetés” oszlop és az Ellenőrzés nézet jelzi. A táblázat oszlopait a „Változatok egymás mellett” rész írja le.

A kiválasztott megoldással együtt a kiesés eseti korlátozásként is bekerül, így a későbbi újratervezés sem tesz órát azokra a napokra. A **Visszavonás** hivatkozás a megoldást és a korlátozást is visszaveszi. Az értesítők a „Közzététel óta változott” nézet viszonyítási állapotához képest készülnek: ha közzétételkor rögzítetted a közzétett állapotot, pontosan a mostani változás szerepel bennük.

### Jobb órarend keresése

Mindkét optimalizáló változat a mostani órarendből indul, a kemény feltételeket végig betartja, és akár az alkalmak nagy részét is áthelyezheti. Előtte rögzítsd, ami nem mozdulhat.

| Kapcsoló | Alapállapot | Hatás |
| --- | --- | --- |
| A kézi módosítások rögzítve maradnak | Bekapcsolva | Az optimalizáló nem mozdítja el, amit te helyeztél át; amit korábban ő maga, azt igen. |
| Az oktatók péntek/szombat igénye kemény feltétel | Bekapcsolva | Kikapcsolva a napigény csak súlyozott szempont. |

**Mi a fontos?** A két kapcsoló alatt adod meg, mire törekedjen a program. Először válassz előbeállítást, utána szükség szerint finomíts a csúszkákkal.

| Előbeállítás | Mikor válaszd |
| --- | --- |
| Kiegyensúlyozott | Az alapértékek: elsősorban kevés tanítási nap, mérsékelten hosszú napokkal. |
| Minél kevesebb tanítási nap | A lehető legkevesebbszer kelljen bejönni; cserébe a napok hosszabbak lehetnek. |
| Rövidebb napok | Egyik nap se legyen hosszú és lyukas; cserébe több tanítási nap lehet. |
| Oktatóknak kedvezőbb | Az oktatók órái kevesebb napra tömörülnek; az évfolyamok napjainak száma kicsit nőhet. |
| Több szabad hétvége | A péntek és a szombat együtt mozog, hogy több hétvége maradjon teljesen szabad; cserébe a tanítási napok száma kicsit nőhet. |

Minden szempont csúszkájának öt fokozata van: nem számít, kevésbé fontos, fontos (alapérték), nagyon fontos, a legfontosabb. A szempontok: kevesebb tanítási nap az évfolyamoknak, ne legyenek túl hosszú napok, tömör napok kevés lyukasórával, kevesebb tanítási nap az oktatóknak, több teljesen szabad hétvége, az online arány kövesse a célt. Egy szempont erősítése a többi rovására megy; hogy mit hozott a változtatás, azt a futás utáni „Előtte / Utána” táblázat mutatja. A beállítást a gyors és az alapos változat egyformán használja, és újratöltés után is megmarad.

Az alapos futás állása a böngészőben látszik, és megszakítható; a megszakított futásnak nincs részeredménye. Az időkeret percben állítható, hosszabb idő általában jobb eredményt ad. A végén az új órarend az `eredmeny\ÉÉÉÉ-HH-NN_ÓÓPP` mappába kerül:

| Fájl | Tartalom |
| --- | --- |
| `orarend-bongeszo.html` | A böngészős felület az új órarenddel |
| `orarendjavaslat.xlsx` | Évfolyamonkénti rács és összefoglaló |
| `oktatoi_orarendek_javaslat.xlsx` | Oktatói lapok |
| `megoldas.json`, `sol.json`, `beallitasok.json` | A futás adatai a visszakereshetőséghez |

### Változatok egymás mellett

Ha nem tudod előre, melyik szempont mennyit ér, készíttess több órarendet egyszerre. A „Mi a fontos?” rész alatti **változat készítése** gomb minden előbeállítással lefuttat egy gyors keresést ugyanabból a kiinduló órarendból (ha a csúszkák egyéni állásban vannak, azzal is), és a mutatókat egy táblázatban mutatja meg egymás mellett.

| Oszlop | Mit mutat |
| --- | --- |
| Áthelyezett alkalom | Hány alkalom kerülne új helyre a mostani órarendhez képest |
| Kemény hiba | Az Ellenőrzés nézet kemény hibáinak száma; jó változatnál 0 |
| Figyelmeztetés | Az Ellenőrzés nézet figyelmeztetéseinek száma (például választható tárgyak ütközése, nem teljesülő napigény) |
| Évfolyam-nap, Oktatói nap | A tanítási napok száma az évfolyamok, illetve az oktatók összesítésében |
| Szabad hétvége | Az évfolyamok teljesen szabad hétvégéinek összege (a több a jobb) |
| Lyukasóra, 8 tanóránál hosszabb nap | A napok tömörsége és hossza |
| Online arány | Az online tanórák aránya |

A kis számok a mostani órarendhez mért változást jelzik (kék: javult, piros: romlott), a vastag érték a változatok közül a legjobb. A **Mi mozdul?** felsorolja egy változat áthelyezéseit, az **Ezt választom** életbe lépteti. Amíg nem választasz, a megnyitott órarend nem változik; a választás a Kézi módosítások nézetben látszik, és egy lépésben visszavonható (Ctrl+Z). Választás után másik változatra is átválthatsz.

A „Mennyit változhat az órarend?” választó tervezéskor maradjon „Szabadon átrendezhető” álláson. Közzétett órarendnél válaszd a „Kevés áthelyezéssel” állást: ekkor minden áthelyezésnek ára van, és a változatok csak ott térnek el a mostanitól, ahol megéri. A változatonkénti idő másodpercben állítható; a keresések egyszerre futnak, annyi, amennyit a gép elbír. A legjobbnak látszó céllal utána érdemes a teljes optimalizálást is lefuttatni: állítsd be az előbeállítást, és indítsd el az alapos változatot.

### Amit a program mindig betart

- Egy oktatónak és egy évfolyamnak egyszerre csak egy órája lehet.
- Az oktató kizárt napjaira nem kerül óra, a rögzített napok a helyükön maradnak.
- Egy évfolyam egy napja vagy teljesen online, vagy teljesen személyes; ugyanez igaz az oktatókra.
- A zárthelyi alkalmak mindig személyesek.
- Egy nap legfeljebb 12 tanóra (8:00–18:30).
- Egy tárgy alkalmai az oktató által megadott sorrendben követik egymást.
- Személyes alkalomhoz megfelelő típusú, elég nagy, szabad terem kell; a speciális laborokban egyszerre egy óra lehet.
- A szaktájékoztató csak az első hétvégére kerülhet.

### A súlyok (Haladó)

A „Haladó: a célfüggvény súlyai” rész alapból össze van csukva. Ugyanazokat a számokat mutatja, amelyeket a „Mi a fontos?” előbeállításai és csúszkái állítanak: egy fokozat az alapérték szorzója (0, fele, alapérték, kétszeres, négyszeres). Itt akkor írj át számot, ha a fokozatok közötti értékre van szükséged; az ilyen érték a csúszkánál „egyéni érték” felirattal látszik. A nagyobb súly fontosabb szempontot jelent.

| Szempont | Alapérték | Mit büntet |
| --- | --- | --- |
| Tanítási nap | 100 | Minden nap, amikor egy évfolyamnak be kell jönnie vagy be kell jelentkeznie. Ez a legfontosabb cél. |
| Nap hossza | 6 | Az évfolyam napjának minden tanórája az első óra kezdetétől az utolsó végéig, a lyukasórákkal együtt. |
| 8 tanóra feletti óra | 5 | Minden tanóra, amellyel egy nap túllépi a 8 tanórát. |
| 10 tanóra feletti óra | 25 | További pótdíj a 10 tanóra feletti órákért. |
| Oktatói nap | 15 | Minden nap, amikor egy oktatónak órája van. |
| Hétvége | 60 | Minden hétvége, amelyen egy évfolyamnak van órája. Ettől a péntek és a szombat együtt mozog, és több teljesen szabad hétvége marad. Amíg kisebb a tanítási nap súlyánál, a napok száma emiatt nem nő; 0 kikapcsolja. |
| Ugyanaz a tárgy egy hétvégén | 8 | Ha egy tárgy két egymást követő alkalma ugyanannak a hétvégének a péntekére és szombatjára esik. |
| Kötelező tárgy pénteken | 2 | Enyhe terelés: a kötelező tárgyak lehetőleg szombatra kerüljenek. |
| Eltérés az online célaránytól | 2 | Évfolyamonként minden tanóra eltérés a célaránytól. |
| Oktatói napigény megsértése | 150 | Csak akkor számít, ha a napigény nem kemény feltétel. |
| Online célarány (%) | 50 | Célérték, nem korlát. |

Az Áttekintés „Évfolyam-hétvége” mutatója azt számolja, összesen hány hétvégén van órája az évfolyamoknak; minél kisebb, annál több a szabad hétvége.

Ha rövidebb napokat szeretnél akár több tanítási nap árán is, válaszd a „Rövidebb napok” előbeállítást. Az **Alapértékek visszaállítása** gomb mindent visszatesz.

### Indítás böngészős gomb nélkül

A Haladó rész alatti **Beállítások mentése fájlba** gomb az `orarend-beallitasok.json` fájlba menti a beállításokat; a fájl maradhat a Letöltések mappában. Ezután a `futtat.bat` (teljes optimalizálás, 10 perc) vagy az `ujratervez.bat` (alapos újratervezés, 3 perc) a legfrissebb beállításfájllal számol. Más időkeret parancssorból adható meg, például `futtat.bat 30`.

## Közzététel

A közzétételi csomag egy lépésben készül el a `kozzetetel\ÉÉÉÉ-HH-NN_ÓÓPPMM` mappába: a Műveletek nézet **Közzétételi csomag készítése** gombjával, vagy böngésző nélkül a `kozzetesz.bat` fájllal.

### A csomag elkészítése

1. Nézd meg az Ellenőrzés nézetet: kemény hiba ne maradjon.
2. A Műveletek nézet 6. lépésénél nyomd meg a **Közzétételi csomag készítése** gombot. A csomag a megnyitott órarendből készül, a kézi módosításokkal együtt; a nézet jelzi, ha az órarendben kemény hiba maradt.
3. A gomb alatt megjelenik, hány fájl készült, és a figyelmeztetések listája; a csomag mappája innen megnyitható.
4. Olvasd el a figyelmeztetéseket (az `OSSZEFOGLALO.txt` fájlban is benne vannak), és nézd át a kész fájlokat.
5. A böngésző „Közzététel óta változott” nézetében nyomd meg a **Közzétett állapot rögzítése** gombot, és a letöltött `orarend-kozzetett-dátum.json` fájlt tedd el a közzétett órarend mellé.

| A csomag része | Tartalom |
| --- | --- |
| `<KÉPZÉS>_<félév>.xlsx` | Képzésenként egy munkafüzet, évfolyamonként egy lap: rács, online/személyes sor, tárgylista, teremkód. Kézzel tovább szerkeszthető. |
| `oktatok_orarendje.xlsx` | Oktatónként egy lap |
| `oktatoi_naptarak\` | Oktatónként egy naptárfájl (`.ics`) az oktató összes órájával |
| `neptun_rogzites.xlsx` | Kurzusonként az alkalmak (dátum, időpont, terem) a Neptunba rögzítéshez, „Rögzítve” oszloppal a kipipáláshoz, és kurzusonkénti összesítő |
| `pdf\` | Ugyanezek PDF-ben, fekvő A4, laponként egy oldal; a kari oldalra feltölthető |
| `hallgatoi\` | Képzésenként egy önálló HTML-órarend a hallgatóknak; telefonon is jól olvasható, a kari oldalra feltölthető |
| `OSSZEFOGLALO.txt` | Mi készült, miből, és a figyelmeztetések: átfedés, terem nélküli óra, létszám nagyobb a teremnél |

**Oktatói naptárfájl.** Az `oktatoi_naptarak` mappa fájljait e-mailben küldheted el az oktatóknak. A fájlt megnyitva az Outlook, a Google Naptár vagy a telefon naptára felveszi az oktató összes óráját: időpont, tárgy, évfolyamok, terem vagy „online (Teams)”. Egyetlen oktató fájlja a böngészőből is menthető: az Oktató nézet címsorában a **Naptárfájl** gomb a kiválasztott oktató mostani óráit menti, a kézi módosításokkal együtt. Ha az órarend később változik, küldd el újra a fájlt: a legtöbb naptár a korábban betöltött bejegyzéseket frissíti, nem kettőzi meg. Az Outlook asztali változata megnyitáskor új naptárként is felveheti; ilyenkor a régit törölni kell.

**Hallgatói órarend.** A `hallgatoi` mappa fájljai dupla kattintással, internet nélkül is megnyílnak. Fent a félév választható ki, alatta négy nézet van: Alkalmak (időrendben), Naptár, Félév és Tárgyak. Minden óránál látszik a tárgy neve és kódja, az oktató, a tárgy típusa, az online vagy személyes forma és a terem. Az elmúlt alkalmak halványak, a következő kiemelt. A hallgató elrejtheti a fel nem vett tárgyakat, és a látható órákat a saját naptárába mentheti. A fájl nem frissül magától: ha az órarend változik, az újat kell feltölteni.

Böngészős gomb nélkül: a szerkesztősáv vagy a Beállítások nézet **Közzétételi csomag** gombja az `orarend-kozzetetel.json` fájlba menti a mostani órarendet (maradhat a Letöltések mappában), utána a `kozzetesz.bat` ebből vagy a legutóbbi futás eredményéből dolgozik, amelyik frissebb.

A feliratok a `beallitasok\kozzetetel.json` fájlban írhatók át, amelyet az első futás hoz létre: a félév jele, a képzések teljes neve, a kieső hetek megjegyzése (például „Húsvét”), az első hét neve, egyedi teremkódok és a lap alján álló megjegyzés. Egy adott fájl vagy eredménymappa a `kozzetesz.bat` fájlra húzva is megadható.

### Változás a közzététel után

A „Közzététel óta változott” nézet a mostani órarendet veti össze a rögzített közzétett állapottal, és elkészíti az értesítők szövegét.

1. Végezd el a változtatást: kézi áthelyezés, eseti korlátozás és újratervezés, vagy új alapos futás.
2. Nyisd meg a „Közzététel óta változott” nézetet. Új futás eredményénél a **Viszonyítási változat betöltése** gombbal add meg az eltett `orarend-kozzetett-dátum.json` fájlt vagy a közzétett órarend HTML-fájlját.
3. Nézd át az eltéréseket, majd használd a kész szövegeket és listákat.
4. Az értesítések kiküldése és a Neptun átírása után rögzítsd újra a közzétett állapotot. Így a következő változásnál csak az újak látszanak.

| Lap a nézetben | Mit ad |
| --- | --- |
| Összevetés | Az eltérések: régi és új nap, időpont, forma, terem, valamint az új és a törölt alkalmak |
| Hallgatói értesítők | Évfolyamonként egy kész szöveg; a „Másolás” gombbal a Neptun-üzenetbe illeszthető. Az aláírás átírható. |
| Oktatói értesítők | Ugyanez oktatónként |
| Neptun-lista | A Neptunban kézzel átírandó sorok tárgykód szerint, régi és új dátummal, idővel, teremmel. Excelbe másolható vagy CSV-be menthető. |

Az alkalmak tartalom szerint párosulnak (tárgykód, oktató, évfolyamok), ezért egy áthelyezés egyetlen változásként jelenik meg. A szaktájékoztató nem Neptun-kurzus, a Neptun-listában nem szerepel.

## Az adatok védelme és mentése

A valódi adat négy helyen van a program mappájában: az `adatok` mappa, a `felev_adatok.xlsx`, a `beallitasok` és az `eredmeny` mappa. A frissítés és a telepítő ezekhez nem nyúl, a kiadási zip pedig egyiket sem tartalmazza.

| Mikor | Mit érdemes menteni |
| --- | --- |
| Hosszabb kézi szerkesztés után | **Módosítások fájlba** a szerkesztősávon, mert a kézi módosítások csak a böngészőben vannak |
| Közzétételkor | A közzétételi csomag mappája és az `orarend-kozzetett-dátum.json` |
| Munkafüzet nagyobb átírása és `betolt.bat` előtt | A teljes `helyi_optimalizalo` mappa másolata |

A program maga is ment: a `betolt.bat` a régi adatkészletet és órarendet az `adatok\archiv` mappába, a `frissit.bat` az előző programváltozatot az `elozo_verzio` mappába, az `igeny_begyujt.bat` a munkafüzet előző állapotát az `igenyek\mentes` mappába teszi.

Valódi adatot tartalmazó fájlt ne tölts fel a GitHubra; hibajelentéshez e-mailben vagy a közös mappán keresztül küldd.

## Hibaelhárítás

| Mit látsz | Ok | Teendő |
| --- | --- | --- |
| „Nincs kapcsolat” a Beállítások nézet tetején | A saját gépen futó program nem fut (leállítottad, vagy fél óra tétlenség után magától leállt) | Indítsd el újra az asztali ikonnal (`orarend.bat`), majd „Újra keresem”. |
| „A program nem tud írni ebbe a fájlba” | A megnevezett fájl nyitva van, jellemzően Excelben | Zárd be ott, és indítsd újra a lépést. Semmi sem veszett el. |
| „Váratlan hiba történt” | Programhiba | A részletek a `hibanaplo.txt` fájlban vannak; küldd el a karbantartónak. A lépés megismételhető, az adatok épek. |
| A `betolt.bat` hibákat sorol fel | Elírás a munkafüzetben | Javítsd a megnevezett cellát, és indítsd újra. A program addig semmit sem változtat. |
| „Ezt a nézetet most nem sikerült megjeleníteni” | Hibás mentett nézetállapot a böngészőben | Nyomd meg a **Nézet alaphelyzetbe** gombot. Az órarend és a módosítások megmaradnak. |
| Az indítófájl a telepítőhöz irányít | Hiányzik a futtatási környezet | Futtasd a program mappájában lévő `telepit.bat` fájlt. |
| A Windows nem engedi futtatni a letöltött `.bat` fájlt | SmartScreen-figyelmeztetés | „További információ”, majd „Futtatás mindenképpen”. |
| A `frissit.bat` nem éri el az internetet | Hálózati korlátozás | Tedd a kiadás zipjét a Letöltések mappába, és indítsd újra a `frissit.bat` fájlt. |
| Frissítés után is a régi felület látszik | A lap még a frissítés előttről van nyitva, vagy nem az `orarend.bat` nyitotta meg | Zárd be a lapot, és indítsd el az `orarend.bat` fájlt; az a megnyitáskor az órarend felületét is frissíti. |
| Nem tudod, melyik programváltozat fut | | A fejlécben a félév neve mellett és a Súgó tetején áll a programváltozat száma. Ugyanez van a program mappájának `VERZIO.txt` fájljában. |
| Halvány órák a rácsban | Aktív szűrő | „Szűrők törlése”. |
| Nem lehet húzni az órát | A Szerkesztés nincs bekapcsolva | Kapcsold be a fejlécben. |
| Üres a Terem nézet | Az eredeti változat van kiválasztva, abban nincs teremkiosztás | Válts az optimalizált javaslatra. |
| Eltűntek a kézi módosítások | Másik böngészőben, másik gépen vagy másik órarendfájlban vagy | Nyisd meg ugyanazt a fájlt ugyanabban a böngészőben, vagy töltsd be a mentett módosításfájlt. |
| Az új ablak nem nyílik meg | A böngésző letiltotta a felugró ablakot | Nyisd meg kézzel ugyanazt az oldalt egy másik ablakban. |

Hibajelentéshez sokat segít: képernyőkép a böngészőről, a program üzenete a gomb alatt (vagy az `indito_naplo.txt`), és az `eredmeny` mappa érintett almappájának neve.

### Ismert korlátok

- A szerkesztősáv **Betöltés** gombja kérdés nélkül lecseréli a mostani módosításokat.
- A munkafüzet oszlopait a program sorrend szerint olvassa: oszlopot ne szúrj be és ne cserélj fel.
- A monogramoknál számít a kis- és nagybetű.
- A megszakított alapos futásnak nincs részeredménye.
- A böngészőben kézzel áthelyezett alkalmakat a `betolt.bat` csak alapos újratervezés vagy teljes optimalizálás után tekinti a kész órarend részének.
- A megoldó nem bizonyít optimumot, és két futás eredménye eltérhet egymástól.

## Fogalomtár

| Fogalom | Jelentés |
| --- | --- |
| Alkalom | Egy tárgy egy oktatóval tartott, összefüggő blokkja egy napon |
| Tanóra | 45 perces egység; a napi rács 12 tanóra, 8:00-tól 18:30-ig |
| Évfolyam | Órarendi csoport, például „PI BSc 2”: egy képzés egy féléve |
| Évfolyam-nap | Egy évfolyam egy tanítási napja. Ha két évfolyam ugyanazon a napon tanul, az két évfolyam-nap. |
| Oktatói nap | Egy oktató egy napja, amikor órája van |
| Lyukasóra | Üres tanóra egy évfolyam napján az első és az utolsó órája között |
| Kemény feltétel | Szabály, amelyet az órarend nem sérthet meg |
| Puha feltétel | Szempont, amelyet a program súlyozva igyekszik teljesíteni |
| Eseti korlátozás | Utólag felvett akadály: terem, oktató, évfolyam vagy mindenki egy adott napon és időszakban |
| Rögzítés | Egy alkalom helyben tartása; az optimalizáló nem mozdítja |
| Újratervezés | A kész órarend javítása a lehető legkevesebb áthelyezéssel |
| Optimalizálás | Jobb órarend keresése; bármelyik nem rögzített alkalom elmozdulhat |
| Szaktájékoztató | Az induló évfolyam 1 tanórás alkalma a szakfelelőssel az első hétvégén |
| Viszonyítási változat | A közzétett órarend rögzített állapota, amelyhez a változásokat méri a program |
| Napszabály | Évfolyamra vonatkozó napkötés az igénybekérésben: „kötelező: szombat” vagy „csak péntek” |
