// Közös segédfüggvények a böngészős tesztekhez (Puppeteer + helyben telepített Chrome/Edge).
// Környezeti változók:
//   ORAREND_HTML   a vizsgált egyfájlos felület (alapérték: dist/orarend-bongeszo-minta.html, lásd eszkozok/csomag.py)
//   CHROME_PATH    a böngésző futtatható fájlja (alapérték: a szokásos telepítési helyek)
//   ORAREND_KEPEK  ha meg van adva, ide kerülnek a képernyőképek
const puppeteer = require('puppeteer-core'), fs = require('fs'), path = require('path'), { pathToFileURL } = require('url');
const HTML = path.resolve(process.env.ORAREND_HTML || path.join(__dirname, '..', '..', 'dist', 'orarend-bongeszo-minta.html'));
const KEPEK = process.env.ORAREND_KEPEK;

function chrome() {
  const pf = process.env['PROGRAMFILES'] || 'C:\\Program Files', pf86 = process.env['PROGRAMFILES(X86)'] || 'C:\\Program Files (x86)';
  const c = [process.env.CHROME_PATH, '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', pf + '\\Google\\Chrome\\Application\\chrome.exe', pf86 + '\\Google\\Chrome\\Application\\chrome.exe',
    pf86 + '\\Microsoft\\Edge\\Application\\msedge.exe', pf + '\\Microsoft\\Edge\\Application\\msedge.exe'].filter(Boolean);
  const f = c.find(x => fs.existsSync(x));
  if (!f) throw new Error('Nem találok Chrome-ot vagy Edge-et. Add meg a CHROME_PATH környezeti változóban.');
  return f;
}
if (!fs.existsSync(HTML)) { console.error('Nincs meg a vizsgálandó felület: ' + HTML + '\nElőbb: python eszkozok/csomag.py'); process.exit(2); }

let hibak = 0;
module.exports = {
  HTML,
  url: hash => pathToFileURL(HTML).href + '#' + hash,
  launch: () => puppeteer.launch({ executablePath: chrome(), headless: 'new', args: ['--no-sandbox', '--disable-gpu'] }),
  sleep: ms => new Promise(r => setTimeout(r, ms)),
  kep: async (p, nev) => { if (KEPEK) { fs.mkdirSync(KEPEK, { recursive: true }); await p.screenshot({ path: path.join(KEPEK, nev + '.png') }); } },
  // egy ellenőrzés: kiírja az eredményt, hibánál a teszt végén nem nulla a kilépési kód
  ok: (nev, felt, info) => { console.log((felt ? '  ok    ' : '  HIBA  ') + nev + (info !== undefined ? '   ' + (typeof info === 'string' ? info : JSON.stringify(info)) : '')); if (!felt) hibak++; },
  vege: async (b, errs) => { await b.close(); if (errs && errs.length) { console.log('  HIBA  oldalhibák: ' + errs.join(' | ')); hibak++; } console.log(hibak ? `${hibak} ellenőrzés hibás` : 'minden ellenőrzés rendben'); process.exit(hibak ? 1 : 0); },
};
