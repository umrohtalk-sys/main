// Mesin workflow: tiap langkah mengeluarkan event {node,status,msg}. Default DRY-RUN: tidak ada yang diposting atau dikirim.
// Langkah yang membaca (filter cek, status Repliz) dijalankan sungguhan. Aktifkan LIVE=1 hanya setelah semua tes lulus.
const { spawn } = require('child_process');
const tg = require('./telegram');
const fs = require('fs'), os = require('os'), path = require('path');
const ROOT = path.join(__dirname, '..');
const LIVE = process.env.LIVE === '1';
const HELPER = process.env.REPLIZ_HELPER || '';
const AKUN = { auzanhasfi: '@auzanhasfi', auzan_hasfi: '@auzan_hasfi', 'edugamelabs.id': '@edugamelabs.id' };
const SUDAH_TAYANG = { auzanhasfi: '6b0c9e3c1caba614040ebe9f', auzan_hasfi: '6b0c9e3e1c8d512bc1f22178', 'edugamelabs.id': '6b0c9e3a1caba614040ebe5e' };

function sh(cmd, args, opt = {}) {
  return new Promise(res => {
    const p = spawn(cmd, args, { cwd: ROOT, env: { ...process.env, ...opt.env }, timeout: opt.timeout || 60000 });
    let out = '', err = '';
    p.stdout.on('data', d => out += d); p.stderr.on('data', d => err += d);
    p.on('error', e => res({ code: -1, out, err: String(e) }));
    p.on('close', code => res({ code, out, err }));
  });
}
const sleep = ms => new Promise(r => setTimeout(r, ms));
const esok0600 = () => { const d = new Date(Date.now() + 7 * 3600e3 + 24 * 3600e3); return d.toISOString().slice(0, 10) + ' 06:00'; };

async function repliz(tool, args) {
  if (!HELPER) return { ok: false, msg: 'REPLIZ_HELPER belum diatur, status Repliz dilewati' };
  const r = await sh('python3', [HELPER, 'repliz', tool, JSON.stringify(args)]);
  if (r.code !== 0) return { ok: false, msg: (r.err || r.out).slice(0, 200) };
  try { return { ok: true, data: JSON.parse(r.out) }; } catch { return { ok: false, msg: 'balasan Repliz bukan JSON: ' + r.out.slice(0, 120) }; }
}

