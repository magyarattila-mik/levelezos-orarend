"""A kozzetesz.bat tesztjéhez (GitHub Actions, Windows): elkészült-e a közzétételi csomag, PDF-ekkel együtt.

  ellenoriz_kozzetetel.py <csomag>
"""
import glob, os, sys


def main():
    pkg = sys.argv[1]; ki = sorted(glob.glob(os.path.join(pkg, 'kozzetetel', '*')))
    if not ki: sys.exit('HIBA: nincs kozzetetel mappa, a kozzetesz.bat nem készített csomagot.')
    d = ki[-1]; nevek = os.listdir(d); xl = [n for n in nevek if n.endswith('.xlsx')]; pdf = glob.glob(os.path.join(d, 'pdf', '*.pdf'))
    for kell in ('oktatok_orarendje.xlsx', 'neptun_rogzites.xlsx', 'OSSZEFOGLALO.txt'):
        if kell not in nevek: sys.exit(f'HIBA: hiányzik a csomagból: {kell}')
    hallg = glob.glob(os.path.join(d, "hallgatoi", "*.html"))
    if len(hallg) != len(xl) - 2 or any(os.path.getsize(p) < 20000 for p in hallg): sys.exit(f"HIBA: {len(xl) - 2} hallgatói HTML helyett {len(hallg)} készült, vagy üres.")
    if len(xl) < 4: sys.exit(f'HIBA: kevés Excel-fájl készült: {xl}')
    if len(pdf) != len(xl) - 1: sys.exit(f'HIBA: {len(xl) - 1} PDF helyett {len(pdf)} készült (reportlab vagy betűkészlet hiányzik?).')
    if any(os.path.getsize(p) < 2000 for p in pdf): sys.exit('HIBA: üres PDF készült.')
    with open(os.path.join(d, 'OSSZEFOGLALO.txt'), encoding='utf-8-sig') as f: t = f.read()
    if 'PDF NEM KÉSZÜLT' in t: sys.exit('HIBA: az összefoglaló szerint nem készült PDF.')
    print(f'Rendben: {os.path.basename(d)}: {len(xl)} Excel, {len(pdf)} PDF.')


if __name__ == '__main__':
    main()
