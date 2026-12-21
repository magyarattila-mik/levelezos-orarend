# Levelezős órarend

A levelezős képzések órarendjének tervezőrendszere: böngészős felület az órarend megtekintésére és kézi
szerkesztésére, valamint helyi optimalizáló (Google OR-Tools CP-SAT), amely az oktatói igényekből órarendet készít.

[![Tesztek](../../actions/workflows/teszt.yml/badge.svg)](../../actions/workflows/teszt.yml)

## Adatvédelem: mi kerülhet a repóba

**Csak kód és kitalált minta-adat.** Nem kerülhet be Neptun-export, létszámlista névvel, oktatói kitöltés,
valódi órarend (`sessions.json`, `megoldas.json`, `bea_occ.json`), Excel-, PDF- vagy zip-fájl. A valódi félévi adatok
helye a NextCloud-mappa.

Három védelem van:

1. a `.gitignore` kizárja az adatfájlokat és az adatmappákat,
2. az `eszkozok/adatvedelem.py` minden feltöltésnél lefut a GitHub Actionsben, és hibát jelez, ha adatfájlt talál,
3. a tesztek és a kiadás a `minta/general.py` által előállított kitalált adatkészlettel dolgoznak
   (kitalált oktatók, tárgyak, termek, létszámok).

## Mi hol van

| Mappa | Tartalom |
|---|---|
| `bongeszo/template.html` | A teljes böngészős felület egyetlen fájlban (HTML, CSS, JavaScript). Az adat a `/*DATA*/` helyőrző helyére kerül. |
| `bongeszo/tesztek/` | Böngészős tesztek (Puppeteer): szerkesztés, igények, új tárgy, optimalizálás, újratervezés, változások és értesítők, nézetek, megbízhatóság (adatvesztés és elakadás elleni védelmek). |
| `optimalizalo/program/` | `run.py` (vezérlés), `felev.py` (félévi munkafüzet beolvasása), `solve.py` (CP-SAT modell), `out.py` (független ellenőrzés, teremkiosztás, Excel), `build_html.py` (a felület összeállítása). |
| `optimalizalo/program/igeny.py`, `igenyurlap.html` | Oktatói igénybekérés: `igeny.py urlap` a munkafüzetből egyfájlos, offline kitölthető űrlapot készít (`igenyurlap.html` a sablon, `/*URLAP*/` helyőrzővel), `igeny.py begyujt` a visszakapott `igeny_*.json` válaszokat ellenőrzi és a munkafüzet Tárgyak és Oktatók lapjára írja. A bekérés szabályai két helyen vannak, egyezniük kell: az űrlap `hibak()` függvénye és az `igeny.py` `ellenoriz()` függvénye. |
| `optimalizalo/program/kozzetesz.py`, `kozzetesz.bat` | Közzétételi csomag egy lépésben: képzésenkénti Excel és PDF, oktatói órarend, Neptun-rögzítési lista. Forrása a böngésző „Közzétételi csomag” gombjával mentett `orarend-kozzetetel.json` vagy a legutóbbi futás. Az Excel és a PDF ugyanabból a lapmodellből (`lapmodell`) készül. |
| `optimalizalo/program/indito.py`, `orarend.bat` | Indító: megnyitja a legutóbbi órarendet, és csak erről a gépről elérhető kiszolgálót futtat (127.0.0.1, véletlen kapu, véletlen kulcs), amelyen át a felület Beállítások nézete elindítja a `run.py`-t (teljes optimalizálás, alapos újratervezés), lekérdezi az állását és megnyitja az eredményt. A felületen az `IND` objektum és az `ind*` függvények a párja. Az asztali parancsikon ikonja: `program/orarend.ico` (ugyanaz a rajz, mint a felület lapikonja). |
| `optimalizalo/program/hiba.py` | Közös hibakezelés a parancssori programokhoz (`hiba.futtat(main)`): nyitott fájlnál érthető üzenet, váratlan hibánál a részletek a csomag `hibanaplo.txt` fájljába kerülnek. |
| `optimalizalo/*.bat`, `OLVASSEL.txt` | Windowsos indítófájlok és a felhasználói leírás. |
| `kezikonyv/KEZIKONYV.md`, `kezikonyv/abrak/` | A felhasználói kézikönyv forrása (képernyőképek a kitalált mintáról). A csomagoló ebből készíti a csomag `KEZIKONYV.pdf` fájlját (`eszkozok/kezikonyv.py`). Minden kiadásnál frissíteni kell: az első sor `kezikonyv-verzio` jelzésének egyeznie kell a kiadás számával, különben a Kiadás folyamat megáll. |
| `minta/general.py` | A kitalált minta-adatkészlet előállítója (determinisztikus). |
| `eszkozok/csomag.py` | A letölthető csomag összeállítása: `dist/helyi_optimalizalo.zip` és `dist/orarend-bongeszo-minta.html`. |
| `eszkozok/adatvedelem.py` | Ellenőrzi, hogy nincs adatfájl a repóban. |
| `eszkozok/ellenoriz_kibontas.py` | Ellenőrzi, hogy a kiadási zip meglévő mappára bontva sem ír felül felhasználói adatot. |
| `kiadasok/` | Kiadásonkénti tesztlista (`SABLON.md` és verziónként egy fájl): mi változott, mit kell valódi adaton kipróbálni. |
| `tesztek/` | A helyi optimalizáló Python-tesztjei. |
| `archiv/2026-27-2_elso_lanc/` | Az első félév egyszeri szkriptjei (kézi Excel-órarend és oktatói kitöltések beolvasása, első modell). Már nem ezek futnak. |

