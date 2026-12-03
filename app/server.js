// Server tanpa dependensi: UI statis, SSE log langsung, 3 mode (jadwal, klik, chat), dan penjadwal mini.
const http = require('http'), fs = require('fs'), path = require('path');
const crypto = require('crypto');
const { WORKFLOWS, parseChat, AKUN, LIVE } = require('./runner');
const tg = require('./telegram');
const PORT = process.env.PORT || 8787;
const runs = new Map(); let seq = 0;
const jadwal = [ // WIB. Penjadwal memeriksa tiap 20 detik.
  { id: 'j1', nama: 'Thread @auzanhasfi', workflow: 'thread', akun: 'auzanhasfi', jam: ['06:00', '17:00'], aktif: true },
  { id: 'j2', nama: 'Thread @auzan_hasfi', workflow: 'thread', akun: 'auzan_hasfi', jam: ['06:00', '17:00'], aktif: true },
  { id: 'j3', nama: 'Thread @edugamelabs.id', workflow: 'thread', akun: 'edugamelabs.id', jam: ['06:00', '17:00'], aktif: true },
  { id: 'j4', nama: 'Album Virda', workflow: 'virda', jam: ['06:19'], aktif: true }
];

function startRun(workflow, akun, mode, opts = {}) {
  const W = WORKFLOWS[workflow]; if (!W) throw new Error('workflow tidak dikenal: ' + workflow);
  const id = 'r' + (++seq), run = { id, workflow, akun, mode, status: 'jalan', events: [], subs: new Set(), waiters: [] };
  runs.set(id, run);
  const emit = (node, status, msg) => { const e = { i: run.events.length, t: Date.now(), node, status, msg }; run.events.push(e); run.subs.forEach(r => r.write(`data: ${JSON.stringify(e)}\n\n`)); };
  // Thread selalu butuh keputusan manusia. Hanya workflow tanpa approval (Virda) yang boleh auto. Tanpa jawaban dalam batas waktu = dibatalkan.
  const auto = opts.auto && workflow === 'virda';
  const batas = Number(process.env.APPROVAL_TIMEOUT_MS || 30 * 60e3);
  const decide = () => auto ? Promise.resolve('approve') : new Promise(r => { const t = setTimeout(() => r('timeout'), batas); t.unref(); run.waiters.push(k => { clearTimeout(t); r(k); }); });
  W.run({ id, akun, mode, emit, decide }).then(s => finish(run, s)).catch(e => { emit('sys', 'err', 'Error: ' + e.message); finish(run, 'gagal'); });
  return run;
}
function finish(run, s) { run.status = s; const e = { i: run.events.length, t: Date.now(), node: 'sys', status: 'end', msg: s }; run.events.push(e); run.subs.forEach(r => { r.write(`data: ${JSON.stringify(e)}\n\n`); r.end(); }); }

const body = req => new Promise(r => { let b = ''; req.on('data', d => b += d); req.on('end', () => { try { r(JSON.parse(b || '{}')); } catch { r({}); } }); });
const json = (res, code, o) => { res.writeHead(code, { 'Content-Type': 'application/json' }); res.end(JSON.stringify(o)); };

