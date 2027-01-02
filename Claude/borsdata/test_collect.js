// node test_collect.js    runs collect.gs against a pretend Google Sheet
const fs = require('fs'), vm = require('vm'), assert = require('assert');
let clock = Date.UTC(2027, 0, 2, 12), calls = {}, limit = 1e9, triggers = [], props = {}, slow = 2;
class Sheet {
  constructor() { this.c = {}; this.rows = 1000; this.cols = 26; }
  clear() { this.c = {}; }
  size() { let r = 0, k = 0; for (const x in this.c) if (this.c[x] !== '') { const [a, b] = x.split(',').map(Number); r = Math.max(r, a); k = Math.max(k, b); } return [r, k]; }
  getLastRow() { return this.size()[0]; } getLastColumn() { return this.size()[1]; }
  getMaxRows() { return this.rows; } getMaxColumns() { return this.cols; }
  insertRowsAfter(a, n) { this.rows += n; } insertColumnsAfter(a, n) { this.cols += n; }
  getDataRange() { const [r, k] = this.size(); return this.getRange(1, 1, r || 1, k || 1); }
  getRange(r, k, n = 1, m = 1) {
    const s = this, get = () => Array.from({ length: n }, (_, i) => Array.from({ length: m }, (_, j) => s.c[[r + i, k + j]] ?? ''));
    return { getValues: get, getDisplayValues: () => get().map(x => x.map(String)), getValue: () => get()[0][0], getDisplayValue: () => String(get()[0][0]), setNumberFormat() {},
      setValues(v) { assert(v.length === n && v.every(x => x.length === m), 'shape'); assert(r + n - 1 <= s.rows && k + m - 1 <= s.cols, 'outside the sheet'); v.forEach((x, i) => x.forEach((y, j) => { s.c[[r + i, k + j]] = y; })); },
      setFormula(f) { s.c[[r, k]] = 'Loading...'; pending.push({ s, r, k, f, left: slow }); } };
  }
}
let pending = [];
const sheets = {}, item = ['Helår', 'Omsättning', 'Rapport Datum', 'InstrumentId'];
function answer(f) {
  calls[f] = (calls[f] || 0) + 1;
  if (f === '=BD_INSTRUMENTS()') return [['InstrumentId', 'Name', 'Country', 'Instrument'], ...Array.from({ length: 150 }, (_, i) => [i + 1, 'S' + i, i % 3 ? 'Sverige' : 'Norge', i % 10 === 4 ? 'Pref' : 'Aktier'])];
  let m = f.match(/REPORT_(\w+)\((\d+)\)/);
  if (m) {
    if (m[2] === '3') return [['#ERROR!']];
    if (m[2] === '6' && calls[f] < 2) return [['#ERROR!']];
    const n = m[1] === 'R12' ? 40 : 15;
    return [['S' + m[2], m[1] === 'R12' ? 'R12' : 'Year', ...Array.from({ length: n }, (_, i) => 'P' + i)], ...item.map(x => [x + (x === 'Helår' ? ' ' : ''), '', ...Array.from({ length: n }, (_, i) => x === 'InstrumentId' ? Number(m[2]) : x + i)])];
  }
  m = f.match(/DATE\("(.+)"\)/);
  if (m[1].endsWith('12-31')) return [['Name', 'InstrumentId', 'Date', 'Open', 'High', 'Low', 'Close', 'Volume']];
  return [['Name', 'InstrumentId', 'Date', 'Open', 'High', 'Low', 'Close', 'Volume'], ...[1, 2, 3].map(i => ['S', i, m[1], 1, 1, 1, i, 9])];
}
const box = {
  Date: class extends Date { constructor(...a) { a.length ? super(...a) : super(clock); } static now() { return clock; } },
  SpreadsheetApp: { getActive: () => ({ getSheetByName: n => sheets[n] || null, insertSheet: n => (sheets[n] = new Sheet()) }),
    flush() { pending = pending.filter(p => { if (--p.left > 0) return true; if (p.s.c[[p.r, p.k]] === 'Loading...') answer(p.f).forEach((x, i) => x.forEach((y, j) => { p.s.c[[p.r + i, p.k + j]] = y; })); return false; }); } },
  Utilities: { sleep: ms => { clock += ms; } }, LockService: { getDocumentLock: () => ({ tryLock: () => true, releaseLock() {} }) },
  PropertiesService: { getDocumentProperties: () => ({ getProperty: k => props[k], setProperty: (k, v) => { props[k] = v; } }) },
  ScriptApp: { getProjectTriggers: () => triggers.slice(), deleteTrigger: t => triggers.splice(triggers.indexOf(t), 1), newTrigger: f => ({ timeBased: () => ({ everyMinutes: () => ({ create: () => triggers.push({ getHandlerFunction: () => f }) }) }) }) },
};
vm.createContext(box); vm.runInContext(fs.readFileSync(__dirname + '/collect.gs', 'utf8'), box);
const done = () => String(sheets.status.c['1,1']).startsWith('DONE');
box.start(); let runs = 1;
assert(!done() && triggers.length === 1, 'should need several runs');
while (!done()) { clock += 600000; box.run(); assert(++runs < 200); }
const rows = s => { const [r, k] = sheets[s].size(); return Array.from({ length: r }, (_, i) => Array.from({ length: k }, (_, j) => sheets[s].c[[i + 1, j + 1]])); };
const ids = rows('companies').slice(1).filter(r => r[2] === 'Sverige' && r[3] === 'Aktier').map(r => r[0]), rep = rows('reports'), h = rep[0];
assert.deepStrictEqual(h, ['Type', 'Report', ...item]);
for (const i of ids) for (const [t, n] of [['R12', 40], ['Year', 15]]) assert.strictEqual(rep.filter(r => r[0] === t && r[5] === i).length, i === 3 ? 0 : n, `${t} ${i}`);
assert(rep.slice(1).every(r => r[4].slice(13) === r[1].slice(1)), 'columns are mixed up');
const days = [...new Set(rows('prices').slice(1).map(r => r[1]))].sort(), months = [...new Set(days.map(d => d.slice(0, 7)))];
assert.strictEqual(months.length, 241); assert(days.includes('2018-12-28') && days.includes('2026-12-30') && days.includes('2007-06-29'));
assert.deepStrictEqual(rows('problems').map(r => r.slice(0, 2).join()).sort(), ['R12,3', 'Year,3']);
assert.strictEqual(triggers.length, 0);
console.log('ok', runs, 'runs,', rep.length - 1, 'reports,', rows('prices').length - 1, 'prices,', sheets.status.c['1,1']);

