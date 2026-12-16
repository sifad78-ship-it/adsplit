# AdSplit

Web landing page dengan **A/B testing**, pelacakan funnel pemasaran, dashboard KPI, dan simulator anggaran iklan.
Dibuat untuk Tugas Pembuatan Web Digital Marketing (Dosen: Chairuddin), judul nomor 3 "AdSplit".
Brand fiktif yang dipromosikan: **Tuang** (kopi langganan). Seluruh data pada proyek ini adalah **data simulasi**.

**Anggota kelompok**

| Nama | Peran |
|---|---|
| (Siti Fadhillah) | Backend, database, KPI, simulator, dashboard admin |
| (Saniah) | Landing page A/B, banner cookie consent, kebijakan privasi, laporan |

## Fitur

- **Dua varian landing page (A/B)** dengan pembagian acak 50:50. Varian dicatat di database, sehingga satu pengunjung selalu melihat varian yang sama.
- **Form lead capture** (nama, email, kota, usia) dan aksi akhir **Konfirmasi langganan** (conversion).
- **Tracking UTM** (`utm_source`, `utm_medium`, `utm_campaign`) pada setiap tautan masuk.
- **Funnel di database**: Impression → Click → Visit → Lead → Conversion (model AIDA).
- **Dashboard KPI**: CTR, Conversion Rate, CPL, CPA, ROAS, perbandingan kanal.
- **Uji A/B**: tabel pemenang, uplift, dan uji signifikansi (Z-test dua proporsi).
- **Segmentasi audiens** berdasarkan 2 variabel: kota dan kelompok usia.
- **Simulator anggaran iklan** (budget, CPC, lead rate → estimasi klik, lead, CPA, ROAS) dengan 3 skenario.
- **Generator link UTM** dengan riwayat tautan, dan **Daftar lead**.
- **Cookie consent granular** dan **Kebijakan Privasi** (rujukan UU PDP No. 27/2022). Pengunjung tidak dilacak sebelum menekan *Terima*.
- **Login admin** untuk semua halaman pengelolaan.

## Teknologi

Python 3.10+, Flask, Flask-SQLAlchemy, **MySQL** (final) atau SQLite (pengembangan cepat), Bootstrap 5, Faker (data dummy).

## Instalasi

Kebutuhan: **Python 3.10+** (centang *Add Python to PATH* saat instalasi) dan **Git**. Perintah di bawah untuk Windows (PowerShell).

1. Ambil kode:
   ```
   git clone https://github.com/sifad78-ship-it/adsplit.git
   cd adsplit
   ```
2. Buat virtual environment dan pasang library:
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
   Jika PowerShell menolak `activate`, jalankan dulu `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`.
3. Buat file konfigurasi: salin `.env.example` menjadi `.env`, lalu isi `SECRET_KEY` dan `ADMIN_PASSWORD`.
   File `.env` berisi rahasia dan **tidak ikut ke GitHub**.
4. Pilih database: **Opsi A (MySQL, sesuai ketentuan tugas)** atau **Opsi B (SQLite, tanpa instalasi tambahan)**. Keduanya dijelaskan di bawah.
5. Jalankan:
   ```
   flask --app app run --debug
   ```
6. Buka `http://127.0.0.1:5000/admin` dan masuk dengan `ADMIN_PASSWORD` dari `.env`.

> Tanpa file `.env`, aplikasi memakai SQLite dan password admin bawaan `admin123`. **Ganti sebelum aplikasi dipublikasikan.**

## Opsi A: Database MySQL

Diuji dengan MySQL Server 8 dan MySQL Workbench di Windows.

**1. Pastikan server MySQL menyala.** Di PowerShell: `Get-Service *mysql*`. Statusnya harus `Running`. Jika `Stopped`, jalankan PowerShell sebagai Administrator lalu `Start-Service MySQL80` (sesuaikan dengan nama layanan yang muncul).

**2. Buat database dan pengguna khusus.** Buka MySQL Workbench, sambungkan ke server, lalu jalankan di tab Query (pilih semua, klik ikon petir pertama atau tekan `Ctrl + Shift + Enter`):
```sql
CREATE DATABASE IF NOT EXISTS adsplit CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'adsplit_user'@'localhost' IDENTIFIED BY 'GantiDenganPasswordAnda';
GRANT ALL PRIVILEGES ON adsplit.* TO 'adsplit_user'@'localhost';
FLUSH PRIVILEGES;
```
Hasil `0 row(s) affected` pada perintah-perintah ini adalah normal. Gunakan password yang hanya berisi huruf dan angka agar tidak perlu dikodekan di URL.

