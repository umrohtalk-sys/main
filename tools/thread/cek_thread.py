"""Pemeriksa draf thread pola 9 post (rujukan: escape room @auzanhasfi DgSSz8_iSEA).

Pakai:  python3 tools/thread/cek_thread.py drafts/thread/<file>.json [riwayat.json]
Keluar 0 = LULUS (boleh posting), 1 = ada GAGAL (wajib diperbaiki dulu).

Format draf (JSON):
{
  "akun": "auzanhasfi" | "auzan_hasfi" | "edugamelabs.id",
  "jadwal_wib": "2026-11-30 19:50",
  "game": "slug-preview-game",
  "posts": ["hook", "1. ...", "2. ...", ..., "8. ..."],   # tepat 9
  "prompt": "teks prompt panjang untuk lampiran post 4"
}
riwayat.json (opsional, dibuat posting.py): {"posts": [{"at": iso, "text": "..."}]} post terakhir akun itu.
"""
import json, re, sys, datetime, urllib.request

AKUN = {
    "auzanhasfi":     {"bahasa": "ms", "id": "6afc6588fc43f81b789dbef5", "topic": "AI Threads"},
    "auzan_hasfi":    {"bahasa": "ms", "id": "6afae687fc43f81b7897afd4", "topic": "AI Threads"},
    "edugamelabs.id": {"bahasa": "id", "id": "6afc6737fc43f81b789dc479", "topic": "Guru"},
}
JUDUL = {
    "ms": ["Kenapa aku buat", "Cuba main dulu", "Salin prompt", "Tampal dalam AI", "Baiki", "Nak prompt game lain",
           "Kenapa ramai cikgu ambil yang Pro", "Nak belajar sama-sama"],
    "id": ["Kenapa aku bikin", "Coba main dulu", "Salin prompt", "Tempel ke AI", "Perbaiki", "Mau prompt game lain",
           "Kenapa banyak guru ambil yang Pro", "Mau belajar bareng"],
}
LINK = {
    "ms": {"galeri": "demoprompt.edugamelabs.com", "pro": "lptoolsid.edugamelabs.com/ms/",
           "wa": "chat.whatsapp.com/KzZo7lCMKNuIZ79rBMScxX"},
    "id": {"galeri": "demoprompt.edugamelabs.com/id", "pro": "lptoolsid.edugamelabs.com/id/",
           "wa": "chat.whatsapp.com/I9TMY7nm3CU1afwM34jcDm"},
}
SEKSI = {
    "ms": ["PERANAN", "MATLAMAT", "DATA KELAS", "CARA MAIN", "MOD KELAS", "PAPARAN", "SOALAN", "TEKNIKAL", "HASIL"],
    "id": ["PERAN", "TUJUAN", "DATA KELAS", "ALUR PERMAINAN", "MODE KELAS", "TAMPILAN", "SOAL", "TEKNIS", "HASIL"],
}
# kata penanda bahasa yang salah tempat
SALAH_BAHASA = {
    "ms": r"\b(nggak|gak|aja|kalian|banget|udah|bikin|gimana|dong|loh)\b",
    "id": r"\b(korang|tak|nak|kat|je|dah|cikgu|berbaloi|percuma|tampal)\b",
}
KLISE = [r"\banda\b", r"di era digital", r"mari kita", r"penting untuk diingat", r"kesimpulannya", r"yuk simak",
         r"berikut adalah", r"tidak hanya .* tetapi juga", r"dalam dunia pendidikan yang", r"lptoolsmy"]
# hook kuat (dari analisa top 10, docs/ANALISA-TOP-THREADS.md)
HOOK_KUAT = r"ketagih|kecanduan|berhenti|jangan|khas untuk|khusus untuk|step by step|bang,|kak,|free|percuma|gratis"
NAMA_TERKENAL = r"roblox|mobile legends?|clash royale|plants vs zombies|angry birds|minecraft|magic chess|cut the rope|" \
                r"temple run|subway|pes|efootball|fifa|among us|red alert|pinball|tetris|mario|free fire|pubg|" \
                r"pok[eé]mon|candy crush|claude|gemini|chatgpt|antigravity"
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")

