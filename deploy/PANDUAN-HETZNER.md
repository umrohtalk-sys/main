# Pasang di Hetzner (tanpa MCP, tanpa membuka web ke internet)

Aman karena halaman web hanya bisa dibuka lewat terowongan SSH dari Mac-mu. Hanya port SSH yang terbuka.
**Belum diuji di server Hetzner sungguhan.** Skrip lulus cek sintaks dan semua tes dijalankan di sini. Ikuti dengan urutan ini dan laporkan setiap pesan error.

## 1. Buat server (di console.hetzner.cloud)
1. Buat Project, lalu **Add Server**: Ubuntu 24.04, tipe terkecil yang tersedia (shared vCPU, RAM 2 GB sudah lebih dari cukup; aplikasi memakai ±100 MB).
2. Lokasi: pilih Eropa (Nuremberg/Helsinki). Jaraknya tidak berpengaruh untuk aplikasi ini, dan sumber yang saya baca menyebut kapasitas Singapura terbatas.
3. **SSH key**: di Terminal Mac jalankan `ssh-keygen -t ed25519`, lalu salin isi `~/.ssh/id_ed25519.pub` ke kolom SSH Key. Jangan pilih login kata sandi.
4. Catat alamat IP servernya.

## 2. Salin repo dari Mac
```
ssh root@IP "mkdir -p /opt/edugame"
rsync -a --exclude .git ./ root@IP:/opt/edugame/
```
(jalankan dari folder repo `main`)

## 3. Pasang
```
ssh root@IP
bash /opt/edugame/deploy/hetzner-setup.sh      # putaran 1: membuat /etc/edugame.env
nano /etc/edugame.env                          # isi semua nilai GANTI, simpan
bash /opt/edugame/deploy/hetzner-setup.sh      # putaran 2: menyalakan layanan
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
