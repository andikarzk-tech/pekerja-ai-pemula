"""Pekerja otomatis: tulis naskah -> bacakan -> rakit jadi video -> kirim ke Telegram -> jadwalkan ke YouTube.
Kamu TIDAK perlu mengubah file ini. Yang diubah cukup perintah.txt, suara.txt, dan kurir.txt."""
import base64, datetime, difflib, json, os, random, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request, uuid

KUNCI = os.environ.get("GEMINI_API_KEY", "").strip()
BOT = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHAT = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
PIXABAY = os.environ.get("PIXABAY_API_KEY", "").strip()
YT_ID = os.environ.get("YT_CLIENT_ID", "").strip()
YT_RAHASIA = os.environ.get("YT_CLIENT_SECRET", "").strip()
URL_AI = os.environ.get("URL_AI", "https://generativelanguage.googleapis.com/v1beta/interactions")
URL_TG = os.environ.get("URL_TG", "https://api.telegram.org")

URL_PIXABAY = os.environ.get("URL_PIXABAY", "https://pixabay.com/api/videos/")
URL_IZIN = os.environ.get("URL_IZIN", "https://oauth2.googleapis.com")
URL_YT = os.environ.get("URL_YT", "https://www.googleapis.com")

# Dicoba berurutan. Kalau yang pertama habis jatah atau tutup, lanjut ke berikutnya.
MODEL_TULIS = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
MODEL_SUARA = ["gemini-3.8-flash-lite-tts", "gemini-3.8-flash-tts"]


def berhenti(pesan):
    print("\n=== BERHENTI ===\n" + pesan)
    sys.exit(1)


def kirim(url, data, header):
    req = urllib.request.Request(url, data=data, headers=header, method="POST")
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read())


def tanya_ai(daftar_model, isi):
    masalah = []
    for model in daftar_model:
        for coba in range(2):
            try:
                hasil = kirim(URL_AI, json.dumps(dict(isi, model=model)).encode(),
                              {"Content-Type": "application/json", "x-goog-api-key": KUNCI})
                print("Model dipakai:", model)
                return hasil
            except urllib.error.HTTPError as e:
                teks = e.read().decode(errors="replace")[:300]
                masalah.append(f"{model}: kode {e.code} {teks}")
                if e.code in (401, 403) or "API key not valid" in teks:
                    berhenti("Kunci Gemini ditolak. Buat kunci baru di aistudio.google.com/apikey, "
                             "lalu perbarui GEMINI_API_KEY di Secrets.\n" + teks)
                if e.code < 500:
                    break
            except (urllib.error.URLError, TimeoutError) as e:
                masalah.append(f"{model}: {e}")
            time.sleep(5)
    berhenti("Semua model gagal. Biasanya karena jatah gratis hari ini habis. Coba lagi besok.\n"
             + "\n".join(masalah))


def ambil(hasil, jenis, kolom):
    """Ambil bagian teks atau audio dari jawaban AI."""
    return [c[kolom] for s in hasil.get("steps", []) if s.get("type") == "model_output"
            for c in s.get("content", []) if c.get("type") == jenis and c.get(kolom)]


def telegram(perintah, data=None, berkas=None):
    data = data or {}
    if berkas:
        batas = uuid.uuid4().hex
        jenis = f"multipart/form-data; boundary={batas}"
        badan = b""
        for k, v in data.items():
            badan += f'--{batas}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        for k, nama in berkas.items():
            with open(nama, "rb") as f:
                badan += (f'--{batas}\r\nContent-Disposition: form-data; name="{k}"; filename="{nama}"\r\n'
                          "Content-Type: application/octet-stream\r\n\r\n").encode() + f.read() + b"\r\n"
        badan += f"--{batas}--\r\n".encode()
    else:
        jenis = "application/json"
        badan = json.dumps(data).encode()
    try:
        for coba in range(5):
            try:
                return kirim(f"{URL_TG}/bot{BOT}/{perintah}", badan, {"Content-Type": jenis})["result"]
            except urllib.error.HTTPError as e:
                if e.code < 500 or coba == 4:
                    raise
            except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
                if coba == 4:
                    berhenti(f"Telegram tidak bisa dihubungi: {e}. Coba Run lagi.")
            print("Telegram tersendat, coba lagi...")
            time.sleep(5 * (coba + 1))
    except urllib.error.HTTPError as e:
        teks = e.read().decode(errors="replace")[:300]
        if e.code in (401, 404):
            berhenti("Token bot Telegram salah. Salin ulang dari @BotFather ke TELEGRAM_BOT_TOKEN.")
        if e.code == 409:
            berhenti("Bot ini sedang dipakai mesin lain. Buat bot baru di @BotFather, "
                     "lalu perbarui TELEGRAM_BOT_TOKEN.")
        berhenti(f"Telegram menolak ({perintah}), kode {e.code}: {teks}\n"
                 "Pastikan kamu sudah menekan START di bot kamu.")


