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
| `bongeszo/tesztek/` | Böngészős tesztek (Puppeteer): szerkesztés, igények, új tárgy, optimalizálás, újratervezés, nézetek. |
| `optimalizalo/program/` | `run.py` (vezérlés), `felev.py` (félévi munkafüzet beolvasása), `solve.py` (CP-SAT modell), `out.py` (független ellenőrzés, teremkiosztás, Excel), `build_html.py` (a felület összeállítása). |
| `optimalizalo/*.bat`, `OLVASSEL.txt` | Windowsos indítófájlok és a felhasználói leírás. |
| `minta/general.py` | A kitalált minta-adatkészlet előállítója (determinisztikus). |
| `eszkozok/csomag.py` | A letölthető csomag összeállítása: `dist/helyi_optimalizalo.zip` és `dist/orarend-bongeszo-minta.html`. |
| `eszkozok/adatvedelem.py` | Ellenőrzi, hogy nincs adatfájl a repóban. |
| `tesztek/` | A helyi optimalizáló Python-tesztjei. |
| `archiv/2026-27-2_elso_lanc/` | Az első félév egyszeri szkriptjei (kézi Excel-órarend és oktatói kitöltések beolvasása, első modell). Már nem ezek futnak. |

## Fejlesztés

Előfeltétel: Python 3.9+ és Node.js 20+, a böngészős tesztekhez Chrome vagy Edge.

```
pip install -r requirements.txt
npm ci

python eszkozok/csomag.py --perc 0.5                          # csomag + minta-órarend a dist mappába
python -m unittest discover -s tesztek -p "teszt_*.py" -v     # a helyi optimalizáló tesztjei
npm test                                                      # böngészős tesztek a dist/orarend-bongeszo-minta.html fájlon
node bongeszo/tesztek/futtat.js igenyek                       # csak egy teszt
```

A böngészős tesztek környezeti változói: `ORAREND_HTML` (másik felületfájl vizsgálata), `CHROME_PATH`,
`ORAREND_KEPEK` (képernyőképek mappája). A tesztek tetszőleges adatkészleten futnak, de valódi adattal készült
képernyőképet ne tölts fel sehová.

### Hol kell módosítani egy új szabálynál

Egy új kemény feltételt öt helyen kell felvenni, különben a felület és az optimalizáló mást fog gondolni:

- `bongeszo/template.html`: `analyze()` (ellenőrzés), `probe()` (húzás közbeni jelzés), `makeOptimizer()` `feas()` függvénye (böngészős kereső),
- `optimalizalo/program/solve.py` (a CP-SAT modell) és `out.py` (a modelltől független ellenőrzés).

### A felület felépítése röviden

- Adatmodell: `D.versions.opt` (javaslat) és `D.versions.bea` (az eredeti kézi órarend, ha van) alkalomlistái.
- Szerkesztés: `applyChange`, `moveTo`, `probe`, visszavonási verem; mentés a böngésző helyi tárolójába.
- Igények nézet: `E.prefs`, az alkalomlista ebből épül újra (`rebuildOpt`).
- Böngészős optimalizáló: `makeOptimizer` (szimulált hűtés, kiszorítási láncos javítás), Web Workerben fut.
- A mentett beállításfájl (`orarend-beallitasok.json`) viszi át a súlyokat, korlátozásokat, rögzítéseket és igényeket a helyi optimalizálóba.

## Automatikus tesztek (GitHub Actions)

A `Tesztek` folyamat minden feltöltésnél lefut:

- **Linux:** adatvédelmi ellenőrzés, a helyi optimalizáló tesztjei, csomagkészítés, böngészős tesztek. A kész csomag
  és a képernyőképek a futás mellékleteként letölthetők.
- **Windows:** a `futtat.bat`, az `ujratervez.bat` és a `betolt.bat` tényleges futtatása tiszta gépen
  (saját Python-környezet telepítésével együtt).

## Kiadás

```
git tag v0.1.0
git push origin v0.1.0
```

A `Kiadás` folyamat összeállítja a csomagot, lefuttatja a böngészős teszteket, és a kiadáshoz csatolja a
`helyi_optimalizalo-<verzió>.zip` és az `orarend-bongeszo-minta-<verzió>.html` fájlt. A folyamat kézzel is
indítható az Actions lapról.

A kiadott csomag a **minta-adatkészletet** tartalmazza. Frissítéskor a saját (NextCloud) mappádban a `program`
mappát, az indítófájlokat, az `OLVASSEL.txt` fájlt és az `adatok/template.html` fájlt cseréld le; az `adatok`
mappa többi fájlja a valódi félév, az maradjon.

## Ismert korlátok

- Minden, a kiinduló órarendtől eltérő helyű alkalom „kézi módosításnak” számít, az is, amelyet egy korábbi
  újratervezés mozdított el, vagy amelynek az Igények nézetben a hosszát írtad át. Bekapcsolt „kézi módosítások
  rögzítése” mellett ezeket a következő újratervezés akkor sem mozdítja el, ha közben tiltott napra vagy eseti
  korlátozás alá kerültek; ilyenkor a hiba megmarad, és a rögzítést ki kell kapcsolni.
- Az eredménymappák neve perc pontosságú: két, ugyanabban a percben befejezett futás ugyanabba a mappába ír.
- A CP-SAT megoldó nem bizonyít optimumot; hosszabb időkeret általában jobb eredményt ad.
