# Pasang di Hostinger VPS (diatur Claude lewat MCP, tanpa membuka web ke internet)

Halaman web hanya bisa dibuka lewat terowongan SSH dari Mac-mu. Hanya port SSH yang terbuka.
**Belum diuji di VPS Hostinger sungguhan.** Skrip lulus cek sintaks dan semua tes dijalankan di sini. Laporkan setiap pesan error.

## 0. Sekali saja: akun dan MCP (kamu yang mengerjakan)
1. Beli **VPS Hostinger** di hPanel: Ubuntu 24.04 (OS polos, tanpa panel tambahan), paket terkecil sudah cukup (aplikasi ±100 MB). Cek harga perpanjangan, karena harga awal sering promo.
2. Saat membuat VPS, **tempel SSH key** dari Mac (`ssh-keygen -t ed25519`, lalu salin isi `~/.ssh/id_ed25519.pub`). Jangan pakai login kata sandi saja.
3. Buat **token API Hostinger** di hPanel. Simpan hanya untuk dirimu. Jangan tempel di chat.
4. Tambahkan server MCP Hostinger ke Claude lewat pengaturan konektor/MCP (alamat resmi `mcp.hostinger.com`, panduan: hostinger.com/support, "Hostinger API MCP Server"), dan masukkan token di sana. Perintah beli VPS jangan diizinkan otomatis.
5. Kabari saya. Saya periksa daftar alatnya, lalu coba **status, berhenti, dan mulai** di VPS ini sebelum pasang apa pun.

## 1. Catat alamat IP VPS dari hPanel

## 2. Salin repo dari Mac
```
ssh root@IP "mkdir -p /opt/edugame"
rsync -a --exclude .git ./ root@IP:/opt/edugame/
```
(jalankan dari folder repo `main`)

## 3. Pasang
```
ssh root@IP
bash /opt/edugame/deploy/setup-vps.sh      # putaran 1: membuat /etc/edugame.env
nano /etc/edugame.env                          # isi semua nilai GANTI, simpan
bash /opt/edugame/deploy/setup-vps.sh      # putaran 2: menyalakan layanan
```
Isi `/etc/edugame.env`: kata sandi login baru, token bot **baru** dari @BotFather, chat id kamu, dan kunci Repliz. Berkas itu hanya bisa dibaca root dan tidak masuk git. Biarkan `LIVE=0`.

## 4. Buka halamannya
Di Mac: `ssh -L 8787:127.0.0.1:8787 root@IP`, lalu buka http://localhost:8787 dan masuk dengan kata sandi tadi.

## 5. Perintah berguna
- Log: `journalctl -u edugame -f`
- Mulai ulang: `systemctl restart edugame`
- Ubah rahasia: `nano /etc/edugame.env` lalu mulai ulang

## Yang BELUM ada (jujur)
- Langkah "Buat draf" masih memakai draf 2 Des yang sudah ada di `drafts/thread/`. Pembuatan draf baru (Claude/Haiku/Sonnet) belum dibangun.
- Unggah ke Repliz dan laporan ke Telegram masih mode uji walau `LIVE=1`. Kirim pratinjau dan baca tombol Telegram sudah jalan dan sudah diuji dengan Telegram palsu.
- Jangan ubah `LIVE=1` sebelum pemilik menyetujui setelah uji di server.
