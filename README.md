# Pekerja AI untuk pemula

Tiap pagi sekitar jam 05.13 WIB, empat pekerja ini jalan sendiri:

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

Pekerja 3 harus sudah jalan. Semuanya tetap di repository yang sama. Siapkan waktu sekitar 30 menit, cukup sekali.

> **Matikan dulu terjemahan otomatis di Chrome** (titik tiga > Terjemahkan > Tampilkan aslinya). Kalau diterjemahkan, nama tombolnya jadi beda dengan panduan ini.

**1. Buat halaman kecil untuk aplikasimu**

Google meminta alamat halaman sebelum aplikasimu boleh dipakai terus.

1. Di GitHub, buat repository baru bernama `namakamu.github.io`. Ganti *namakamu* dengan username GitHub kamu, persis. Pilih **Public**.
2. Buat dua file di situ, **Add file > Create new file**:

| Nama file | Isinya |
|---|---|
| `index.html` | [salin dari sini](https://raw.githubusercontent.com/andikarzk-tech/pekerja-ai-pemula/main/halaman/index.html) |
| `privacy.html` | [salin dari sini](https://raw.githubusercontent.com/andikarzk-tech/pekerja-ai-pemula/main/halaman/privacy.html) |

3. Tunggu beberapa menit, lalu buka `https://namakamu.github.io`. Kalau halamannya muncul, lanjut.

**2. Siapkan proyek di Google**

Pakai akun Google yang punya channel YouTube kamu.

1. Buka [console.cloud.google.com](https://console.cloud.google.com), lalu buat proyek baru. Tawaran **Start free** atau kartu kredit **diabaikan saja**.
2. Buka [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com), tekan **Enable**.
3. Buka [Google Auth Platform](https://console.cloud.google.com/auth/overview), tekan **Get started**. Isi nama aplikasi `pekerja youtube` dan email kamu. Untuk Audience pilih **External**.
4. Buka menu **Branding**, lalu isi dan **Save**:
   - Application home page: `https://namakamu.github.io`
   - Privacy policy link: `https://namakamu.github.io/privacy.html`
   - Authorized domains: `namakamu.github.io`
5. Buka menu **Audience**, tekan **Publish app**, lalu **Confirm**. Statusnya harus **In production**.

> Langkah 5 jangan dilewati. Selama statusnya masih **Testing**, izinnya mati sendiri setelah 7 hari dan kurirnya berhenti.

**3. Ambil dua kunci**

1. Buka menu **Clients**, tekan **Create client**.
2. Application type: **TVs and Limited Input devices**. Nama bebas, misalnya `pekerja-4`. Kalau ada pilihan **AI-powered agent**, jangan dicentang.
3. Tekan **Create**. Salin **Client ID** dan **Client secret** saat itu juga.
4. Simpan di Secrets `pekerja-1` kamu, **Settings > Secrets and variables > Actions**:

| Name | Secret |
|---|---|
| `YT_CLIENT_ID` | Client ID |
| `YT_CLIENT_SECRET` | Client secret |

> **Client secret hanya tampil sekali.** Kalau terlanjur ditutup, buat client baru dan pakai pasangan yang baru.

**4. Tentukan jam dan channel**

Buat file `kurir.txt` di repository kamu, isinya dua baris:

```
17.00
@namachannelkamu
```

Baris 1 jam tayang (WIB). Baris 2 pengaman: videonya tidak akan masuk ke channel lain.

**5. Jalankan**

1. Buka **Actions > Pekerja harian > Run workflow**. Tekan sekali saja.
2. Tunggu pesan **Kurir minta izin YouTube** di Telegram. Buka tautannya, masukkan kodenya, pilih akun dan channel yang benar.
3. Muncul tulisan *Google hasn't verified this app*? Itu aplikasi buatanmu sendiri. Pastikan namanya sama dengan yang kamu buat tadi, tekan **Advanced**, lanjutkan, lalu izinkan.

Kodenya ditunggu 12 menit. Lewat dari itu, tekan **Run workflow** lagi. Izin ini cukup sekali.

Telegram akan mengabari judul dan jam tayangnya. Satu hari satu video. Kalau jam tayangnya kurang dari 1 jam lagi, atau hari itu sudah ada video, jadwalnya digeser ke hari berikutnya.

> Videonya tayang **publik**. Tonton dulu di Telegram. Kalau ada yang salah, hapus lewat tautan YouTube Studio di pesan itu sebelum jam tayang.

Mau berhenti mengunggah? Hapus `YT_CLIENT_ID` dari Secrets. Pekerja 1 sampai 3 tetap jalan.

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

> Dulu memakai Buffer? Versi ini langsung ke YouTube, jadi `BUFFER_API_KEY` tidak dipakai lagi dan boleh dihapus. Ikuti **Menyalakan Pekerja 4** dari awal. Video yang sudah dijadwalkan di Buffer tetap tayang.

## Mengubah isinya

| File | Isinya |
|---|---|
| `perintah.txt` | Tugas penulis. Ganti kata *kucing* dengan tema kamu. |
| `suara.txt` | Baris 1: nama suara, misalnya `Puck`, `Kore`, `Charon`. Baris 2: gaya bicara. |
| `kurir.txt` | Baris 1: jam tayang di YouTube (WIB), misalnya `17.00`. Baris 2: `@channel` kamu. |

`riwayat.txt` dibuat otomatis, isinya tema yang sudah pernah ditulis supaya tidak diulang. Hapus kalau mau mulai dari awal. `izin-youtube.enc` juga dibuat otomatis, isinya izin YouTube yang sudah dikunci. Jangan dihapus.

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
| Izin YouTube diminta terus | Status aplikasi masih **Testing**, atau `YT_CLIENT_SECRET` baru diganti |
| YT_CLIENT_ID ditolak Google | Jenis client-nya bukan **TVs and Limited Input devices** |
| YouTube Data API v3 belum dinyalakan | Tekan **Enable** di proyek Google yang sama dengan client-nya |
| Izinnya untuk channel lain | Tekan Run workflow lagi, lalu pilih channel yang sesuai `kurir.txt` |

## Perlu diketahui

- Paket gratis Gemini punya batas harian, dan isinya bisa dipakai Google untuk mengembangkan produknya. Jangan menulis hal rahasia di `perintah.txt`.
- Jadwal GitHub sering terlambat, kadang berjam-jam, dan sesekali terlewat. Kalau hari itu belum ada kabar di Telegram, tekan **Run workflow** sendiri.
- Klip dari Pixabay adalah video stok, jadi kadang kurang pas dengan kalimatnya. Tonton dulu sebelum diunggah.
- Pekerja 4 menandai videonya sebagai buatan AI, karena naskah dan suaranya memang dari AI.
- Baca dulu naskahnya sebelum dipakai. AI bisa salah.
