import pytest
from app import app
from config import get_db_connection, init_database, reset_data_awal


@pytest.fixture(autouse=True)
def setup_database():
    app.config["TESTING"] = True
    init_database(seed_demo=True)
    reset_data_awal()
    yield
    reset_data_awal()


@pytest.fixture
def client():
    with app.test_client() as client:
        yield client


def ambil_alat_by_kode(kode):
    conn = get_db_connection(include_db=True)
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM alat_praktikum WHERE kode_alat = %s", (kode,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row


def test_halaman_utama(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"ASIBPAP" in res.data
    assert b"Multimeter Digital" in res.data


def test_tambah_alat_berhasil(client):
    res = client.post(
        "/tambah-alat",
        data={"kode": "ALT-003", "nama": "Mikroskop Binokuler", "stok": "4"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    alat = ambil_alat_by_kode("ALT-003")
    assert alat is not None
    assert alat["stok_tersedia"] == 4


def test_mitigasi_r07_duplikasi_kode_alat(client):
    res = client.post(
        "/tambah-alat",
        data={"kode": "ALT-001", "nama": "Alat Duplikat", "stok": "3"},
        follow_redirects=True,
    )
    assert b"sudah terdaftar" in res.data


def test_mitigasi_r07_input_kosong(client):
    res = client.post(
        "/tambah-alat",
        data={"kode": "", "nama": "", "stok": ""},
        follow_redirects=True,
    )
    assert b"wajib diisi" in res.data


def test_mitigasi_r05_pinjam_melebihi_stok(client):
    osc = ambil_alat_by_kode("ALT-002")
    res = client.post(
        "/pinjam-alat",
        data={"alat_id": str(osc["id"]), "peminjam": "Alifah", "jumlah": "3"},
        follow_redirects=True,
    )
    assert b"Stok tidak mencukupi" in res.data
    osc_after = ambil_alat_by_kode("ALT-002")
    assert osc_after["stok_tersedia"] == 2
    assert osc_after["sedang_dipinjam"] == 0


def test_mitigasi_r08_pinjam_dan_kembalikan_sinkron(client):
    multimeter = ambil_alat_by_kode("ALT-001")
    client.post(
        "/pinjam-alat",
        data={"alat_id": str(multimeter["id"]), "peminjam": "Maulidyah", "jumlah": "2"},
        follow_redirects=True,
    )

    alat_pinjam = ambil_alat_by_kode("ALT-001")
    assert alat_pinjam["stok_tersedia"] == 3
    assert alat_pinjam["sedang_dipinjam"] == 2

    conn = get_db_connection(include_db=True)
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT id, status FROM riwayat_peminjaman WHERE alat_id = %s", (multimeter["id"],))
    trx = cur.fetchone()
    cur.close()
    conn.close()

    assert trx is not None
    assert trx["status"] == "Dipinjam"

    client.post(f"/kembalikan-alat/{trx['id']}", follow_redirects=True)
    alat_kembali = ambil_alat_by_kode("ALT-001")
    assert alat_kembali["stok_tersedia"] == 5
    assert alat_kembali["sedang_dipinjam"] == 0


def test_mitigasi_r06_hapus_alat_sedang_dipinjam_ditolak(client):
    multimeter = ambil_alat_by_kode("ALT-001")
    client.post(
        "/pinjam-alat",
        data={"alat_id": str(multimeter["id"]), "peminjam": "Rusfaldi", "jumlah": "1"},
        follow_redirects=True,
    )
    res = client.post(f"/hapus-alat/{multimeter['id']}", follow_redirects=True)
    assert b"masih ada 1 unit yang sedang dipinjam" in res.data
    assert ambil_alat_by_kode("ALT-001") is not None