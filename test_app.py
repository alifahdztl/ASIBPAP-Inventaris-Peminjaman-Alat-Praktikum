import pytest
from app import app, inventaris, riwayat_peminjaman, tambah_alat_baru, proses_pinjam_alat, proses_kembali_alat, hapus_alat_by_id


@pytest.fixture(autouse=True)
def reset_data():
    """Reset data sebelum setiap skenario test dijalankan."""
    inventaris.clear()
    inventaris.extend([
        {"id": 1, "kode": "ALT-001", "nama": "Multimeter Digital", "stok": 5, "dipinjam": 0},
    ])
    riwayat_peminjaman.clear()


def test_halaman_utama():
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert b"Aplikasi Inventaris Barang" in response.data


def test_tambah_alat_valid():
    sukses, pesan = tambah_alat_baru("ALT-002", "Solder Listrik", 3)
    assert sukses is True
    assert len(inventaris) == 2


def test_validasi_data_kosong():
    sukses, pesan = tambah_alat_baru("", "", 2)
    assert sukses is False
    assert "tidak boleh kosong" in pesan


def test_validasi_data_ganda():
    sukses, pesan = tambah_alat_baru("ALT-001", "Multimeter Digital", 2)
    assert sukses is False
    assert "Data ganda" in pesan


def test_peminjaman_dan_pengembalian():
    sukses_pinjam, _ = proses_pinjam_alat(1, "Budi", 2)
    assert sukses_pinjam is True
    assert inventaris[0]["stok"] == 3
    assert inventaris[0]["dipinjam"] == 2

    sukses_kembali, _ = proses_kembali_alat(1)
    assert sukses_kembali is True
    assert inventaris[0]["stok"] == 5
    assert inventaris[0]["dipinjam"] == 0


def test_hapus_alat():
    sukses, _ = hapus_alat_by_id(1)
    assert sukses is True
    assert len(inventaris) == 0