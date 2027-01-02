// Collects Börsdata's history in this Google Sheet with the Börsdata add-on's own functions.
// Paste it under Extensions > Apps Script, then run "test" first and "start" after that.
// When that is DONE, "addNordic" adds the accounts of Denmark, Finland and Norway to the same sheet and keeps everything there.
// It continues by itself every ten minutes until the sheet "status" says DONE. "stop" ends it early.

const COUNTRIES = ['Sverige'];
const NORDIC = ['Danmark', 'Finland', 'Norge'];
const FIRST_MONTH = '2006-12';
const MAX_MINUTES = 4;   // Google stops a run after six
const ROWS = 45;         // rows kept free for each report table
const REPORTS_AT_ONCE = 16, DAYS_AT_ONCE = 4, WAIT_SECONDS = 60, TRIES = 3;

function test() { begin_(3, 2); }
function start() { begin_(1e9, 1e9); }

// Clears nothing. The prices of these countries came with the Swedish ones. Safe to run again: companies already in the queue are skipped.
function addNordic() {
  const book = SpreadsheetApp.getActive(), props = PropertiesService.getDocumentProperties();
  if (['companies', 'reports', 'prices', 'problems', 'status', 'work', 'queue'].some(n => !book.getSheetByName(n)) || book.getSheetByName('reports').getLastRow() < 2 || !props.getProperty('next')) {
    throw new Error('Run this in the sheet that holds the Swedish data. Nothing was changed.');
  }
  const queue = book.getSheetByName('queue'), last = queue.getLastRow();
  const known = new Set(queue.getRange(1, 1, last, 2).getDisplayValues().map(j => j[0] + j[1]));
  const jobs = [];
  companies_(book.getSheetByName('companies').getDataRange().getValues(), NORDIC).forEach(i => ['R12', 'Year'].forEach(t => { if (!known.has(t + i)) jobs.push([t, i, 0]); }));
  if (jobs.length) {
    queue.getRange(last + 1, 2, jobs.length, 1).setNumberFormat('@');
    write_(queue, last + 1, jobs);
  }
  stop();
  ScriptApp.newTrigger('run').timeBased().everyMinutes(10).create();
  run();
}

function companies_(list, countries) {
  const at = n => list[0].indexOf(n);
  return list.slice(1).filter(r => countries.includes(r[at('Country')]) && r[at('Instrument')] === 'Aktier').map(r => r[at('InstrumentId')]);
}

function stop() {
  ScriptApp.getProjectTriggers().forEach(t => { if (t.getHandlerFunction() === 'run') ScriptApp.deleteTrigger(t); });
}

function begin_(maxCompanies, maxMonths) {
  stop();
  const book = SpreadsheetApp.getActive();
  ['companies', 'reports', 'prices', 'problems', 'status', 'work', 'queue'].forEach(n => {
    const s = book.getSheetByName(n) || book.insertSheet(n);
    s.clear();
  });
  const work = book.getSheetByName('work');
  work.getRange(1, 1).setFormula('=BD_INSTRUMENTS()');
  if (!wait_(() => work.getRange(1, 1).getValue() === 'InstrumentId')) {
    throw new Error('The Börsdata add-on did not answer. It said: ' + work.getRange(1, 1).getDisplayValue() + '. Check that =BD_INSTRUMENTS() works in this sheet.');
  }
  const list = work.getDataRange().getValues();
  write_(book.getSheetByName('companies'), 1, list);
  const ids = companies_(list, COUNTRIES).slice(0, maxCompanies);
  const jobs = [];
  ids.forEach(i => jobs.push(['R12', i, 0], ['Year', i, 0]));
  months_().slice(0, maxMonths).forEach(d => jobs.push(['price', d, 0]));
  const queue = book.getSheetByName('queue');
  queue.getRange(1, 2, jobs.length, 1).setNumberFormat('@');
  write_(queue, 1, jobs);
  PropertiesService.getDocumentProperties().setProperty('next', '1');
  write_(book.getSheetByName('prices'), 1, [['InstrumentId', 'Date', 'Close', 'Volume']]);
  ScriptApp.newTrigger('run').timeBased().everyMinutes(10).create();
  run();
}

function run() {
  const lock = LockService.getDocumentLock();
  if (!lock.tryLock(1000)) return;
  try {
    const began = Date.now(), book = SpreadsheetApp.getActive(), queue = book.getSheetByName('queue'), props = PropertiesService.getDocumentProperties();
    while (Date.now() - began < MAX_MINUTES * 60000) {
      const next = Number(props.getProperty('next')), last = queue.getLastRow();
      if (next > last) { finish_(book); return; }
      let jobs = queue.getRange(next, 1, Math.min(REPORTS_AT_ONCE, last - next + 1), 3).getDisplayValues();
      const price = jobs[0][0] === 'price';
      const end = jobs.findIndex((j, i) => (j[0] === 'price') !== price || (price && i >= DAYS_AT_ONCE));
      if (end > 0) jobs = jobs.slice(0, end);
      const again = price ? prices_(book, jobs) : reports_(book, jobs);
      if (again.length) {
        queue.getRange(last + 1, 2, again.length, 1).setNumberFormat('@');
        write_(queue, last + 1, again);
      }
      props.setProperty('next', String(next + jobs.length));
      status_(book, 'Working: ' + (next + jobs.length - 1) + ' of ' + (last + again.length));
    }
  } finally {
    lock.releaseLock();
  }
}

