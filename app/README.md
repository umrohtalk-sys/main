# Workflow EduGame (prototipe lokal)

Tiga mode memicu workflow yang sama: **Jadwal** (jam WIB), **Klik** (tombol), **Chat** (kalimat bebas).
Log tampil langsung per node lewat Server-Sent Events. Gate Approve/Revisi menghentikan thread sebelum diunggah.

```
PORT=8787 REPLIZ_HELPER=/jalur/mcp.py node app/server.js    # buka http://localhost:8787
node app/test/run.test.js                                    # 17 tes API/penjadwal/chat
PORT=8787 node app/test/e2e.js                               # tes browser untuk 3 mode
```

## Aturan keselamatan (jangan diubah tanpa izin pemilik)
- **Mode uji secara bawaan.** Tidak ada yang diposting atau dikirim ke Telegram/Repliz kecuali `LIVE=1`. Langkah baca (filter `cek_thread.py`, status Repliz) berjalan sungguhan.
- **Thread selalu menunggu Approve.** Hanya Virda (SOP 17d) yang berjalan otomatis. Tanpa jawaban 30 menit (`APPROVAL_TIMEOUT_MS`) = dibatalkan, tidak ada yang diunggah.
- **Belum ada login.** Jangan buka ke internet sebelum ada autentikasi, karena halaman ini bisa memicu posting.
- Kunci (Repliz, Telegram, Anthropic) hanya lewat environment variable/secret host, tidak pernah di file.

## Keputusan hosting (riset 3 Des 2026, diperiksa ke dokumen resmi)
| Pilihan | Cocok? | Alasan |
|---|---|---|
| Server selalu aktif kecil (VPS, Fly, Railway, Render) | **Ya, rekomendasi** | Menjalankan app ini apa adanya: SSE, penjadwal, python untuk filter, status run di memori/SQLite. |
| Netlify Functions | Hanya untuk bagian kecil | Fungsi biasa maks 60 dtk, scheduled 30 dtk, background 15 mnt dan tidak bisa streaming. Log langsung harus diganti polling + penyimpanan (Blobs), dan python filter harus ditulis ulang. |
| Routine Claude (`POST /v1/claude_code/routines/{id}/fire`) | Untuk langkah "buat draf", bukan seluruh app | Token bearer per routine (rahasia, jangan di browser), 30 fire/jam per routine, 100/jam per akun, tanpa idempotency (retry = sesi ganda), tidak mengembalikan log. Header `anthropic-beta` tidak wajib. |

Sumber: dokumen routines-fire (platform.claude.com), docs.netlify.com functions configuration/background/scheduled, Telegram Bot API (callback_query, answerCallbackQuery).
