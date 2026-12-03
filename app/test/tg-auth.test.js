// Tes Telegram (server palsu) dan login. node app/test/tg-auth.test.js
const assert = require('assert'), http = require('http'), { spawnSync } = require('child_process'), path = require('path');
process.env.TG_TOKEN = 'TOKEN_PALSU'; process.env.TG_CHAT = '111'; process.env.TG_POLL_S = '1';
let lulus = 0; const t = async (n, f) => { try { await f(); lulus++; console.log('OK  ', n); } catch (e) { console.log('GAGAL', n, '\n    ', e.message); process.exitCode = 1; } };
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const sent = [], answered = []; let queue = [];
  const mock = http.createServer((req, res) => { let b = ''; req.on('data', d => b += d); req.on('end', async () => {
    const m = req.url.split('/').pop(), body = JSON.parse(b || '{}'); res.setHeader('Content-Type', 'application/json');
    if (!req.url.includes('/botTOKEN_PALSU/')) return res.end(JSON.stringify({ ok: false, description: 'token salah' }));
    if (m === 'sendMessage') { sent.push(body); return res.end(JSON.stringify({ ok: true, result: { message_id: 1 } })); }
    if (m === 'answerCallbackQuery') { answered.push(body); return res.end('{"ok":true,"result":true}'); }
    if (m === 'getUpdates') { await sleep(150); const q = queue; queue = []; return res.end(JSON.stringify({ ok: true, result: q })); }
    res.end('{"ok":false}'); }); });
  await new Promise(r => mock.listen(0, r)); process.env.TG_API = 'http://127.0.0.1:' + mock.address().port;
  const { server, startRun, runs, tombol } = require('../server'); const tg = require('../telegram');
  await new Promise(r => server.listen(0, r)); let stop = false; tg.poll(tombol, () => stop);
  const cb = (id, chat, data) => ({ update_id: Math.floor(Math.random() * 1e9), callback_query: { id: 'q' + id, data, message: { chat: { id: chat } } } });
  const tunggu = async (f, ms = 15000) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if (f()) return; await sleep(100); } throw new Error('waktu habis'); };

  await t('telegram: pratinjau terkirim dengan tombol Approve/Revisi untuk run itu', async () => {
    const r = startRun('thread', 'auzanhasfi', 'klik'); await tunggu(() => sent.length >= 1);
    const kb = sent[0].reply_markup.inline_keyboard[0]; assert.strictEqual(sent[0].chat_id, '111');
    assert.deepStrictEqual(kb.map(x => x.callback_data), ['ap:' + r.id, 'rv:' + r.id]); assert.ok(/LULUS/.test(sent[0].text));
    await tunggu(() => r.waiters.length === 1);
    // tombol dari orang asing HARUS diabaikan
    queue.push(cb(1, 999, 'ap:' + r.id)); await sleep(1500);
    assert.strictEqual(r.waiters.length, 1, 'tombol orang asing tidak boleh memutuskan'); assert.strictEqual(answered.length, 0);
    // tombol dari pemilik
    queue.push(cb(2, 111, 'ap:' + r.id)); await tunggu(() => r.status !== 'jalan');
    assert.strictEqual(r.status, 'selesai'); assert.strictEqual(answered[0].text, 'Disetujui');
  });
  await t('telegram: data tombol aneh diabaikan, tombol basi dijawab "Tidak ada yang menunggu"', async () => {
    const n = answered.length; queue.push(cb(3, 111, 'hapus:semua'), cb(4, 111, 'ap:r99999')); await tunggu(() => answered.length > n);
    assert.strictEqual(answered[answered.length - 1].text, 'Tidak ada yang menunggu'); assert.strictEqual(answered.length, n + 1);
  });
  await t('telegram: token salah -> run gagal dengan pesan jelas, tidak menggantung', async () => {
    const asli = process.env.TG_TOKEN; process.env.TG_TOKEN = 'SALAH'; const r = startRun('thread', 'auzan_hasfi', 'klik'); await tunggu(() => r.status !== 'jalan'); process.env.TG_TOKEN = asli;
    assert.strictEqual(r.status, 'gagal'); assert.ok(r.events.some(e => e.node === 'n4' && e.status === 'err'));
  });
  stop = true; process.env.TG_TOKEN = '';
  const req = (m, p, b, h = {}) => new Promise(res => { const r = http.request({ port: server.address().port, path: p, method: m, headers: { 'Content-Type': 'application/json', ...h } }, x => { let d = ''; x.on('data', c => d += c); x.on('end', () => res({ code: x.statusCode, h: x.headers, body: d })); }); r.end(b ? JSON.stringify(b) : undefined); });
  process.env.APP_PASSWORD = 'sandi-uji-123';
  await t('login: tanpa cookie, API 401 dan halaman diganti form masuk', async () => { assert.strictEqual((await req('GET', '/api/jadwal')).code, 401); assert.ok((await req('GET', '/')).body.includes('Kata')); assert.strictEqual((await req('POST', '/api/run', { workflow: 'virda' })).code, 401); });
  await t('login: cookie palsu ditolak', async () => assert.strictEqual((await req('GET', '/api/jadwal', null, { Cookie: 's=' + 'a'.repeat(64) })).code, 401));
  let ck; await t('login: sandi benar -> cookie HttpOnly, API terbuka', async () => {
    const r = await req('POST', '/login', { password: 'sandi-uji-123' }); assert.strictEqual(r.code, 200); ck = r.h['set-cookie'][0]; assert.ok(/HttpOnly/.test(ck) && /SameSite=Strict/.test(ck));
    assert.strictEqual((await req('GET', '/api/jadwal', null, { Cookie: ck.split(';')[0] })).code, 200); });
  await t('login: 5 sandi salah -> percobaan ke-6 diblokir 429 (sandi benar pun ditolak)', async () => {
    for (let i = 0; i < 5; i++) assert.strictEqual((await req('POST', '/login', { password: 'salah' + i })).code, 401);
    assert.strictEqual((await req('POST', '/login', { password: 'sandi-uji-123' })).code, 429); });
  await t('login: blokir berakhir setelah 15 menit', async () => {
    const asli = Date.now; Date.now = () => asli() + 16 * 60e3; try { assert.strictEqual((await req('POST', '/login', { password: 'sandi-uji-123' })).code, 200); } finally { Date.now = asli; } });
  await t('keamanan: LIVE=1 tanpa APP_PASSWORD menolak start', () => {
    const r = spawnSync('node', [path.join(__dirname, '..', 'server.js')], { env: { ...process.env, LIVE: '1', APP_PASSWORD: '', PORT: '0' }, encoding: 'utf8', timeout: 5000 });
    assert.strictEqual(r.status, 1); assert.ok(/APP_PASSWORD/.test(r.stderr)); });
  console.log(`${lulus} tes lulus`); setTimeout(() => process.exit(), 100);
})();
