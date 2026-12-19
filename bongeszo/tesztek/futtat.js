// Az összes böngészős teszt futtatása egymás után: node bongeszo/tesztek/futtat.js [névrészlet]
const { spawnSync } = require('child_process'), fs = require('fs'), path = require('path');
const szuro = process.argv[2] || '';
const tesztek = fs.readdirSync(__dirname).filter(f => f.endsWith('.test.js') && f.includes(szuro)).sort();
const rossz = [];
for (const t of tesztek) {
  console.log('\n=== ' + t);
  const r = spawnSync(process.execPath, [path.join(__dirname, t)], { stdio: 'inherit' });
  if (r.status !== 0) rossz.push(t);
}
console.log('\n' + (rossz.length ? 'HIBÁS: ' + rossz.join(', ') : `Mind a ${tesztek.length} teszt rendben.`));
process.exit(rossz.length ? 1 : 0);
