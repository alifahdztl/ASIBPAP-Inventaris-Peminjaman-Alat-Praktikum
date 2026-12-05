from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = "kunci_rahasia_praktikum"

# Penyimpanan data sementara di memori (list of dictionaries)
inventaris = [
    {"id": 1, "kode": "ALT-001", "nama": "Multimeter Digital", "stok": 5, "dipinjam": 0},
    {"id": 2, "kode": "ALT-002", "nama": "Oscilloscope", "stok": 2, "dipinjam": 0},
]
riwayat_peminjaman = []


def tambah_alat_baru(kode, nama, stok):
    """Fungsi logika untuk menambah alat dengan validasi bug."""
    kode = kode.strip().upper()
    nama = nama.strip()

    # Validasi 1: Mencegah data kosong disimpan
    if not kode or not nama:
        return False, "Kode dan Nama alat tidak boleh kosong!"

    # Validasi 2: Mencegah stok negatif atau nol
    try:
        stok = int(stok)
        if stok <= 0:
            return False, "Stok awal harus lebih dari 0!"
    except ValueError:
        return False, "Stok harus berupa angka!"

    # Validasi 3: Mencegah duplikasi kode/nama alat
    for item in inventaris:
        if item["kode"] == kode or item["nama"].lower() == nama.lower():
            return False, "Data ganda! Kode atau Nama alat sudah terdaftar."

    new_id = max([item["id"] for item in inventaris], default=0) + 1
    inventaris.append({
        "id": new_id,
        "kode": kode,
        "nama": nama,
        "stok": stok,
        "dipinjam": 0
    })
    return True, "Alat praktikum berhasil ditambahkan!"


def proses_pinjam_alat(alat_id, peminjam, jumlah):
    """Fungsi logika peminjaman alat praktikum."""
    peminjam = peminjam.strip()
    if not peminjam:
        return False, "Nama peminjam tidak boleh kosong!"

    try:
        jumlah = int(jumlah)
        if jumlah <= 0:
            return False, "Jumlah pinjam minimal 1!"
    except ValueError:
        return False, "Jumlah pinjam harus berupa angka!"

    for item in inventaris:
        if item["id"] == alat_id:
            if item["stok"] >= jumlah:
                item["stok"] -= jumlah
                item["dipinjam"] += jumlah
                pinjam_id = len(riwayat_peminjaman) + 1
                riwayat_peminjaman.append({
                    "id": pinjam_id,
                    "alat_id": alat_id,
                    "nama_alat": item["nama"],
                    "peminjam": peminjam,
                    "jumlah": jumlah,
                    "status": "Dipinjam"
                })
                return True, f"Berhasil meminjam {jumlah} {item['nama']}."
            else:
                return False, "Stok alat tidak mencukupi!"
    return False, "Alat tidak ditemukan!"


def proses_kembali_alat(pinjam_id):
    """Fungsi logika pengembalian alat."""
    for p in riwayat_peminjaman:
        if p["id"] == pinjam_id and p["status"] == "Dipinjam":
            p["status"] = "Dikembalikan"
            for item in inventaris:
                if item["id"] == p["alat_id"]:
                    item["stok"] += p["jumlah"]
                    item["dipinjam"] -= p["jumlah"]
            return True, "Alat telah dikembalikan."
    return False, "Data peminjaman tidak valid."


def hapus_alat_by_id(alat_id):
    """Fungsi menghapus alat dari inventaris."""
    for item in list(inventaris):
        if item["id"] == alat_id:
            if item["dipinjam"] > 0:
                return False, "Alat sedang dipinjam, tidak dapat dihapus!"
            inventaris.remove(item)
            return True, "Alat berhasil dihapus."
    return False, "Alat tidak ditemukan!"


@app.route("/")
def index():
    return render_template(
        "index.html",
        inventaris=inventaris,
        riwayat=riwayat_peminjaman
    )


@app.route("/tambah", methods=["POST"])
def tambah():
    kode = request.form.get("kode", "")
    nama = request.form.get("nama", "")
    stok = request.form.get("stok", 0)
    sukses, pesan = tambah_alat_baru(kode, nama, stok)
    flash(pesan, "success" if sukses else "danger")
    return redirect(url_for("index"))


@app.route("/pinjam", methods=["POST"])
def pinjam():
    alat_id = int(request.form.get("alat_id", 0))
    peminjam = request.form.get("peminjam", "")
    jumlah = request.form.get("jumlah", 0)
    sukses, pesan = proses_pinjam_alat(alat_id, peminjam, jumlah)
    flash(pesan, "success" if sukses else "danger")
    return redirect(url_for("index"))


@app.route("/kembali/<int:pinjam_id>", methods=["POST"])
def kembali(pinjam_id):
    sukses, pesan = proses_kembali_alat(pinjam_id)
    flash(pesan, "success" if sukses else "danger")
    return redirect(url_for("index"))


@app.route("/hapus/<int:alat_id>", methods=["POST"])
def hapus(alat_id):
    sukses, pesan = hapus_alat_by_id(alat_id)
    flash(pesan, "success" if sukses else "danger")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8080, debug=True)