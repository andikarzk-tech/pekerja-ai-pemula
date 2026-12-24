"""Pekerja otomatis: tulis naskah -> bacakan -> kirim ke Telegram.
Kamu TIDAK perlu mengubah file ini. Yang diubah cukup perintah.txt dan suara.txt."""
import base64, json, os, subprocess, sys, time, urllib.error, urllib.request, uuid

KUNCI = os.environ.get("GEMINI_API_KEY", "").strip()
BOT = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHAT = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
URL_AI = os.environ.get("URL_AI", "https://generativelanguage.googleapis.com/v1beta/interactions")
URL_TG = os.environ.get("URL_TG", "https://api.telegram.org")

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
        return kirim(f"{URL_TG}/bot{BOT}/{perintah}", badan, {"Content-Type": jenis})["result"]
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


def main():
    if not KUNCI:
        berhenti("GEMINI_API_KEY belum ada di Secrets.")
    if not BOT:
        berhenti("TELEGRAM_BOT_TOKEN belum ada di Secrets.")
    perintah = baca("perintah.txt") or berhenti("File perintah.txt belum ada atau kosong.")
    chat = CHAT or cari_chat()

    print("Pekerja 1: menulis naskah...")
    hasil = tanya_ai(MODEL_TULIS, {"input": perintah + "\n\nTulis HANYA kalimat yang diucapkan. "
                     "Tanpa judul, tanpa keterangan adegan, tanpa simbol."})
    naskah = "".join(ambil(hasil, "text", "text")).strip() or berhenti("AI tidak menulis apa pun. Coba lagi.")
    telegram("sendMessage", {"chat_id": chat, "text": "Naskah hari ini:\n\n" + naskah[:3900]})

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
    print("Selesai. Cek Telegram.")


if __name__ == "__main__":
    main()
