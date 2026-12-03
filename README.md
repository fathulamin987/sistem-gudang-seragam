# SeragamKu - Manajemen Inventaris Seragam (Flask)

## Cara menjalankan
1. Nyalakan MySQL/MariaDB (XAMPP), lalu impor `gudang_seragam.sql` lewat phpMyAdmin
   (buat database `gudang_seragam` terlebih dulu, atau impor langsung - file sudah memuat nama database).
2. Pasang dependensi:  `pip install -r requirements.txt`
3. Jalankan:           `python app.py`
4. Buka                http://127.0.0.1:5000

Koneksi bawaan: host 127.0.0.1, user `root`, password kosong, database `gudang_seragam`.
Ubah lewat variabel lingkungan `DB_HOST`, `DB_USER`, `DB_PASS`, `DB_NAME`.

## Hubungan dengan database
| Halaman | Sumber data |
|---|---|
| Dashboard | tabel seragam, gudang, stok_gudang; view v_kapasitas_gudang, v_stok_per_toko |
| Data Seragam | view v_daftar_seragam_lengkap |
| Stok Gudang | view v_stok_per_toko |
| Barang Masuk / Keluar | stored procedure SP_BarangMasuk / SP_BarangKeluar (trigger kapasitas ikut bekerja) |
| Data Gudang | view v_kapasitas_gudang |
| Data Toko | tabel toko + gudang + stok_gudang |
| Laporan | SP_CekStokJenjang dan v_stok_per_toko |