def cari_chat():
    """Kalau TELEGRAM_CHAT_ID belum diisi, tunggu pesan masuk ke bot (paling lama 3 menit)."""
    nama = "@" + telegram("getMe").get("username", "?")
    print(f"Buka t.me/{nama[1:]} di Telegram, tekan START, ketik halo. Saya tunggu 3 menit...", flush=True)
    for _ in range(4):
        for u in reversed(telegram("getUpdates", {"timeout": 45})):
            for isi in u.values():
                chat = isi.get("chat", {}) if isinstance(isi, dict) else {}
                if chat.get("type") == "private":
                    telegram("sendMessage", {"chat_id": chat["id"], "text":
                             f"Halo! Chat ID kamu: {chat['id']}\n\nSimpan angka itu di GitHub Secrets "
                             "dengan nama TELEGRAM_CHAT_ID, supaya saya bisa kirim tiap pagi."})
                    return str(chat["id"])
    berhenti(f"Belum ada pesan masuk ke {nama}. Pastikan halo dikirim ke {nama}, bukan bot lain. "
             "Kalau namanya bukan bot yang kamu buat, perbarui TELEGRAM_BOT_TOKEN.")


def baca(nama):
    if not os.path.exists(nama):
        return ""
    with open(nama, encoding="utf-8") as f:
        return f.read().strip()


def catat(naskah):
    """Simpan kalimat pertama, supaya besok temanya tidak diulang."""
    lama = baca("riwayat.txt").splitlines()
    with open("riwayat.txt", "w", encoding="utf-8") as f:
        f.write("\n".join((lama + [" ".join(naskah.split())[:120]])[-30:]) + "\n")


def mirip(naskah, riwayat):
    """True kalau pembukanya hampir sama dengan salah satu tema di riwayat."""
    awal = " ".join(naskah.split())[:120].lower()
    return any(difflib.SequenceMatcher(None, awal, r.strip().lower(), autojunk=False).ratio() >= 0.6
               for r in riwayat.splitlines() if r.strip())


def larangan_pembuka(riwayat):
    """Dua kata pertama yang sudah dipakai berulang, misalnya 'Pernah gak', dilarang dipakai lagi."""
    awal = [" ".join(r.split()[:2]) for r in riwayat.splitlines() if len(r.split()) > 1]
    bosan = sorted({a for a in awal if awal.count(a) > 1})
    return "\nDilarang memulai naskah dengan: " + ", ".join(f'"{a}"' for a in bosan) + "." if bosan else ""


def tulis_naskah(perintah, riwayat):
    """Minta naskah ke AI. Kalau mirip yang lama, cari topik kecil lain lalu tulis ulang, paling banyak 3 kali."""
    dasar = perintah + larangan_pembuka(riwayat)
    pesan = dasar + ("\n\nSudah pernah dibuat, jangan diulang, pilih topik lain:\n" + riwayat if riwayat else "")
    topik = []
    for ke in range(3):
        hasil = tanya_ai(MODEL_TULIS, {"input": pesan + "\n\nTulis HANYA kalimat yang diucapkan. "
                         "Tanpa judul, tanpa keterangan adegan, tanpa simbol."})
        naskah = re.sub(r"[*_#`]", "", "".join(ambil(hasil, "text", "text"))).strip()
        if not naskah:
            berhenti("AI tidak menulis apa pun. Coba lagi.")
        if not mirip(naskah, riwayat):
            break
        print(f"Naskah ke-{ke + 1} mirip yang lama" + (", tulis ulang." if ke < 2 else ", tetap dipakai."))
        if not topik and ke < 2:
            hasil = tanya_ai(MODEL_TULIS, {"input": "Ini perintah untuk membuat video:\n" + perintah +
                             "\n\nYang sudah pernah dibuat:\n" + riwayat + "\n\nSebutkan 10 topik kecil yang masih "
                             "sesuai tema tapi jelas berbeda dari semua yang sudah dibuat, dan berbeda satu sama lain. "
                             "Satu topik per baris, paling banyak 12 kata, tanpa nomor, tanpa penjelasan."})
            topik = [t.strip(" -*.0123456789") for t in "".join(ambil(hasil, "text", "text")).splitlines()]
            topik = [t for t in topik if len(t) > 8]
            random.shuffle(topik)
        if topik:
            pilihan = topik.pop()
            print("Topik baru:", pilihan)
            pesan = dasar + "\n\nTopik video kali ini WAJIB: " + pilihan
    return naskah


