# ⚗️ ASIBPAP
### *Aplikasi Sederhana Inventaris Barang dan Peminjaman Alat Praktikum*

> *"Mencatat lebih rapi, meminjam lebih tertib, memantau lebih pasti."*

**ASIBPAP** adalah aplikasi berbasis web yang dirancang untuk membantu pengelolaan inventaris peralatan laboratorium praktikum sekaligus mencatat proses peminjaman, pengembalian, dan riwayat transaksi secara terstruktur[cite: 6, 7]. Dibangun menggunakan **Python (Flask)** dan terhubung langsung ke **MySQL (`asibpap_db`)**, aplikasi ini menyatukan informasi stok dan alur transaksi dalam satu tampilan yang ringkas, jelas, dan mudah digunakan oleh **Mahasiswa** maupun **Asisten Praktikum**[cite: 6, 8].

---

## ✨ Fitur Utama Aplikasi

* **📊 Dashboard Ringkasan**
  Menampilkan ringkasan cepat mengenai jumlah jenis alat praktikum yang terdaftar serta total catatan riwayat transaksi yang telah terjadi.
* **➕ Tambah Alat Praktikum Baru**
  Menyediakan formulir pengisian *Kode Alat*, *Nama Alat*, dan *Stok Awal* untuk menambahkan item peralatan baru ke daftar inventaris laboratorium dengan pengecekan validasi dan keunikan kode[cite: 6, 8].
* **📋 Form Peminjaman Alat**
  Mempermudah pencatatan peminjaman melalui pemilihan alat yang tersedia, pengisian *Nama Peminjam* (mahasiswa atau asisten), penentuan *Jumlah Pinjam*, serta pemrosesan transaksi pinjam dengan validasi ketersediaan stok.
* **📦 Daftar Inventaris Alat Praktikum**
  Menyajikan tabel inventaris yang memuat *Kode*, *Nama Alat*, *Stok Tersedia*, jumlah unit yang *Sedang Dipinjam*, serta tombol *Hapus* yang terlindungi saat alat masih berstatus dipinjam.
* **🔄 Alur Pengembalian & Riwayat Transaksi**
  Mendukung proses pengembalian alat agar *Stok Tersedia* kembali bertambah, jumlah *Sedang Dipinjam* berkurang, serta status dan waktu transaksi tercatat rapi dalam riwayat[cite: 6, 8].
* **♻️ Reset Data Awal Terkontrol**
  Memudahkan pengembalian data ke kondisi awal demo saat pengujian atau demonstrasi proyek berlangsung.

---

## 🗂️ Struktur Proyek

```text
ASIBPAP/
├── .github/
│   └── workflows/
│       └── ci-cd.yml
├── templates/
│   └── index.html
├── config.py
├── app.py
├── test_app.py
├── README.md
└── requirements.txt