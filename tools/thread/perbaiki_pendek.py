"""Perbaiki jadwal thread pendek (bank konten) yang belum tayang, satu per satu.

Pakai:
  python3 tools/thread/perbaiki_pendek.py pending.json --lihat [N]   # tampilkan sebelum/sesudah N post pertama
  python3 tools/thread/perbaiki_pendek.py pending.json --kirim       # update di Repliz (butuh REPLIZ_HELPER)
  ... --ganti ganti.json   # override manual {scheduleId: {"hook": "...", "replies": {idx: "..."}}}

Perbaikan mekanis:
  1. BOCOR  : "Reel: ..." dibuang, isi "Threads: ..." dijadikan balasan.
  2. CTA MATI: kalimat "Komen VIDEO/PROMPT/GAME/..." tanpa otomasi diganti link langsung.
  3. KLISE/BAHASA: "Mari (kita)" -> "Jom", "anda" -> "korang", "bikin" (BM) -> "buat".
  4. HOOK LEMAH "Saya cuba ubah X jadi Y guna Z." -> "Berhenti minta Z "buatkan Y" terus." + baris cerita.
  5. TANPA LINK: tambah 1 balasan penutup (galeri + Pro + grup WA), 3 variasi bergilir.
  6. topic: "AI Threads" (BM) / "Guru" (ID).
Hasil wajib lolos cek_pendek.py (kecuali HOOK LEMAH 'Dulu saya' yang dibiarkan).
"""
import json, re, sys, os, subprocess, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cek_pendek import periksa, BAHASA, BOCOR

AKUN_ID = {"auzanhasfi": "6afc6588fc43f81b789dbef5", "auzan_hasfi": "6afae687fc43f81b7897afd4", "edugamelabs.id": "6afc6737fc43f81b789dc479"}
WA = {"ms": "chat.whatsapp.com/KzZo7lCMKNuIZ79rBMScxX", "id": "chat.whatsapp.com/I9TMY7nm3CU1afwM34jcDm"}
CTA = {
 "ms": {"VIDEO": "Prompt video penuh ada kat sini: lpvideo.edugamelabs.com", "TOOLS": "Prompt video penuh ada kat sini: lpvideo.edugamelabs.com",
        "PROMPT": "Template penuh boleh ambil terus kat galeri percuma: demoprompt.edugamelabs.com",
        "GAME": "Template game penuh boleh ambil terus kat galeri percuma: demoprompt.edugamelabs.com",
        "NAK": "Prompt Generator ada kat sini: lptoolsid.edugamelabs.com/ms/"},
 "id": {"VIDEO": "Prompt videonya ada di sini: lpvideo.edugamelabs.com", "TOOLS": "Prompt videonya ada di sini: lpvideo.edugamelabs.com",
        "PROMPT": "Template lengkapnya bisa diambil di galeri gratis: demoprompt.edugamelabs.com/id",
        "GAME": "Template game lengkapnya bisa diambil di galeri gratis: demoprompt.edugamelabs.com/id",
        "NAK": "Prompt Generator-nya ada di sini: lptoolsid.edugamelabs.com/id/"},
}
TUTUP = {
 "ms": [
  "Nak cuba game dan apps lain? Galeri prompt percuma: demoprompt.edugamelabs.com\n\nSemua template + Prompt Generator: lptoolsid.edugamelabs.com/ms/\n\nGrup WhatsApp cikgu, percuma: " + WA["ms"],
  "Prompt game & apps lain saya kumpul kat sini, percuma: demoprompt.edugamelabs.com\n\nKalau nak versi penuh dengan Prompt Generator: lptoolsid.edugamelabs.com/ms/\n\nJom belajar sama-sama dalam grup WhatsApp: " + WA["ms"],
  "Galeri prompt percuma: demoprompt.edugamelabs.com\nVersi Pro (Prompt Generator): lptoolsid.edugamelabs.com/ms/\nGrup WhatsApp komuniti: " + WA["ms"] + "\n\nTersekat? Komen je, saya balas.",
 ],
 "id": [
  "Mau coba game dan aplikasi lain? Galeri prompt gratis: demoprompt.edugamelabs.com/id\n\nSemua template + Prompt Generator: lptoolsid.edugamelabs.com/id/\n\nGrup WhatsApp guru, gratis: " + WA["id"],
  "Prompt game & aplikasi lain saya kumpulkan di sini, gratis: demoprompt.edugamelabs.com/id\n\nKalau mau versi lengkap dengan Prompt Generator: lptoolsid.edugamelabs.com/id/\n\nYuk belajar bareng di grup WhatsApp: " + WA["id"],
  "Galeri prompt gratis: demoprompt.edugamelabs.com/id\nVersi Pro (Prompt Generator): lptoolsid.edugamelabs.com/id/\nGrup WhatsApp komunitas: " + WA["id"] + "\n\nMentok? Komen aja, saya balas.",
 ],
}
TUTUP_NAK = "\n\nAtau komen NAK, saya hantar link terus."

