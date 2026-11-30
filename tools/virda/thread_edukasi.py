"""Thread edukasi Bidan Virda (Threads @bidanvirdaa) — draf, cek, kirim ke Repliz.

Pakai:
  python3 tools/virda/thread_edukasi.py cek   drafts/thread/virda/edukasi-202612.json
  python3 tools/virda/thread_edukasi.py kirim drafts/thread/virda/edukasi-202612.json   (butuh env REPLIZ_HELPER)
  python3 tools/virda/thread_edukasi.py status drafts/thread/virda/edukasi-202612.json
Pola: hook (≤3 baris, tanpa link) → 5 poin bernomor → artikel sumber → pricelist bidanvirda.edugamelabs.com.
"""
import json, os, re, subprocess, sys, time, datetime as dt

ACC = "6afc6815fc43f81b789dc731"
PRICELIST = "bidanvirda.edugamelabs.com"
KLISE = r"\banda\b|berikut adalah|di era digital|yuk simak|kesimpulannya|penting untuk diingat|\bkorang\b|\bnak\b"

def cek(t):
    m = []
    p = t["posts"]
    if len(p) != 8: m.append(f"jumlah post {len(p)} (harus 8)")
    h = p[0]
    if len([b for b in h.splitlines() if b.strip()]) > 3 or len(h) > 220: m.append("hook terlalu panjang")
    if "http" in h: m.append("hook berisi link")
    for i in range(1, 6):
        if not p[i].startswith(f"{i}."): m.append(f"post {i+1} tidak bernomor {i}.")
    if not re.search(r"https?://", p[6]): m.append("post 7 tanpa link artikel")
    if PRICELIST not in p[7]: m.append("post 8 tanpa link pricelist")
    for i, x in enumerate(p, 1):
        if len(x) > 500: m.append(f"post {i} {len(x)} karakter")
        k = re.findall(KLISE, x.lower())
        if k: m.append(f"post {i} klise/bahasa lain {k}")
        if re.search(r"rp ?\d|\d+ ?(rb|ribu|k)\b", x.lower()): m.append(f"post {i} menyebut harga (jangan, harga ada di pricelist)")
    w = dt.datetime.strptime(t["jadwal_wib"], "%Y-%m-%d %H:%M")
    if w <= dt.datetime.utcnow() + dt.timedelta(hours=7): m.append("jadwal sudah lewat")
    return m

def repliz(tool, args):
    for c in range(5):
        r = subprocess.run(["python3", os.environ["REPLIZ_HELPER"], "repliz", tool, json.dumps(args)], capture_output=True, text=True)
        out = r.stdout.strip()
        if "429" in out or r.returncode: time.sleep(5 * (c + 1)); continue
        try: return json.loads(out[out.index("{"):])
        except ValueError: return {"raw": out}
    return {"error": out}

if __name__ == "__main__":
    cmd, path = sys.argv[1], sys.argv[2]
    D = json.load(open(path))
    gagal = 0
    for t in D:
        if cmd == "cek":
            m = cek(t); gagal += bool(m)
            print(t["jadwal_wib"], t["judul"], "LULUS" if not m else m)
        elif cmd == "kirim":
            if t.get("scheduleId"): print("sudah", t["judul"]); continue
            if cek(t): print("BELUM LULUS", t["judul"]); gagal += 1; continue
            w = dt.datetime.strptime(t["jadwal_wib"], "%Y-%m-%d %H:%M") - dt.timedelta(hours=7)
            res = repliz("repliz_create_schedule", {"accountId": ACC, "type": "text", "topic": "Parenting",
                         "description": t["posts"][0], "scheduleAt": w.strftime("%Y-%m-%dT%H:%M:00.000Z"),
                         "replies": [{"type": "text", "description": x, "delay": 0} for x in t["posts"][1:]]})
            t["scheduleId"] = res.get("scheduleId"); print("TERJADWAL", t["jadwal_wib"], t["judul"], res)
            json.dump(D, open(path, "w"), ensure_ascii=False, indent=1); time.sleep(2)
        elif cmd == "status" and t.get("scheduleId"):
            d = repliz("repliz_get_schedule", {"scheduleId": t["scheduleId"]})
            print(t["jadwal_wib"], t["judul"], d.get("status"), [r.get("status") for r in d.get("replies", [])], d.get("errorMessage") or "")
    sys.exit(1 if gagal else 0)
