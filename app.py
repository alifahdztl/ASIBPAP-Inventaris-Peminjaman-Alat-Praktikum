import os
import sys
import threading
import webbrowser
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash
from mysql.connector import Error
from config import Config, get_db_connection, init_database, reset_data_awal


def get_base_dir():
    """Mengambil direktori dasar baik saat mode skrip biasa maupun PyInstaller (.exe)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


BASE_DIR = get_base_dir()
app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
)
app.config.from_object(Config)
app.secret_key = app.config["SECRET_KEY"]


def format_waktu(dt_val):
    if not dt_val:
        return "-"
    if isinstance(dt_val, datetime):
        return dt_val.strftime("%d-%m-%Y %H:%M")
    return str(dt_val)


@app.route("/", methods=["GET"])
def index():
    inventaris = []
    alat_tersedia = []
    riwayat = []

    try:
        conn = get_db_connection(include_db=True)
        cur = conn.cursor(dictionary=True)

        cur.execute(
            """
            SELECT id, kode_alat AS kode, nama_alat AS nama,
                   stok_awal, stok_tersedia AS stok, sedang_dipinjam AS dipinjam
            FROM alat_praktikum
            ORDER BY id ASC
            """
        )
        inventaris = cur.fetchall()
        alat_tersedia = [item for item in inventaris if item["stok"] > 0]

        cur.execute(
            """
            SELECT r.id, r.alat_id, a.kode_alat AS kode, a.nama_alat AS nama_alat,
                   r.nama_peminjam AS peminjam, r.jumlah_pinjam AS jumlah,
                   r.waktu_pinjam, r.waktu_kembali, r.status
            FROM riwayat_peminjaman r
            JOIN alat_praktikum a ON r.alat_id = a.id
            ORDER BY r.id DESC
            """
        )
        rows_riwayat = cur.fetchall()
        for row in rows_riwayat:
            row["waktu_pinjam"] = format_waktu(row["waktu_pinjam"])
            row["waktu_kembali"] = format_waktu(row["waktu_kembali"])
            riwayat.append(row)

        cur.close()
        conn.close()
    except Error as err:
        flash(f"Gagal memuat data dari database asibpap_db: {err}", "error")

    return render_template(
        "index.html",
        inventaris=inventaris,
        alat_tersedia=alat_tersedia,
        riwayat=riwayat,
        total_jenis=len(inventaris),
        total_riwayat=len(riwayat),
    )


@app.route("/tambah-alat", methods=["POST"])
def tambah_alat():
    kode = request.form.get("kode", "").strip().upper()
    nama = request.form.get("nama", "").strip()
    stok_raw = request.form.get("stok", "").strip()

    # Mitigasi R07: Validasi input form kosong
    if not kode or not nama or not stok_raw:
        flash("Semua kolom (Kode Alat, Nama Alat, dan Stok Awal) wajib diisi!", "error")
        return redirect(url_for("index"))

    try:
        stok = int(stok_raw)
        if stok < 0:
            flash("Stok awal tidak boleh bernilai negatif!", "error")
            return redirect(url_for("index"))
    except ValueError:
        flash("Stok awal harus berupa angka bulat!", "error")
        return redirect(url_for("index"))

    try:
        conn = get_db_connection(include_db=True)
        cur = conn.cursor(dictionary=True)

        # Mitigasi R07: Cegah duplikasi Kode Alat
        cur.execute("SELECT id FROM alat_praktikum WHERE UPPER(kode_alat) = %s", (kode,))
        if cur.fetchone():
            flash(f"Kode Alat '{kode}' sudah terdaftar! Gunakan kode lain.", "error")
            cur.close()
            conn.close()
            return redirect(url_for("index"))

        cur.execute(
            """
            INSERT INTO alat_praktikum (kode_alat, nama_alat, stok_awal, stok_tersedia, sedang_dipinjam)
            VALUES (%s, %s, %s, %s, 0)
            """,
            (kode, nama, stok, stok),
        )
        conn.commit()
        cur.close()
        conn.close()
        flash(f"Alat '{nama}' ({kode}) berhasil disimpan ke inventaris.", "success")
    except Error as err:
        flash(f"Gagal menyimpan alat ke database: {err}", "error")

    return redirect(url_for("index"))


@app.route("/pinjam-alat", methods=["POST"])
def pinjam_alat():
    alat_id_raw = request.form.get("alat_id", "").strip()
    peminjam = request.form.get("peminjam", "").strip()
    jumlah_raw = request.form.get("jumlah", "").strip()

    # Mitigasi R07: Validasi input form peminjaman kosong
    if not alat_id_raw or not peminjam or not jumlah_raw:
        flash("Pilih alat, isi nama peminjam, dan masukkan jumlah pinjam!", "error")
        return redirect(url_for("index"))

    try:
        alat_id = int(alat_id_raw)
        jumlah = int(jumlah_raw)
    except ValueError:
        flash("Input alat atau jumlah pinjam tidak valid!", "error")
        return redirect(url_for("index"))

    # Mitigasi R05: Jumlah pinjam minimal 1
    if jumlah < 1:
        flash("Jumlah pinjam minimal adalah 1 unit!", "error")
        return redirect(url_for("index"))

    try:
        conn = get_db_connection(include_db=True)
        cur = conn.cursor(dictionary=True)

        cur.execute(
            """
            SELECT id, kode_alat, nama_alat, stok_tersedia, sedang_dipinjam
            FROM alat_praktikum
            WHERE id = %s FOR UPDATE
            """,
            (alat_id,),
        )
        alat = cur.fetchone()

        if not alat:
            conn.rollback()
            flash("Alat praktikum tidak ditemukan!", "error")
            cur.close()
            conn.close()
            return redirect(url_for("index"))

        # Mitigasi R05: Cegah jumlah pinjam melebihi Stok Tersedia
        if jumlah > alat["stok_tersedia"]:
            conn.rollback()
            flash(
                f"Stok tidak mencukupi! Stok '{alat['nama_alat']}' saat ini hanya {alat['stok_tersedia']} unit.",
                "error",
            )
            cur.close()
            conn.close()
            return redirect(url_for("index"))

        # Mitigasi R08: Pembaruan stok_tersedia, sedang_dipinjam, dan riwayat_peminjaman secara serentak
        cur.execute(
            """
            UPDATE alat_praktikum
            SET stok_tersedia = stok_tersedia - %s,
                sedang_dipinjam = sedang_dipinjam + %s
            WHERE id = %s
            """,
            (jumlah, jumlah, alat_id),
        )

        waktu_pinjam = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            """
            INSERT INTO riwayat_peminjaman (alat_id, nama_peminjam, jumlah_pinjam, waktu_pinjam, status)
            VALUES (%s, %s, %s, %s, 'Dipinjam')
            """,
            (alat_id, peminjam, jumlah, waktu_pinjam),
        )

        conn.commit()
        cur.close()
        conn.close()
        flash(
            f"Berhasil mencatat peminjaman {jumlah} unit '{alat['nama_alat']}' oleh {peminjam}.",
            "success",
        )
    except Error as err:
        flash(f"Gagal memproses peminjaman: {err}", "error")

    return redirect(url_for("index"))


@app.route("/kembalikan-alat/<int:riwayat_id>", methods=["POST"])
def kembalikan_alat(riwayat_id):
    try:
        conn = get_db_connection(include_db=True)
        cur = conn.cursor(dictionary=True)

        cur.execute(
            """
            SELECT r.id, r.alat_id, r.jumlah_pinjam, r.status, a.nama_alat, a.sedang_dipinjam
            FROM riwayat_peminjaman r
            JOIN alat_praktikum a ON r.alat_id = a.id
            WHERE r.id = %s FOR UPDATE
            """,
            (riwayat_id,),
        )
        transaksi = cur.fetchone()

        if not transaksi:
            conn.rollback()
            flash("Data transaksi peminjaman tidak ditemukan!", "error")
            cur.close()
            conn.close()
            return redirect(url_for("index"))

        if transaksi["status"] == "Dikembalikan":
            conn.rollback()
            flash("Alat pada transaksi ini sudah dikembalikan sebelumnya.", "error")
            cur.close()
            conn.close()
            return redirect(url_for("index"))

        jumlah_kembali = transaksi["jumlah_pinjam"]
        dipinjam_baru = max(0, transaksi["sedang_dipinjam"] - jumlah_kembali)

        # Mitigasi R08: Pulihkan stok_tersedia, kurangi sedang_dipinjam, dan perbarui riwayat
        cur.execute(
            """
            UPDATE alat_praktikum
            SET stok_tersedia = stok_tersedia + %s,
                sedang_dipinjam = %s
            WHERE id = %s
            """,
            (jumlah_kembali, dipinjam_baru, transaksi["alat_id"]),
        )

        waktu_kembali = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute(
            """
            UPDATE riwayat_peminjaman
            SET status = 'Dikembalikan', waktu_kembali = %s
            WHERE id = %s
            """,
            (waktu_kembali, riwayat_id),
        )

        conn.commit()
        cur.close()
        conn.close()
        flash(
            f"Alat '{transaksi['nama_alat']}' ({jumlah_kembali} unit) telah dikembalikan.",
            "success",
        )
    except Error as err:
        flash(f"Gagal memproses pengembalian alat: {err}", "error")

    return redirect(url_for("index"))


@app.route("/hapus-alat/<int:alat_id>", methods=["POST"])
def hapus_alat(alat_id):
    try:
        conn = get_db_connection(include_db=True)
        cur = conn.cursor(dictionary=True)

        cur.execute(
            "SELECT id, kode_alat, nama_alat, sedang_dipinjam FROM alat_praktikum WHERE id = %s",
            (alat_id,),
        )
        alat = cur.fetchone()

        if not alat:
            flash("Data alat tidak ditemukan!", "error")
            cur.close()
            conn.close()
            return redirect(url_for("index"))

        # Mitigasi R06: Tolak penghapusan jika Sedang Dipinjam > 0
        if alat["sedang_dipinjam"] > 0:
            flash(
                f"Gagal menghapus '{alat['nama_alat']}' karena masih ada {alat['sedang_dipinjam']} unit yang sedang dipinjam!",
                "error",
            )
            cur.close()
            conn.close()
            return redirect(url_for("index"))

        cur.execute("DELETE FROM riwayat_peminjaman WHERE alat_id = %s", (alat_id,))
        cur.execute("DELETE FROM alat_praktikum WHERE id = %s", (alat_id,))
        conn.commit()
        cur.close()
        conn.close()
        flash(f"Alat '{alat['nama_alat']}' ({alat['kode_alat']}) berhasil dihapus.", "success")
    except Error as err:
        flash(f"Gagal menghapus alat dari database: {err}", "error")

    return redirect(url_for("index"))


@app.route("/reset-demo", methods=["POST"])
def reset_demo():
    # Mitigasi R02: Reset data awal terkontrol
    try:
        reset_data_awal()
        flash("Data berhasil dikembalikan ke kondisi awal demo.", "success")
    except Error as err:
        flash(f"Gagal mereset data awal: {err}", "error")
    return redirect(url_for("index"))


def buka_browser():
    webbrowser.open("http://127.0.0.1:5000")


if __name__ == "__main__":
    init_database(seed_demo=True)
    if app.config["AUTO_OPEN_BROWSER"] and os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        threading.Timer(1.0, buka_browser).start()
    app.run(host="127.0.0.1", port=5000, debug=False)