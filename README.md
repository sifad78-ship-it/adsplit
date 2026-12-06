# AdSplit

Web landing page dengan **A/B testing**, pelacakan funnel pemasaran, dashboard KPI, dan simulator anggaran iklan.
Dibuat untuk Tugas Pembuatan Web Digital Marketing (Dosen: Chairuddin), judul nomor 3 "AdSplit".

**Anggota kelompok**

| Nama | Peran |
|---|---|
| (isi nama Orang A) | Backend, database, KPI, simulator |
| (isi nama Orang B) | Frontend, dashboard, cookie consent, laporan |

## Fitur

- **2 varian landing page (A/B)** dengan pembagian trafik acak 50:50. Varian disimpan di cookie, sehingga satu pengunjung selalu melihat varian yang sama.
- **Form lead capture** (nama, email, kota, usia) dan aksi akhir (conversion).
- **Tracking UTM** (`utm_source`, `utm_medium`, `utm_campaign`) pada setiap tautan masuk.
- **Funnel di database**: Impression → Click → Visit → Lead → Conversion (model AIDA).
- **Dashboard KPI**: CTR, Conversion Rate, CPL, CPA, ROAS, perbandingan kanal.
- **Tabel pemenang A/B** lengkap dengan uplift dan uji signifikansi (Z-test dua proporsi).
- **Segmentasi audiens** berdasarkan 2 variabel: kota dan kelompok usia.
- **Simulator anggaran iklan** (budget, CPC, lead rate → estimasi klik, lead, CPA, ROAS) dengan 3 skenario.
- **Generator link UTM** dengan riwayat tautan.
- **Login admin** untuk halaman dashboard, simulator, dan generator UTM.
- **Cookie consent** dan **Kebijakan Privasi** (rujukan UU PDP No. 27/2022).

## Teknologi

Python 3.10+, Flask, Flask-SQLAlchemy, SQLite (pengembangan) atau MySQL/PostgreSQL (final), Bootstrap 5, Chart.js, Faker (data dummy).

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
4. (Opsional) Salin `.env.example` menjadi `.env`, lalu ubah `ADMIN_PASSWORD`, `SECRET_KEY`, dan `DATABASE_URL`.
   Tanpa `.env`, aplikasi memakai SQLite dan password admin bawaan `admin123`. **Ganti password ini sebelum aplikasi dipublikasikan.**
5. Buat tabel dan isi data dummy:
   ```
   flask --app app init-db
   python seed.py
   ```
6. Jalankan:
   ```
   flask --app app run --debug
   ```

## Halaman

| Alamat | Fungsi | Login |
|---|---|---|
| `/promo?utm_source=instagram&utm_medium=cpc&utm_campaign=promo_desember` | Landing page A atau B (`?v=A` / `?v=B` untuk pratinjau tanpa pencatatan) | tidak |
| `/terima-kasih` | Halaman terima kasih dan tombol konfirmasi langganan (conversion) | tidak |
| `/privasi` | Kebijakan Privasi | tidak |
| `/admin` | Pintu masuk admin (login lalu dashboard) | ya |
| `/dashboard` | Dashboard KPI, funnel, uji A/B, kanal, segmentasi | ya |
| `/leads` | Daftar lead | ya |
| `/simulator` | Simulator anggaran iklan | ya |
| `/utm` | Generator link UTM | ya |

## Alur persetujuan cookie (UU PDP)

1. Pengunjung membuka landing page. Varian A/B ditampilkan, tetapi **belum ada yang dicatat** dan belum ada cookie pelacak.
2. Pengunjung menekan **Terima**: backend mencatat persetujuan di tabel `consents`, membuat pengunjung (varian + UTM), mencatat click dan visit, lalu memasang cookie `adsplit_vid`.
3. Pengunjung menekan **Tolak**: hanya persetujuan yang dicatat, tanpa pelacakan.
4. Mengisi form (dengan centang persetujuan) tetap bisa dilakukan walau banner ditolak; lead dicatat atas persetujuan eksplisit di form.

