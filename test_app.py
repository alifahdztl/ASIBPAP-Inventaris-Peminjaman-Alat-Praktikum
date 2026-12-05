import pytest
from app import app, inventaris, riwayat, next_alat_id, next_pinjam_id


@pytest.fixture(autouse=True)
def reset_state():
    """Mereset data in-memory sebelum setiap fungsi test dijalankan."""
    inventaris.clear()
    riwayat.clear()

    inventaris.extend([
        {
            "id": 1,
            "kode": "ALT-001",
            "nama": "Mikroskop Cahaya",
            "stok": 5,
            "dipinjam": 0,
        },
        {
            "id": 2,
            "kode": "ALT-002",
            "nama": "Multimeter Digital",
            "stok": 3,
            "dipinjam": 0,
        },
    ])

    app.config["TESTING"] = True
    app.config["SECRET_KEY"] = "test-secret-key"
    yield


def test_halaman_utama():
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert b"ASIBPAP" in response.data
    assert (
        b"Aplikasi Sederhana Inventaris Barang dan Peminjaman Alat Praktikum"
        in response.data
    )


def test_tambah_alat_valid():
    client = app.test_client()
    response = client.post(
        "/tambah",
        data={"kode": "ALT-003", "nama": "Gelas Ukur 250ml", "stok": "4"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert any(item["kode"] == "ALT-003" for item in inventaris)


def test_validasi_data_kosong():
    client = app.test_client()
    response = client.post(
        "/tambah",
        data={"kode": "", "nama": "", "stok": ""},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert len(inventaris) == 2


def test_validasi_data_ganda():
    client = app.test_client()
    response = client.post(
        "/tambah",
        data={"kode": "ALT-001", "nama": "Mikroskop Duplikat", "stok": "2"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert sum(1 for item in inventaris if item["kode"] == "ALT-001") == 1


def test_peminjaman_dan_pengembalian():
    client = app.test_client()
    alat_id = inventaris[0]["id"]

    # Proses peminjaman
    res_pinjam = client.post(
        "/pinjam",
        data={"alat_id": str(alat_id), "peminjam": "Alifah", "jumlah": "2"},
        follow_redirects=True,
    )
    assert res_pinjam.status_code == 200
    assert inventaris[0]["stok"] == 3
    assert inventaris[0]["dipinjam"] == 2
    assert len(riwayat) == 1
    assert riwayat[0]["status"] == "Dipinjam"

    # Proses pengembalian
    pinjam_id = riwayat[0]["id"]
    res_kembali = client.post(f"/kembali/{pinjam_id}", follow_redirects=True)
    assert res_kembali.status_code == 200
    assert inventaris[0]["stok"] == 5
    assert inventaris[0]["dipinjam"] == 0
    assert riwayat[0]["status"] == "Dikembalikan"


def test_hapus_alat():
    client = app.test_client()
    alat_id = inventaris[1]["id"]
    response = client.post(f"/hapus/{alat_id}", follow_redirects=True)
    assert response.status_code == 200
    assert not any(item["id"] == alat_id for item in inventaris)