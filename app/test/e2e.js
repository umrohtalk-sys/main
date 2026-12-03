// Tes browser: node app/test/e2e.js  (server harus jalan di PORT)
const { chromium } = require('playwright');
const URL = 'http://localhost:' + (process.env.PORT || 8791), OUT = process.env.OUT || '.';
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1280, height: 700 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && !/fonts|ERR_|favicon/.test(m.text()) && errs.push(m.text()));
  let gagal = 0; const cek = (n, ok, d = '') => { console.log(ok ? 'OK  ' : 'GAGAL', n, ok ? '' : d); if (!ok) gagal++; };
  await p.goto(URL); await p.waitForFunction(() => /Mode uji/.test(document.getElementById('live').textContent));
  cek('badge mode uji tampil', true);
  // KLIK
  await p.click('[data-m=klik]'); await p.click('[data-a="auzanhasfi"]');
  await p.waitForSelector('#n5.wait', { timeout: 20000 }); cek('klik: berhenti menunggu di node Balasan', true);
  cek('klik: tombol Approve muncul', await p.isVisible('#ap'));
  await p.screenshot({ path: OUT + '/klik-tunggu.png' });
  await p.click('#rv'); await p.waitForFunction(() => /Revisi 1/.test(document.getElementById('log').textContent), null, { timeout: 8000 }); cek('klik: Revisi memutar ulang draf', true);
  await p.waitForSelector('#n5.wait', { timeout: 8000 }); await p.click('#ap');
  await p.waitForFunction(() => /\[end\] selesai/.test(document.getElementById('log').textContent), null, { timeout: 20000 });
  cek('klik: semua node 6-8 selesai', await p.$$eval('#n6.done,#n7.done,#n8.done', x => x.length) === 3);
  await p.screenshot({ path: OUT + '/klik-selesai.png' });
  // CHAT
  await p.click('[data-m=chat]'); await p.fill('#msg', 'jalankan thread'); await p.press('#msg', 'Enter');
  await p.waitForFunction(() => /Akun mana/.test(document.getElementById('chat').textContent)); cek('chat: tanya akun kalau tidak disebut', true);
  await p.fill('#msg', 'tolong posting album virda'); await p.press('#msg', 'Enter');
  await p.waitForFunction(() => /v3 · ok · Mode uji/.test(document.getElementById('log').textContent) && /\[end\] selesai/.test(document.getElementById('log').textContent), null, { timeout: 15000 });
  cek('chat: virda selesai tanpa approval', await p.$$eval('#v1.done,#v2.done,#v3.done', x => x.length) === 3);
  await p.screenshot({ path: OUT + '/chat.png' });
  // JADWAL
  await p.click('[data-m=jadwal]'); await p.waitForSelector('[data-t=j1]');
  await p.click('[data-t=j1]'); await p.waitForFunction(() => document.querySelector('[data-t=j1]').textContent === 'Mati'); cek('jadwal: toggle mematikan jadwal pertama', true);
  await p.click('[data-t=j1]'); await p.click('[data-sim]');
  await p.waitForSelector('#n5.wait', { timeout: 20000 }); cek('jadwal: thread terjadwal TETAP minta approve', true);
  await p.screenshot({ path: OUT + '/jadwal.png' });
  // ponsel
  await p.setViewportSize({ width: 390, height: 800 }); await p.waitForTimeout(300);
  cek('ponsel: halaman tidak scroll horizontal', await p.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1));
  cek('tanpa error konsol', errs.length === 0, errs.join('|'));
  await b.close(); process.exit(gagal ? 1 : 0);
})();