## Cara menguji varian A/B

Buka link `/promo?...` di jendela biasa, lalu di jendela **incognito**. Pembagian varian bersifat acak, jadi kadang sama beberapa kali. Tulisan `[debug] Kamu melihat varian ...` di bagian bawah halaman hanya untuk pengembangan dan harus dihapus sebelum demo.

## Data dummy

`python seed.py` menghapus seluruh data lama lalu membuat data simulasi 30 hari terakhir, dengan hasil yang selalu sama (random seed tetap):

| Tabel | Jumlah | Syarat tugas |
|---|---|---|
| `leads` (pelanggan) | 172 | minimal 100 |
| `events` (interaksi funnel) | 3.826 | minimal 500 |
| `visitors` | 1.800 | |
| `ad_costs` | 294 | |
| `consents` | 1.800 | |
| `campaigns` | 2 | |

## Pindah ke MySQL

1. Instal MySQL Server (atau gunakan MySQL dari XAMPP) dan buat database:
   ```sql
   CREATE DATABASE adsplit CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
2. Di file `.env`, isi:
   ```
   DATABASE_URL=mysql+pymysql://root:PASSWORD@localhost:3306/adsplit?charset=utf8mb4
   ```
   (XAMPP biasanya memakai user `root` dengan password kosong: `mysql+pymysql://root:@localhost:3306/adsplit?charset=utf8mb4`)
3. Buat tabel dan data:
   ```
   flask --app app init-db
   python seed.py
   ```

PostgreSQL: gunakan `DATABASE_URL=postgresql://user:password@localhost:5432/adsplit` dan instal `psycopg2-binary` (`pip install psycopg2-binary`).

## Database dump dan dataset

- **Dataset CSV** (semua tabel, semua jenis database): `python export_csv.py`. Hasilnya ada di folder `dataset/`.
- **Dump SQL MySQL**: `mysqldump -u root -p adsplit > adsplit_dump.sql`
  (atau lewat phpMyAdmin/MySQL Workbench: *Export*).
- **Memulihkan dump**: `mysql -u root -p adsplit < adsplit_dump.sql`

## Desain

Semua warna disimpan sebagai variabel di blok `:root` pada `static/css/adsplit.css`. Aksen tunggal adalah hijau sage (`--c-accent`);
untuk mengganti brand cukup ubah nilai itu. Halaman admin memakai `admin_base.html` (sidebar); sisi pengunjung punya tema sendiri di `static/css/style.css` (brand fiktif "Tuang") lewat `public_base.html`.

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

- Data pribadi yang dikumpulkan dibatasi pada nama, email, kota, dan usia, hanya untuk keperluan kampanye.
- Cookie yang dipakai: `adsplit_vid` (penentu varian A/B dan pengenal pengunjung) dan cookie sesi login admin.
- Persetujuan cookie dicatat di tabel `consents` sebagai audit log.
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
│   ├── public_base.html, landing_a.html, landing_b.html, _lead_form.html,
│   │   _cookie_banner.html, thanks.html, privacy.html     # sisi pengunjung (Orang B)
│   └── base.html, admin_base.html, dashboard.html, leads.html,
│       simulator.html, utm.html, login.html, _admin_nav.html   # sisi admin (Orang A)
└── static/
    ├── css/style.css   # gaya sisi pengunjung (Orang B)
    ├── css/adsplit.css # fondasi desain admin: warna (variabel), tombol, kartu, tabel
    ├── css/admin.css   # sidebar dan dashboard admin
    └── js/consent.js   # banner cookie
```

## Pembagian kerja

- **Orang A**: `app.py`, `models.py`, `kpi.py`, `simulator.py`, `utm.py`, `seed.py`, database, README.
- **Orang B**: folder `templates/` dan `static/`, cookie consent, Kebijakan Privasi, laporan, slide.

Aturan kerja bersama: `git pull` sebelum mulai, `git add .`, `git commit -m "pesan"`, lalu `git push` setelah selesai.
