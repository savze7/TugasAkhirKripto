-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Waktu pembuatan: 06 Nov 2025 pada 08.00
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
-- Database: `transfer_agent1`
--

-- --------------------------------------------------------

--
-- Struktur dari tabel `agents`
--

CREATE TABLE `agents` (
  `id` int(11) NOT NULL,
  `username` varchar(100) NOT NULL,
  `password` varchar(255) NOT NULL,
  `nama_lengkap` varchar(100) NOT NULL,
  `klub_asal` varchar(100) DEFAULT NULL,
  `jabatan` varchar(100) DEFAULT NULL,
  `role` enum('admin','agen') DEFAULT 'agen',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data untuk tabel `agents`
--

INSERT INTO `agents` (`id`, `username`, `password`, `nama_lengkap`, `klub_asal`, `jabatan`, `role`, `created_at`) VALUES
(1, 'operator', 'f5182c34f66c46ba5c185fbad8f71db1c8da173b6f6c4c1bc8ecfcfdd426fd10', '$I*	', '', '*\ZO2', 'admin', '2025-11-06 05:43:46'),
(2, 'Dida', 'f5182c34f66c46ba5c185fbad8f71db1c8da173b6f6c4c1bc8ecfcfdd426fd10', '/\rT.	', '&\nB4\0', '(7&', 'agen', '2025-11-06 05:44:28'),
(3, 'Jepe', 'f5182c34f66c46ba5c185fbad8f71db1c8da173b6f6c4c1bc8ecfcfdd426fd10', '%\ZK(\0\ZE', '(\Z\n\0', '8\0I&\r\0', 'agen', '2025-11-06 05:45:08');

-- --------------------------------------------------------

--
-- Struktur dari tabel `files`
--

CREATE TABLE `files` (
  `id` int(11) NOT NULL,
  `file_name` varchar(255) DEFAULT NULL,
  `file_path` varchar(512) DEFAULT NULL,
  `encrypted` tinyint(1) DEFAULT 0,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data untuk tabel `files`
--

INSERT INTO `files` (`id`, `file_name`, `file_path`, `encrypted`, `created_at`) VALUES
(1, 'RUNDOWN PKK ARKAVIA 2025.docx', NULL, 1, '2025-11-05 11:52:37'),
(2, 'Analisa Bisnis Star Up.pdf', NULL, 1, '2025-11-05 11:54:20'),
(3, 'Contoh-surat-perjanjian-kerjasama-dalam-bidang-olah-raga-FH-UII.doc', NULL, 1, '2025-11-05 11:56:20'),
(4, 'PKN.docx', NULL, 1, '2025-11-05 12:05:08'),
(5, 'RUNDOWN PKK ARKAVIA 2025.docx', NULL, 1, '2025-11-05 19:58:23'),
(6, 'RUNDOWN PKK ARKAVIA 2025.docx', NULL, 1, '2025-11-05 20:01:04'),
(7, 'Tugas Pengolahan Citra-C.docx', NULL, 1, '2025-11-05 20:02:00'),
(8, 'TEKS MC TIRAKATAN.docx', NULL, 1, '2025-11-06 05:55:56'),
(9, '_Proposal KP 123230153_123230188.docx', NULL, 1, '2025-11-06 06:46:18');

-- --------------------------------------------------------

--
-- Struktur dari tabel `transfer_logs`
--

CREATE TABLE `transfer_logs` (
  `id` int(11) NOT NULL,
  `agent_id` int(11) NOT NULL,
  `receiver_id` int(11) DEFAULT NULL,
  `pemain_encrypted` text NOT NULL,
  `klub_tujuan_encrypted` text NOT NULL,
  `harga_encrypted` text NOT NULL,
  `keterangan_encrypted` text DEFAULT NULL,
  `aksi` enum('enkripsi','dekripsi') NOT NULL,
  `algoritma` varchar(100) NOT NULL,
  `decrypt_code_hash` varchar(255) DEFAULT NULL,
  `waktu` datetime DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data untuk tabel `transfer_logs`
--

INSERT INTO `transfer_logs` (`id`, `agent_id`, `receiver_id`, `pemain_encrypted`, `klub_tujuan_encrypted`, `harga_encrypted`, `keterangan_encrypted`, `aksi`, `algoritma`, `decrypt_code_hash`, `waktu`) VALUES
(1, 2, 3, 'gAAAAABpDEH8VI71expDqJ4WC8R79P0WUkTkRmP00k1HJ63yHIclYWfgTguKH8hqtPplVdQIFG4mfQhqpk_8fnQiNkyvOWWoCA==', 'gAAAAABpDEH8u8d7LJbY8WzUXevKInj8tU5FObIFuKFHTtmXTpm6ljAmRCVo2KyhymYsYdCFvu1zadJd1-CKTBWmELXsW_kRuQ==', 'gAAAAABpDEH8tURQI-XgQqMGO0W_gOeK_haDtxRTHkrtkWvGj0Wx_YbSlejfaNt4Ln8R0DctjGl3v8CXwsWeVUKBL4wO_QnDXw==', 'gAAAAABpDEH83st6hZzqlqCXe32HT_2g11zmxnIKJxrollBgwVhSWAaWvr6iY7sdrlEcbSiSo0ly9tjxS-R22Zk82t7zYklF2w==', 'enkripsi', 'Vigenere+Fernet', '612464e638d4afe25bab197b3f60f70705483db0ae7b51cc1521994d85351632', '2025-11-06 13:36:44');

--
-- Indexes for dumped tables
--

--
-- Indeks untuk tabel `agents`
--
ALTER TABLE `agents`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `username` (`username`);

--
-- Indeks untuk tabel `files`
--
ALTER TABLE `files`
  ADD PRIMARY KEY (`id`);

--
-- Indeks untuk tabel `transfer_logs`
--
ALTER TABLE `transfer_logs`
  ADD PRIMARY KEY (`id`),
  ADD KEY `agent_id` (`agent_id`),
  ADD KEY `receiver_id` (`receiver_id`);

--
-- AUTO_INCREMENT untuk tabel yang dibuang
--

--
-- AUTO_INCREMENT untuk tabel `agents`
--
ALTER TABLE `agents`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=4;

--
-- AUTO_INCREMENT untuk tabel `files`
--
ALTER TABLE `files`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=10;

--
-- AUTO_INCREMENT untuk tabel `transfer_logs`
--
ALTER TABLE `transfer_logs`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- Ketidakleluasaan untuk tabel pelimpahan (Dumped Tables)
--

--
-- Ketidakleluasaan untuk tabel `transfer_logs`
--
ALTER TABLE `transfer_logs`
  ADD CONSTRAINT `transfer_logs_ibfk_1` FOREIGN KEY (`agent_id`) REFERENCES `agents` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `transfer_logs_ibfk_2` FOREIGN KEY (`receiver_id`) REFERENCES `agents` (`id`) ON DELETE SET NULL;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
