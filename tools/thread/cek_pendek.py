"""Pemeriksa thread pendek / formula (jadwal massal bank konten) di Repliz.

Pakai: python3 tools/thread/cek_pendek.py pending.json   (output laporan per post)
pending.json = {"<akun>": [schedule Repliz, ...]} hasil repliz_list_schedules status pending.
Dipakai juga oleh perbaiki_pendek.py.
"""
import json, re, sys

BAHASA = {"auzanhasfi": "ms", "auzan_hasfi": "ms", "edugamelabs.id": "id"}
SALAH = {"ms": r"\b(nggak|gak|aja|kalian|banget|udah|bikin|gimana|dong|loh)\b",
         "id": r"\b(korang|nak|kat|je|cikgu|berbaloi|percuma|tampal)\b"}
KLISE = r"\banda\b|mari (kita )?semak|mari kita|penting untuk diingat|kesimpulannya|yuk simak|berikut adalah|di era digital"
BOCOR = r"(^|\n)\s*(reel|threads|caption|hook|cta|visual|b-roll|naskah)\s*:"
CTA_MATI = {"auzanhasfi": r"komen (video|tools|nak|prompt|game)\b", "edugamelabs.id": r"komen (video|tools|nak|prompt|game)\b",
            "auzan_hasfi": r"komen (video|prompt|game)\b"}  # @auzan_hasfi Threads hanya otomasi TOOLS & NAK
LINK = r"edugamelabs\.com|chat\.whatsapp\.com"

def periksa(akun, s):
    bhs = BAHASA[akun]
    posts = [s.get("description") or ""] + [r.get("description") or "" for r in s.get("replies", [])]
    semua = "\n".join(posts)
    masalah = []
    if re.search(BOCOR, semua, re.I | re.M): masalah.append("BOCOR: catatan produksi (Reel:/Threads:) ikut terposting")
    if re.search(CTA_MATI[akun], semua, re.I): masalah.append("CTA MATI: 'Komen …' tanpa otomasi di akun ini")
    if not re.search(LINK, semua): masalah.append("TANPA LINK: tidak ada galeri/Pro/WA")
    m = re.findall(SALAH[bhs], semua.lower())
    if m: masalah.append(f"BAHASA: kata bahasa lain {sorted(set(m))}")
    k = re.findall(KLISE, semua.lower())
    if k: masalah.append(f"KLISE: {sorted(set(k))}")
    for i, p in enumerate(posts, 1):
        if len(p) > 500: masalah.append(f"PANJANG: post {i} {len(p)} karakter")
    if len([b for b in posts[0].splitlines() if b.strip()]) > 3: masalah.append("HOOK: lebih dari 3 baris")
    if re.match(r"\s*(saya (cuba|coba)|dulu saya)", posts[0], re.I): masalah.append("HOOK LEMAH: formula 'Saya cuba/Dulu saya' (median ±400–1.000 views)")
    if len(posts) == 1: masalah.append("TUNGGAL: satu post tanpa balasan")
    return masalah

if __name__ == "__main__":
    P = json.load(open(sys.argv[1]))
    import collections
    for akun, docs in P.items():
        c = collections.Counter()
        for s in sorted(docs, key=lambda s: s["scheduleAt"]):
            m = periksa(akun, s)
            for x in m: c[x.split(":")[0]] += 1
        print(akun, len(docs), "post:", dict(c))
