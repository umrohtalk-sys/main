"""Posting draf thread lewat Repliz, HANYA kalau cek_thread.py lulus.

Pakai:
  python3 tools/thread/posting.py cek   drafts/thread/<file>.json      # tarik riwayat akun + jalankan pemeriksa
  python3 tools/thread/posting.py kirim drafts/thread/<file>.json      # cek ulang, lalu jadwalkan di Repliz
  python3 tools/thread/posting.py perbarui drafts/thread/<file>.json   # ganti isi jadwal pending (scheduleId di draf)
  python3 tools/thread/posting.py status <scheduleId>                  # cek hasil setelah tayang

Butuh helper MCP Repliz di luar repo (kunci TIDAK boleh di repo):
  export REPLIZ_HELPER=/path/ke/mcp.py   (dipanggil: python3 $REPLIZ_HELPER repliz <tool> '<json>')
"""
import json, os, subprocess, sys, datetime, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cek_thread import AKUN  # noqa: E402

def repliz(tool, args):
    helper = os.environ.get("REPLIZ_HELPER")
    if not helper:
        # Tanpa helper: pakai klien di repo dengan kunci dari environment (GitHub Actions secret).
        import repliz_mcp
        if not repliz_mcp.tersedia():
            sys.exit("Kunci Repliz belum ada: set REPLIZ_ACCESS_KEY + REPLIZ_SECRET_KEY, atau REPLIZ_HELPER.")
        try: teks = repliz_mcp.panggil_teks(tool, args)
        except Exception as e: sys.exit(f"Repliz error: {e}")
        try: return json.loads(teks)
        except Exception:
            if "error" not in teks.lower(): return {"raw": teks.strip()[:300]}
            sys.exit(f"Repliz error: {teks[-300:]}")
    o = subprocess.run(["python3", helper, "repliz", tool, json.dumps(args)], capture_output=True, text=True,
                       cwd=os.path.dirname(helper))
    try: return json.loads(o.stdout)
    except Exception:
        # update_schedule kadang membalas teks biasa (bukan JSON) walau berhasil
        if o.returncode == 0 and "error" not in o.stdout.lower(): return {"raw": o.stdout.strip()[:300]}
        sys.exit(f"Repliz error: {o.stdout[-300:]} {o.stderr[-300:]}")

def riwayat(akun_id):
    d = repliz("repliz_list_content", {"accountId": akun_id})
    return {"posts": [{"at": p["createdAt"], "text": (p.get("description") or "")} for p in d.get("docs", [])[:25]]}

def cek(path):
    d = json.load(open(path))
    r = riwayat(AKUN[d["akun"]]["id"])
    # tambahkan isi thread lengkap riwayat ke teks supaya slug game ikut terbaca
    sched = repliz("repliz_list_schedules", {"accountIds": [AKUN[d["akun"]]["id"]], "status": "success", "limit": 10})
    for s in (sched.get("docs", sched) if isinstance(sched, dict) else sched):
        txt = (s.get("description") or "") + "\n" + "\n".join(x.get("description", "") for x in s.get("replies", []))
        r["posts"].append({"at": s.get("scheduleAt", ""), "text": txt})
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False); json.dump(r, f); f.close()
    return subprocess.run(["python3", os.path.join(HERE, "cek_thread.py"), path, f.name]).returncode

def kirim(path):
    if cek(path) != 0: sys.exit("Draf GAGAL cek. Perbaiki dulu, tidak diposting.")
    d = json.load(open(path)); a = AKUN[d["akun"]]
    t = datetime.datetime.strptime(d["jadwal_wib"], "%Y-%m-%d %H:%M") - datetime.timedelta(hours=7)
    replies = []
    for i, p in enumerate(d["posts"][1:], start=1):
        r = {"type": "text", "description": p, "delay": 0}
        if i == 3: r["textAttachment"] = {"text": d["prompt"], "link": ""}
        replies.append(r)
    res = repliz("repliz_create_schedule", {"accountId": a["id"], "type": "text", "topic": a["topic"],
                 "description": d["posts"][0], "scheduleAt": t.strftime("%Y-%m-%dT%H:%M:00.000Z"), "replies": replies})
    print("TERJADWAL", d["akun"], d["jadwal_wib"], "WIB", res)
    d["scheduleId"] = res.get("scheduleId"); json.dump(d, open(path, "w"), ensure_ascii=False, indent=1)

def perbarui(path):
    """Ganti isi jadwal yang MASIH pending (scheduleId di draf) dengan isi draf, setelah lulus cek."""
    if cek(path) != 0: sys.exit("Draf GAGAL cek. Perbaiki dulu, tidak diperbarui.")
    d = json.load(open(path)); sid = d.get("scheduleId") or d.get("ganti_scheduleId")
    if not sid: sys.exit("Draf belum punya scheduleId/ganti_scheduleId. Pakai 'kirim'.")
    lama = repliz("repliz_get_schedule", {"scheduleId": sid})
    if lama.get("status") != "pending": sys.exit(f"Jadwal {sid} berstatus {lama.get('status')}, tidak bisa diganti.")
    t = datetime.datetime.strptime(d["jadwal_wib"], "%Y-%m-%d %H:%M") - datetime.timedelta(hours=7)
    replies = []
    for i, p in enumerate(d["posts"][1:], start=1):
        r = {"type": "text", "description": p, "delay": 0}
        if i == 3: r["textAttachment"] = {"text": d["prompt"], "link": ""}
        replies.append(r)
    res = repliz("repliz_update_schedule", {"scheduleId": sid, "type": "text", "topic": AKUN[d["akun"]]["topic"],
                 "description": d["posts"][0], "scheduleAt": t.strftime("%Y-%m-%dT%H:%M:00.000Z"), "replies": replies})
    print("DIPERBARUI", d["akun"], d["jadwal_wib"], "WIB", sid, str(res)[:200])
    d["scheduleId"] = sid; json.dump(d, open(path, "w"), ensure_ascii=False, indent=1)

def status(sid):
    d = repliz("repliz_get_schedule", {"scheduleId": sid})
    rs = [r.get("status") for r in d.get("replies", [])]
    att = [i for i, r in enumerate(d.get("replies", []), 1) if (r.get("textAttachment") or {}).get("text")]
    print(d.get("account", {}).get("name"), d.get("scheduleAt"), "utama:", d.get("status"), "balasan:", rs,
          "lampiran di balasan", att, d.get("errorMessage") or "")

if __name__ == "__main__":
    cmd, arg = sys.argv[1], sys.argv[2]
    {"cek": lambda: sys.exit(cek(arg)), "kirim": lambda: kirim(arg), "perbarui": lambda: perbarui(arg), "status": lambda: status(arg)}[cmd]()
