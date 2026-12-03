#!/usr/bin/env bash
# Pasang app/ di server Ubuntu 24.04 (Hostinger VPS). Jalankan sebagai root SEKALI, dari folder repo yang sudah disalin ke /opt/edugame.
# Tidak membuka port web ke internet: akses lewat terowongan SSH.
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Jalankan sebagai root"; exit 1; }
[ -f /opt/edugame/app/server.js ] || { echo "Salin repo ke /opt/edugame dulu"; exit 1; }
apt-get update -y
apt-get install -y python3 curl ca-certificates ufw fail2ban
if ! command -v node >/dev/null || [ "$(node -p 'process.versions.node.split(".")[0]')" -lt 18 ]; then
  curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
  apt-get install -y nodejs
fi
id edugame >/dev/null 2>&1 || useradd --system --home /opt/edugame --shell /usr/sbin/nologin edugame
chown -R edugame:edugame /opt/edugame
# berkas rahasia: hanya root yang bisa baca, TIDAK di repo. Isi lewat nano, lalu simpan.
if [ ! -f /etc/edugame.env ]; then
  install -m 600 -o root -g root /opt/edugame/deploy/edugame.env.example /etc/edugame.env
  echo ">> Isi /etc/edugame.env dulu (nano /etc/edugame.env), lalu jalankan skrip ini lagi."; exit 0
fi
grep -q 'GANTI' /etc/edugame.env && { echo "Masih ada nilai GANTI di /etc/edugame.env"; exit 1; }
install -m 644 /opt/edugame/deploy/edugame.service /etc/systemd/system/edugame.service
systemctl daemon-reload && systemctl enable --now edugame
ufw default deny incoming && ufw default allow outgoing && ufw allow OpenSSH && ufw --force enable
systemctl enable --now fail2ban
sleep 2; systemctl --no-pager status edugame | head -8
curl -fsS http://127.0.0.1:8787/api/health >/dev/null 2>&1 && echo "Server hidup. (Health perlu login jika APP_PASSWORD diisi)" || echo "Health membutuhkan login: ini normal jika APP_PASSWORD diisi. Cek: journalctl -u edugame -n 30"
