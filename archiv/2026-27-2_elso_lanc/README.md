# Az első félév (2026/27-2) egyszeri szkriptjei

Ezek a szkriptek az első órarend elkészítésekor futottak, és megőrzésre kerültek ide. A mostani rendszer
(`optimalizalo/program/`) már nem használja őket: a félévi adatok a `felev_adatok.xlsx` munkafüzetből jönnek.

| Fájl | Szerep |
|---|---|
| `imp.py` | A kézzel készített Excel-órarendek (évfolyamonkénti rács) beolvasása. |
| `chk.py` | Az órarend ellenőrzése: évfolyam- és oktatóütközések, tárgyak és monogramok összerendelése. |
| `exp.py` | Az oktatói kitöltések (szakonkénti Excel) beolvasása, `problem.json` kiírása. |
| `prep.py` | `problem.json` → `sessions.json` (konkrét alkalmak, létszámok, teremigény). |
| `solve.py`, `out.py`, `stat.py` | Az első CP-SAT modell, az ellenőrzés és Excel-kimenet, gyors statisztika. |

A bemeneti Excel-fájlok, a létszámok, a teremlista és a kézi bontások nem részei a repónak. Az utóbbi hármat a
`prep.py` és a `chk.py` a `helyi_adatok.json` fájlból olvassa (szerkezete: `helyi_adatok.minta.json`).
Ez a kiszervezés a repóba költöztetéskor készült, és valódi adaton azóta nem futott le újra.
