"""Cek thread yang SUDAH TAYANG terhadap naskahnya (permintaan pemilik 8 Des 2026).

Tiap jam (jadwal cloud), untuk tiap akun Threads:
  1. Ambil jadwal Repliz yang tayang dalam ~26 jam terakhir.
  2. Status 'error'  -> coba ulang SATU kali (repliz_retry_schedule). Dicatat di file status
     supaya tidak diulang lagi jam berikutnya.
  3. Status 'success' -> bangun ulang thread yang tayang (repliz_list_content type=reply) dan
     bandingkan bagian per bagian dengan naskah di jadwal:
       - jumlah bagian lengkap, tiap bagian punya postId dan benar-benar tayang
       - urutan runtut (tiap bagian membalas bagian sebelumnya)
       - teks sama dengan naskah
       - lampiran (textAttachment/link prompt) ikut tayang
       - nomor bagian berurutan (1., 2., 3. ...) bila naskah memakai nomor
       - thread mode "sharing" (draf di repo) tidak boleh berisi link
  4. Bagian yang hilang/beda HANYA dilaporkan. Tidak pernah posting ulang atau menghapus.

Pakai:
  export REPLIZ_HELPER=/path/ke/mcp.py
  python3 tools/thread/cek_tayang.py            # cek + coba ulang yang error
  python3 tools/thread/cek_tayang.py --coba     # cek saja, tanpa coba ulang
  python3 tools/thread/cek_tayang.py --jam 72   # jendela waktu lain (default 26 jam)
Keluaran: ringkasan; baris "MASALAH" hanya muncul bila ada yang salah.
"""
import datetime as dt, glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from posting import repliz as _repliz  # noqa: E402

AKUN_THREADS = {
    "growwai.id": "6b155c8bbef40366751e6dfd",
    "auzanhasfi": "6afc6588fc43f81b789dbef5",
    "auzan_hasfi": "6afae687fc43f81b7897afd4",
    "edugamelabs.id": "6afc6737fc43f81b789dc479",
}
DRAF = os.path.join(HERE, "..", "..", "drafts", "thread")
STATUS = os.path.join(DRAF, "_cek_tayang_status.json")   # di .gitignore
LINK_RE = re.compile(r"https?://|www\.|\b[\w-]+\.(?:com|net|app|id|my|link)\b", re.I)
WIB = dt.timezone(dt.timedelta(hours=7))

def repliz(tool, args):
    try: return _repliz(tool, args)
    except SystemExit as e: return {"error": str(e)}

def norm(t): return " ".join((t or "").split())

def wib(iso): return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(WIB).strftime("%d %b %H:%M")

def muat_status():
    try: return json.load(open(STATUS))
    except Exception: return {"dicoba_ulang": {}}

def draf_sharing():
    """Hook (80 huruf pertama) dari draf repo bermode sharing."""
    out = set()
    for p in glob.glob(os.path.join(DRAF, "**", "*.json"), recursive=True):
        try: d = json.load(open(p))
        except Exception: continue
        if isinstance(d, dict) and d.get("mode") == "sharing":
            posts = d.get("posts") or []
            hook = posts[0] if posts and isinstance(posts[0], str) else d.get("hook", "")
            if hook: out.add(norm(hook)[:80].lower())
    return out

def balasan_tayang(acc_id, root_ids):
    """Semua balasan milik akun yang rootId-nya ada di root_ids: {postId: item}."""
    hasil, token, halaman = {}, None, 0
    sisa = set(root_ids)
    while halaman < 8:
        a = {"accountId": acc_id, "type": "reply"}
        if token: a["nextToken"] = token
        r = repliz("repliz_list_content", a)
        if "error" in r: return hasil, r["error"]
        for c in r.get("docs", []):
            ai = c.get("additionalInfo") or {}
            if ai.get("rootId") in root_ids: hasil[c["id"]] = c
        token = r.get("nextToken"); halaman += 1
        ada_root = {c["additionalInfo"]["rootId"] for c in hasil.values()}
        if not token or not (sisa - ada_root) and halaman >= 2: break
    return hasil, None

def nomor(teks):
    m = re.match(r"\s*(\d+)\.\s", teks or "")
    return int(m.group(1)) if m else None

def cek_jadwal(s, live, sharing_hooks):
    """Kembalikan daftar masalah satu jadwal yang sudah tayang."""
    m = []
    root = s.get("postId")
    if not root: return ["post utama tidak punya postId (tidak tayang?)"]
    parts = [s.get("description", "")] + [r.get("description", "") for r in s.get("replies", [])]
    sharing = norm(parts[0])[:80].lower() in sharing_hooks
    sebelum = root
    for i, r in enumerate(s.get("replies", []), start=2):
        label = f"bagian {i}"
        pid = r.get("postId")
        if r.get("status") != "success" or not pid:
            m.append(f"{label} TIDAK tayang (status {r.get('status')})"); sebelum = None; continue
        c = live.get(pid)
        if not c: m.append(f"{label} tidak ditemukan di Threads (postId {pid})"); sebelum = pid; continue
        ai = c.get("additionalInfo") or {}
        if sebelum and ai.get("parentId") != sebelum:
            m.append(f"{label} urutan salah: membalas {ai.get('parentId')}, seharusnya {sebelum}")
        if norm(c.get("description")) != norm(r.get("description")):
            m.append(f"{label} teks beda dari naskah: tayang \"{norm(c.get('description'))[:60]}\"")
        ta = r.get("textAttachment") or {}
        if (ta.get("text") or ta.get("link")) and not c.get("textAttachment"):
            m.append(f"{label} lampiran prompt/link HILANG")
        sebelum = pid
    # nomor runtut
    nums = [(i + 1, nomor(t)) for i, t in enumerate(parts) if nomor(t) is not None]
    for (ia, a), (ib, b) in zip(nums, nums[1:]):
        if b != a + 1: m.append(f"penomoran loncat: bagian {ia} nomor {a} lalu bagian {ib} nomor {b}")
    if sharing:
        for i, t in enumerate(parts, start=1):
            if LINK_RE.search(t or ""): m.append(f"bagian {i} berisi link padahal mode sharing")
    return m

