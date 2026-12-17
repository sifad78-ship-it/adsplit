# AdSplit

Web landing page dengan **A/B testing**, pelacakan funnel pemasaran, dashboard KPI, dan simulator anggaran iklan.
Dibuat untuk Tugas Pembuatan Web Digital Marketing (Dosen: Chairuddin), judul nomor 3 "AdSplit".

## Anggota kelompok

| Nama | Peran |
|---|---|
| Siti Fadhillah | Backend, database, KPI, simulator, dashboard admin |
| Saniah | Frontend halaman publik (landing A/B), cookie consent, kebijakan privasi, laporan |

## Fitur

- **2 varian landing page (A/B)** dengan pembagian trafik acak 50:50. Pengunjung hanya dicatat dan diberi cookie setelah menekan Terima di banner cookie. Setelah itu ia selalu melihat varian yang sama. Tanpa persetujuan, tidak ada data kunjungan yang disimpan.
- **Form lead capture** (nama, email, kota, usia, dan kotak persetujuan) dan aksi akhir (conversion).
- **Tracking UTM** (`utm_source`, `utm_medium`, `utm_campaign`) pada setiap tautan masuk.
- **Funnel di database**: Impression → Click → Visit → Lead → Conversion (model AIDA).
- **Dashboard KPI**: CTR, Conversion Rate, CPL, CPA, ROAS, perbandingan kanal.
- **Tabel pemenang A/B** lengkap dengan uplift dan uji signifikansi (Z-test dua proporsi).
- **Segmentasi audiens** berdasarkan 2 variabel: kota dan kelompok usia.
- **Simulator anggaran iklan** (budget, CPC, lead rate → estimasi klik, lead, CPA, ROAS) dengan 3 skenario.
- **Generator link UTM** dengan riwayat tautan.
- **Login admin** untuk dashboard, simulator, dan generator UTM.
- **Cookie consent** (Terima atau Tolak, dicatat di tabel `consents`) dan **Kebijakan Privasi** yang merujuk UU PDP No. 27/2022.

## Pemenuhan ketentuan tugas

| Ketentuan | Di mana |
|---|---|
| Tracking UTM | Parameter `utm_*` pada tautan masuk disimpan bersama data pengunjung. Tautan dibuat di halaman `/utm`. |
| Funnel di database | Tabel `events` (click, visit, lead, conversion) dan `ad_costs` (impression dan biaya). |
| Dashboard KPI | Halaman `/dashboard`: CTR, Conversion Rate, CPL, CPA, ROAS. |
| Segmentasi minimal 2 variabel | Kota dan kelompok usia. |
| Cookie consent dan Kebijakan Privasi | Banner cookie, tabel `consents`, halaman Kebijakan Privasi. |
| Data minimal 100 pelanggan dan 500 interaksi | 172 lead dan 3.826 event (lihat bagian Data dummy). |

## Teknologi

Python 3.10+, Flask, Flask-SQLAlchemy, PyMySQL, MySQL (final) atau SQLite (pengembangan), Bootstrap 5 (halaman publik), Faker (data dummy).

## Instalasi (Windows)

1. Instal **Python 3.10+** dari python.org (centang *Add Python to PATH*) dan **Git**.
2. Ambil kode dan masuk ke foldernya:
   ```
   git clone https://github.com/sifad78-ship-it/adsplit.git
   cd adsplit
   ```
3. Buat dan aktifkan virtual environment, lalu instal library:
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
   Jika PowerShell menolak `activate`, jalankan dulu `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`.
4. Buat file `.env` dari contoh. File ini tidak ikut GitHub, jadi setiap anggota membuatnya sendiri:
   ```
   Copy-Item .env.example .env
   ```
   Isi `SECRET_KEY`, `ADMIN_PASSWORD`, dan `DATABASE_URL`. Tanpa `.env`, aplikasi memakai SQLite dan password admin bawaan `admin123`. **Ganti password ini sebelum aplikasi dipublikasikan.**
5. Buat tabel dan isi data dummy:
   ```
   flask --app app init-db
   python seed.py
   ```
6. Jalankan:
   ```
   flask --app app run --debug
   ```

## Memakai MySQL (XAMPP)

