# 🧪 ASIBPAP — Aplikasi Sederhana Inventaris Barang dan Peminjaman Alat Praktikum

> **Sistem pencatatan inventaris serta peminjaman dan pengembalian alat praktikum berbasis web dengan alur DevOps, pengujian otomatis, dan CI/CD GitHub Actions.**

---

## ✨ Ringkasan Aplikasi

**ASIBPAP** 
Aplikasi yang dirancang untuk membantu pengelolaan peralatan laboratorium atau kegiatan praktikum agar lebih tertib, transparan, dan minim kesalahan pencatatan. Melalui antarmuka web yang ringan, pengguna dapat memantau ketersediaan alat sekaligus mencatat keluar-masuk peminjaman secara langsung.

---

## 🚀 Fitur Utama

* **Manajemen Inventaris Alat** — Menambahkan data alat baru (kode alat, nama alat, dan stok awal), melihat stok tersedia serta jumlah yang sedang dipinjam, dan menghapus item yang tidak sedang dipinjam.
* **Peminjaman & Pengembalian Alat** — Mencatat peminjaman alat oleh mahasiswa atau peminjam dengan pengecekan stok otomatis, serta memperbarui status pengembalian ketika alat kembali.
* **Validasi & Pencegahan Bug** — Menolak input kosong, mencegah stok tidak valid, serta menghindari duplikasi kode atau nama alat pada daftar inventaris.

---

## 🛠️ Implementasi Materi UAS

* **DevOps** — Menerapkan siklus pengembangan bertahap mulai dari perencanaan, penulisan kode, pengujian otomatis, hingga proses *build* dan *deployment*.
* **Manajemen Risiko** — Mengidentifikasi risiko kehilangan kode atau kesalahan program, serta memitigasinya melalui kontrol versi Git di GitHub dan pengujian otomatis.
* **CI/CD (GitHub Actions)** — Menjalankan pengujian otomatis menggunakan `pytest` serta menyiapkan paket *deployment* secara otomatis saat perubahan di-*push* atau di-*merge*.
* **Bug Analysis** — Menguji skenario input kosong, data ganda, dan ketersediaan stok guna memastikan sistem berjalan sesuai harapan.

---

## 📂 Struktur Project

```text
ASIBPAP/
├── .github/
│   └── workflows/
│       └── ci-cd.yml
├── templates/
│   └── index.html
├── app.py
├── test_app.py
├── requirements.txt
└── README.md