def main():
    coba = "--coba" in sys.argv
    jam = int(sys.argv[sys.argv.index("--jam") + 1]) if "--jam" in sys.argv else 26
    now = dt.datetime.now(dt.timezone.utc)
    st = muat_status(); sharing_hooks = draf_sharing()
    laporan, ok, berjalan = [], 0, 0
    for nama, acc in AKUN_THREADS.items():
        r = repliz("repliz_list_schedules", {"accountIds": [acc], "limit": 100,
                   "fromDate": (now - dt.timedelta(hours=jam)).isoformat(), "toDate": now.isoformat()})
        if "error" in r: laporan.append(f"@{nama}: gagal membaca jadwal: {r['error'][:150]}"); continue
        rinci = []
        for d in r.get("docs", []):
            s = repliz("repliz_get_schedule", {"scheduleId": d["_id"]})
            if "error" not in s: rinci.append(s)
        selesai = [s for s in rinci if s.get("status") == "success"]
        live, err = balasan_tayang(acc, {s["postId"] for s in selesai if s.get("postId")})
        if err: laporan.append(f"@{nama}: gagal membaca balasan tayang: {err[:150]}")
        for s in sorted(rinci, key=lambda x: x["scheduleAt"]):
            sid, waktu = s["_id"], wib(s["scheduleAt"])
            n = 1 + len(s.get("replies", []))
            st_ = s.get("status"); rs = [x.get("status") for x in s.get("replies", [])]
            if st_ == "error" or "error" in rs:
                if sid in st["dicoba_ulang"]:
                    laporan.append(f"@{nama} {waktu} ({sid}): MASALAH masih error setelah dicoba ulang "
                                   f"{st['dicoba_ulang'][sid]}. Perlu dicek manual (akun/token?).")
                elif (now - dt.datetime.fromisoformat(s["scheduleAt"].replace("Z", "+00:00"))).total_seconds() > 3 * 3600:
                    laporan.append(f"@{nama} {waktu} ({sid}): MASALAH status error, sudah lewat 3 jam jadi TIDAK "
                                   f"dicoba ulang otomatis (biar konten lama tidak tiba-tiba tayang)")
                elif coba:
                    laporan.append(f"@{nama} {waktu} ({sid}): MASALAH status error (mode --coba, tidak dicoba ulang)")
                else:
                    rr = repliz("repliz_retry_schedule", {"scheduleId": sid})
                    st["dicoba_ulang"][sid] = now.astimezone(WIB).strftime("%d %b %H:%M WIB")
                    hasil = "gagal: " + rr["error"][:120] if "error" in rr else "terkirim, dicek lagi jam depan"
                    if "error" in rr and "token" in rr["error"].lower(): hasil += " -> akun perlu disambung ulang di Repliz"
                    laporan.append(f"@{nama} {waktu} ({sid}): MASALAH Repliz error, dicoba ulang 1x ({hasil})")
                continue
            if st_ in ("pending", "process") or "pending" in rs or "process" in rs:
                telat = (now - dt.datetime.fromisoformat(s["scheduleAt"].replace("Z", "+00:00"))).total_seconds() / 60
                total_delay = sum(int(x.get("delay") or 0) for x in s.get("replies", []))
                if telat > total_delay + 30:
                    laporan.append(f"@{nama} {waktu} ({sid}): MASALAH macet di status {st_}/{rs} "
                                   f"{int(telat)} menit setelah jadwal")
                else: berjalan += 1
                continue
            masalah = cek_jadwal(s, live, sharing_hooks)
            if masalah:
                laporan.append(f"@{nama} {waktu} ({sid}, {n} bagian): MASALAH\n    - " + "\n    - ".join(masalah)
                               + (f"\n    link: {s['postUrl']}" if s.get("postUrl") else ""))
            else: ok += 1
    if not coba:
        os.makedirs(DRAF, exist_ok=True)
        json.dump(st, open(STATUS, "w"), indent=1, ensure_ascii=False)
    print(f"Cek thread tayang {now.astimezone(WIB):%d %b %H:%M} WIB (jendela {jam} jam): "
          f"{ok} thread lengkap & runtut, {berjalan} masih berjalan, "
          f"{sum('MASALAH' in x for x in laporan)} bermasalah.")
    for x in laporan: print("-", x)

if __name__ == "__main__":
    main()