def main():
    d = json.load(open(sys.argv[1]))
    riwayat = json.load(open(sys.argv[2]))["posts"] if len(sys.argv) > 2 else None
    gagal, saran, ok = [], [], []
    akun = d.get("akun")
    if akun not in AKUN:
        print("GAGAL: akun tidak dikenal:", akun); sys.exit(1)
    bhs = AKUN[akun]["bahasa"]; P = d.get("posts", []); prompt = d.get("prompt", "")

    # Mode "sharing" (permintaan pemilik 8 Des 2026): thread murni berbagi, TANPA link apa pun.
    # Link (contoh, galeri, Pro, WA) baru dipasang otomatis sebagai balasan oleh fyp_link.py
    # kalau post itu masuk FYP (views melewati ambang akun).
    sharing = d.get("mode") == "sharing"
    # 1. struktur
    if sharing:
        if not 6 <= len(P) <= 9: gagal.append(f"Mode sharing: jumlah post {len(P)}, harus 6–9 (hook + bernomor).")
        for i in range(1, len(P)):
            first = P[i].splitlines()[0] if P[i] else ""
            if not first.startswith(f"{i}. "): gagal.append(f"Post {i+1} harus diawali '{i}. ' (sekarang: '{first[:40]}').")
    elif len(P) != 9: gagal.append(f"Jumlah post {len(P)}, harus 9 (hook + 8 bernomor).")
    for i, judul in enumerate([] if sharing else JUDUL[bhs], start=1):
        if i < len(P):
            first = P[i].splitlines()[0] if P[i] else ""
            if not first.startswith(f"{i}. "): gagal.append(f"Post {i+1} harus diawali '{i}. ' (sekarang: '{first[:40]}').")
            elif judul.lower() not in first.lower(): saran.append(f"Post {i+1}: judul biasanya '{i}. {judul}…' (sekarang '{first}').")
    # 2. hook
    if P:
        h = P[0]; baris = [b for b in h.splitlines() if b.strip()]
        gaya_ajak = "disclaimer" in h.lower()  # gaya "Cikgu, lepas ni tak perlu… Lets jom! *Disclaimer" (permintaan pemilik 2 Des 2026)
        if gaya_ajak:
            if len(h) > 500 or len(baris) > 9: gagal.append(f"Hook gaya ajak terlalu panjang ({len(baris)} baris, {len(h)} karakter). Maks 9 baris / 500 karakter.")
            if len(baris[0]) > 160: gagal.append("Hook gaya ajak: baris pertama maks 160 karakter.")
            if not re.search(r"like|repost", h.lower()): gagal.append("Hook gaya ajak harus ada ajakan like/repost dan follow.")
        elif len(baris) > 3 or len(h) > 220: gagal.append(f"Hook terlalu panjang ({len(baris)} baris, {len(h)} karakter). Maks 3 baris / 220 karakter.")
        if "http" in h or ".com" in h: gagal.append("Hook tidak boleh berisi link.")
        if not re.search(HOOK_KUAT, h.lower()): saran.append("Hook belum memakai pola terbukti (ketagih/kecanduan, berhenti, KHAS/KHUSUS UNTUK, step by step, free/percuma).")
        if not re.search(NAMA_TERKENAL, h.lower()): saran.append("Hook belum menyebut game/alat terkenal (Roblox, Mobile Legends, Clash Royale…). Data: game generik views jauh lebih rendah.")
    # 3. panjang, link, bahasa, klise
    for i, p in enumerate(P, start=1):
        if len(p) > 500: gagal.append(f"Post {i}: {len(p)} karakter (maks 500).")
        if p.count("http") + len(re.findall(r"\b[\w-]+\.(?:com|net|app)\b", p)) > 10 or p.count(".com") > 5: gagal.append(f"Post {i}: terlalu banyak link (maks 5).")
        m = re.findall(SALAH_BAHASA[bhs], p.lower())
        if m: gagal.append(f"Post {i}: kata bahasa lain di akun {akun}: {sorted(set(m))}")
        for k in KLISE:
            if re.search(k, p.lower()): gagal.append(f"Post {i}: frasa terlarang/klise '{k}'.")
    semua = "\n".join(P)
    em = EMOJI.findall(semua)
    if len(em) > 2: gagal.append(f"Emoji {len(em)} (maks 2 per thread).")
    # 4. link wajib di post yang benar (mode sharing: justru dilarang ada link)
    L = LINK[bhs]
    if sharing:
        for i, p in enumerate(P, start=1):
            if re.search(r"https?://|www\.|\b[\w-]+\.(?:com|net|app|id|my|link)\b", p.lower()):
                gagal.append(f"Mode sharing: post {i} berisi link. Link dipasang otomatis saat FYP, bukan di thread.")
        url = "https://" + (d.get("contoh") or "").removeprefix("https://")
        if not d.get("contoh") or "preview.edugamelabs.com/" not in url:
            gagal.append("Mode sharing: isi field 'contoh' dengan link preview (dipakai fyp_link.py).")
        else:
            try:
                code = urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=20).status
            except Exception as e:
                code = getattr(e, "code", str(e))
            (ok if code == 200 else gagal).append(f"Link contoh (untuk komen FYP) {url} → {code}")
    def ada(idx, s, nama):
        if sharing: return
        if idx < len(P) and s in P[idx]: ok.append(f"{nama} ada di post {idx+1}")
        else: gagal.append(f"Post {idx+1} harus berisi link {nama}: {s}")
    if len(P) > 2 and not sharing:
        m = re.search(r"preview\.edugamelabs\.com/[\w/-]+", P[2])
        if not m: gagal.append("Post 3 harus berisi link preview game (preview.edugamelabs.com/...).")
        else:
            url = "https://" + m.group(0)
            if d.get("game") and d["game"] not in url: gagal.append(f"Link preview tidak cocok dengan game '{d['game']}'.")
            try:
                code = urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=20).status
            except Exception as e:
                code = getattr(e, "code", str(e))
            (ok if code == 200 else gagal).append(f"Link preview {url} → {code}")
    ada(6, L["galeri"], "galeri"); ada(7, L["pro"], "Pro"); ada(8, L["wa"], "grup WhatsApp")
    if bhs == "ms" and len(P) > 6 and "demoprompt.edugamelabs.com/id" in P[6]: gagal.append("Akun BM memakai galeri /id.")
    if akun == "auzan_hasfi" and P and "NAK" not in P[-1]: saran.append("@auzan_hasfi biasanya ditutup 'Komen NAK' (otomasi NAK aktif).")
    if akun != "auzan_hasfi" and "komen nak" in semua.lower(): gagal.append("CTA 'Komen NAK' hanya untuk @auzan_hasfi.")
    # 5. prompt lampiran
    if not prompt: gagal.append("Prompt lampiran kosong.")
    else:
        if len(prompt) > 10000: gagal.append(f"Prompt {len(prompt)} karakter (maks 10.000).")
        hilang = [s for s in SEKSI[bhs] if not re.search(rf"^{s}\b", prompt, re.M)]
        if hilang: gagal.append(f"Prompt kurang bagian: {hilang}")
        if "[" not in prompt: gagal.append("Prompt tidak punya bagian [kurungan] untuk diganti guru.")
        if not re.search(r"\n\n", prompt): gagal.append("Prompt harus dipisah baris kosong antar bagian.")
        if len(P) > 3 and "[" not in P[3]: saran.append("Post 4 (Salin prompt) sebaiknya memberi contoh penggantian [kurungan].")
    # 6. jadwal
    try:
        t = datetime.datetime.strptime(d["jadwal_wib"], "%Y-%m-%d %H:%M")
        now_wib = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=7)
        if t <= now_wib: gagal.append(f"Jadwal {d['jadwal_wib']} WIB sudah lewat.")
    except Exception:
        gagal.append("jadwal_wib harus format 'YYYY-MM-DD HH:MM' (WIB).")
    # 7. riwayat akun: game & hook tidak boleh dobel
    if riwayat:
        game = (d.get("game") or "").lower()
        batas = (datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(days=3)).isoformat()
        for r in riwayat:
            if r["at"] >= batas and game and game in r["text"].lower():
                gagal.append(f"Game '{game}' sudah diposting akun ini {r['at'][:16]} (kurang dari 3 hari).")
            if P and r["text"].strip()[:60] == P[0].strip()[:60]:
                gagal.append(f"Hook kembar dengan post {r['at'][:16]}.")
        ok.append(f"Riwayat {len(riwayat)} post terakhir dicek")

    print(f"=== CEK DRAF {akun} ({'BM' if bhs=='ms' else 'ID'}) · jadwal {d.get('jadwal_wib')} WIB · game {d.get('game')}")
    for i, p in enumerate(P, start=1):
        print(f"  post {i}: {len(p):3d} kar | {p.splitlines()[0][:70] if p else ''}")
    print(f"  prompt: {len(prompt)} kar")
    for x in ok: print("  OK    ", x)
    for x in saran: print("  SARAN ", x)
    for x in gagal: print("  GAGAL ", x)
    print("HASIL:", "LULUS" if not gagal else f"GAGAL ({len(gagal)})")
    sys.exit(1 if gagal else 0)

if __name__ == "__main__":
    main()
