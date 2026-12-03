# SeragamKu — Sistem Manajemen Inventaris & Distribusi Seragam Sekolah

**SeragamKu** adalah aplikasi web manajemen inventaris stok seragam sekolah multi-toko dan multi-gudang berbasis **Flask (Python)** dan **MySQL/MariaDB**. Project ini dikembangkan untuk memenuhi tugas **Mata Kuliah Basis Data**, dengan fokus pada perancangan skema relasional (termasuk pola *supertype–subtype*), integritas referensial (*foreign key* & *cascading rules*), *view*, *stored procedure*, dan *trigger* di sisi database.

---

## Tujuan & Ruang Lingkup Aplikasi

Dalam pengelolaan distribusi seragam sekolah, setiap cabang toko memiliki gudang penyimpanan dengan kapasitas maksimal tertentu, sedangkan katalog seragam terbagi menjadi dua kategori utama: **Seragam Nasional** (memiliki atribut jenis nasional, potongan, model lengan) dan **Seragam Custom** (memiliki atribut jenis custom, nama sekolah, isi paket).

Aplikasi ini dibangun untuk:
1. Mengelola data master **Toko**, **Gudang**, dan **Katalog Seragam** (Nasional & Custom) secara terstruktur (*CRUD*).
2. Memantau ketersediaan stok seragam di tiap gudang dan cabang toko secara *real-time*.
3. Mencatat transaksi **Barang Masuk** dan **Barang Keluar** melalui *stored procedure* dengan validasi kapasitas otomatis di level database (*trigger*).
4. Menyajikan ringkasan kapasitas gudang, peringatan gudang hampir penuh (`>= 80%`), serta laporan stok per jenjang pendidikan (`TK`, `SD`, `SMP`, `SMA`).

---

## Arsitektur & Fitur Database (`gudang_seragam`)

Seluruh struktur basis data didefinisikan pada file [`gudang_seragam.sql`](gudang_seragam.sql) menggunakan engine **InnoDB** dan charset **utf8mb4**.

