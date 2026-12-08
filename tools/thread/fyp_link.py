"""Link otomatis saat FYP (permintaan pemilik 8 Des 2026).

Thread mode "sharing" diposting TANPA link (murni berbagi). Skrip ini memantau views tiap
thread sharing; begitu views melewati ambang akun, akun itu membalas post-nya sendiri dengan
link contoh + galeri + Pro + grup WhatsApp. Sekali per post (aman dijalankan berulang).

Pakai:
  export REPLIZ_HELPER=/path/ke/mcp.py        # helper Repliz di luar repo (kunci tidak di repo)
  python3 tools/thread/fyp_link.py            # cek + pasang link kalau lewat ambang
  python3 tools/thread/fyp_link.py --coba     # hanya laporan, tidak memasang apa pun
Jalankan tiap jam (jadwal Claude / cron VPS).
"""
import datetime, glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cek_thread import AKUN, LINK  # noqa: E402
from posting import repliz as _repliz  # noqa: E402

def repliz(tool, args):
    """Seperti posting.repliz, tapi error satu akun tidak menghentikan akun lain."""
    try: return _repliz(tool, args)
    except SystemExit as e: return {"error": str(e)}

# Ambang views "masuk FYP" per akun (median 4 Des: 162 / 1.113 / 152 views). Ubah sesuai data.
AMBANG = {"auzanhasfi": 1000, "auzan_hasfi": 3000, "edugamelabs.id": 500}
UMUR_MAKS_HARI = 7          # post lebih tua dari ini tidak dipantau lagi
DRAF = os.path.join(HERE, "..", "..", "drafts", "thread")

def teks_link(akun, contoh):
    L = LINK[AKUN[akun]["bahasa"]]
    if AKUN[akun]["bahasa"] == "ms":
        return (f"Untuk yang nak cuba terus, ni link-nya:\n\nContoh yang aku bina: {contoh}\n"
                f"Galeri prompt percuma: {L['galeri']}\nPrompt Generator (Pro): {L['pro']}\n"
                f"Grup WhatsApp cikgu: {L['wa']}\n\nSemua produk dan kelas kami: edugamelabs.com")
    return (f"Buat yang mau langsung coba, ini link-nya:\n\nContoh yang aku bikin: {contoh}\n"
            f"Galeri prompt gratis: {L['galeri']}\nPrompt Generator (Pro): {L['pro']}\n"
            f"Grup WhatsApp guru: {L['wa']}\n\nSemua produk dan kelas kami: edugamelabs.com")

def kunci(t):
    return " ".join((t or "").split())[:80].lower()

def main():
    coba = "--coba" in sys.argv
    draf = {}
    for f in glob.glob(os.path.join(DRAF, "*.json")):
        try: d = json.load(open(f))
        except Exception: continue
        if d.get("mode") == "sharing" and d.get("posts"):
            draf[(d["akun"], kunci(d["posts"][0]))] = (f, d)
    if not draf:
        print("Tidak ada draf mode sharing."); return
    batas = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=UMUR_MAKS_HARI)
    for akun in sorted({a for a, _ in draf}):
        aid = AKUN[akun]["id"]
        res = repliz("repliz_list_content", {"accountId": aid})
        if not isinstance(res, dict) or "docs" not in res:
            print(f"@{akun}: gagal membaca konten ({str(res)[:120]})"); continue
        for c in res["docs"]:
            hit = draf.get((akun, kunci(c.get("description"))))
            if not hit: continue
            f, d = hit
            dibuat = datetime.datetime.fromisoformat(c["createdAt"].replace("Z", "+00:00"))
            if dibuat < batas: continue
            if d.get("link_fyp"):
                print(f"@{akun} {d['jadwal_wib']}: link sudah dipasang {d['link_fyp']['at'][:16]}"); continue
            st = repliz("repliz_get_content_statistic", {"contentId": c["id"], "accountId": aid})
            views = int((st or {}).get("views") or 0)
            if views < AMBANG[akun]:
                print(f"@{akun} {d['jadwal_wib']}: {views} views (ambang {AMBANG[akun]}), belum"); continue
            # jaga dobel: kalau di komentar sudah ada link edugamelabs.com, anggap sudah
            km = repliz("repliz_get_content_comments", {"contentId": c["id"], "accountId": aid})
            if "edugamelabs.com" in json.dumps(km if isinstance(km, dict) else {}):
                d["link_fyp"] = {"at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "views": views, "catatan": "sudah ada di komentar"}
                json.dump(d, open(f, "w"), ensure_ascii=False, indent=1); continue
            teks = teks_link(akun, d["contoh"])
            if coba:
                print(f"@{akun} {d['jadwal_wib']}: {views} views, LEWAT ambang -> akan pasang link (mode coba)"); continue
            r = repliz("repliz_create_content_comment", {"contentId": c["id"], "accountId": aid, "text": teks})
            d["link_fyp"] = {"at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "views": views, "hasil": r}
            json.dump(d, open(f, "w"), ensure_ascii=False, indent=1)
            print(f"@{akun} {d['jadwal_wib']}: {views} views -> LINK DIPASANG {r}")

if __name__ == "__main__":
    main()