// Denmark, Finland and Norway are added afterwards
const before = { reports: rows('reports'), prices: rows('prices'), companies: rows('companies') };
slow = 30; box.addNordic(); runs = 1;
assert(!done() && triggers.length === 1, 'should need several runs');
clock += 600000; box.addNordic();  // pressed twice by mistake
while (!done()) { clock += 600000; box.run(); assert(++runs < 200); }
const more = rows('reports'), north = before.companies.slice(1).filter(r => r[2] === 'Norge' && r[3] === 'Aktier').map(r => r[0]);
assert.deepStrictEqual(more.slice(0, before.reports.length), before.reports); assert.deepStrictEqual(rows('prices'), before.prices); assert.deepStrictEqual(rows('companies'), before.companies);
for (const i of north) for (const [t, n] of [['R12', 40], ['Year', 15]]) assert.strictEqual(more.filter(r => r[0] === t && r[5] === i).length, n, `${t} ${i}`);
assert.strictEqual(more.length, before.reports.length + north.length * 55); assert.strictEqual(triggers.length, 0);
const rest = sheets.reports; sheets.reports = new Sheet(); assert.throws(() => box.addNordic(), /Nothing was changed/); sheets.reports = rest;
console.log('ok added', north.length, 'companies in', runs, 'runs');
