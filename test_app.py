import pytest
import app as app_module
from app import app


@pytest.fixture(autouse=True)
def reset_state():
    app.config["TESTING"] = True
    app_module.users[:] = [
        {
            "id": 1,
            "nama": "Asisten Lab",
            "username": "admin",
            "password_hash": app_module.generate_password_hash("admin123"),
        }
    ]
    app_module.inventaris[:] = [
        {"id": 1, "kode": "ALT-001", "nama": "Multimeter Digital", "stok": 5, "dipinjam": 0},
        {"id": 2, "kode": "ALT-002", "nama": "Oscilloscope", "stok": 2, "dipinjam": 0},
    ]
    app_module.riwayat_peminjaman[:] = []
    yield


@pytest.fixture
def client():
    with app.test_client() as test_client:
        yield test_client


@pytest.fixture
def auth_client(client):
    res = client.post(
        "/login",
        data={"username": "admin", "password": "admin123"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    return client


def ambil_alat_by_kode(kode):
    for item in app_module.inventaris:
        if item["kode"] == kode:
            return item
    return None


def test_halaman_utama_dan_dashboard(auth_client):
    res = auth_client.get("/dashboard", follow_redirects=True)
    assert res.status_code == 200
    assert b"ASIBPAP" in res.data
    assert b"Multimeter Digital" in res.data


def test_tambah_alat_berhasil(auth_client):
    res = auth_client.post(
        "/tambah",
        data={"kode": "ALT-003", "nama": "Mikroskop Binokuler", "stok": "4"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    alat = ambil_alat_by_kode("ALT-003")
    assert alat is not None
    assert alat["stok"] == 4


def test_mitigasi_r07_duplikasi_kode_alat(auth_client):
    res = auth_client.post(
        "/tambah",
        data={"kode": "ALT-001", "nama": "Alat Duplikat", "stok": "3"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert "sudah terdaftar".encode("utf-8") in res.data


def test_mitigasi_r07_input_kosong(auth_client):
    res = auth_client.post(
        "/tambah",
        data={"kode": "", "nama": "", "stok": ""},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert "tidak boleh kosong".encode("utf-8") in res.data


def test_mitigasi_r05_pinjam_melebihi_stok(auth_client):
    osc = ambil_alat_by_kode("ALT-002")
    assert osc is not None
    res = auth_client.post(
        "/pinjam",
        data={"alat_id": str(osc["id"]), "peminjam": "Alifah", "jumlah": "3"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert "Stok alat tidak mencukupi!".encode("utf-8") in res.data
    osc_after = ambil_alat_by_kode("ALT-002")
    assert osc_after["stok"] == 2
    assert osc_after["dipinjam"] == 0


def test_mitigasi_r08_pinjam_dan_kembalikan_sinkron(auth_client):
    multimeter = ambil_alat_by_kode("ALT-001")
    assert multimeter is not None
    res_pinjam = auth_client.post(
        "/pinjam",
        data={"alat_id": str(multimeter["id"]), "peminjam": "Maulidyah", "jumlah": "2"},
        follow_redirects=True,
    )
    assert res_pinjam.status_code == 200

    alat_pinjam = ambil_alat_by_kode("ALT-001")
    assert alat_pinjam["stok"] == 3
    assert alat_pinjam["dipinjam"] == 2

    trx = next(
        (p for p in app_module.riwayat_peminjaman if p["alat_id"] == multimeter["id"]),
        None,
    )
    assert trx is not None
    assert trx["status"] == "Dipinjam"

    res_kembali = auth_client.post(f"/kembali/{trx['id']}", follow_redirects=True)
    assert res_kembali.status_code == 200
    alat_kembali = ambil_alat_by_kode("ALT-001")
    assert alat_kembali["stok"] == 5
    assert alat_kembali["dipinjam"] == 0


def test_mitigasi_r06_hapus_alat_sedang_dipinjam_ditolak(auth_client):
    multimeter = ambil_alat_by_kode("ALT-001")
    assert multimeter is not None
    auth_client.post(
        "/pinjam",
        data={"alat_id": str(multimeter["id"]), "peminjam": "Rusfaldi", "jumlah": "1"},
        follow_redirects=True,
    )
    res = auth_client.post(f"/hapus/{multimeter['id']}", follow_redirects=True)
    assert res.status_code == 200
    assert "Alat sedang dipinjam, tidak dapat dihapus!".encode("utf-8") in res.data
    assert ambil_alat_by_kode("ALT-001") is not None