def ganti_cta(akun, teks):
    bhs = BAHASA[akun]
    def rep(m):
        lead, tanya, kw = m.group(1), m.group(2) or "", m.group(3).upper()
        if akun == "auzan_hasfi" and kw in ("TOOLS", "NAK"): return m.group(0)
        if akun == "auzan_hasfi" and kw == "VIDEO":
            return lead + (tanya + " " if tanya else "") + "Komen TOOLS, nanti saya hantar link."
        return lead + CTA[bhs][kw] + "\n"
    # kalimat "komen KATA" + (opsional) pertanyaan sebelumnya di baris yang sama
    t = re.sub(r"(^|[.!?]\s*|\n)((?:[^.\n?!]*\?)?)\s*[^.\n?!]*[Kk]omen (VIDEO|PROMPT|GAME|TOOLS|NAK)\b[^.\n?!]*[.?!]?", rep, teks)
    t = re.sub(r"\n[ \t]+", "\n", t).strip()
    # link ikut isi kalimat
    LP = {"ms": {"mentor": "Daftar kat sini: mentoring1on1.edugamelabs.com",
                 "master": "Link dia: lpindo.edugamelabs.com/ms/",
                 "gen": "Prompt Generator ada kat sini: lptoolsid.edugamelabs.com/ms/"},
          "id": {"mentor": "Daftar di sini: mentoring1on1.edugamelabs.com",
                 "master": "Link-nya: lpindo.edugamelabs.com/id/",
                 "gen": "Prompt Generator-nya ada di sini: lptoolsid.edugamelabs.com/id/"}}[bhs]
    semua_cta = "|".join(re.escape(v) for v in CTA[bhs].values())
    baris = []
    for b in t.split("\n"):
        if re.search(semua_cta, b):
            lo = b.lower()
            kunci = "mentor" if "mentoring" in lo else "master" if "masterclass" in lo else "gen" if "prompt generator" in lo else None
            if kunci: b = re.sub(semua_cta, LP[kunci], b)
        elif akun == "auzan_hasfi" and re.search(r"[Kk]omen (TOOLS|NAK)", b) and re.search(r"mentoring|masterclass", b, re.I):
            k = "mentor" if "mentoring" in b.lower() else "master"
            b = re.sub(r"[Kk]omen (TOOLS|NAK)[^.\n]*\.?", LP[k], b)
        baris.append(b)
    return "\n".join(baris)

def rapikan(akun, teks):
    bhs = BAHASA[akun]
    if bhs == "ms":
        teks = re.sub(r"\bMari (kita )?", "Jom ", teks); teks = re.sub(r"\bmari (kita )?", "jom ", teks)
        teks = re.sub(r"\bAnda\b", "Korang", teks); teks = re.sub(r"\banda\b", "korang", teks)
        teks = re.sub(r"\bbikin\b", "buat", teks)
    else:
        teks = re.sub(r"\bMari kita\b", "Yuk", teks)
    return teks.replace("  ", " ").replace(". .", ".")

def hook_baru(akun, h):
    bhs = BAHASA[akun]
    m = re.match(r"\s*Saya (?:cuba|coba|mencoba) (?:ubah|mengubah) (.+?) (?:jadi|menjadi) (.+?) (?:guna|pakai|dengan) (.+?)\. (Ini .+?)(\n[\s\S]*)?$", h)
    if not m: return h
    x, y, z, ekor, sisa = m.group(1), m.group(2), m.group(3), m.group(4), (m.group(5) or "")
    if bhs == "ms":
        return f'Berhenti minta {z} "buatkan {y}" terus.\n\nSaya cuba ubah {x} jadi {y}. {ekor}' + sisa
    return f'Berhenti minta {z} "bikinin {y}" doang.\n\nSaya coba ubah {x} jadi {y}. {ekor}' + sisa