# ---------- Pekerja 3: perakit video ----------

def bagi_adegan(naskah, paling_banyak=8):
    """Satu kalimat = satu adegan. Kalimat yang terlalu pendek digabung."""
    adegan = []
    for k in re.split(r"(?<=[.!?])\s+", " ".join(naskah.split())):
        if adegan and (len(k) < 25 or len(adegan[-1]) < 25):
            adegan[-1] += " " + k
        elif k:
            adegan.append(k)
    while len(adegan) > paling_banyak:
        i = min(range(len(adegan) - 1), key=lambda n: len(adegan[n]) + len(adegan[n + 1]))
        adegan[i:i + 2] = [adegan[i] + " " + adegan[i + 1]]
    return adegan


# Terlalu umum untuk mencari gambar: hasilnya bisa siapa saja dan di mana saja.
UMUM = {"person", "people", "man", "woman", "men", "women", "human", "someone", "face", "life", "lifestyle", "thing",
        "relax", "relaxed", "calm", "happy", "peace", "nature", "beach", "idea", "success", "background", "video"}


def kata_kunci(adegan):
    """Minta AI memilih kata pencarian gambar untuk tiap adegan. Hasil: (subjek utama, daftar kata)."""
    isi = "\n".join(f"{i}. {a}" for i, a in enumerate(adegan, 1))
    hasil = tanya_ai(MODEL_TULIS, {"input":
                     "Kamu memilih video stok untuk naskah di bawah. Baris pertama tulis '0.' lalu subjek utama "
                     "naskah dalam 1 kata bahasa Inggris. Harus benda atau hewan yang jelas bentuknya (contoh: cat, "
                     "money, coffee), BUKAN person, people, woman, life, atau lifestyle. Lalu satu baris per nomor "
                     "kalimat, 2 sampai 3 kata bahasa Inggris, format '1. kata'. Subjek utama WAJIB ikut di tiap "
                     "baris, ditambah benda atau kegiatan yang gampang difilmkan (contoh: 'cat running', 'money "
                     "wallet', 'money phone payment'). Kalau kalimatnya soal perasaan atau hasil, tetap pakai benda "
                     "yang berkaitan dengan tema. Jangan pemandangan, wajah orang, atau kiasan. Tanpa penjelasan.\n\n" + isi})
    kunci = dict(re.findall(r"(\d+)[.):]\s*([A-Za-z][A-Za-z ,'-]*)", "".join(ambil(hasil, "text", "text"))))
    subjek = kunci.get("0", "").strip(" ,")
    kata = [kunci.get(str(i), "").strip(" ,") for i in range(1, len(adegan) + 1)]
    if not subjek or subjek.lower().rstrip("s") in UMUM or subjek.lower() in UMUM:
        # AI memberi subjek yang terlalu umum: pakai kata benda yang paling sering muncul
        semua = [w for k in kata for w in k.lower().split() if len(w) > 2 and w not in UMUM]
        subjek = max(semua, key=semua.count) if semua else ""
    # Kalimat yang subjeknya tertinggal ditambahi, supaya gambarnya tidak keluar dari tema
    return subjek, [k if not subjek or any(ada_label(w, k) for w in subjek.split()) else
                    " ".join([subjek] + [w for w in k.split() if w.lower() not in UMUM][:2]) for k in kata]