## Fejlesztés

Előfeltétel: Python 3.9+ és Node.js 20+, a böngészős tesztekhez Chrome vagy Edge.

```
pip install -r requirements.txt
npm ci

python eszkozok/csomag.py --perc 0.5 --teszt-adat             # csomag + minta-órarend a dist mappába (a kicsomagolt példányban a minta betöltve)
python -m unittest discover -s tesztek -p "teszt_*.py" -v     # a helyi optimalizáló tesztjei
npm test                                                      # böngészős tesztek a dist/orarend-bongeszo-minta.html fájlon
node bongeszo/tesztek/futtat.js igenyek                       # csak egy teszt
```

A böngészős tesztek környezeti változói: `ORAREND_HTML` (másik felületfájl vizsgálata), `CHROME_PATH`,
`ORAREND_KEPEK` (képernyőképek mappája). A tesztek tetszőleges adatkészleten futnak, de valódi adattal készült
képernyőképet ne tölts fel sehová.

### A kész órarend megtartása betöltéskor

A `felev.py betolt` a munkafüzet változása után nem dobja el a kész órarendet: az alkalmakat tartalom szerint párosítja a korábbiakkal
(tárgykód, oktató, az alkalom sorszáma és hossza; szaktájékoztatónál évfolyam és szakfelelős), a párosítottak helyét átviszi az új
`adatok/megoldas.json` fájlba, és 4-es kóddal tér vissza. A `betolt.bat` erre minimális változtatású újratervezést indít (`run.py --mod ujraterv`),
amely a hiányos kiinduló órarendből a hiányzó alkalmakat beilleszti. Ha az alkalmak kevesebb mint fele párosítható, teljes optimalizálás fut.

### Hol kell módosítani egy új szabálynál

Egy új kemény feltételt öt helyen kell felvenni, különben a felület és az optimalizáló mást fog gondolni:

- `bongeszo/template.html`: `analyze()` (ellenőrzés), `probe()` (húzás közbeni jelzés), `makeOptimizer()` `feas()` függvénye (böngészős kereső),
- `optimalizalo/program/solve.py` (a CP-SAT modell) és `out.py` (a modelltől független ellenőrzés).

### A felület felépítése röviden

- Adatmodell: `D.versions.opt` (javaslat) és `D.versions.bea` (az eredeti kézi órarend, ha van) alkalomlistái.
- Szerkesztés: `applyChange`, `moveTo`, `probe`, visszavonási verem; mentés a böngésző helyi tárolójába.
  A módosítások órarendenként külön kulcs alá kerülnek (`EKEY` = `lev-orarend-edits-v1:` + `D.made`, legfeljebb 12 órarendé marad meg), mert a fájlból
  megnyitott lapok közös tárolón osztoznak. A nézetállapot (`lev-orarend-v1`) közös; induláskor a `cleanState` ellenőrzi.
