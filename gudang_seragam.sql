-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Waktu pembuatan: 03 Des 2026 pada 05.12
-- Versi server: 10.4.32-MariaDB
-- Versi PHP: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `gudang_seragam`
--

DELIMITER $$
--
-- Prosedur
--
CREATE DEFINER=`root`@`localhost` PROCEDURE `SP_BarangKeluar` (IN `p_id_gudang` VARCHAR(10), IN `p_kode_seragam` VARCHAR(10), IN `p_jumlah_keluar` INT)   BEGIN
    DECLARE v_stok_sekarang INT DEFAULT -1;

    SELECT jumlah_stok INTO v_stok_sekarang
    FROM stok_gudang
    WHERE id_gudang = p_id_gudang AND kode_seragam = p_kode_seragam;

    IF v_stok_sekarang = -1 OR v_stok_sekarang < p_jumlah_keluar THEN
        SELECT 'GAGAL: Stok seragam di gudang tidak mencukupi!' AS Pesan;
    ELSE
        UPDATE stok_gudang
        SET jumlah_stok = jumlah_stok - p_jumlah_keluar
        WHERE id_gudang = p_id_gudang AND kode_seragam = p_kode_seragam;

        SELECT CONCAT('BERHASIL: Dikeluarkan ', p_jumlah_keluar, ' pcs seragam ', p_kode_seragam, ' dari ', p_id_gudang) AS Pesan;
    END IF;
END$$

CREATE DEFINER=`root`@`localhost` PROCEDURE `SP_BarangMasuk` (IN `p_id_gudang` VARCHAR(10), IN `p_kode_seragam` VARCHAR(10), IN `p_jumlah_masuk` INT)   BEGIN
    DECLARE v_ada_seragam INT DEFAULT 0;

    SELECT COUNT(*) INTO v_ada_seragam
    FROM seragam
    WHERE kode_seragam = p_kode_seragam;

    IF v_ada_seragam = 0 THEN
        SELECT 'GAGAL: Kode seragam tidak ditemukan di katalog!' AS Pesan;
    ELSE
        INSERT INTO stok_gudang (id_gudang, kode_seragam, jumlah_stok)
        VALUES (p_id_gudang, p_kode_seragam, p_jumlah_masuk)
        ON DUPLICATE KEY UPDATE jumlah_stok = jumlah_stok + p_jumlah_masuk;

        SELECT CONCAT('BERHASIL: Ditambahkan ', p_jumlah_masuk, ' pcs seragam ', p_kode_seragam, ' ke ', p_id_gudang) AS Pesan;
    END IF;
END$$

CREATE DEFINER=`root`@`localhost` PROCEDURE `SP_CekStokJenjang` (IN `p_jenjang` VARCHAR(10))   BEGIN
    SELECT * FROM v_stok_per_toko WHERE jenjang = p_jenjang;
END$$

DELIMITER ;

-- --------------------------------------------------------

--
-- Struktur dari tabel `gudang`
--

