# Cara Deploy GRATIS ke Streamlit Community Cloud

Ini akan membuat aplikasi Anda punya alamat web sendiri (contoh:
`novel-saya.streamlit.app`) yang bisa dibuka dari laptop, HP, browser
mana saja — gratis, tanpa kartu kredit.

## Yang dibutuhkan
- Akun GitHub (gratis, buat di github.com kalau belum punya)
- Akun Streamlit Community Cloud (gratis, login pakai akun GitHub)
- API key Gemini gratis (aistudio.google.com/apikey) — dimasukkan nanti
  LANGSUNG DI APLIKASINYA saat dipakai, bukan di sini, jadi aman.

## LANGKAH 1 — Upload kode ke GitHub

1. Buka github.com, login/daftar.
2. Klik tombol hijau **"New"** (buat repository baru).
3. Nama repository bebas, misal `novel-generator`. Pilih **Public**
   (lebih gampang, atau Private juga bisa). Klik **Create repository**.
4. Di halaman repo kosong itu, klik **"uploading an existing file"**.
5. Drag & drop 3 file ini ke situ: `app.py`, `requirements.txt`, `README.md`.
6. Scroll bawah, klik **"Commit changes"**.

Selesai — kode Anda sekarang ada di GitHub.

## LANGKAH 2 — Deploy ke Streamlit Cloud

1. Buka **share.streamlit.io**, klik **"Sign in"**, pilih **Continue with GitHub**.
2. Izinkan (Authorize) Streamlit mengakses akun GitHub Anda.
3. Klik tombol **"Create app"** / **"New app"**.
4. Pilih:
   - Repository: `nama-akun-anda/novel-generator`
   - Branch: `main`
   - Main file path: `app.py`
5. Klik **"Deploy!"**.
6. Tunggu 1-3 menit (Streamlit install dependency otomatis dari
   `requirements.txt`). Setelah selesai, Anda dapat URL publik seperti
   `https://novel-generator-xxxx.streamlit.app`.

## LANGKAH 3 — Pakai aplikasinya

1. Buka URL tadi dari browser (laptop atau HP, sama saja).
2. Di sidebar kiri, paste **Gemini API Key** Anda (ambil gratis di
   aistudio.google.com/apikey). Key ini hanya dipakai selama tab
   browser terbuka, tidak disimpan di server manapun.
3. Isi tab **Story Bible**, **Gaya Bahasa**, **Outline Bab** sesuai
   novel Anda (sudah ada contoh bawaan "Jas Beraroma Vanilla" yang
   bisa langsung diedit/dihapus).
4. Ke tab **Generate**, pilih bab, klik **"Generate Bab Terpilih"**.
5. **PENTING:** sebelum menutup tab browser, klik **"Download Project
   (.zip)"** di sidebar untuk menyimpan hasil kerja Anda (story bible +
   semua bab + progress). Aplikasi gratis ini TIDAK menyimpan data
   secara permanen di server — kalau app "tidur" (tidak dibuka >7 hari)
   atau restart, data di dalamnya bisa hilang.
6. Lain kali mau lanjut: buka lagi URL-nya, upload zip yang tadi
   di-download lewat **"Upload Project (.zip)"** di sidebar.

## Catatan
- Aplikasi gratis Streamlit Cloud akan "tidur" kalau tidak dibuka
  beberapa hari — tinggal buka URL-nya lagi, otomatis bangun (~30 detik).
- Kalau nanti mau update kode (misal saya kasih perbaikan baru), tinggal
  upload ulang file yang berubah ke GitHub repo yang sama — Streamlit
  Cloud otomatis re-deploy dalam ~1 menit.
- Kalau muncul error saat deploy, screenshot pesan errornya dan kirim
  ke saya, biasanya gampang diperbaiki.