**3. Isi `.env`:**
```
DATABASE_URL=mysql+pymysql://adsplit_user:GantiDenganPasswordAnda@localhost:3306/adsplit?charset=utf8mb4
```
Jika password mengandung simbol, tulis dalam bentuk kode: `@` menjadi `%40`, `#` menjadi `%23`, `/` menjadi `%2F`, `:` menjadi `%3A`, `%` menjadi `%25`.
Anda boleh memakai akun `root` sebagai gantinya: `mysql+pymysql://root:PASSWORD@localhost:3306/adsplit?charset=utf8mb4`.

**4. Buat tabel dan isi data dummy:**
```
flask --app app init-db
python seed.py
```
Pada MySQL, `seed.py` memakan waktu sekitar setengah menit. Jika berhasil, ringkasan akhirnya memuat `leads : 172`.

**5. Periksa di Workbench:** muat ulang panel *Schemas*. Database `adsplit` harus berisi 7 tabel: `ad_costs`, `campaigns`, `consents`, `events`, `leads`, `utm_links`, `visitors`.

## Opsi B: SQLite (tanpa instalasi database)

Cukup biarkan `DATABASE_URL=sqlite:///adsplit.db` di `.env` (atau tanpa `.env`), lalu jalankan `flask --app app init-db` dan `python seed.py`. Database tersimpan sebagai file di folder `instance/`.

## Memulihkan database dari dump

File dump (`adsplit_dump.sql`) disertakan sebagai luaran proyek. Cara memulihkannya di MySQL milik penilai:

**Lewat MySQL Workbench (paling mudah):**
1. Menu **Server → Data Import**.
2. Pilih **Import from Self-Contained File** dan tunjuk `adsplit_dump.sql`.
3. Klik **Start Import**.
4. Pada `.env`, isi `DATABASE_URL` dengan akun MySQL milik Anda sendiri (biasanya `root`). Dump tidak membawa pengguna `adsplit_user`.

**Lewat terminal (PowerShell tidak mendukung tanda `<`):**
```
mysql -u root -p -e "source E:/lokasi/adsplit_dump.sql"
```
Gunakan garis miring `/` pada alamat file. Jika `mysql` tidak dikenali, jalankan dari folder `bin` instalasi MySQL.

Setelah dipulihkan, jalankan aplikasi seperti biasa. **Tidak perlu** menjalankan `seed.py`, karena script itu **menghapus seluruh data lalu mengisi ulang**.

## Membuat dump dan dataset

- **Dump SQL (Workbench):** menu **Server → Data Export**, centang schema `adsplit`, pilih **Export to Self-Contained File**, centang **Include Create Schema**, lalu **Start Export**.
- **Dataset CSV (semua tabel):** `python export_csv.py`. Hasilnya ada di folder `dataset/`.

## Halaman

| Alamat | Fungsi | Login |
|---|---|---|
| `/promo?utm_source=instagram&utm_medium=cpc&utm_campaign=promo_desember` | Landing page A atau B (`?v=A` / `?v=B` untuk pratinjau tanpa pencatatan) | tidak |
| `/terima-kasih` | Halaman terima kasih dan tombol konfirmasi langganan (conversion) | tidak |
| `/privasi` | Kebijakan Privasi | tidak |
| `/admin` | Pintu masuk admin (login, lalu otomatis ke dashboard) | ya |
| `/dashboard` | Dashboard KPI, funnel, uji A/B, kanal, segmentasi | ya |
| `/leads` | Daftar lead | ya |
| `/simulator` | Simulator anggaran iklan | ya |
| `/utm` | Generator link UTM | ya |

Alamat `/` mengarahkan pengunjung biasa ke landing page, dan admin yang sudah login ke dashboard.

## Cara menguji varian A/B

Buka link `/promo?...` di jendela biasa, lalu di jendela **incognito**. Pembagian varian bersifat acak, jadi kadang sama beberapa kali. Untuk melihat tampilan tertentu tanpa mencatat apa pun, tambahkan `?v=A` atau `?v=B`.

## Alur persetujuan cookie (UU PDP)

1. Pengunjung membuka landing page. Varian ditampilkan, tetapi **belum ada yang dicatat** dan belum ada cookie pelacak.
2. Pengunjung menekan **Terima**: persetujuan tercatat di tabel `consents`, pengunjung dibuat (varian dan UTM), click dan visit tercatat, lalu cookie `adsplit_vid` dipasang.
3. Pengunjung menekan **Tolak**: hanya persetujuan yang tercatat, tanpa pelacakan.
4. Mengisi form (dengan centang persetujuan) tetap bisa dilakukan walau banner ditolak. Lead dicatat atas persetujuan eksplisit di form.