def unduh(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r:
        return r.read()


def bagian_bagus(nama):
    """Cari potongan terpanjang yang bukan layar hitam, polos, atau latar hijau. Hasil: (mulai, panjang) detik."""
    s = 24
    mentah = subprocess.run(["ffmpeg", "-v", "error", "-t", "40", "-i", nama, "-an", "-vf",
                             f"fps=2,scale={s}:{s}", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
                            capture_output=True).stdout
    bagus, terbaik, awal = [], (0, 0), None
    for i in range(0, len(mentah) - s * s * 3 + 1, s * s * 3):
        titik = [mentah[j:j + 3] for j in range(i, i + s * s * 3, 3)]
        terang = [sum(t) / 3 for t in titik]
        hijau = sum(t[1] > 140 and t[1] > 1.7 * max(t[0], t[2]) for t in titik) / len(titik)
        bagus.append(sum(terang) / len(terang) > 20 and max(terang) - min(terang) > 40 and hijau < 0.15)
    for i, b in enumerate(bagus + [False]):
        if b and awal is None:
            awal = i
        if not b and awal is not None:
            if i - awal > terbaik[1]:
                terbaik = (awal, i - awal)
            awal = None
    mulai, panjang = terbaik[0] / 2, terbaik[1] / 2
    if mulai > 0:                          # jauhi tepi yang masih gelap atau hijau
        mulai, panjang = mulai + 0.5, panjang - 0.5
    if terbaik[0] + terbaik[1] < len(bagus):
        panjang -= 0.5
    return mulai, max(panjang, 0)


def ada_label(kata, label):
    """Cocokkan per kata utuh, supaya 'cat' tidak dianggap ada di dalam 'education'."""
    k = kata.lower().rstrip("s")
    return any(w.rstrip("s") == k or (len(k) > 4 and w[:5] == k[:5]) for w in re.findall(r"[a-z]+", label.lower()))


def cari_klip(kata, subjek, butuh, nama, sudah):
    """Cari satu klip di Pixabay yang belum dipakai, layak, dan cukup panjang. Hasil: (nama, mulai, panjang)."""
    try:
        cari = json.loads(unduh(URL_PIXABAY + "?" + urllib.parse.urlencode(
            {"key": PIXABAY, "q": kata, "video_type": "film", "safesearch": "true", "per_page": 40})))
    except urllib.error.HTTPError as e:
        teks = e.read().decode(errors="replace")[:200].replace(PIXABAY, "***")
        if e.code in (400, 401, 403) and "key" in teks.lower():
            berhenti("Kunci Pixabay ditolak. Salin ulang dari pixabay.com/api/docs ke PIXABAY_API_KEY.\n" + teks)
        return print(f"Pixabay kode {e.code} untuk '{kata}'")
    except (urllib.error.URLError, TimeoutError) as e:
        return print(f"Pixabay tidak menjawab untuk '{kata}': {e}")
    ada = [h for h in cari.get("hits", []) if h["id"] not in sudah and h.get("duration", 99) >= butuh
           and not re.search(r"green ?screen|chroma|greenscreen|alpha channel", h.get("tags", "").lower())]
    random.shuffle(ada)                    # acak dulu, lalu yang labelnya paling cocok naik ke atas
    ada.sort(key=lambda h: -sum(ada_label(k, h.get("tags", "")) for k in kata.split()))
    if subjek:                             # utamakan klip yang labelnya memang memuat subjek utama
        ada = [h for h in ada if all(ada_label(k, h.get("tags", "")) for k in subjek.split())] or (
            [] if kata != subjek else ada)
    for h in ada[:5]:
        klip = next((h["videos"][u] for u in ("medium", "small", "tiny") if h["videos"].get(u, {}).get("url")), None)
        if not klip:
            continue
        sudah.add(h["id"])
        try:
            data = unduh(klip["url"])
        except (urllib.error.URLError, TimeoutError):
            continue
        with open(nama, "wb") as f:
            f.write(data)
        mulai, panjang = bagian_bagus(nama)
        if panjang >= butuh:
            return nama, mulai, panjang
        print(f"  klip {h['id']} dilewati (gelap, latar hijau, atau terlalu pendek)")


def jam(d):
    return f"{int(d // 3600)}:{int(d // 60) % 60:02d}:{d % 60:05.2f}"


def tulis_teks(adegan, mulai):
    """Teks di layar, 3 kata sekali muncul, mengikuti panjang suara."""
    baris = []
    for a, (t0, t1) in zip(adegan, mulai):
        kata = a.replace("{", "").replace("}", "").replace("\\", "").split()
        potong = []
        for k in kata:                     # paling banyak 3 kata atau 20 huruf, putus setelah tanda baca
            if potong and len(potong[-1].split()) < 3 and len(potong[-1] + k) < 20 and potong[-1][-1] not in ",.!?":
                potong[-1] += " " + k
            else:
                potong.append(k)
        total, t = sum(len(p) for p in potong), t0
        for p in potong:
            t2 = t + (t1 - t0) * len(p) / total
            baris.append(f"Dialogue: 0,{jam(t)},{jam(t2)},T,,0,0,0,,{p.upper()}")
            t = t2
    with open("teks.ass", "w", encoding="utf-8") as f:
        f.write("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n\n[V4+ Styles]\n"
                "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, "
                "Outline, Shadow, Alignment, MarginL, MarginR, MarginV\n"
                "Style: T,DejaVu Sans,84,&H0000E5FF,&H00000000,&H00000000,-1,1,9,0,2,120,120,560\n\n[Events]\n"
                "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
                + "\n".join(baris) + "\n")


def cari_jeda():
    """Titik tengah tiap jeda bicara di suara.wav."""
    log = subprocess.run(["ffmpeg", "-i", "suara.wav", "-af", "silencedetect=noise=-35dB:d=0.18", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return [float(b) - float(d) / 2 for b, d in re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", log)]


def rakit_video(naskah):
    lama = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 "suara.wav"], check=True, capture_output=True, text=True).stdout)
    adegan = bagi_adegan(naskah)
    total, t, mulai = sum(len(a) + 6 for a in adegan), 0.0, []
    jeda, kira = cari_jeda(), 0.0
    for a in adegan:                       # waktu adegan = panjang kalimat, digeser ke jeda bicara terdekat
        kira += lama * (len(a) + 6) / total
        dekat = min(jeda, key=lambda j: abs(j - kira), default=kira)
        t2 = dekat if a is not adegan[-1] and abs(dekat - kira) < 1.2 and dekat > t + 0.8 else max(kira, t + 0.5)
        mulai.append((t, t2))
        t = t2
    mulai[-1] = (mulai[-1][0], max(lama, mulai[-1][0] + 0.5))
    subjek, kunci = kata_kunci(adegan)
    print("Subjek utama:", subjek or "-")
    sudah, potongan = set(), []            # adegan panjang dipecah supaya gambar berganti tiap 2 sampai 4 detik
    for (t0, t1), kata in zip(mulai, kunci):
        n = max(1, round((t1 - t0) / 3.2))
        for _ in range(n):
            lebar = (t1 - t0) / n
            klip = next((k for c in dict.fromkeys((kata, subjek)) if c
                         for k in [cari_klip(c, subjek, lebar + 0.1, f"klip{len(potongan)}.mp4", sudah)] if k), None)
            print(f"Gambar {len(potongan) + 1}: {kata or '-'} -> {'dapat' if klip else 'kosong'}")
            potongan.append((klip, lebar))
    dapat = [k for k, _ in potongan if k] or berhenti("Tidak ada klip yang cocok di Pixabay. "
                                                      "Coba tema yang lebih umum.")
    tulis_teks(adegan, mulai)
    masuk, saring = [], ""
    for i, (k, lebar) in enumerate(potongan):
        nama, awal, _ = k or dapat[i % len(dapat)]
        masuk += ["-ss", f"{awal:.2f}", "-t", f"{lebar + 0.2:.3f}", "-i", nama]
        saring += (f"[{i}:v]fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,"
                   f"format=yuv420p,tpad=stop_mode=clone:stop_duration={lebar:.3f},trim=duration={lebar:.3f},"
                   f"setpts=PTS-STARTPTS[v{i}];")
    n = len(potongan)
    saring += "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,subtitles=teks.ass[v];"
    saring += f"[{n}:a]loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *masuk, "-i", "suara.wav", "-filter_complex", saring,
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                    "-maxrate", "6M", "-bufsize", "12M", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-shortest",
                    "-movflags", "+faststart", "video.mp4"], check=True)


