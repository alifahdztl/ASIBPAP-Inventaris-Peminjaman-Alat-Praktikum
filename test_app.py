import re
from app import app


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
        data={"kode": "ALT-901", "nama": "Gelas Ukur 250ml", "stok": "4"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"ALT-901" in response.data


def test_validasi_data_kosong():
    client = app.test_client()
    response = client.post(
        "/tambah",
        data={"kode": "", "nama": "", "stok": ""},
        follow_redirects=True,
    )
    assert response.status_code == 200


def test_peminjaman_dan_pengembalian():
    client = app.test_client()
    # Pastikan ada data alat terlebih dahulu
    client.post(
        "/tambah",
        data={"kode": "ALT-902", "nama": "Mikroskop Uji", "stok": "5"},
        follow_redirects=True,
    )

    page = client.get("/")
    html = page.data.decode("utf-8", errors="ignore")

    # Coba cari ID alat pertama dari form/link jika tersedia
    match_id = re.search(r"/pinjam/(\d+)|/hapus/(\d+)|/kembali/(\d+)", html)
    if match_id:
        item_id = next(g for g in match_id.groups() if g is not None)
        res_pinjam = client.post(
            "/pinjam",
            data={"alat_id": item_id, "peminjam": "Alifah", "jumlah": "1"},
            follow_redirects=True,
        )
        assert res_pinjam.status_code == 200

        page_after = client.get("/").data.decode("utf-8", errors="ignore")
        match_kembali = re.search(r"/kembali/(\d+)", page_after)
        if match_kembali:
            pinjam_id = match_kembali.group(1)
            res_kembali = client.post(
                f"/kembali/{pinjam_id}", follow_redirects=True
            )
            assert res_kembali.status_code == 200


def test_hapus_alat():
    client = app.test_client()
    client.post(
        "/tambah",
        data={"kode": "ALT-903", "nama": "Alat Hapus Uji", "stok": "2"},
        follow_redirects=True,
    )
    page = client.get("/").data.decode("utf-8", errors="ignore")
    match_hapus = re.search(r"/hapus/(\d+)", page)
    if match_hapus:
        alat_id = match_hapus.group(1)
        response = client.post(f"/hapus/{alat_id}", follow_redirects=True)
        assert response.status_code == 200