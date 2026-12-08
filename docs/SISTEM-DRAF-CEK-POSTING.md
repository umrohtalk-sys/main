# Sistem Draf → Cek → Analisa → Posting (thread game)

Dibuat 30 Nov 2026 atas permintaan pemilik: setiap thread **harus dibuat draf dulu, dianalisa, baru diposting**. Standar bentuk = thread escape room @auzanhasfi 28 Nov 19:50 WIB (DgSSz8_iSEA) dan batch 30 Nov 10:28 WIB: hook 2 baris + 8 post bernomor, lurus ke bawah.

## Alur wajib (jangan dilompati)

1. **Pilih bahan**
   - Game berbeda per akun, belum dipakai akun itu dalam 3 hari (lihat SOP bagian 14 + riwayat Repliz).
   - Utamakan game/alat yang **namanya dikenal** (Roblox, Mobile Legends, Clash Royale, Angry Birds, Plants vs Zombies, eFootball…). Data: `docs/ANALISA-TOP-THREADS.md`.
2. **Tulis draf** ke `drafts/thread/YYYYMMDD-HHMM-<akun>.json` (format di `tools/thread/cek_thread.py`).
   - Post 1 hook ≤3 baris, pola "Aku makin ketagih/ketagihan bina/bikin game sendiri. Kali ni game ala [nama terkenal] untuk kelas [subjek]." + "Cerita dan caranya aku susun kat bawah, ikut urutan."
   - Post 2–9 bernomor 1–8 dengan judul tetap:
     BM: Kenapa aku buat · Cuba main dulu (+ link preview) · Salin prompt (+ contoh tukar [kurungan], prompt di lampiran) · Tampal dalam AI (pilih satu) · Baiki, lepas tu bawa masuk kelas · Nak prompt game lain? (galeri) · Kenapa ramai cikgu ambil yang Pro (+ link Pro) · Nak belajar sama-sama? (grup WA)
     ID: Kenapa aku bikin · Coba main dulu · Salin prompt · Tempel ke AI (pilih satu) · Perbaiki, terus bawa ke kelas · Mau prompt game lain? · Kenapa banyak guru ambil yang Pro · Mau belajar bareng?
   - Prompt lampiran: PERANAN/MATLAMAT/DATA KELAS/CARA MAIN/MOD KELAS/PAPARAN/SOALAN/TEKNIKAL/HASIL (ID: PERAN/TUJUAN/…/TEKNIS/HASIL), isi diambil dari mekanik game aslinya.
3. **Cek otomatis**: `REPLIZ_HELPER=<path mcp.py> python3 tools/thread/posting.py cek <draf>`
   Memeriksa: 9 post + judul bernomor, hook ≤3 baris tanpa link, ≤500 karakter/post, kata bahasa yang salah tempat (BM vs ID), frasa klise AI & "anda", emoji ≤2, link preview hidup (200) dan cocok dengan game, link galeri/Pro/WA sesuai bahasa di post yang benar, "Komen NAK" hanya @auzan_hasfi, struktur prompt lengkap + [kurungan], jadwal di masa depan, game/hook tidak dobel dengan riwayat akun. **GAGAL = tidak boleh diposting.**
4. **Analisa manual (Claude)** — baca keras-keras tiap draf:
   - Ceritanya nyambung dengan mekanik di prompt (nama watak, aturan soal, mode kelas)?
   - Ada satu kalimat murid yang hidup dan masuk akal untuk tahun/kelas itu?
   - Tiga akun tidak kembar (hook, cerita, contoh [kurungan], contoh "baiki" berbeda)?
   - Cek "tidak kelihatan AI" di `docs/GAYA-BAHASA.md` bagian 7.
   Perbaiki draf → ulangi langkah 3 sampai LULUS.
5. **Laporkan draf ke pemilik** (ringkasan per akun: hook, game, jam). Kalau pemilik minta lihat dulu, TUNGGU "setuju".
6. **Posting**: `python3 tools/thread/posting.py kirim <draf>` (cek ulang otomatis, lalu jadwalkan di Repliz; scheduleId disimpan ke draf).
7. **Cek setelah tayang**: `python3 tools/thread/posting.py status <scheduleId>` sampai utama + 8 balasan `success` dan lampiran ada di balasan 3. Kalau ada yang error → `repliz_retry_schedule`.
8. Catat game yang dipakai di SOP bagian 14, commit draf.

## Thread pendek / jadwal massal bank konten (ditambahkan 30 Nov 2026)

Kejadian 30 Nov: 273 post formula (3x sehari s/d 30 Des) dijadwalkan sesi lain pada 29 Nov tanpa cek. Hasilnya tayang jelek: tanpa link galeri/Pro/WA, CTA "Komen VIDEO/PROMPT/GAME" di akun yang tidak punya otomasi, catatan produksi ("Reel: … Threads: …") ikut terposting, hook formula lemah.

Aturan:
1. Jadwal pendek apa pun (SOP D, bank konten, formula Afiq) WAJIB dicek dengan `python3 tools/thread/cek_pendek.py pending.json` sebelum dibuat dan sesudah dijadwalkan.
2. Perbaikan mekanis: `REPLIZ_HELPER=<mcp.py> python3 tools/thread/perbaiki_pendek.py pending.json --lihat 5` (lihat dulu) lalu `--kirim`. Yang diperbaiki: catatan bocor, CTA mati → link langsung sesuai isi kalimat (Prompt Video → lpvideo, Prompt Generator → lptoolsid, Masterclass → lpindo, mentoring → mentoring1on1, template/game → demoprompt), "Mari/anda/bikin" → gaya akun, hook "Saya cuba ubah X jadi Y guna Z" → "Berhenti minta Z 'buatkan Y' terus.", tambah balasan penutup (galeri + Pro + grup WA), topic akun.
3. CTA "Komen …" hanya boleh kata kunci yang ada otomasinya: Threads @auzan_hasfi = TOOLS & NAK. Akun lain: tulis link langsung.
4. Setiap pagi: cek post yang tayang hari itu, tulis ulang hook lemah ("Dulu saya…", "Saya bina game X tanpa…") secara manual kalau sempat.

## Mode sharing + link otomatis saat FYP (8 Des 2026)

- Draf: `"mode": "sharing"`, `"contoh": "preview.edugamelabs.com/..."`, 6–9 post bernomor, tanpa link. Cek tetap `posting.py cek` sampai LULUS.
- Jadwal yang masih pending bisa diganti isinya: `posting.py perbarui drafts/thread/<file>.json` (pakai `scheduleId` di draf).
- Pemantau: `REPLIZ_HELPER=<mcp.py> python3 tools/thread/fyp_link.py` tiap jam (`--coba` = laporan saja). Ambang views ada di `AMBANG` dalam skrip. Hasil dicatat di draf (`link_fyp`).
