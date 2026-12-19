"""Az indítófájlok (.bat) tesztjéhez: megnézi, hogy a csomag eredmeny mappájában megvan-e a várt számú hibátlan futás.
Az indítófájlok kilépési kódja mindig 0 (a végén billentyűre várnak), ezért az eredményt a kimeneti fájlokból ellenőrizzük.

  ellenoriz_futas.py <csomag> <várt futások száma> [--archiv]   ellenőrzés
  ellenoriz_futas.py <csomag> --minta                           a minta_futtat.bat után: van MINTA_ eredmény, az adatok mappa nem változott
  ellenoriz_futas.py <csomag> --lenyomat                        az adatok mappa lenyomatának mentése a --minta ellenőrzéshez
  ellenoriz_futas.py <csomag> --var [--modosit]                 megvárja a következő percet (az eredménymappa neve perc pontosságú);
                                                                --modosit: a munkafüzetben megnöveli az első évfolyam létszámát
"""
import datetime, glob, hashlib, json, os, sys, time


def main():
    pkg = sys.argv[1]; a = sys.argv[2:]
    if '--lenyomat' in a or '--minta' in a:
        ad = os.path.join(pkg, 'adatok'); lp = os.path.join(pkg, '..', 'adatok_lenyomat.json'); most = {}
        for f in sorted(os.listdir(ad)) + ['../felev_adatok.xlsx']:
            p = os.path.join(ad, f)
            if os.path.isfile(p):
                with open(p, 'rb') as fh: most[f] = hashlib.sha256(fh.read()).hexdigest()
        if '--lenyomat' in a:
            with open(lp, 'w', encoding='utf-8') as fh: json.dump(most, fh)
            print('Lenyomat mentve:', sorted(most)); return
        with open(lp, encoding='utf-8') as fh: regi = json.load(fh)
        if regi != most: sys.exit(f'HIBA: a minta-futás megváltoztatta az adatokat: {sorted(set(regi.items()) ^ set(most.items()))}')
        mf = sorted(glob.glob(os.path.join(pkg, 'eredmeny', 'MINTA_*', 'orarend-bongeszo.html')))
        if not mf: sys.exit('HIBA: nincs MINTA_ kezdetű eredménymappa a böngészős felülettel.')
        with open(mf[-1], encoding='utf-8') as fh:
            if '"minta":true' not in fh.read(): sys.exit('HIBA: a minta-futás felületén nincs minta-jelzés.')
        print('Rendben: a minta-futás külön mappába dolgozott, az adatok érintetlenek, a felület jelzi a minta-adatot.'); return
    if '--var' in a:
        runs = sorted(d for d in glob.glob(os.path.join(pkg, 'eredmeny', '*')) if os.path.isdir(d) and not os.path.basename(d).startswith('MINTA_'))
        while runs and datetime.datetime.now().strftime('%Y-%m-%d_%H%M') == os.path.basename(runs[-1]): time.sleep(2)
        if '--modosit' in a:
            from openpyxl import load_workbook
            p = os.path.join(pkg, 'felev_adatok.xlsx'); wb = load_workbook(p); ws = wb['Évfolyamok']; ws.cell(2, 2, int(ws.cell(2, 2).value) + 1); wb.save(p)
            print('A munkafüzet módosítva:', ws.cell(2, 1).value, ws.cell(2, 2).value)
        return
    n = int(a[0]); runs = sorted(d for d in glob.glob(os.path.join(pkg, 'eredmeny', '*')) if os.path.isdir(d) and not os.path.basename(d).startswith('MINTA_'))
    print('Futások:', [os.path.basename(r) for r in runs])
    if len(runs) != n: sys.exit(f'HIBA: {n} futást vártam, {len(runs)} van.')
    out = runs[-1]
    for f in ('orarend-bongeszo.html', 'orarendjavaslat.xlsx', 'oktatoi_orarendek_javaslat.xlsx', 'megoldas.json', 'osszegzes.json'):
        if not os.path.exists(os.path.join(out, f)): sys.exit(f'HIBA: hiányzik {f} a(z) {out} mappából.')
    with open(os.path.join(out, 'osszegzes.json'), encoding='utf-8') as f: Z = json.load(f)
    if Z['hibak']: sys.exit(f"HIBA: kemény hibák az órarendben: {Z['hibak'][:5]}")
    if '--archiv' in a and not glob.glob(os.path.join(pkg, 'adatok', 'archiv', '*', 'sessions.json')): sys.exit('HIBA: a régi adatkészlet nem került az archiv mappába.')
    print(f"Rendben: {os.path.basename(out)}, évfolyam-nap {Z['evfolyam_nap']}, kemény hiba 0.")


if __name__ == '__main__':
    main()