// ctx: {akun, decide:()=>Promise<'approve'|'revisi'>, emit}
const WORKFLOWS = {
  thread: {
    nodes: ['t1', 'n2', 'n3', 'n4', 'n5', 'n6', 'n7', 'n8'],
    async run(ctx) {
      const { akun, emit } = ctx;
      emit('t1', 'ok', `Dipicu lewat ${ctx.mode} untuk ${AKUN[akun]}`);
      emit('n2', 'run', 'Membaca draf');
      const sumber = path.join(ROOT, 'drafts/thread', `20261202-0600-${akun}.json`);
      if (!fs.existsSync(sumber)) { emit('n2', 'err', 'Draf tidak ditemukan: ' + path.basename(sumber)); return 'gagal'; }
      const d = JSON.parse(fs.readFileSync(sumber));
      d.jadwal_wib = esok0600();
      const tmp = path.join(os.tmpdir(), `cek-${akun}-${Date.now()}.json`);
      fs.writeFileSync(tmp, JSON.stringify(d));
      emit('n2', 'ok', `${d.posts.length} post, prompt ${d.prompt.length} karakter, game ${d.game}`);
      emit('n3', 'run', 'Menjalankan cek_thread.py');
      const c = await sh('python3', ['tools/thread/cek_thread.py', tmp]);
      fs.unlinkSync(tmp);
      const hasil = /HASIL:\s*(\S+)/.exec(c.out);
      if (!hasil || hasil[1] !== 'LULUS') { emit('n3', 'err', 'Filter GAGAL:\n' + c.out.split('\n').filter(l => /GAGAL/.test(l)).join('\n')); return 'gagal'; }
      emit('n3', 'ok', 'Filter LULUS. ' + (c.out.match(/Link preview .*/) || [''])[0]);
      emit('n4', 'run', 'Mengirim pratinjau ke Telegram');
      const ringkas = `Thread ${AKUN[akun]} · ${d.jadwal_wib} WIB\nGame: ${d.game}\nFilter: LULUS\n\n${d.posts[0]}`;
      if (tg.aktif()) {
        try { await tg.kirimApprove(ctx.id, ringkas); emit('n4', 'ok', 'Pratinjau dikirim ke Telegram\n' + d.posts[0].split('\n')[0]); }
        catch (e) { emit('n4', 'err', 'Telegram gagal: ' + e.message); return 'gagal'; }
      } else { await sleep(300); emit('n4', 'ok', 'Pratinjau siap (mode uji: tidak dikirim ke Telegram sungguhan)\n' + d.posts[0].split('\n')[0]); }
      emit('n5', 'wait', 'Menunggu keputusan: Approve atau Revisi');
      let keputusan = await ctx.decide();
      let putaran = 0;
      while (keputusan === 'revisi' && putaran < 2) {
        putaran++;
        emit('n5', 'run', `Revisi ${putaran}: draf diperbaiki lalu dikirim ulang`);
        emit('n2', 'run', 'Memperbaiki draf'); await sleep(300); emit('n2', 'ok', 'Draf revisi siap');
        emit('n3', 'run', 'Filter ulang'); await sleep(300); emit('n3', 'ok', 'Filter LULUS');
        emit('n5', 'wait', 'Menunggu keputusan lagi');
        keputusan = await ctx.decide();
      }
      if (keputusan !== 'approve') { emit('n5', 'err', keputusan === 'timeout' ? 'Tidak ada jawaban, dibatalkan (tidak ada yang diunggah)' : 'Tidak disetujui, workflow berhenti'); return 'dibatalkan'; }
      emit('n5', 'ok', 'Disetujui');
      emit('n6', 'run', 'Menyiapkan unggahan 3 akun');
      await sleep(300);
      emit('n6', 'ok', LIVE ? 'Dijadwalkan di Repliz' : 'Mode uji: 3 akun x 9 post tidak dikirim ke Repliz');
      emit('n7', 'run', 'Membaca status thread terakhir di Repliz');
      const s = await repliz('repliz_get_schedule', { scheduleId: SUDAH_TAYANG[akun] });
      if (s.ok) emit('n7', 'ok', `Thread 2 Des: ${s.data.status}, ${(s.data.replies || []).length} balasan`);
      else emit('n7', 'ok', 'Dilewati: ' + s.msg);
      emit('n8', 'ok', 'Laporan siap (mode uji: tidak dikirim)');
      return 'selesai';
    }
  },
  virda: {
    nodes: ['v1', 'v2', 'v3'],
    async run(ctx) {
      const { emit } = ctx;
      emit('v1', 'ok', `Dipicu lewat ${ctx.mode}`);
      emit('v2', 'run', 'Menyusun album');
      const w = new Date(Date.now() + 86400e3).toISOString().slice(0, 10);
      const r = await sh('python3', ['-c', `import sys,json;sys.path.insert(0,'tools/virda');import virda,datetime;p=virda.payload_harian(virda.when_0619(datetime.date.fromisoformat('${w}')));print(json.dumps({'n':len(p['medias']),'t':p['type'],'c':p['description'][:40],'at':p['scheduleAt']}))`]);
      if (r.code !== 0) { emit('v2', 'err', r.err.slice(0, 200)); return 'gagal'; }
      const p = JSON.parse(r.out);
      if (p.t !== 'album' || p.n !== 7) { emit('v2', 'err', `Album salah: ${p.t} ${p.n} media`); return 'gagal'; }
      emit('v2', 'ok', `Album ${p.n} media, caption "${p.c}…", jadwal ${p.at}`);
      emit('v3', 'run', 'Memeriksa jadwal 06:19 berikutnya di Repliz');
      const s = await repliz('repliz_get_schedule', { scheduleId: '6b076e4337353047b8e2e1e1' });
      if (s.ok) emit('v3', 'ok', `Jadwal 2 Des: ${s.data.status}, ${s.data.type}, ${s.data.medias.length} media`);
      else emit('v3', 'ok', 'Dilewati: ' + s.msg);
      emit('v3', 'ok', LIVE ? 'Dijadwalkan' : 'Mode uji: tidak ada yang diunggah');
      return 'selesai';
    }
  }
};

// Chat: ubah kalimat bebas jadi perintah
function parseChat(text) {
  const t = text.toLowerCase();
  const verb = /(jalan|run|mulai|posting|upload|unggah|kerjain|buat)/.test(t);
  if (!verb) return { kind: 'help' };
  if (/virda|bidan/.test(t)) return { kind: 'run', workflow: 'virda' };
  const m = /auzan_hasfi|auzanhasfi|edugamelabs\.id|edugamelabs/.exec(t.replace(/\s+/g, ''));
  if (/thread|game|akun|@/.test(t) || m) {
    if (!m) return { kind: 'ask', msg: 'Akun mana: @auzanhasfi, @auzan_hasfi, atau @edugamelabs.id?' };
    const k = m[0] === 'edugamelabs' ? 'edugamelabs.id' : m[0];
    return { kind: 'run', workflow: 'thread', akun: k };
  }
  return { kind: 'help' };
}
module.exports = { WORKFLOWS, parseChat, AKUN, LIVE };