CREATE TABLE `gudang` (
  `id_gudang` varchar(10) NOT NULL,
  `id_toko` varchar(10) NOT NULL,
  `nama_gudang` varchar(100) NOT NULL,
  `kapasitas_maksimal` int(11) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data untuk tabel `gudang`
--

INSERT INTO `gudang` (`id_gudang`, `id_toko`, `nama_gudang`, `kapasitas_maksimal`) VALUES
('GDG-01', 'TKO-01', 'Gudang Utama Bangkalan', 1000),
('GDG-02', 'TKO-02', 'Gudang Pusat Surabaya', 1500),
('GDG-03', 'TKO-03', 'Gudang Distribusi Sidoarjo', 1200),
('GDG-04', 'TKO-04', 'Gudang Stok Gresik', 900),
('GDG-05', 'TKO-05', 'Gudang Utama Malang', 1100);

-- --------------------------------------------------------

--
-- Struktur dari tabel `seragam`
--

CREATE TABLE `seragam` (
  `kode_seragam` varchar(10) NOT NULL,
  `nama_seragam` varchar(100) NOT NULL,
  `jenjang` enum('TK','SD','SMP','SMA') NOT NULL,
  `kategori` enum('Nasional','Custom') NOT NULL,
  `ukuran` varchar(10) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data untuk tabel `seragam`
--

INSERT INTO `seragam` (`kode_seragam`, `nama_seragam`, `jenjang`, `kategori`, `ukuran`) VALUES
('SRG-01', 'Setelan Seragam TK', 'TK', 'Nasional', 'M'),
('SRG-02', 'Setelan Merah-Putih SD', 'SD', 'Nasional', 'L'),
('SRG-03', 'Setelan Biru-Putih SMP', 'SMP', 'Nasional', 'L'),
('SRG-04', 'Setelan Abu-Putih SMA', 'SMA', 'Nasional', 'XL'),
('SRG-05', 'Setelan Putih-Hitam SMA', 'SMA', 'Nasional', 'L'),
('SRG-06', 'Kemeja Batik Sekolah SD', 'SD', 'Custom', 'M'),
('SRG-07', 'Seragam Identitas / Almamater SMP', 'SMP', 'Custom', 'L'),
('SRG-08', 'Setelan Olahraga SMA', 'SMA', 'Custom', 'XL'),
('SRG-09', 'Setelan Seragam Muslim TK', 'TK', 'Custom', 'S'),
('SRG-10', 'Kemeja Batik Identitas SMA', 'SMA', 'Custom', 'L');

-- --------------------------------------------------------

--
-- Struktur dari tabel `seragam_custom`
--

CREATE TABLE `seragam_custom` (
  `kode_seragam` varchar(10) NOT NULL,
  `jenis_custom` enum('Batik','Identitas','Olahraga','Muslim') NOT NULL,
  `nama_sekolah` varchar(100) NOT NULL,
  `isi_paket` varchar(100) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data untuk tabel `seragam_custom`
--

INSERT INTO `seragam_custom` (`kode_seragam`, `jenis_custom`, `nama_sekolah`, `isi_paket`) VALUES
('SRG-06', 'Batik', 'SDN 1 Bangkalan', 'Kemeja Batik Lengan Pendek Saja'),
('SRG-07', 'Identitas', 'SMPN 2 Surabaya', 'Rompi & Kemeja Identitas Sekolah'),
('SRG-08', 'Olahraga', 'SMAN 1 Sidoarjo', 'Kaos Lengan Panjang & Celana Training'),
('SRG-09', 'Muslim', 'TK Al-Hikmah Gresik', 'Baju Koko/Tunik & Celana/Rok Panjang'),
('SRG-10', 'Batik', 'SMAN 3 Malang', 'Kemeja Batik Lengan Panjang Saja');

-- --------------------------------------------------------

--
-- Struktur dari tabel `seragam_nasional`
--

CREATE TABLE `seragam_nasional` (
  `kode_seragam` varchar(10) NOT NULL,
  `jenis_nasional` enum('TK','Merah-Putih','Biru-Putih','Abu-Putih','Putih-Hitam','Pramuka') NOT NULL,
  `jenis_potongan` varchar(50) NOT NULL,
  `model_lengan` varchar(30) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data untuk tabel `seragam_nasional`
--

INSERT INTO `seragam_nasional` (`kode_seragam`, `jenis_nasional`, `jenis_potongan`, `model_lengan`) VALUES
('SRG-01', 'TK', 'Setelan Lengkap', 'Lengan Pendek'),
('SRG-02', 'Merah-Putih', 'Setelan Lengkap', 'Lengan Pendek'),
('SRG-03', 'Biru-Putih', 'Setelan Lengkap', 'Lengan Pendek'),
('SRG-04', 'Abu-Putih', 'Setelan Lengkap', 'Lengan Panjang'),
('SRG-05', 'Putih-Hitam', 'Setelan Lengkap', 'Lengan Panjang');

-- --------------------------------------------------------

--
-- Struktur dari tabel `stok_gudang`
--

CREATE TABLE `stok_gudang` (
  `id_gudang` varchar(10) NOT NULL,
  `kode_seragam` varchar(10) NOT NULL,
  `jumlah_stok` int(11) NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data untuk tabel `stok_gudang`
--

INSERT INTO `stok_gudang` (`id_gudang`, `kode_seragam`, `jumlah_stok`) VALUES
('GDG-01', 'SRG-02', 300),
('GDG-02', 'SRG-04', 450),
('GDG-03', 'SRG-08', 250),
('GDG-04', 'SRG-09', 200),
('GDG-05', 'SRG-10', 320);

--
-- Trigger `stok_gudang`
--
DELIMITER $$
CREATE TRIGGER `TRG_CekKapasitas_Insert` BEFORE INSERT ON `stok_gudang` FOR EACH ROW BEGIN
    DECLARE v_kapasitas INT;
    DECLARE v_total_sekarang INT;

    IF NEW.jumlah_stok < 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'GAGAL: Jumlah stok tidak boleh bernilai negatif!';
    END IF;

    SELECT kapasitas_maksimal INTO v_kapasitas
    FROM gudang
    WHERE id_gudang = NEW.id_gudang;

    SELECT COALESCE(SUM(jumlah_stok), 0) INTO v_total_sekarang
    FROM stok_gudang
    WHERE id_gudang = NEW.id_gudang;

    IF (v_total_sekarang + NEW.jumlah_stok) > v_kapasitas THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'GAGAL: Total stok melebihi kapasitas maksimal gudang!';
    END IF;
END
$$
DELIMITER ;
DELIMITER $$
CREATE TRIGGER `TRG_CekKapasitas_Update` BEFORE UPDATE ON `stok_gudang` FOR EACH ROW BEGIN
    DECLARE v_kapasitas INT;
    DECLARE v_total_lain INT;

    IF NEW.jumlah_stok < 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'GAGAL: Jumlah stok tidak boleh bernilai negatif!';
    END IF;

    SELECT kapasitas_maksimal INTO v_kapasitas
    FROM gudang
    WHERE id_gudang = NEW.id_gudang;

    SELECT COALESCE(SUM(jumlah_stok), 0) INTO v_total_lain
    FROM stok_gudang
    WHERE id_gudang = NEW.id_gudang AND kode_seragam <> OLD.kode_seragam;

    IF (v_total_lain + NEW.jumlah_stok) > v_kapasitas THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'GAGAL: Total stok melebihi kapasitas maksimal gudang!';
    END IF;
END
$$
DELIMITER ;

-- --------------------------------------------------------

--
-- Struktur dari tabel `toko`
--

CREATE TABLE `toko` (
  `id_toko` varchar(10) NOT NULL,
  `nama_toko` varchar(100) NOT NULL,
  `alamat` varchar(255) NOT NULL,
  `kota` varchar(50) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data untuk tabel `toko`
--

INSERT INTO `toko` (`id_toko`, `nama_toko`, `alamat`, `kota`) VALUES
('TKO-01', 'Toko Seragam Pelajar Bangkalan', 'Jl. Trunojoyo No. 15', 'Bangkalan'),
('TKO-02', 'Toko Seragam Pelajar Surabaya', 'Jl. Ahmad Yani No. 88', 'Surabaya'),
('TKO-03', 'Toko Seragam Pelajar Sidoarjo', 'Jl. Diponegoro No. 42', 'Sidoarjo'),
('TKO-04', 'Toko Seragam Pelajar Gresik', 'Jl. Dr. Sutomo No. 10', 'Gresik'),
('TKO-05', 'Toko Seragam Pelajar Malang', 'Jl. Soekarno Hatta No. 19', 'Malang');

-- --------------------------------------------------------

--
-- Stand-in struktur untuk tampilan `v_daftar_seragam_lengkap`
-- (Lihat di bawah untuk tampilan aktual)
--
CREATE TABLE `v_daftar_seragam_lengkap` (
`kode_seragam` varchar(10)
,`nama_seragam` varchar(100)
,`jenjang` enum('TK','SD','SMP','SMA')
,`kategori` enum('Nasional','Custom')
,`ukuran` varchar(10)
,`jenis_nasional` enum('TK','Merah-Putih','Biru-Putih','Abu-Putih','Putih-Hitam','Pramuka')
,`jenis_potongan` varchar(50)
,`model_lengan` varchar(30)
,`jenis_custom` enum('Batik','Identitas','Olahraga','Muslim')
,`nama_sekolah` varchar(100)
,`isi_paket` varchar(100)
,`total_stok_semua_gudang` decimal(32,0)
);

-- --------------------------------------------------------

--
-- Stand-in struktur untuk tampilan `v_kapasitas_gudang`
-- (Lihat di bawah untuk tampilan aktual)
--
CREATE TABLE `v_kapasitas_gudang` (
`id_gudang` varchar(10)
,`nama_gudang` varchar(100)
,`nama_toko` varchar(100)
,`kapasitas_maksimal` int(11)
,`total_terisi` decimal(32,0)
,`sisa_kapasitas` decimal(33,0)
,`persentase_terisi` decimal(37,1)
);

-- --------------------------------------------------------

--
-- Stand-in struktur untuk tampilan `v_stok_per_toko`
-- (Lihat di bawah untuk tampilan aktual)
--
CREATE TABLE `v_stok_per_toko` (
`id_toko` varchar(10)
,`nama_toko` varchar(100)
,`id_gudang` varchar(10)
,`nama_gudang` varchar(100)
,`kode_seragam` varchar(10)
,`nama_seragam` varchar(100)
,`jenjang` enum('TK','SD','SMP','SMA')
,`kategori` enum('Nasional','Custom')
,`ukuran` varchar(10)
,`jumlah_stok` int(11)
);

-- --------------------------------------------------------

--
-- Struktur untuk view `v_daftar_seragam_lengkap`
--
DROP TABLE IF EXISTS `v_daftar_seragam_lengkap`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `v_daftar_seragam_lengkap`  AS SELECT `s`.`kode_seragam` AS `kode_seragam`, `s`.`nama_seragam` AS `nama_seragam`, `s`.`jenjang` AS `jenjang`, `s`.`kategori` AS `kategori`, `s`.`ukuran` AS `ukuran`, `sn`.`jenis_nasional` AS `jenis_nasional`, `sn`.`jenis_potongan` AS `jenis_potongan`, `sn`.`model_lengan` AS `model_lengan`, `sc`.`jenis_custom` AS `jenis_custom`, `sc`.`nama_sekolah` AS `nama_sekolah`, `sc`.`isi_paket` AS `isi_paket`, coalesce(sum(`sg`.`jumlah_stok`),0) AS `total_stok_semua_gudang` FROM (((`seragam` `s` left join `seragam_nasional` `sn` on(`s`.`kode_seragam` = `sn`.`kode_seragam`)) left join `seragam_custom` `sc` on(`s`.`kode_seragam` = `sc`.`kode_seragam`)) left join `stok_gudang` `sg` on(`s`.`kode_seragam` = `sg`.`kode_seragam`)) GROUP BY `s`.`kode_seragam`, `s`.`nama_seragam`, `s`.`jenjang`, `s`.`kategori`, `s`.`ukuran`, `sn`.`jenis_nasional`, `sn`.`jenis_potongan`, `sn`.`model_lengan`, `sc`.`jenis_custom`, `sc`.`nama_sekolah`, `sc`.`isi_paket` ;

-- --------------------------------------------------------

--
-- Struktur untuk view `v_kapasitas_gudang`
--
DROP TABLE IF EXISTS `v_kapasitas_gudang`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `v_kapasitas_gudang`  AS SELECT `g`.`id_gudang` AS `id_gudang`, `g`.`nama_gudang` AS `nama_gudang`, `t`.`nama_toko` AS `nama_toko`, `g`.`kapasitas_maksimal` AS `kapasitas_maksimal`, coalesce(sum(`sg`.`jumlah_stok`),0) AS `total_terisi`, `g`.`kapasitas_maksimal`- coalesce(sum(`sg`.`jumlah_stok`),0) AS `sisa_kapasitas`, round(coalesce(sum(`sg`.`jumlah_stok`),0) / `g`.`kapasitas_maksimal` * 100,1) AS `persentase_terisi` FROM ((`gudang` `g` join `toko` `t` on(`g`.`id_toko` = `t`.`id_toko`)) left join `stok_gudang` `sg` on(`g`.`id_gudang` = `sg`.`id_gudang`)) GROUP BY `g`.`id_gudang`, `g`.`nama_gudang`, `t`.`nama_toko`, `g`.`kapasitas_maksimal` ;

-- --------------------------------------------------------

--
-- Struktur untuk view `v_stok_per_toko`
--
DROP TABLE IF EXISTS `v_stok_per_toko`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `v_stok_per_toko`  AS SELECT `t`.`id_toko` AS `id_toko`, `t`.`nama_toko` AS `nama_toko`, `g`.`id_gudang` AS `id_gudang`, `g`.`nama_gudang` AS `nama_gudang`, `s`.`kode_seragam` AS `kode_seragam`, `s`.`nama_seragam` AS `nama_seragam`, `s`.`jenjang` AS `jenjang`, `s`.`kategori` AS `kategori`, `s`.`ukuran` AS `ukuran`, `sg`.`jumlah_stok` AS `jumlah_stok` FROM (((`stok_gudang` `sg` join `gudang` `g` on(`sg`.`id_gudang` = `g`.`id_gudang`)) join `toko` `t` on(`g`.`id_toko` = `t`.`id_toko`)) join `seragam` `s` on(`sg`.`kode_seragam` = `s`.`kode_seragam`)) ;

--
-- Indexes for dumped tables
--

--
-- Indeks untuk tabel `gudang`
--
ALTER TABLE `gudang`
  ADD PRIMARY KEY (`id_gudang`),
  ADD KEY `fk_gudang_toko` (`id_toko`);

--
-- Indeks untuk tabel `seragam`
--
ALTER TABLE `seragam`
  ADD PRIMARY KEY (`kode_seragam`),
  ADD KEY `idx_seragam_jenjang` (`jenjang`),
  ADD KEY `idx_seragam_kategori` (`kategori`);

--
-- Indeks untuk tabel `seragam_custom`
--
ALTER TABLE `seragam_custom`
  ADD PRIMARY KEY (`kode_seragam`);

--
-- Indeks untuk tabel `seragam_nasional`
--
ALTER TABLE `seragam_nasional`
  ADD PRIMARY KEY (`kode_seragam`);

--
-- Indeks untuk tabel `stok_gudang`
--
ALTER TABLE `stok_gudang`
  ADD PRIMARY KEY (`id_gudang`,`kode_seragam`),
  ADD KEY `fk_stok_seragam` (`kode_seragam`);

--
-- Indeks untuk tabel `toko`
--
ALTER TABLE `toko`
  ADD PRIMARY KEY (`id_toko`),
  ADD KEY `idx_toko_nama` (`nama_toko`);

--
-- Ketidakleluasaan untuk tabel pelimpahan (Dumped Tables)
--

--
-- Ketidakleluasaan untuk tabel `gudang`
--
ALTER TABLE `gudang`
  ADD CONSTRAINT `fk_gudang_toko` FOREIGN KEY (`id_toko`) REFERENCES `toko` (`id_toko`) ON UPDATE CASCADE;

--
-- Ketidakleluasaan untuk tabel `seragam_custom`
--
ALTER TABLE `seragam_custom`
  ADD CONSTRAINT `fk_custom_seragam` FOREIGN KEY (`kode_seragam`) REFERENCES `seragam` (`kode_seragam`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Ketidakleluasaan untuk tabel `seragam_nasional`
--
ALTER TABLE `seragam_nasional`
  ADD CONSTRAINT `fk_nasional_seragam` FOREIGN KEY (`kode_seragam`) REFERENCES `seragam` (`kode_seragam`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Ketidakleluasaan untuk tabel `stok_gudang`
--
ALTER TABLE `stok_gudang`
  ADD CONSTRAINT `fk_stok_gudang` FOREIGN KEY (`id_gudang`) REFERENCES `gudang` (`id_gudang`) ON DELETE CASCADE ON UPDATE CASCADE,
  ADD CONSTRAINT `fk_stok_seragam` FOREIGN KEY (`kode_seragam`) REFERENCES `seragam` (`kode_seragam`) ON DELETE CASCADE ON UPDATE CASCADE;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