### 1. Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    TOKO ||--o{ GUDANG : "memiliki"
    GUDANG ||--o{ STOK_GUDANG : "menyimpan"
    SERAGAM ||--o{ STOK_GUDANG : "tercatat_di"
    SERAGAM ||--o| SERAGAM_NASIONAL : "subtipe_nasional"
    SERAGAM ||--o| SERAGAM_CUSTOM : "subtipe_custom"

    TOKO {
        varchar(10) id_toko PK
        varchar(100) nama_toko
        varchar(255) alamat
        varchar(50) kota
    }

    GUDANG {
        varchar(10) id_gudang PK
        varchar(10) id_toko FK
        varchar(100) nama_gudang
        int kapasitas_maksimal
    }

    SERAGAM {
        varchar(10) kode_seragam PK
        varchar(100) nama_seragam
        enum jenjang "TK, SD, SMP, SMA"
        enum kategori "Nasional, Custom"
        varchar(10) ukuran
    }

    SERAGAM_NASIONAL {
        varchar(10) kode_seragam PK,FK
        enum jenis_nasional "TK, Merah-Putih, Biru-Putih, Abu-Putih, Putih-Hitam, Pramuka"
        varchar(50) jenis_potongan
        varchar(30) model_lengan
    }

    SERAGAM_CUSTOM {
        varchar(10) kode_seragam PK,FK
        enum jenis_custom "Batik, Identitas, Olahraga, Muslim"
        varchar(100) nama_sekolah
        varchar(100) isi_paket
    }

    STOK_GUDANG {
        varchar(10) id_gudang PK,FK
        varchar(10) kode_seragam PK,FK
        int jumlah_stok
    }
```

### 2. Penjelasan Tabel & Relasi

| Tabel | Primary Key | Foreign Key & Aturan Relasi | Keterangan |
|---|---|---|---|
| `toko` | `id_toko` | — | Menyimpan data cabang toko (`nama_toko`, `alamat`, `kota`). |
| `gudang` | `id_gudang` | `id_toko` → `toko(id_toko)` (`ON UPDATE CASCADE`) | Menyimpan data gudang beserta `kapasitas_maksimal`. Toko yang masih memiliki gudang tidak dapat dihapus sebelum gudangnya dihapus/dipindahkan. |
| `seragam` | `kode_seragam` | — | Tabel induk (*supertype*) katalog seragam dengan `jenjang`, `kategori`, dan `ukuran`. |
| `seragam_nasional` | `kode_seragam` | `kode_seragam` → `seragam(kode_seragam)` (`ON DELETE CASCADE`, `ON UPDATE CASCADE`) | Tabel subtipe khusus seragam kategori `Nasional`. |
| `seragam_custom` | `kode_seragam` | `kode_seragam` → `seragam(kode_seragam)` (`ON DELETE CASCADE`, `ON UPDATE CASCADE`) | Tabel subtipe khusus seragam kategori `Custom`. |
| `stok_gudang` | `(id_gudang, kode_seragam)` | `id_gudang` → `gudang(id_gudang)` & `kode_seragam` → `seragam(kode_seragam)` (`ON DELETE CASCADE`, `ON UPDATE CASCADE`) | Tabel penghubung (*associative entity* M:N) yang menyimpan `jumlah_stok` tiap seragam di masing-masing gudang. |

### 3. Indeks (*Indexes*)

Selain *Primary Key* dan indeks *Foreign Key*, basis data memiliki indeks tambahan untuk mempercepat pencarian dan pengelompokan:
- `idx_seragam_jenjang` pada `seragam(jenjang)`
- `idx_seragam_kategori` pada `seragam(kategori)`
- `idx_toko_nama` pada `toko(nama_toko)`

### 4. Views (Tampilan Virtual)

| Nama View | Tabel Sumber | Kegunaan di Aplikasi |
|---|---|---|
| `v_daftar_seragam_lengkap` | `seragam`, `seragam_nasional`, `seragam_custom`, `stok_gudang` | Menggabungkan atribut seragam induk, detail subtipe (Nasional/Custom), dan agregasi `total_stok_semua_gudang` untuk halaman **Data Seragam**. |
| `v_kapasitas_gudang` | `gudang`, `toko`, `stok_gudang` | Menghitung `total_terisi`, `sisa_kapasitas`, dan `persentase_terisi` tiap gudang. Dipakai di **Dashboard**, **Data Gudang**, **Barang Masuk/Keluar**, dan **notifikasi header** (`>= 80%`). |
| `v_stok_per_toko` | `stok_gudang`, `gudang`, `toko`, `seragam` | Menampilkan rincian stok lengkap beserta toko dan gudangnya untuk **Dashboard**, **Stok Gudang**, dan **Laporan**. |

### 5. Stored Procedures

| Prosedur | Parameter | Cara Kerja |
|---|---|---|
| `SP_BarangMasuk` | `p_id_gudang`, `p_kode_seragam`, `p_jumlah_masuk` | Mengecek apakah `p_kode_seragam` ada di tabel `seragam`, lalu menambah stok ke `stok_gudang` menggunakan `INSERT ... ON DUPLICATE KEY UPDATE` dan mengembalikan kolom `Pesan`. |
| `SP_BarangKeluar` | `p_id_gudang`, `p_kode_seragam`, `p_jumlah_keluar` | Mengecek `jumlah_stok` di `stok_gudang`. Jika mencukupi, mengurangi stok dan mengembalikan pesan `BERHASIL`; jika tidak mencukupi, menolak transaksi dengan pesan `GAGAL`. |
| `SP_CekStokJenjang` | `p_jenjang` | Mengambil rincian stok dari `v_stok_per_toko` sesuai jenjang pendidikan (`TK`, `SD`, `SMP`, `SMA`) untuk halaman **Laporan**. |

### 6. Triggers (Validasi Integritas Kapasitas)

Kedua *trigger* berikut menjaga agar data stok tidak pernah negatif dan tidak melebihi `kapasitas_maksimal` gudang meskipun mutasi dilakukan langsung di database:
- **`TRG_CekKapasitas_Insert`** (`BEFORE INSERT ON stok_gudang`): memvalidasi `NEW.jumlah_stok >= 0` serta memastikan `(v_total_sekarang + NEW.jumlah_stok) <= v_kapasitas`. Jika melanggar, database membangkitkan `SIGNAL SQLSTATE '45000'`.
- **`TRG_CekKapasitas_Update`** (`BEFORE UPDATE ON stok_gudang`): memvalidasi `NEW.jumlah_stok >= 0` serta memastikan `(v_total_lain + NEW.jumlah_stok) <= v_kapasitas`. Jika melanggar, database membangkitkan `SIGNAL SQLSTATE '45000'`.

### 7. Data Awal (*Seed Data*)

File `gudang_seragam.sql` sudah memuat data contoh awal:
- **5 Toko** (`TKO-01` s.d. `TKO-05` di Bangkalan, Surabaya, Sidoarjo, Gresik, Malang)
- **5 Gudang** (`GDG-01` s.d. `GDG-05`)
- **10 Seragam** (`SRG-01` s.d. `SRG-10`: 5 Nasional & 5 Custom)
- **5 Entri Stok Awal** di `stok_gudang`

---

## Fitur Aplikasi Web

| Halaman | Route | Sumber Database & Operasi |
|---|---|---|
| **Dashboard** | `/` | Agregasi tabel `seragam`, `gudang`, `stok_gudang`, serta view `v_kapasitas_gudang` & `v_stok_per_toko`. |
| **Data Seragam** | `/seragam` | Read dari `v_daftar_seragam_lengkap` (pencarian + filter jenjang & kategori) dan **CRUD** ke `seragam`, `seragam_nasional`, & `seragam_custom` secara transaksional. |
| **Stok Gudang** | `/stok` | Menampilkan & mencari rincian stok per gudang/toko dari `v_stok_per_toko`. |
| **Barang Masuk** | `/barang-masuk` | Memanggil `SP_BarangMasuk` dan menampilkan pesan sukses/penolakan dari *trigger* kapasitas. |
| **Barang Keluar** | `/barang-keluar` | Memanggil `SP_BarangKeluar` dengan validasi kecukupan stok dari prosedur. |
| **Data Gudang** | `/gudang` | Menampilkan metrik kapasitas dari `v_kapasitas_gudang` dan **CRUD** ke tabel `gudang` (termasuk validasi kapasitas minimal terhadap stok terisi). |
| **Data Toko** | `/toko` | Menampilkan cabang toko, daftar gudang terkait, dan total stok serta **CRUD** ke tabel `toko`. |
| **Laporan** | `/laporan` | Rekap stok per jenjang (`TK`, `SD`, `SMP`, `SMA`) dan rincian stok melalui `SP_CekStokJenjang` serta `v_stok_per_toko`. |

---

## Teknologi yang Digunakan

- **Backend**: Python 3, Flask (`Flask>=3.0`)
- **Database Driver**: PyMySQL (`PyMySQL>=1.1`)
- **Database**: MySQL / MariaDB (diuji dengan MariaDB 10.4 / XAMPP)
- **Frontend**: HTML (Jinja2 Templates), CSS (`static/style.css`), JavaScript vanilla ringan untuk toggle form subtipe seragam

---

## Struktur Direktori

```text
seragamku/
├── app.py                  # Aplikasi Flask, konfigurasi DB, transaksi CRUD, & pemanggilan SP
├── gudang_seragam.sql      # Dump skema database (tabel, index, view, stored procedure, trigger, seed data)
├── requirements.txt        # Dependensi Python (Flask, PyMySQL)
├── static/
│   └── style.css           # Stylesheet tema antarmuka SeragamKu
└── templates/
    ├── _icons.html         # Makro ikon SVG
    ├── base.html           # Layout utama (sidebar, header pencarian, lonceng notifikasi)
    ├── dashboard.html      # Halaman ringkasan inventaris
    ├── seragam.html        # Daftar & filter katalog seragam
    ├── seragam_form.html   # Form tambah/edit seragam (Nasional & Custom)
    ├── stok.html           # Daftar stok per gudang & toko
    ├── mutasi.html         # Form Barang Masuk & Barang Keluar
    ├── gudang.html         # Daftar kapasitas gudang
    ├── gudang_form.html    # Form tambah/edit gudang
    ├── toko.html           # Daftar cabang toko
    ├── toko_form.html      # Form tambah/edit toko
    ├── laporan.html        # Laporan stok per jenjang pendidikan
    └── error.html          # Halaman fallback jika koneksi database gagal
```

---

## Cara Menjalankan di Lokal

1. **Siapkan Database MySQL/MariaDB**
   - Jalankan layanan MySQL/MariaDB (misalnya melalui **XAMPP**).
   - Buka **phpMyAdmin** (atau MySQL CLI), buat database bernama `gudang_seragam`, lalu impor file `gudang_seragam.sql` ke dalamnya.

2. **Install Dependensi Python**
   ```bash
   pip install -r requirements.txt
   ```

3. **Konfigurasi Koneksi (Opsional)**
   Secara default `app.py` menggunakan konfigurasi berikut:
   - `DB_HOST`: `127.0.0.1`
   - `DB_USER`: `root`
   - `DB_PASS`: *(kosong)*
   - `DB_NAME`: `gudang_seragam`

   Jika berbeda, atur lewat *environment variable* sebelum menjalankan aplikasi (contoh di PowerShell):
   ```powershell
   $env:DB_HOST="127.0.0.1"
   $env:DB_USER="root"
   $env:DB_PASS="password_kamu"
   $env:DB_NAME="gudang_seragam"
   ```

4. **Jalankan Aplikasi**
   ```bash
   python app.py
   ```
   Buka browser dan akses: **http://127.0.0.1:5000**
