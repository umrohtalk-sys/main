// Tes otomatis tanpa dependensi: node app/test/run.test.js
const assert = require('assert'), http = require('http');
const { parseChat } = require('../runner');
const { server, tick, jadwal } = require('../server');
let lulus = 0; const t = async (n, f) => { try { await f(); lulus++; console.log('OK  ', n); } catch (e) { console.log('GAGAL', n, '\n    ', e.message); process.exitCode = 1; } };
const req = (m, p, b) => new Promise((res, rej) => { const r = http.request({ port: server.address().port, path: p, method: m, headers: { 'Content-Type': 'application/json' } }, x => { let d = ''; x.on('data', c => d += c); x.on('end', () => res({ code: x.statusCode, body: d })); }); r.on('error', rej); r.end(b ? JSON.stringify(b) : undefined); });
const sse = id => new Promise(res => req('GET', `/api/runs/${id}/stream`).then(r => res(r.body.split('\n\n').filter(Boolean).map(s => JSON.parse(s.replace('data: ', ''))))));
(async () => {
  await new Promise(r => server.listen(0, r));
  await t('parseChat: thread akun', () => assert.deepStrictEqual(parseChat('Tolong jalankan thread @auzanhasfi sekarang'), { kind: 'run', workflow: 'thread', akun: 'auzanhasfi' }));
  await t('parseChat: auzan_hasfi tidak tertukar auzanhasfi', () => assert.strictEqual(parseChat('jalankan thread @auzan_hasfi').akun, 'auzan_hasfi'));
  await t('parseChat: edugamelabs.id', () => assert.strictEqual(parseChat('posting game edugamelabs.id').akun, 'edugamelabs.id'));
  await t('parseChat: virda', () => assert.strictEqual(parseChat('upload album virda').workflow, 'virda'));
  await t('parseChat: akun tidak disebut -> tanya', () => assert.strictEqual(parseChat('jalankan thread').kind, 'ask'));
  await t('parseChat: tanpa kata kerja -> bantuan', () => assert.strictEqual(parseChat('halo apa kabar').kind, 'help'));
  await t('health: mode uji aktif', async () => { const r = JSON.parse((await req('GET', '/api/health')).body); assert.strictEqual(r.live, false); });
  await t('run: akun salah ditolak 400', async () => assert.strictEqual((await req('POST', '/api/run', { workflow: 'thread', akun: 'x' })).code, 400));
  await t('run: workflow salah ditolak 400', async () => assert.strictEqual((await req('POST', '/api/run', { workflow: 'x' })).code, 400));
  await t('decision: run tidak ada 404', async () => assert.strictEqual((await req('POST', '/api/runs/r999/decision', { keputusan: 'approve' })).code, 404));
  await t('thread klik: berhenti di approve lalu selesai', async () => {
    const { id } = JSON.parse((await req('POST', '/api/run', { workflow: 'thread', akun: 'auzanhasfi', mode: 'klik' })).body);
    for (let i = 0; i < 100; i++) { const d = await req('POST', `/api/runs/${id}/decision`, { keputusan: 'approve' }); if (d.code === 200) break; await new Promise(r => setTimeout(r, 200)); if (i === 99) throw new Error('tidak pernah menunggu keputusan'); }
    await new Promise(r => setTimeout(r, 1500));
    const ev = await sse(id); const last = ev[ev.length - 1];
    const gagal = ev.filter(e => e.status === 'err');
    assert.strictEqual(gagal.length, 0, 'ada langkah gagal: ' + JSON.stringify(gagal));
    assert.strictEqual(last.msg, 'selesai', 'akhir: ' + last.msg);
    assert.ok(ev.some(e => e.node === 'n3' && e.status === 'ok'), 'filter harus ok');
  });
  await t('thread: revisi dulu lalu approve', async () => {
    const { id } = JSON.parse((await req('POST', '/api/run', { workflow: 'thread', akun: 'edugamelabs.id', mode: 'chat' })).body);
    const tunggu = async k => { for (let i = 0; i < 100; i++) { if ((await req('POST', `/api/runs/${id}/decision`, { keputusan: k })).code === 200) return; await new Promise(r => setTimeout(r, 200)); } throw new Error('tidak menunggu'); };
    await tunggu('revisi'); await tunggu('approve'); await new Promise(r => setTimeout(r, 1500));
    const ev = await sse(id); assert.strictEqual(ev[ev.length - 1].msg, 'selesai'); assert.ok(ev.some(e => /Revisi 1/.test(e.msg)));
  });
  await t('virda: album 7 media, selesai tanpa approval', async () => {
    const { id } = JSON.parse((await req('POST', '/api/run', { workflow: 'virda', mode: 'klik' })).body);
    await new Promise(r => setTimeout(r, 3500)); const ev = await sse(id);
    assert.ok(ev.some(e => e.node === 'v2' && /Album 7 media/.test(e.msg)), JSON.stringify(ev.slice(-3)));
    assert.strictEqual(ev[ev.length - 1].msg, 'selesai');
  });
  await t('jadwal: picu sekali per menit, tidak dobel', () => {
    const at = new Date('2026-12-05T23:00:00Z'); // 06:00 WIB
    process.env.APPROVAL_TIMEOUT_MS = '500'; const a = tick(at), b = tick(at); assert.strictEqual(a.length, 3); assert.strictEqual(b.length, 0);
  });
  await t('jadwal: yang dimatikan tidak dipicu', async () => {
    const j = jadwal.find(x => x.id === 'j4'); j.aktif = false; const r = tick(new Date('2026-12-06T23:19:00Z')); j.aktif = true; assert.strictEqual(r.length, 0);
  });
  await t('jadwal: thread TIDAK auto-approve, menunggu keputusan; timeout = dibatalkan', async () => {
    const { startRun } = require('../server'); process.env.APPROVAL_TIMEOUT_MS = '800';
    const r = startRun('thread', 'auzanhasfi', 'jadwal', { auto: true });
    await new Promise(x => setTimeout(x, 3500));
    const ev = r.events; assert.ok(ev.some(e => e.node === 'n5' && e.status === 'wait'), 'harus menunggu');
    assert.ok(!ev.some(e => e.node === 'n6'), 'tidak boleh sampai unggah'); assert.strictEqual(r.status, 'dibatalkan'); delete process.env.APPROVAL_TIMEOUT_MS;
  });
  await t('statis: / mengembalikan HTML, ../ ditolak', async () => { assert.ok((await req('GET', '/')).body.includes('<title>')); assert.notStrictEqual((await req('GET', '/..%2Fserver.js')).code, 200); });
  console.log(`${lulus} tes lulus`); server.close(); setTimeout(() => process.exit(), 4000).unref();
})();