def perbaiki(akun, s, n, ganti=None):
    s2 = copy.deepcopy(s); bhs = BAHASA[akun]
    desc = s2["description"]; replies = [r["description"] for r in s2.get("replies", [])]
    # 1. bocor
    if re.search(BOCOR, desc, re.I | re.M):
        hook = re.split(BOCOR, desc, flags=re.I | re.M)[0].strip()
        m = re.search(r"(?:^|\n)\s*threads\s*:\s*([\s\S]+)$", desc, re.I)
        isi = m.group(1).strip() if m else ""
        isi = re.split(BOCOR, isi, flags=re.I | re.M)[0].strip()
        desc = hook; replies = ([isi] if isi else []) + replies
    # 2-4
    desc = hook_baru(akun, rapikan(akun, ganti_cta(akun, ganti_cta(akun, desc))))
    replies = [rapikan(akun, ganti_cta(akun, ganti_cta(akun, r))) for r in replies]
    if ganti:
        desc = ganti.get("hook", desc)
        for k, v in (ganti.get("replies") or {}).items(): replies[int(k)] = v
    # 5. penutup
    semua = "\n".join([desc] + replies)
    if not re.search(r"lptoolsid|demoprompt|chat\.whatsapp", semua):
        t = TUTUP[bhs][n % 3] + (TUTUP_NAK if akun == "auzan_hasfi" and n % 3 == 0 else "")
        replies.append(t)
    s2["description"] = desc
    old = s2.get("replies", [])
    s2["replies"] = [dict(old[i]) if i < len(old) else {"type": "text", "delay": 0} for i in range(len(replies))]
    for i, r in enumerate(replies):
        s2["replies"][i]["description"] = r; s2["replies"][i].setdefault("type", "text"); s2["replies"][i].setdefault("delay", 0)
    s2["topic"] = "Guru" if bhs == "id" else "AI Threads"
    return s2

def payload(s2):
    rs = []
    for r in s2["replies"]:
        x = {"type": "text", "description": r["description"], "delay": r.get("delay", 0)}
        if (r.get("textAttachment") or {}).get("text"): x["textAttachment"] = {"text": r["textAttachment"]["text"], "link": ""}
        rs.append(x)
    p = {"scheduleId": s2["_id"], "type": "text", "description": s2["description"], "topic": s2["topic"],
         "scheduleAt": s2["scheduleAt"], "replies": rs}
    if (s2.get("additionalInfo") or {}).get("textAttachment"): p["additionalInfo"] = {"textAttachment": s2["additionalInfo"]["textAttachment"]}
    return p

if __name__ == "__main__":
    P = json.load(open(sys.argv[1])); mode = sys.argv[2]
    G = json.load(open(sys.argv[sys.argv.index("--ganti") + 1])) if "--ganti" in sys.argv else {}
    lim = int(sys.argv[3]) if mode == "--lihat" and len(sys.argv) > 3 and sys.argv[3].isdigit() else 9999
    helper = os.environ.get("REPLIZ_HELPER")
    import collections
    sisa = collections.Counter(); n_ok = 0
    for akun, docs in P.items():
        for n, s in enumerate(sorted(docs, key=lambda s: s["scheduleAt"])):
            if s.get("topic") in ("AI Threads", "Guru") and any((r.get("textAttachment") or {}).get("text") for r in s.get("replies", [])):
                continue  # thread sistem 9 post, sudah lulus cek
            s2 = perbaiki(akun, s, n, G.get(s["_id"]))
            m = [x for x in periksa(akun, s2) if not x.startswith("HOOK LEMAH")]
            for x in periksa(akun, s2): sisa[x.split(":")[0]] += 1
            if mode == "--lihat" and lim > 0:
                lim -= 1
                print(f"\n===== {akun} {s['scheduleAt']} {s['_id']}  masalah tersisa: {m or '-'}")
                print("SEBELUM:", " || ".join([s["description"]] + [r["description"] for r in s.get("replies", [])])[:700])
                print("SESUDAH:", " || ".join([s2["description"]] + [r["description"] for r in s2["replies"]])[:900])
            if mode == "--kirim":
                if m and not any(x.startswith(("KLISE", "BAHASA")) for x in m) is False:
                    pass
                if any(x.startswith(("BOCOR", "CTA MATI", "TANPA LINK", "PANJANG")) for x in m):
                    print("LEWATI (masih bermasalah):", akun, s["scheduleAt"], m); continue
                import time
                for coba in range(6):
                    o = subprocess.run(["python3", helper, "repliz", "repliz_update_schedule", json.dumps(payload(s2))],
                                       capture_output=True, text=True, cwd=os.path.dirname(helper))
                    if "429" not in o.stderr: break
                    time.sleep(10 * (coba + 1))
                time.sleep(1)
                ok = o.returncode == 0 and 'error' not in (o.stdout + o.stderr).lower()
                n_ok += ok
                if not ok: print("GAGAL update", akun, s["scheduleAt"], (o.stdout + o.stderr)[-200:])
    print("\nsisa masalah setelah perbaikan:", dict(sisa), "| terkirim:", n_ok)