# ---------- Pekerja 4: kurir, langsung ke YouTube ----------

WIB = datetime.timezone(datetime.timedelta(hours=7))
CHAT_AKTIF = [CHAT]
TITIPAN = [""]                    # judul dan tagar, ikut dikirim kalau harus unggah manual
FILE_IZIN = "izin-youtube.enc"    # izin channel, terkunci memakai YT_CLIENT_SECRET


def gagal_kurir(pesan):
    """Videonya sudah aman di Telegram, jadi cukup beri tahu lalu berhenti."""
    telegram("sendMessage", {"chat_id": CHAT_AKTIF[0], "text": "Kurir gagal, videonya belum dijadwalkan. "
                             "Unggah manual dulu ya.\n\n" + pesan[:1000]})
    if TITIPAN[0]:
        telegram("sendMessage", {"chat_id": CHAT_AKTIF[0], "text": TITIPAN[0]})
    berhenti(pesan)


def google(url, data=None, header=None, cara=None):
    """Hasil: (kode, isi, header). Kode 4xx tidak dianggap galat di sini, supaya bisa dijelaskan."""
    for coba in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=header or {}, method=cara),
                                        timeout=600) as r:
                return r.status, json.loads(r.read() or b"{}"), r.headers
        except urllib.error.HTTPError as e:
            teks = e.read().decode(errors="replace")
            if e.code < 500 or coba == 2:
                try:
                    return e.code, json.loads(teks), e.headers
                except ValueError:
                    return e.code, {"error": teks[:300]}, e.headers
        except (urllib.error.URLError, TimeoutError) as e:
            if coba == 2:
                gagal_kurir(f"Google tidak menjawab: {e}")
        time.sleep(5)


