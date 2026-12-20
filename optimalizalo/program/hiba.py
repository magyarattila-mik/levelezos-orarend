"""Közös hibakezelés az indítófájlokból futó programokhoz: a felhasználó ne nyers Python-hibaüzenetet lásson.

  futtat(fo)  lefuttatja a program fő függvényét; a visszatérési értéke lesz a kilépési kód.

A leggyakoribb valódi hiba, hogy a munkafüzet vagy egy kimeneti fájl éppen nyitva van Excelben: erre külön, érthető üzenet
jár. Minden más váratlan hiba részletei a csomag gyökerében lévő hibanaplo.txt fájlba kerülnek, a képernyőre csak egy rövid
összefoglaló és a teendő.
"""
import datetime, os, sys, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def foglalt_uzenet(e):
    f = getattr(e, 'filename', None)
    return ('NEM SIKERÜLT: a program nem tud írni ebbe a fájlba' + (f': {f}' if f else '.') + '\n'
            'Valószínűleg nyitva van egy másik programban (például Excelben). Zárd be ott, majd indítsd újra ezt a lépést.\n'
            'Semmi sem veszett el: a félbemaradt lépés megismételhető.')


def futtat(fo):
    try:
        sys.exit(fo())
    except KeyboardInterrupt:
        sys.exit('\nMegszakítva.')
    except PermissionError as e:
        sys.exit('\n' + foglalt_uzenet(e))
    except Exception as e:      # váratlan hiba: a részletek naplóba, a képernyőre érthető összefoglaló
        naplo = os.path.join(ROOT, 'hibanaplo.txt')
        try:
            with open(naplo, 'a', encoding='utf-8') as f:
                f.write(f"\n=== {datetime.datetime.now():%Y-%m-%d %H:%M:%S}  {' '.join(sys.argv)}\n{traceback.format_exc()}")
            hol = f'A részletek ide kerültek: {naplo}\nEzt a fájlt küldd el annak, aki a programot karbantartja.'
        except OSError:
            hol = 'A részletek:\n' + traceback.format_exc()
        sys.exit(f'\nNEM SIKERÜLT: váratlan hiba történt ({type(e).__name__}: {e}).\n{hol}\nAz adataid nem sérültek: a félbemaradt lépés megismételhető.')
