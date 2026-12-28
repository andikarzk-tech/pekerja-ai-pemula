# Pekerja AI untuk pemula

Tiap pagi jam 05.00 WIB, empat pekerja ini jalan sendiri:

1. **Penulis** menulis naskah video 30 detik.
2. **Pengisi suara** membacakannya.
3. **Perakit video** mencari klip yang cocok, menempelkan suara dan teks, lalu menjadikannya video tegak.
4. **Kurir** menjadwalkan videonya ke YouTube Shorts.

Hasilnya masuk ke Telegram kamu dulu, jadi bisa ditonton sebelum tayang. Pekerja 3 dan 4 boleh dinyalakan belakangan. Tidak perlu bisa coding, tidak perlu instal program, bisa dari HP.

## Cara pasang

**1. Salin pekerjanya**

Masuk ke akun GitHub, lalu buka [halaman ini](https://github.com/andikarzk-tech/pekerja-ai-pemula/generate). Isi nama `pekerja-1`, pilih **Private**, tekan **Create repository**.

**2. Ambil kunci AI**

Buka [aistudio.google.com/apikey](https://aistudio.google.com/apikey), tekan **Create API key**, lalu salin.

> Kalau muncul halaman yang meminta kartu atau billing, **tutup saja**. Kita pakai yang gratis.

**3. Buat bot Telegram**

Di Telegram, cari **@BotFather**, ketik `/newbot`, ikuti langkahnya, lalu salin token-nya.

**4. Simpan dua kunci itu**

Di repository `pekerja-1` kamu, buka **Settings > Secrets and variables > Actions > New repository secret**. Buat dua:

| Name | Secret |
|---|---|
| `GEMINI_API_KEY` | kunci dari langkah 2 |
| `TELEGRAM_BOT_TOKEN` | token dari langkah 3 |

> Kunci itu seperti PIN ATM. Jangan ditulis di file, jangan dikirim ke siapa pun, jangan ikut ter-screenshot.

**5. Tes**

1. Buka menu **Actions > Pekerja harian > Run workflow**, lalu tekan tombol hijau **Run workflow**.
2. Sambil dia jalan, buka bot kamu di Telegram, tekan **START**, ketik `halo`. Dia menunggu 3 menit.
3. Bot akan mengirim Chat ID, naskah, dan suara.

**6. Simpan Chat ID**

Buat satu secret lagi bernama `TELEGRAM_CHAT_ID`, isinya angka dari bot. Selesai. Besok pagi dia jalan sendiri.

## Menyalakan Pekerja 3 (video)

1. Daftar gratis di [pixabay.com](https://pixabay.com), lalu buka [pixabay.com/api/docs](https://pixabay.com/api/docs/). Kunci kamu tertulis di bagian **key** (harus sudah masuk akun).
2. Simpan di Secrets dengan nama `PIXABAY_API_KEY`.
3. Buka **Actions > Pekerja harian > Run workflow**.

Tanpa kunci ini, Pekerja 1 dan 2 tetap jalan seperti biasa.

## Menyalakan Pekerja 4 (kurir YouTube)

Pekerja 3 harus sudah jalan. Semuanya tetap di repository yang sama, tidak perlu bikin baru.

1. Daftar gratis di [buffer.com](https://buffer.com), lalu sambungkan channel YouTube kamu.
2. Buka [publish.buffer.com/settings/api](https://publish.buffer.com/settings/api), tab **Personal Access**, tekan **+ New Key**. Izinnya biarkan tercentang semua, masa berlakunya pilih **1 year**, lalu tekan **Generate API Key** dan salin.
3. Simpan di Secrets dengan nama `BUFFER_API_KEY`.
4. Buka **Actions > Pekerja harian > Run workflow**. Tekan sekali saja, karena tiap Run menjadwalkan satu video baru.

Telegram akan mengabari judul dan jam tayangnya. Bawaannya jam 17.00 WIB. Mau jam lain? Buat file `kurir.txt`, isinya jam saja, misalnya `19.30`.

> Videonya tayang **publik**. Tonton dulu di Telegram. Kalau ada yang salah, hapus di [publish.buffer.com](https://publish.buffer.com) sebelum jam tayang.

Mau berhenti mengunggah? Hapus `BUFFER_API_KEY` dari Secrets. Pekerja 1 sampai 3 tetap jalan.

## Sudah pasang versi lama?

Ganti dua file. Lewat HP, cara paling aman adalah **hapus dulu, lalu buat baru**, supaya kode lama tidak tercampur.

| File | Isi terbaru |
|---|---|
| `pekerja.py` | [buka](https://raw.githubusercontent.com/andikarzk-tech/pekerja-ai-pemula/main/pekerja.py) |
| `.github/workflows/jadwal.yml` | [buka](https://raw.githubusercontent.com/andikarzk-tech/pekerja-ai-pemula/main/.github/workflows/jadwal.yml) |

Untuk tiap file:

1. Buka filenya di repository kamu, tekan **titik tiga > Delete file**, lalu **Commit changes** dua kali.
2. Buka isi terbaru dari tabel di atas, tekan lama, **Pilih semua**, **Salin**.
3. Di repository kamu, tekan **Add file > Create new file**. Tulis nama file persis seperti di tabel, tempel isinya, lalu **Commit changes**.

Kunci di Secrets tidak perlu dibuat ulang.

## Mengubah isinya

| File | Isinya |
|---|---|
| `perintah.txt` | Tugas penulis. Ganti kata *kucing* dengan tema kamu. |
| `suara.txt` | Baris 1: nama suara, misalnya `Puck`, `Kore`, `Charon`. Baris 2: gaya bicara. |
| `kurir.txt` | Jam tayang di YouTube (WIB), misalnya `17.00`. Boleh tidak ada. |

`riwayat.txt` dibuat otomatis, isinya tema yang sudah pernah ditulis supaya tidak diulang. Hapus kalau mau mulai dari awal.

Hanya mau naskah tanpa suara? Hapus `suara.txt`.

## Kalau gagal

Buka **Actions**, tekan yang bertanda merah, tekan **kerja**, lalu baca tulisan di bawah **BERHENTI**. Penyebabnya ditulis di situ.

| Masalah | Penyebab yang sering |
|---|---|
| Belum ada pesan masuk | Kamu belum menekan START, atau mengirim halo ke bot yang salah |
| Semua model gagal | Jatah gratis hari ini habis. Coba lagi besok |
| Tidak ada klip yang cocok | Temanya terlalu khusus. Pakai tema yang lebih umum |
| Kunci ditolak | Kunci tidak tersalin utuh. Buat ulang |
| SyntaxError | Kode lama tercampur dengan yang baru. Hapus `pekerja.py`, lalu buat baru |
| Kurir gagal | Kunci Buffer kedaluwarsa, atau YouTube belum tersambung di Buffer. Videonya tetap ada di Telegram |

## Perlu diketahui

- Paket gratis Gemini punya batas harian, dan isinya bisa dipakai Google untuk mengembangkan produknya. Jangan menulis hal rahasia di `perintah.txt`.
- Jadwal GitHub kadang terlambat beberapa menit.
- Klip dari Pixabay adalah video stok, jadi kadang kurang pas dengan kalimatnya. Tonton dulu sebelum diunggah.
- Pekerja 4 menandai videonya sebagai buatan AI, karena naskah dan suaranya memang dari AI.
- Baca dulu naskahnya sebelum dipakai. AI bisa salah.