def izin(alamat, **isi):
    return google(URL_IZIN + alamat, urllib.parse.urlencode(dict(isi, client_id=YT_ID)).encode())[:2]


def kunci_file(buka, teks):
    """Mengunci atau membuka FILE_IZIN dengan openssl. Isinya tidak pernah ditampilkan di log."""
    hasil = subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-a", "-A",
                            "-pass", "env:YT_CLIENT_SECRET"] + (["-d"] if buka else []),
                           input=teks.encode(), capture_output=True)
    return hasil.stdout.decode(errors="replace").strip() if hasil.returncode == 0 else ""


def minta_izin():
    """Kirim kode ke Telegram, lalu tunggu sampai pemilik channel menekan Izinkan (paling lama 12 menit)."""
    kode, d = izin("/device/code", scope="https://www.googleapis.com/auth/youtube")
    if kode != 200:
        gagal_kurir("YT_CLIENT_ID ditolak Google. Pastikan jenis client-nya \"TVs and Limited Input devices\".\n"
                    + str(d.get("error_description") or d.get("error")))
    telegram("sendMessage", {"chat_id": CHAT_AKTIF[0], "text":
                             f"Kurir minta izin YouTube (cukup sekali).\n\n1. Buka {d['verification_url']}\n"
                             f"2. Masukkan kode: {d['user_code']}\n3. Pilih channel yang benar, lalu Izinkan\n\n"
                             "Saya tunggu 12 menit. Lewat dari itu, tekan Run workflow lagi."})
    jeda, batas = int(d.get("interval", 5)), time.time() + min(int(d.get("expires_in", 1800)), 720)
    while time.time() < batas:
        time.sleep(jeda)
        _, h = izin("/token", client_secret=YT_RAHASIA, device_code=d["device_code"],
                    grant_type="urn:ietf:params:oauth:grant-type:device_code")
        if h.get("access_token"):
            with open(FILE_IZIN, "w") as f:
                f.write(kunci_file(False, h["refresh_token"]) + "\n")
            return h["access_token"]
        if h.get("error") == "slow_down":
            jeda += 5
        elif h.get("error") != "authorization_pending":
            gagal_kurir("Izin YouTube tidak jadi: " + str(h.get("error_description") or h.get("error")))
    gagal_kurir("Izin YouTube belum diberikan. Tekan Run workflow lagi, nanti dikirim kode baru.")


def masuk_youtube():
    """Pakai izin yang tersimpan. Kalau belum ada atau sudah dicabut, minta izin baru."""
    simpanan = kunci_file(True, baca(FILE_IZIN)) if baca(FILE_IZIN) else ""
    if simpanan:
        kode, h = izin("/token", client_secret=YT_RAHASIA, refresh_token=simpanan, grant_type="refresh_token")
        if h.get("access_token"):
            return h["access_token"]
        if h.get("error") != "invalid_grant":
            gagal_kurir(f"Google menolak, kode {kode}: {h.get('error_description') or h.get('error')}")
    return minta_izin()


def youtube(token, alamat, **isi):
    kode, d, _ = google(f"{URL_YT}/youtube/v3/{alamat}?" + urllib.parse.urlencode(isi),
                        header={"Authorization": "Bearer " + token})
    if kode == 404 and alamat == "playlistItems":
        return {}  # channel baru yang belum punya video
    return d if kode == 200 else gagal_kurir(alasan_youtube(kode, d))


def alasan_youtube(kode, d):
    galat = d.get("error") if isinstance(d.get("error"), dict) else {"message": str(d.get("error"))}
    sebab = (galat.get("errors") or [{}])[0].get("reason", "")
    return {"accessNotConfigured": "YouTube Data API v3 belum dinyalakan (Enable) di proyek Google kamu.",
            "quotaExceeded": "Jatah YouTube API hari ini habis. Coba lagi besok.",
            "uploadLimitExceeded": "YouTube membatasi unggahan channel ini hari ini. Coba lagi besok.",
            "youtubeSignupRequired": "Akun Google itu belum punya channel YouTube."
            }.get(sebab, "YouTube menolak") + f"\nKode {kode}: {galat.get('message', '')[:300]}"