1. Buka XAMPP Control Panel, klik **Start** pada MySQL. MySQL harus menyala sebelum aplikasi dijalankan, termasuk saat demo.
2. Buka `http://localhost/phpmyadmin`, buat database `adsplit` dengan collation `utf8mb4_unicode_ci`. Bisa juga lewat SQL:
   ```sql
   CREATE DATABASE adsplit CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
3. Di `.env`, isi:
   ```
   DATABASE_URL=mysql+pymysql://root:@localhost:3306/adsplit?charset=utf8mb4
   ```
   XAMPP memakai user `root` dengan password kosong. Jika MySQL punya password, tulis di antara `root:` dan `@`. Karakter khusus pada password harus di-encode, misalnya `@` menjadi `%40`.
4. Jalankan `flask --app app init-db` dan `python seed.py`.

PostgreSQL: gunakan `DATABASE_URL=postgresql://user:password@localhost:5432/adsplit` dan instal `psycopg2-binary`.

## Halaman

| Alamat | Fungsi | Login |
|---|---|---|
| `/promo?utm_source=instagram&utm_medium=cpc&utm_campaign=promo_desember` | Landing page (varian A atau B) | tidak |
| `/promo?v=A` atau `/promo?v=B` | Pratinjau satu varian, tanpa pencatatan | tidak |
| `/thanks` | Halaman terima kasih dan tombol konversi | tidak |
| `/privacy` | Kebijakan Privasi | tidak |
| `/login` | Masuk admin | tidak |
| `/dashboard` | KPI, funnel, uji A/B, kanal, segmentasi | ya |
| `/simulator` | Simulator anggaran iklan | ya |
| `/utm` | Generator link UTM | ya |

## Cara menguji varian A/B

Buka `/promo?v=A` dan `/promo?v=B` untuk melihat kedua desain secara langsung. Pratinjau ini tidak dicatat ke database.

Untuk menguji pembagian acak, buka `/promo?...` di jendela biasa, tekan Terima pada banner cookie, lalu ulangi di jendela **incognito**. Pembagian bersifat acak, jadi kadang dua jendela mendapat varian yang sama.

## Data dummy

`python seed.py` menghapus seluruh data lama lalu membuat data simulasi 30 hari terakhir. Hasilnya selalu sama karena random seed tetap. Jumlah di bawah mengikuti `seed.py` terakhir.

| Tabel | Jumlah | Syarat tugas |
|---|---|---|
| `leads` (pelanggan) | 172 | minimal 100 |
| `events` (interaksi funnel) | 3.826 | minimal 500 |
| `visitors` | 1.800 | |
| `ad_costs` | 294 | |
| `consents` | 1.800 | |
| `campaigns` | 2 | |

## Database dump dan dataset

- **Dataset CSV** (semua tabel, semua jenis database): `python export_csv.py`. Hasilnya ada di folder `dataset/`.
- **Dump SQL MySQL** (XAMPP):
  ```
  C:\xampp\mysql\bin\mysqldump.exe -u root --result-file=adsplit_dump.sql adsplit
  ```
- **Memulihkan dump**: di phpMyAdmin pilih database `adsplit`, klik *Import*, lalu pilih file dump. Lewat terminal, gunakan `cmd` karena PowerShell tidak mendukung tanda `<`:
  ```
  cmd /c "C:\xampp\mysql\bin\mysql.exe -u root adsplit < adsplit_dump.sql"
  ```

## Desain

Halaman publik dan halaman admin memakai induk template dan CSS yang terpisah, sehingga mengubah satu sisi tidak memengaruhi sisi lain.

| | Halaman publik | Halaman admin |
|---|---|---|
| Template induk | `base.html` | `admin_root.html`, lalu `admin_base.html` (navigasi) |
| CSS | `static/css/style.css` | `static/css/adsplit.css` (fondasi) dan `static/css/admin.css` |
| Tampilan | Brand fiktif "Tuang", font Fraunces dan DM Sans | Aksen tunggal hijau sage (`--c-accent`) |

Semua warna admin disimpan sebagai variabel di blok `:root` pada `adsplit.css`. Untuk mengganti brand cukup ubah nilai itu.

Halaman publik memuat Bootstrap dan Google Fonts dari CDN, jadi butuh koneksi internet. Tanpa internet, font berganti ke font bawaan dan komponen Bootstrap tidak tampil rapi. Periksa koneksi sebelum demo.

## Rumus KPI

| KPI | Rumus |
|---|---|
| CTR | klik ÷ impression |
| Lead Rate | lead ÷ visit |
| Conversion Rate | conversion ÷ klik |
| CPL (Cost per Lead) | biaya iklan ÷ lead |
| CPA | biaya iklan ÷ conversion |
| ROAS | pendapatan ÷ biaya iklan |
| Uplift A/B | (Lead Rate B − Lead Rate A) ÷ Lead Rate A |