## Data dummy

`python seed.py` **menghapus seluruh data lama** lalu membuat data simulasi 30 hari terakhir. Hasilnya selalu sama di semua komputer (random seed tetap):

| Tabel | Jumlah | Syarat tugas |
|---|---|---|
| `leads` (pelanggan) | 172 | minimal 100 |
| `events` (interaksi funnel) | 3.826 | minimal 500 |
| `visitors` | 1.800 | |
| `ad_costs` | 294 | |
| `consents` | 1.800 | |
| `campaigns` | 2 | |

Peringatan `DeprecationWarning: utcnow` pada Python 3.12 ke atas hanya pemberitahuan versi dan tidak mempengaruhi hasil.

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
- Kedua landing page berbeda dalam banyak elemen sekaligus (headline, warna, tata letak, teks). Hasil uji menunjukkan paket desain mana yang lebih baik, bukan elemen mana yang berpengaruh.

## Privasi dan etika data

- Data pribadi yang dikumpulkan dibatasi pada nama, email, kota, dan usia, hanya untuk keperluan kampanye.
- Cookie: `consent` (pilihan persetujuan), `adsplit_vid` (hanya jika pengunjung menerima), dan cookie sesi (menyelesaikan pendaftaran dan login admin).
- Persetujuan dicatat di tabel `consents` sebagai audit log.
- Seluruh data pada proyek ini adalah data simulasi (Faker), bukan data orang sungguhan.

## Pemecahan masalah

| Pesan | Penyebab dan solusi |
|---|---|
| `Access denied for user ... (1045)` | Password di `.env` tidak sama dengan password pengguna MySQL, atau simbolnya belum dikodekan |
| `Access denied ... to database 'adsplit' (1044)` | Perintah `GRANT` belum dijalankan untuk pengguna tersebut |
| `Unknown database 'adsplit'` | Database belum dibuat (lihat Opsi A, langkah 2) |
| `Can't connect to MySQL server` | Layanan MySQL belum menyala (lihat Opsi A, langkah 1) |
| `cryptography package is required` atau `No module named 'pymysql'` | Virtual environment belum aktif atau `pip install -r requirements.txt` belum dijalankan |
| Tabel di MySQL kosong, tetapi dashboard tetap tampil | Aplikasi masih memakai SQLite. Pastikan `.env` berada satu folder dengan `app.py`, lalu nyalakan ulang server |
| Password admin tidak bekerja, tetapi `admin123` bisa | File `.env` tidak terbaca. Periksa lokasinya dan pastikan `python-dotenv` terpasang |

## Struktur folder

```
adsplit/
├── app.py              # aplikasi Flask: route, login, konsen, konfigurasi
├── models.py           # struktur tabel database
├── kpi.py              # perhitungan KPI, uji A/B, segmentasi
├── simulator.py        # logika simulator anggaran iklan
├── utm.py              # pembuat link UTM
├── seed.py             # pembuat data dummy
├── export_csv.py       # ekspor dataset ke CSV
├── requirements.txt
├── .env.example        # contoh konfigurasi
├── adsplit_dump.sql    # dump database MySQL
├── dataset/            # dataset CSV
├── templates/
│   ├── public_base.html, landing_a.html, landing_b.html, _lead_form.html,
│   │   _cookie_banner.html, thanks.html, privacy.html          # sisi pengunjung
│   └── base.html, admin_base.html, dashboard.html, leads.html,
│       simulator.html, utm.html, login.html, _admin_nav.html   # sisi admin
└── static/
    ├── css/style.css   # gaya sisi pengunjung
    ├── css/adsplit.css # fondasi desain admin: warna (variabel), tombol, kartu, tabel
    ├── css/admin.css   # sidebar dan dashboard admin
    └── js/consent.js   # banner cookie
```

## Desain

Semua warna sisi admin disimpan sebagai variabel di blok `:root` pada `static/css/adsplit.css`. Aksen tunggal adalah hijau sage (`--c-accent`); untuk mengganti tema cukup ubah nilai itu. Sisi pengunjung memakai tema sendiri di `static/css/style.css`.

## Pembagian kerja

- **Orang A**: `app.py`, `models.py`, `kpi.py`, `simulator.py`, `utm.py`, `seed.py`, database, dashboard admin, README.
- **Orang B**: landing page A/B, banner cookie, kebijakan privasi, `static/css/style.css`, `static/js/consent.js`, laporan, slide.

Aturan kerja bersama: `git pull` sebelum mulai, lalu `git add .`, `git commit -m "pesan"`, dan `git push` setelah selesai. Jangan mengunggah lewat tombol Upload di situs GitHub.