def jam_tayang(sekarang=None):
    """Jam dari kurir.txt (contoh isi: 17.00, waktu WIB). Kurang dari 1 jam lagi = besok."""
    cocok = re.match(r"\s*(\d{1,2})(?:[.:](\d{2}))?", baca("kurir.txt") or "17.00")
    jam, menit = (int(cocok[1]), int(cocok[2] or 0)) if cocok else (17, 0)
    if jam > 23 or menit > 59:
        jam, menit = 17, 0
    sekarang = sekarang or datetime.datetime.now(WIB)
    tayang = sekarang.replace(hour=jam, minute=menit, second=0, microsecond=0)
    return tayang if tayang - sekarang >= datetime.timedelta(hours=1) else tayang + datetime.timedelta(days=1)


def hari_kosong(tayang, token, daftar_unggahan):
    """Satu hari satu video. Kalau hari itu sudah ada video atau jadwal, geser ke hari berikutnya."""
    d = youtube(token, "playlistItems", part="contentDetails", playlistId=daftar_unggahan, maxResults=50)
    nomor = [v["contentDetails"]["videoId"] for v in d.get("items", [])]
    video = youtube(token, "videos", part="snippet,status", id=",".join(nomor)).get("items", []) if nomor else []
    terisi = set()
    for v in video:
        jam = v["status"].get("publishAt")
        if not jam and v["status"]["privacyStatus"] == "public":
            jam = v["snippet"]["publishedAt"]
        if jam:
            terisi.add(datetime.datetime.fromisoformat(jam.replace("Z", "+00:00")).astimezone(WIB).date())
    while tayang.date() in terisi:
        tayang += datetime.timedelta(days=1)
    return tayang


def tulis_judul(naskah):
    """Hasil: (judul, keterangan, tagar). Kalau AI ngawur, pakai kalimat pertama naskah."""
    hasil = tanya_ai(MODEL_TULIS, {"input":
                     "Buat judul dan tagar YouTube Shorts untuk naskah di bawah. Bahasa Indonesia santai. Judul paling "
                     "panjang 60 huruf, jujur sesuai isi naskah, tanpa janji berlebihan, tanpa tagar, tanpa tanda "
                     "kutip. Tagar 3 buah. Jawab persis dua baris:\nJUDUL: ...\nTAGAR: #a #b #c\n\n" + naskah})
    teks = "".join(ambil(hasil, "text", "text"))
    judul = re.search(r"JUDUL:\s*(.+)", teks)
    kalimat = re.split(r"(?<=[.!?])\s", " ".join(naskah.split()))[0]
    judul = re.sub(r"[<>*\"]", "", judul[1] if judul else kalimat).strip()
    if len(judul) > 95:
        judul = judul[:95].rsplit(" ", 1)[0]
    tagar = re.findall(r"#\w+", teks.split("TAGAR:")[-1])[:3] if "TAGAR:" in teks else []
    tagar = tagar + ["#shorts"]
    return judul or "Video hari ini", " ".join(tagar) + "\n\nKlip: Pixabay. Suara dan naskah dibantu AI.", tagar


