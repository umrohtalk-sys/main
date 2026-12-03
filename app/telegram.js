// Telegram: kirim pratinjau dengan tombol, lalu baca tombol lewat long polling (koneksi keluar, tanpa alamat publik).
// Hanya menerima tombol dari TG_CHAT. Token hanya dari environment variable.
const https = require('https'), http = require('http');
const API = () => process.env.TG_API || 'https://api.telegram.org';
function call(method, body) {
  return new Promise((res, rej) => {
    const u = new URL(`${API()}/bot${process.env.TG_TOKEN}/${method}`), lib = u.protocol === 'http:' ? http : https;
    const r = lib.request(u, { method: 'POST', headers: { 'Content-Type': 'application/json' }, timeout: 40000 }, x => {
      let d = ''; x.on('data', c => d += c); x.on('end', () => { try { const j = JSON.parse(d); j.ok ? res(j.result) : rej(new Error(j.description || 'telegram error')); } catch (e) { rej(e); } });
    });
    r.on('error', rej); r.on('timeout', () => r.destroy(new Error('timeout'))); r.end(JSON.stringify(body));
  });
}
const aktif = () => !!(process.env.TG_TOKEN && process.env.TG_CHAT);
async function kirimApprove(runId, teks) {
  return call('sendMessage', { chat_id: process.env.TG_CHAT, text: teks.slice(0, 3900), reply_markup: { inline_keyboard: [[{ text: 'Approve', callback_data: 'ap:' + runId }, { text: 'Revisi', callback_data: 'rv:' + runId }]] } });
}
const kirim = teks => call('sendMessage', { chat_id: process.env.TG_CHAT, text: teks.slice(0, 3900) });
// onTombol(runId, 'approve'|'revisi') mengembalikan true kalau ada run yang menunggu
async function poll(onTombol, stop = () => false) {
  let offset = 0;
  while (!stop()) {
    try {
      const ups = await call('getUpdates', { offset, timeout: Number(process.env.TG_POLL_S || 25), allowed_updates: ['callback_query'] });
      for (const u of ups) {
        offset = u.update_id + 1;
        const q = u.callback_query; if (!q) continue;
        if (String(q.message && q.message.chat && q.message.chat.id) !== String(process.env.TG_CHAT)) continue; // orang asing diabaikan
        const m = /^(ap|rv):(r\d+)$/.exec(q.data || ''); if (!m) continue;
        const ok = onTombol(m[2], m[1] === 'ap' ? 'approve' : 'revisi');
        try { await call('answerCallbackQuery', { callback_query_id: q.id, text: ok ? (m[1] === 'ap' ? 'Disetujui' : 'Revisi diterima') : 'Tidak ada yang menunggu' }); } catch (_) {}
      }
    } catch (e) { await new Promise(r => setTimeout(r, 3000)); }
  }
}
module.exports = { aktif, kirimApprove, kirim, poll };