- Igények nézet: `E.prefs`, az alkalomlista ebből épül újra (`rebuildOpt`).
- Böngészős optimalizáló: `makeOptimizer` (szimulált hűtés, kiszorítási láncos javítás), Web Workerben fut.
- A mentett beállításfájl (`orarend-beallitasok.json`) viszi át a súlyokat, korlátozásokat, rögzítéseket és igényeket a helyi optimalizálóba.
- Változások nézet (`viewChanges`): `vDiff` két alkalomlistát vet össze tartalom szerint (tárgykód + oktató + évfolyamok, nem sorszám), ebből készül a
  hallgatói és oktatói értesítő (`vMsgCoh`, `vMsgTea`) és a Neptunban átírandó sorok listája (`vNeptun`). A viszonyítási alap az adatkészlet kiinduló
  állapota, egy rögzített közzétett állapot (`lev-orarend-kozzetett-v1` a böngésző helyi tárolójában), vagy betöltött pillanatkép-, illetve HTML-fájl.
- Összenyitható terem (a neve `+` jellel, például `A227+A228`): a `roomHit` függvényen át a részeivel együtt foglalt az ellenőrzésben, a szabad terem
  keresésében, az eseti korlátozásoknál és a böngészős optimalizálóban (`rgrp`, `rocc`) is.

## A felhasználó adatainak védelme a csomagban

2026-12-19-én a kiadási zip egy használatban lévő mappára bontva felülírta a valódi félév adatait, mert a minta-adat
ugyanazon a néven volt a csomagban (`adatok/sessions.json`, `adatok/megoldas.json`, `felev_adatok.xlsx`). Azóta szabály:

- A csomagban **nincs olyan fájl, amely felhasználói adat helyére bontódhat**. A kitalált adatkészlet a `minta/`
  mappában van (`sessions.json`, `megoldas.json`, `felev_adatok_minta.xlsx`), az `adatok/` mappába csak a
  `template.html` kerül.
- Ezt az `eszkozok/csomag.py` `VEDETT` listája kényszeríti ki (hibával megáll), az `eszkozok/ellenoriz_kibontas.py`
  pedig tényleges kibontással ellenőrzi a tesztekben és a kiadás előtt. Új felhasználói fájlfajta bevezetésekor
  mindkettőt bővíteni kell. Az oktatói igénybekérés mappája (`igenyek/`: kiküldött űrlap, válaszok, mentések) is védett.
- A minta a `minta_futtat.bat` (`run.py --minta`) indítóval próbálható ki: az `adatok` mappához nem nyúl, az
  eredmény `eredmeny/MINTA_<időbélyeg>` mappába kerül.
- Ha a felület minta-adatot mutat (`keszlet == "minta"`), a tetején jelzősáv áll, a lap címe `MINTA`-val kezdődik,
  és a futás elején és végén a parancsablak is kiírja.

## Automatikus tesztek (GitHub Actions)

A `Tesztek` folyamat minden feltöltésnél lefut:

- **Linux:** adatvédelmi ellenőrzés, a helyi optimalizáló tesztjei, csomagkészítés, böngészős tesztek. A kész csomag
  és a képernyőképek a futás mellékleteként letölthetők.
- **Windows, telepítő:** a `telepit.bat` tényleges futtatása a gép Pythonja nélkül (saját Python letöltése), szóközös
  mappába; a telepített program futtatása; újrafuttatva nem ír felül semmit.
- **Windows:** a `futtat.bat`, az `ujratervez.bat`, a `betolt.bat` és a `frissit.bat` tényleges futtatása tiszta gépen
  (saját Python-környezet telepítésével együtt), valamint a `minta_futtat.bat` és a kibontási védelem ellenőrzése.

## Hogyan haladunk: fejlesztés, kiadás, kipróbálás

1. **Változtatás.** Minden változtatás külön ágon, pull requestként érkezik. A `Tesztek` folyamat lefut rajta
   (Linux és Windows); zöld tesztek nélkül nem olvasztjuk be.
2. **Tesztlista.** A kiadás előtt elkészül a `kiadasok/<verzió>.md` a `kiadasok/SABLON.md` alapján: mi változott a
   felhasználó szemével, és mit érdemes a valódi adatokon kipróbálni, lépésenként. Enélkül a `Kiadás` folyamat megáll.