def antar(naskah):
    judul, keterangan, tagar = tulis_judul(naskah)
    TITIPAN[0] = judul + "\n\n" + keterangan
    token = masuk_youtube()
    kanal = youtube(token, "channels", part="snippet,contentDetails", mine="true").get("items") or gagal_kurir(
        "Akun Google itu belum punya channel YouTube.")
    nama, alamat = kanal[0]["snippet"]["title"], kanal[0]["snippet"].get("customUrl", "")
    # Pengaman: kalau kurir.txt menyebut @channel, video tidak akan masuk ke channel lain.
    wajib = re.search(r"@[\w.\-]+", baca("kurir.txt"))
    if wajib and wajib[0].lower() != alamat.lower():
        if os.path.exists(FILE_IZIN):
            os.remove(FILE_IZIN)
        gagal_kurir(f"Izinnya untuk channel {nama} ({alamat}), padahal kurir.txt minta {wajib[0]}. "
                    "Tekan Run workflow lagi, lalu pilih channel yang benar.")
    tayang = hari_kosong(jam_tayang(), token, kanal[0]["contentDetails"]["relatedPlaylists"]["uploads"])
    isi = {"snippet": {"title": judul, "description": keterangan, "tags": [t[1:] for t in tagar],
                       "categoryId": "22", "defaultLanguage": "id", "defaultAudioLanguage": "id"},
           "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True,
                      "publishAt": tayang.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")}}
    with open("video.mp4", "rb") as f:
        video = f.read()
    kode, d, kepala = google(f"{URL_YT}/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                             json.dumps(isi).encode(),
                             {"Authorization": "Bearer " + token, "Content-Type": "application/json; charset=UTF-8",
                              "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(video))})
    if kode == 200:
        kode, d, _ = google(kepala["Location"], video, {"Authorization": "Bearer " + token,
                                                        "Content-Type": "video/mp4"}, "PUT")
    if kode not in (200, 201) or not d.get("id"):
        gagal_kurir(alasan_youtube(kode, d))
    selisih = (tayang.date() - datetime.datetime.now(WIB).date()).days
    hari = {0: "hari ini", 1: "besok"}.get(selisih, f"tanggal {tayang:%d-%m-%Y}")
    telegram("sendMessage", {"chat_id": CHAT_AKTIF[0], "text":
                             f"Kurir: video dijadwalkan tayang {hari} jam {tayang:%H.%M} WIB di {nama}.\n\n"
                             f"Judul: {judul}\n\nTonton dulu videonya. Kalau ada yang salah, hapus sebelum jam itu:\n"
                             f"https://studio.youtube.com/video/{d['id']}/edit"})
    print(f"Dijadwalkan {tayang:%d-%m-%Y %H.%M} WIB di {nama}")


def main():
    if not KUNCI:
        berhenti("GEMINI_API_KEY belum ada di Secrets.")
    if not BOT:
        berhenti("TELEGRAM_BOT_TOKEN belum ada di Secrets.")
    perintah = baca("perintah.txt") or berhenti("File perintah.txt belum ada atau kosong.")
    chat = CHAT or cari_chat()

    print("Pekerja 1: menulis naskah...")
    riwayat = baca("riwayat.txt")
    naskah = tulis_naskah(perintah, riwayat)
    telegram("sendMessage", {"chat_id": chat, "text": "Naskah hari ini:\n\n" + naskah[:3900]})
    catat(naskah)

    # Pekerja 2 hanya jalan kalau suara.txt ada. Baris 1 = nama suara, sisanya = gaya bicara.
    baris = [b.strip() for b in baca("suara.txt").splitlines() if b.strip()]
    if not baris:
        return print("Selesai. (Belum ada suara.txt, jadi hanya naskah.)")
    print("Pekerja 2: membacakan naskah...")
    ucapan = {"type": "text", "text": naskah}
    if baris[1:]:
        ucapan["annotations"] = [{"type": "speech_metadata", "style": " ".join(baris[1:])}]
    hasil = tanya_ai(MODEL_SUARA, {
        "input": [{"type": "user_input", "content": [ucapan]}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": baris[0]}]}})
    audio = ambil(hasil, "audio", "data") or berhenti("AI tidak mengirim suara. Coba lagi.")
    with open("suara.wav", "wb") as f:
        f.write(base64.b64decode(audio[0]))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "suara.wav", "-c:a", "libopus", "-b:a", "64k",
                    "suara.ogg"], check=True)
    telegram("sendVoice", {"chat_id": chat}, {"voice": "suara.ogg"})
    telegram("sendDocument", {"chat_id": chat, "caption": "File suara untuk diedit"}, {"document": "suara.wav"})

    # Pekerja 3 hanya jalan kalau PIXABAY_API_KEY ada di Secrets.
    if not PIXABAY:
        return print("Selesai. Cek Telegram. (PIXABAY_API_KEY belum ada, jadi belum jadi video.)")
    print("Pekerja 3: merakit video...")
    rakit_video(naskah)
    telegram("sendVideo", {"chat_id": chat, "width": 1080, "height": 1920, "supports_streaming": "true",
                           "caption": "Video jadi. Cek dulu sebelum diunggah. Klip: Pixabay"}, {"video": "video.mp4"})

    # Pekerja 4 hanya jalan kalau YT_CLIENT_ID dan YT_CLIENT_SECRET ada di Secrets.
    if not (YT_ID and YT_RAHASIA):
        return print("Selesai. Cek Telegram. (YT_CLIENT_ID belum ada, jadi tidak dijadwalkan ke YouTube.)")
    print("Pekerja 4: mengantar ke YouTube...")
    CHAT_AKTIF[0] = chat
    antar(naskah)
    print("Selesai. Cek Telegram.")


if __name__ == "__main__":
    main()