Catatan perhitungan:
- Impression dan biaya iklan berasal dari tabel `ad_costs` dan tidak memiliki informasi varian. Biaya dibagi ke varian A dan B sesuai porsi klik masing-masing.
- Pendapatan = jumlah conversion × nilai per conversion kampanye.
- Metrik uji A/B adalah Lead Rate, karena jumlah lead lebih banyak dari conversion sehingga ujinya lebih stabil. Varian dinyatakan menang jika p-value < 0,05.
- Segmentasi kota dan usia memakai data lead. Conversion rate segmen = conversion ÷ lead di segmen tersebut.

## Privasi dan etika data

- Data pribadi yang dikumpulkan dibatasi pada nama, email, kota, dan usia, hanya untuk keperluan kampanye. Form lead meminta persetujuan lewat kotak centang yang menaut ke Kebijakan Privasi.
- Cookie yang dipakai:
  - `consent`: menyimpan pilihan pada banner (Terima atau Tolak), berlaku 1 tahun.
  - `adsplit_vid`: pengenal pengunjung dan penentu varian A/B. Hanya dipasang setelah pengunjung menekan Terima.
  - Cookie sesi login admin.
- Persetujuan dicatat di tabel `consents` sebagai audit log.
- Seluruh data pada proyek ini adalah data simulasi (Faker), bukan data orang sungguhan.

## Struktur folder

```
adsplit/
├── app.py              # aplikasi Flask: route, login, konfigurasi
├── models.py           # struktur tabel database
├── kpi.py              # perhitungan KPI, uji A/B, segmentasi
├── simulator.py        # logika simulator anggaran iklan
├── utm.py              # pembuat link UTM
├── seed.py             # pembuat data dummy
├── export_csv.py       # ekspor dataset ke CSV
├── requirements.txt
├── .env.example        # contoh konfigurasi
├── templates/
│   ├── base.html                # induk halaman publik
│   ├── landing_a.html, landing_b.html, thanks.html, privacy.html
│   ├── _cookie_banner.html, _lead_form.html, _sections.html, _cup.html
│   ├── admin_root.html          # induk halaman admin
│   ├── admin_base.html, _admin_nav.html
│   └── dashboard.html, leads.html, login.html, simulator.html, utm.html
└── static/
    ├── css/  style.css (publik), adsplit.css dan admin.css (admin)
    └── js/   consent.js (banner cookie), app.js (halaman publik)
```

## Pembagian kerja

| Pemilik | File |
|---|---|
| Orang A (Siti Fadhillah) | `app.py`, `models.py`, `kpi.py`, `simulator.py`, `utm.py`, `seed.py`, database, seluruh template admin (`admin_root`, `admin_base`, `_admin_nav`, `dashboard`, `leads`, `login`, `simulator`, `utm`), `adsplit.css`, `admin.css` |
| Orang B (Saniah) | `base.html`, `landing_a`, `landing_b`, `thanks`, `privacy`, `_cookie_banner`, `_lead_form`, `_sections`, `_cup`, `style.css`, `static/js/`, laporan, slide |

Aturan kerja bersama:
- Jalankan `git pull` sebelum mulai bekerja. Setelah selesai: `git add -A`, `git commit -m "pesan yang jelas"`, `git push`.
- Pindahkan file antar laptop lewat Git, bukan dengan menyalin satu folder penuh. Menyalin folder `templates` menimpa file milik orang lain.
- Template publik memanggil tiga nama route: `landing`, `submit_lead`, dan `privacy`. Jika nama route di `app.py` diubah, kabari Orang B.
- Orang B yang menambah field baru pada form wajib memberi tahu Orang A, supaya `app.py` membacanya.

## Masalah umum

| Pesan | Penyebab dan perbaikan |
|---|---|
| `Can't connect to MySQL server ... 10061` | MySQL belum menyala. Klik Start pada MySQL di XAMPP. |
| `Access denied for user 'root'` (1045) | Password di `DATABASE_URL` salah, atau karakter khusus belum di-encode. XAMPP bawaan tanpa password. |
| `Unknown database 'adsplit'` | Database belum dibuat. Buat lewat phpMyAdmin. |
| `BuildError: Could not build url for endpoint ...` | Nama route di `app.py` tidak sama dengan yang dipanggil template. Samakan dengan tiga nama di bagian Pembagian kerja. |
| Tampilan dashboard berubah setelah menyalin file frontend | Template atau CSS admin tertimpa. Pulihkan file admin dari Git: `git restore --source=HEAD -- templates static/css`. |