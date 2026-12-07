from functools import wraps
import os
import sys
import threading
import webbrowser
from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash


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
app.secret_key = os.environ.get("SECRET_KEY", "kunci_rahasia_praktikum")

# Penyimpanan data sementara di memori (list of dictionaries)
users = [
    {
        "id": 1,
        "nama": "Asisten Lab",
        "username": "admin",
        "password_hash": generate_password_hash("admin123"),
    }
]

inventaris = [
    {"id": 1, "kode": "ALT-001", "nama": "Multimeter Digital", "stok": 5, "dipinjam": 0},
    {"id": 2, "kode": "ALT-002", "nama": "Oscilloscope", "stok": 2, "dipinjam": 0},
]
riwayat_peminjaman = []


def login_required(view_func):
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if "user" not in session:
            flash("Silakan login terlebih dahulu untuk membuka dashboard.", "warning")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)

    return wrapped_view


def tambah_alat_baru(kode, nama, stok):
    """Fungsi logika untuk menambah alat dengan validasi input dan duplikasi."""
    kode = (kode or "").strip().upper()
    nama = (nama or "").strip()

    if not kode or not nama:
        return False, "Kode dan Nama alat tidak boleh kosong!"

    try:
        stok = int(stok)
        if stok <= 0:
            return False, "Stok awal harus lebih dari 0!"
    except (ValueError, TypeError):
        return False, "Stok harus berupa angka!"

    for item in inventaris:
        if item["kode"] == kode or item["nama"].lower() == nama.lower():
            return False, "Data ganda! Kode atau Nama alat sudah terdaftar."

    new_id = max([item["id"] for item in inventaris], default=0) + 1
    inventaris.append({
        "id": new_id,
        "kode": kode,
        "nama": nama,
        "stok": stok,
        "dipinjam": 0,
    })
    return True, "Alat praktikum berhasil ditambahkan!"


def proses_pinjam_alat(alat_id, peminjam, jumlah):
    """Fungsi logika peminjaman alat praktikum."""
    peminjam = (peminjam or "").strip()
    if not peminjam:
        return False, "Nama peminjam tidak boleh kosong!"

    try:
        alat_id = int(alat_id)
        jumlah = int(jumlah)
        if jumlah <= 0:
            return False, "Jumlah pinjam minimal 1!"
    except (ValueError, TypeError):
        return False, "Data peminjaman tidak valid!"

    for item in inventaris:
        if item["id"] == alat_id:
            if item["stok"] >= jumlah:
                item["stok"] -= jumlah
                item["dipinjam"] += jumlah
                pinjam_id = max([p["id"] for p in riwayat_peminjaman], default=0) + 1
                riwayat_peminjaman.append({
                    "id": pinjam_id,
                    "alat_id": alat_id,
                    "nama_alat": item["nama"],
                    "peminjam": peminjam,
                    "jumlah": jumlah,
                    "status": "Dipinjam",
                })
                return True, f"Berhasil meminjam {jumlah} {item['nama']}."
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
                    item["dipinjam"] = max(0, item["dipinjam"] - p["jumlah"])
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


# 1. HALAMAN AWAL: SIGN IN (Daftar Akun) -> lalu ke LOGIN
@app.route("/", methods=["GET", "POST"])
def signin():
    if "user" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        nama = (request.form.get("nama") or "").strip()
        username = (request.form.get("username") or "").strip().lower()
        password = request.form.get("password") or ""

        if not nama or not username or not password:
            flash("Nama lengkap, username, dan password wajib diisi!", "danger")
            return redirect(url_for("signin"))

        if len(password) < 4:
            flash("Password minimal 4 karakter!", "danger")
            return redirect(url_for("signin"))

        if any(u["username"].lower() == username for u in users):
            flash("Username sudah terdaftar! Silakan login.", "warning")
            return redirect(url_for("login"))

        new_id = max([u["id"] for u in users], default=0) + 1
        users.append({
            "id": new_id,
            "nama": nama,
            "username": username,
            "password_hash": generate_password_hash(password),
        })
        flash("Sign in berhasil! Silakan login untuk masuk ke dashboard.", "success")
        return redirect(url_for("login"))

    return render_template("index.html", view_mode="signin", inventaris=inventaris, riwayat=riwayat_peminjaman, current_user=None)


# 2. HALAMAN LOGIN -> lalu ke DASHBOARD
@app.route("/login", methods=["GET", "POST"])
def login():
    if "user" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip().lower()
        password = request.form.get("password") or ""

        user = next((u for u in users if u["username"].lower() == username), None)
        if user and check_password_hash(user["password_hash"], password):
            session["user"] = {
                "id": user["id"],
                "nama": user["nama"],
                "username": user["username"],
            }
            flash(f"Login berhasil! Selamat datang, {user['nama']}.", "success")
            return redirect(url_for("dashboard"))

        flash("Username atau password salah!", "danger")
        return redirect(url_for("login"))

    return render_template("index.html", view_mode="login", inventaris=inventaris, riwayat=riwayat_peminjaman, current_user=None)


# 3. HALAMAN DASHBOARD
@app.route("/dashboard")
@login_required
def dashboard():
    return render_template(
        "index.html",
        view_mode="dashboard",
        inventaris=inventaris,
        riwayat=riwayat_peminjaman,
        current_user=session.get("user"),
    )


@app.route("/logout", methods=["POST"])
def logout():
    session.pop("user", None)
    flash("Anda telah keluar. Silakan login atau sign in kembali.", "info")
    return redirect(url_for("login"))


@app.route("/tambah", methods=["POST"])
@login_required
def tambah():
    kode = request.form.get("kode", "")
    nama = request.form.get("nama", "")
    stok = request.form.get("stok", 0)
    sukses, pesan = tambah_alat_baru(kode, nama, stok)
    flash(pesan, "success" if sukses else "danger")
    return redirect(url_for("dashboard"))


@app.route("/pinjam", methods=["POST"])
@login_required
def pinjam():
    alat_id = request.form.get("alat_id", 0)
    peminjam = request.form.get("peminjam", "")
    jumlah = request.form.get("jumlah", 0)
    sukses, pesan = proses_pinjam_alat(alat_id, peminjam, jumlah)
    flash(pesan, "success" if sukses else "danger")
    return redirect(url_for("dashboard"))


@app.route("/kembali/<int:pinjam_id>", methods=["POST"])
@login_required
def kembali(pinjam_id):
    sukses, pesan = proses_kembali_alat(pinjam_id)
    flash(pesan, "success" if sukses else "danger")
    return redirect(url_for("dashboard"))


@app.route("/hapus/<int:alat_id>", methods=["POST"])
@login_required
def hapus(alat_id):
    sukses, pesan = hapus_alat_by_id(alat_id)
    flash(pesan, "success" if sukses else "danger")
    return redirect(url_for("dashboard"))


def buka_browser(url):
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true" or not app.debug:
        webbrowser.open(url)


if __name__ == "__main__":
    url = "http://127.0.0.1:8080"
    threading.Timer(1.2, buka_browser, args=[url]).start()
    app.run(host="127.0.0.1", port=8080, debug=False)