const SECRET = crypto.randomBytes(32).toString('hex');
const token = () => crypto.createHmac('sha256', SECRET).update(process.env.APP_PASSWORD || '').digest('hex');
const cookieOk = req => { const m = /(?:^|;\s*)s=([a-f0-9]{64})(?:;|$)/.exec(req.headers.cookie || ''); return !!m && crypto.timingSafeEqual(Buffer.from(m[1]), Buffer.from(token())); };
const LOGIN = '<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Masuk</title><body style="font:15px system-ui;max-width:320px;margin:20vh auto;padding:16px"><h3>EduGame Workflow</h3><input id=p type=password placeholder=Kata&nbsp;sandi style="width:100%;padding:10px;margin:8px 0"><button id=b style="padding:10px 16px">Masuk</button><p id=m style="color:#c00"></p><script>b.onclick=async()=>{const r=await fetch("/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({password:p.value})});if(r.ok)location="/";else m.textContent="Kata sandi salah"};p.onkeydown=e=>{if(e.key=="Enter")b.click()}</script>';
const salah = new Map();
const server = http.createServer(async (req, res) => {
  const u = new URL(req.url, 'http://x');
  try {
    if (process.env.APP_PASSWORD) {
      if (req.method === 'POST' && u.pathname === '/login') {
        const ip = req.socket.remoteAddress, rec = salah.get(ip), n = rec && Date.now() - rec.t < 15 * 60e3 ? rec.n : 0; // blokir berakhir setelah 15 menit
        if (n >= 5) return json(res, 429, { error: 'terlalu banyak percobaan, coba lagi 15 menit' });
        const b = await body(req), a = Buffer.from(String(b.password || '')), p = Buffer.from(process.env.APP_PASSWORD);
        if (a.length === p.length && crypto.timingSafeEqual(a, p)) { salah.delete(ip); res.writeHead(200, { 'Set-Cookie': `s=${token()}; HttpOnly; SameSite=Strict; Path=/; Max-Age=2592000`, 'Content-Type': 'application/json' }); return res.end('{"ok":true}'); }
        salah.set(ip, { n: n + 1, t: Date.now() }); return json(res, 401, { error: 'salah' });
      }
      let ok = false; try { ok = cookieOk(req); } catch (_) {}
      if (!ok) { if (u.pathname.startsWith('/api/')) return json(res, 401, { error: 'belum masuk' }); res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }); return res.end(LOGIN); }
    }
    if (req.method === 'GET' && u.pathname === '/api/health') return json(res, 200, { ok: true, live: LIVE, runs: runs.size });
    if (req.method === 'GET' && u.pathname === '/api/jadwal') return json(res, 200, jadwal);
    if (req.method === 'POST' && u.pathname === '/api/jadwal/toggle') { const b = await body(req); const j = jadwal.find(x => x.id === b.id); if (!j) return json(res, 404, { error: 'jadwal tidak ada' }); j.aktif = !j.aktif; return json(res, 200, j); }
    if (req.method === 'POST' && u.pathname === '/api/run') {
      const b = await body(req);
      if (b.workflow === 'thread' && !AKUN[b.akun]) return json(res, 400, { error: 'akun tidak valid' });
      if (!WORKFLOWS[b.workflow]) return json(res, 400, { error: 'workflow tidak valid' });
      const r = startRun(b.workflow, b.akun, b.mode || 'klik', { auto: b.auto });
      return json(res, 200, { id: r.id });
    }
    if (req.method === 'POST' && u.pathname === '/api/chat') {
      const b = await body(req), p = parseChat(String(b.text || ''));
      if (p.kind === 'run') { const r = startRun(p.workflow, p.akun, 'chat'); return json(res, 200, { reply: `Oke, menjalankan ${p.workflow}${p.akun ? ' ' + AKUN[p.akun] : ''}.`, id: r.id }); }
      if (p.kind === 'ask') return json(res, 200, { reply: p.msg });
      return json(res, 200, { reply: 'Contoh: "jalankan thread @auzanhasfi" atau "posting album virda".' });
    }
    let m;
    if (req.method === 'GET' && (m = /^\/api\/runs\/(r\d+)\/stream$/.exec(u.pathname))) {
      const run = runs.get(m[1]); if (!run) return json(res, 404, { error: 'run tidak ada' });
      res.writeHead(200, { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-cache', Connection: 'keep-alive' });
      run.events.forEach(e => res.write(`data: ${JSON.stringify(e)}\n\n`));
      if (run.status !== 'jalan') return res.end();
      run.subs.add(res); req.on('close', () => run.subs.delete(res)); return;
    }
    if (req.method === 'POST' && (m = /^\/api\/runs\/(r\d+)\/decision$/.exec(u.pathname))) {
      const run = runs.get(m[1]); if (!run) return json(res, 404, { error: 'run tidak ada' });
      const b = await body(req); if (!['approve', 'revisi'].includes(b.keputusan)) return json(res, 400, { error: 'keputusan harus approve atau revisi' });
      const w = run.waiters.shift(); if (!w) return json(res, 409, { error: 'tidak sedang menunggu keputusan' });
      w(b.keputusan); return json(res, 200, { ok: true });
    }
    if (req.method === 'GET') { // statis
      const f = path.join(__dirname, 'public', u.pathname === '/' ? 'index.html' : path.normalize(u.pathname).replace(/^(\.\.[/\\])+/, ''));
      if (f.startsWith(path.join(__dirname, 'public')) && fs.existsSync(f) && fs.statSync(f).isFile()) {
        res.writeHead(200, { 'Content-Type': f.endsWith('.html') ? 'text/html; charset=utf-8' : 'text/plain' }); return res.end(fs.readFileSync(f));
      }
    }
    json(res, 404, { error: 'tidak ditemukan' });
  } catch (e) { json(res, 500, { error: e.message }); }
});

// penjadwal mini: tiap 20 detik cek jam WIB, picu sekali per menit per jadwal
const sudah = new Set();
function tick(now = new Date()) {
  const wib = new Date(now.getTime() + 7 * 3600e3), hm = wib.toISOString().slice(11, 16), tgl = wib.toISOString().slice(0, 10);
  const dipicu = [];
  for (const j of jadwal) if (j.aktif && j.jam.includes(hm) && !sudah.has(j.id + tgl + hm)) { sudah.add(j.id + tgl + hm); dipicu.push(startRun(j.workflow, j.akun, 'jadwal', { auto: true }).id); }
  return dipicu;
}
function tombol(runId, k) { const run = runs.get(runId); const w = run && run.waiters.shift(); if (w) { w(k); return true; } return false; }
if (require.main === module) {
  if (LIVE && !process.env.APP_PASSWORD) { console.error('LIVE=1 wajib disertai APP_PASSWORD. Dihentikan.'); process.exit(1); }
  setInterval(tick, 20000);
  if (tg.aktif()) tg.poll(tombol);
  server.listen(PORT, process.env.HOST || '127.0.0.1', () => console.log(`http://${process.env.HOST || '127.0.0.1'}:${PORT}` + (LIVE ? ' LIVE' : ' (mode uji)') + (tg.aktif() ? ' + Telegram' : '')));
}
module.exports = { server, tick, jadwal, startRun, runs, tombol };
