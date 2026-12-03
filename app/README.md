# Workflow EduGame (prototipe lokal)

Tiga mode memicu workflow yang sama: **Jadwal** (jam WIB), **Klik** (tombol), **Chat** (kalimat bebas).
Log tampil langsung per node lewat Server-Sent Events. Gate Approve/Revisi menghentikan thread sebelum diunggah.

```
PORT=8787 REPLIZ_HELPER=/jalur/mcp.py node app/server.js    # buka http://localhost:8787
node app/test/run.test.js                                    # 17 tes API/penjadwal/chat
node app/test/tg-auth.test.js                                # 9 tes Telegram (server palsu) dan login
PORT=8787 node app/test/e2e.js                               # tes browser untuk 3 mode
```

## Aturan keselamatan (jangan diubah tanpa izin pemilik)
- **Mode uji secara bawaan.** Tidak ada yang diposting atau dikirim ke Telegram/Repliz kecuali `LIVE=1`. Langkah baca (filter `cek_thread.py`, status Repliz) berjalan sungguhan.
- **Thread selalu menunggu Approve.** Hanya Virda (SOP 17d) yang berjalan otomatis. Tanpa jawaban 30 menit (`APPROVAL_TIMEOUT_MS`) = dibatalkan, tidak ada yang diunggah.
- **Login:** isi `APP_PASSWORD` untuk mewajibkan kata sandi (blokir 15 menit setelah 5 salah). `LIVE=1` tanpa `APP_PASSWORD` menolak start. Server hanya mendengar di 127.0.0.1 kecuali `HOST` diubah.
- **Telegram:** isi `TG_TOKEN` dan `TG_CHAT`. Tombol dari chat lain diabaikan. Pemasangan di server: lihat `deploy/PANDUAN-HOSTINGER.md`.
- Kunci (Repliz, Telegram, Anthropic) hanya lewat environment variable/secret host, tidak pernah di file.

## Keputusan hosting (riset 3 Des 2026, diperiksa ke dokumen resmi)
| Pilihan | Cocok? | Alasan |
|---|---|---|
| Server selalu aktif kecil (VPS, Fly, Railway, Render) | **Ya, rekomendasi** | Menjalankan app ini apa adanya: SSE, penjadwal, python untuk filter, status run di memori/SQLite. |
| Netlify Functions | Hanya untuk bagian kecil | Fungsi biasa maks 60 dtk, scheduled 30 dtk, background 15 mnt dan tidak bisa streaming. Log langsung harus diganti polling + penyimpanan (Blobs), dan python filter harus ditulis ulang. |
| Routine Claude (`POST /v1/claude_code/routines/{id}/fire`) | Untuk langkah "buat draf", bukan seluruh app | Token bearer per routine (rahasia, jangan di browser), 30 fire/jam per routine, 100/jam per akun, tanpa idempotency (retry = sesi ganda), tidak mengembalikan log. Header `anthropic-beta` tidak wajib. |

Sumber: dokumen routines-fire (platform.claude.com), docs.netlify.com functions configuration/background/scheduled, Telegram Bot API (callback_query, answerCallbackQuery).