3. **Kiadás.** Az Actions lapon a `Kiadás` folyamat kézi indítása a verziószámmal (vagy `git tag vX.Y.Z` és
   `git push origin vX.Y.Z`). A folyamat összeállítja a csomagot a minta-adatkészlettel, lefuttatja a böngészős
   teszteket, és a kiadáshoz csatolja a `helyi_optimalizalo-<verzió>.zip` és az `orarend-bongeszo-minta-<verzió>.html`
   fájlt. A kiadás leírása maga a tesztlista, és a csomagban `MI_VALTOZOTT.txt` néven is benne van.
4. **Frissítés a felhasználó gépén.** Dupla kattintás a `frissit.bat` fájlra: a kiadási oldalról letölti a legújabb
   csomagot (bejelentkezés és `gh` nélkül; a repó nyilvános), majd lecseréli a programot, az indítófájlokat és
   az `adatok/template.html` fájlt. A valódi félév (`adatok` többi fájlja, `felev_adatok.xlsx`, `beallitasok`,
   `eredmeny`) érintetlen marad, az előző programváltozat az `elozo_verzio` mappába kerül.
5. **Kipróbálás valódi adaton.** A tesztelő a `MI_VALTOZOTT.txt` pontjain megy végig. A visszajelzésből hibajegy vagy
   új pull request lesz. Valódi adatot tartalmazó fájl hibajegybe sem kerülhet.

Az automata tesztek kitalált adaton futnak, ezért a valódi adatokon végzett kézi próba nem hagyható ki: a valódi félév
nagyobb és szorosabb, mint a minta.

## Szaktájékoztató

Az induló évfolyamnak az első hétvégén kb. egyórás szaktájékoztatót tart a szakfelelős (tavasszal csak a mesterszakok
indulnak, ősszel minden szak). A munkafüzet Évfolyamok lapján két oszlop vezérli: `Szakfelelős (monogram)` és
`Szaktájékoztató` (üres / igen / online / személyes). A betöltés (`felev.py`) ebből 1 tanórás alkalmat készít
(`taj: true`, kód `SZAKTAJ`, az évfolyamnak kötelező), az adatkészletben `lead` és `taj` őrzi a jelölést. Szabályok:
csak a naptár első két napjára kerülhet (`solve.py`, a böngésző `probe`/`analyze`/`buildProblem`, `out.py`), a
napon belüli forma-szabályok rá is érvényesek, az online arányba nem számít, a Neptun-listákból kimarad
(`kozzetesz.py`, a böngésző Változások nézete), a közzétett tárgylistában tárgykód nélkül áll. Az igényűrlapon a
szakfelelős a formáját adhatja meg; a begyűjtés az Évfolyamok lapra írja. Tesztek: `tesztek/teszt_szaktaj.py`,
`bongeszo/tesztek/szaktaj.test.js`.

## Telephely

Az évfolyamnak és a teremnek telephelye van (Veszprém, Zalaegerszeg, Nagykanizsa; a munkafüzet Évfolyamok és Termek
lapján, üresen Veszprém). Az adatkészletben `site` (évfolyam → telephely), `roomSite` (terem → telephely), az
alkalmakon `site` (az első évfolyam telephelye). Egy tárgy csak a saját telephelyén kap termet: ezt az `out.py`
teremkiosztása, a `solve.py` telephelyenkénti teremkészlete, a felület `roomsFor()` függvénye és az igénybekérő űrlap teremlistája érvényesíti. Amit a modell még
nem tud: egy oktató két telephely közötti utazása egy napon belül, és telephelyenként eltérő naptár.

## Ismert korlátok

- Az eredménymappák neve perc pontosságú: két, ugyanabban a percben befejezett futás ugyanabba a mappába ír.
- A közzétételi csomag a böngészőből két lépés (mentés gombbal, majd `kozzetesz.bat`), mert a böngésző maga nem ír Excel- és PDF-fájlt; az e-learning tárgyak (alkalom nélkül) a tárgylistába nem kerülnek be, csak figyelmeztetés jelzi őket.
- A CP-SAT megoldó nem bizonyít optimumot; hosszabb időkeret általában jobb eredményt ad.
