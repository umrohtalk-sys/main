// Server tanpa dependensi: UI statis, SSE log langsung, 3 mode (jadwal, klik, chat), dan penjadwal mini.
const http = require('http'), fs = require('fs'), path = require('path');
const { WORKFLOWS, parseChat, AKUN, LIVE } = require('./runner');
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
  W.run({ akun, mode, emit, decide }).then(s => finish(run, s)).catch(e => { emit('sys', 'err', 'Error: ' + e.message); finish(run, 'gagal'); });
  return run;
}
function finish(run, s) { run.status = s; const e = { i: run.events.length, t: Date.now(), node: 'sys', status: 'end', msg: s }; run.events.push(e); run.subs.forEach(r => { r.write(`data: ${JSON.stringify(e)}\n\n`); r.end(); }); }

const body = req => new Promise(r => { let b = ''; req.on('data', d => b += d); req.on('end', () => { try { r(JSON.parse(b || '{}')); } catch { r({}); } }); });
const json = (res, code, o) => { res.writeHead(code, { 'Content-Type': 'application/json' }); res.end(JSON.stringify(o)); };

const server = http.createServer(async (req, res) => {
  const u = new URL(req.url, 'http://x');
  try {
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
if (require.main === module) { setInterval(tick, 20000); server.listen(PORT, () => console.log('http://localhost:' + PORT + (LIVE ? ' LIVE' : ' (mode uji)'))); }
module.exports = { server, tick, jadwal, startRun, runs };