function reports_(book, jobs) {
  const work = book.getSheetByName('work');
  work.clear();
  jobs.forEach((j, i) => work.getRange(i * ROWS + 1, 1).setFormula('=BD_REPORT_' + j[0].toUpperCase() + '(' + j[1] + ')'));
  const ready = v => jobs.map((j, i) => v[i * ROWS] && String(v[i * ROWS][1]).toLowerCase() === j[0].toLowerCase());
  let v = [];
  wait_(() => { v = work.getDataRange().getValues(); return ready(v).every(x => x); });
  const ok = ready(v), sheet = book.getSheetByName('reports');
  let head = sheet.getLastRow() ? sheet.getRange(1, 1, 1, sheet.getLastColumn()).getValues()[0] : ['Type', 'Report'];
  const size = head.length, tables = [];
  jobs.forEach((j, i) => {
    if (!ok[i]) return;
    const t = v.slice(i * ROWS, i * ROWS + ROWS).filter(r => r[0] !== '');
    t.slice(1).forEach(r => { if (!head.includes(String(r[0]).trim())) head.push(String(r[0]).trim()); });
    for (let c = 2; c < t[0].length && t[0][c] !== ''; c++) {
      const row = { Type: j[0], Report: String(t[0][c]) };
      t.slice(1).forEach(r => { row[String(r[0]).trim()] = r[c]; });
      tables.push(row);
    }
  });
  if (head.length !== size || !sheet.getLastRow()) write_(sheet, 1, [head]);
  if (tables.length) write_(sheet, sheet.getLastRow() + 1, tables.map(r => head.map(h => r[h] === undefined ? '' : r[h])));
  return retry_(book, jobs.filter((j, i) => !ok[i]), (j) => work.getRange(jobs.indexOf(j) * ROWS + 1, 1).getDisplayValue());
}

function prices_(book, jobs) {
  const work = book.getSheetByName('work');
  work.clear();
  jobs.forEach((j, i) => work.getRange(1, i * 10 + 1).setFormula('=BD_STOCKPRICE_DATE("' + j[1] + '")'));
  let v = [];
  const ready = i => v.length > 1 && v[0][i * 10 + 1] === 'InstrumentId' && v[1][i * 10 + 1] !== '';
  wait_(() => { v = work.getDataRange().getValues(); return jobs.every((j, i) => ready(i)); }, 25);
  const rows = [], again = [];
  jobs.forEach((j, i) => {
    if (ready(i)) {
      v.slice(1).forEach(r => { if (r[i * 10 + 1] !== '') rows.push([r[i * 10 + 1], r[i * 10 + 2], r[i * 10 + 6], r[i * 10 + 7]]); });
    } else if (Number(j[2]) < 5) {  // the exchange may have been closed: take the day before
      again.push(['price', shift_(j[1], -1), Number(j[2]) + 1]);
    } else {
      retry_(book, [[j[0], j[1], TRIES]], () => 'no prices');
    }
  });
  const sheet = book.getSheetByName('prices');
  if (rows.length) write_(sheet, sheet.getLastRow() + 1, rows);
  return again;
}

function retry_(book, failed, says) {
  const again = [], lost = [];
  failed.forEach(j => Number(j[2]) + 1 < TRIES ? again.push([j[0], j[1], Number(j[2]) + 1]) : lost.push([j[0], j[1], says(j)]));
  const sheet = book.getSheetByName('problems');
  if (lost.length) write_(sheet, sheet.getLastRow() + 1, lost);
  return again;
}

function wait_(done, seconds) {
  const began = Date.now();
  while (Date.now() - began < (seconds || WAIT_SECONDS) * 1000) {
    SpreadsheetApp.flush();
    if (done()) return true;
    Utilities.sleep(2000);
  }
  return false;
}

function write_(sheet, row, values) {
  const wide = values[0].length, missing = row + values.length - 1 - sheet.getMaxRows();
  if (missing > 0) sheet.insertRowsAfter(sheet.getMaxRows(), missing);
  if (wide > sheet.getMaxColumns()) sheet.insertColumnsAfter(sheet.getMaxColumns(), wide - sheet.getMaxColumns());
  sheet.getRange(row, 1, values.length, wide).setValues(values);
}

function finish_(book) {
  stop();
  book.getSheetByName('work').clear();
  const n = s => Math.max(0, book.getSheetByName(s).getLastRow() - 1);
  status_(book, 'DONE: ' + n('reports') + ' reports and ' + n('prices') + ' prices. Problems: ' + book.getSheetByName('problems').getLastRow() + '. Now choose File > Download > Microsoft Excel.');
}

function status_(book, text) {
  write_(book.getSheetByName('status'), 1, [[text], [new Date()]]);
}

function months_() {  // the last weekday of each month that has ended
  const out = [], now = new Date(), d = new Date(Date.UTC(Number(FIRST_MONTH.slice(0, 4)), Number(FIRST_MONTH.slice(5, 7)), 0));
  while (d < now) {
    const x = new Date(d);
    while (x.getUTCDay() === 0 || x.getUTCDay() === 6) x.setUTCDate(x.getUTCDate() - 1);
    out.push(x.toISOString().slice(0, 10));
    d.setUTCDate(1);
    d.setUTCMonth(d.getUTCMonth() + 2);
    d.setUTCDate(0);
  }
  return out;
}

function shift_(day, by) {
  const d = new Date(day + 'T00:00:00Z');
  do { d.setUTCDate(d.getUTCDate() + by); } while (d.getUTCDay() === 0 || d.getUTCDay() === 6);
  return d.toISOString().slice(0, 10);
}
