import os
import mysql.connector
from mysql.connector import Error


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "kunci_rahasia_praktikum_asibpap")
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "asibpap_db")
    AUTO_OPEN_BROWSER = os.getenv("AUTO_OPEN_BROWSER", "true").lower() == "true"


def get_db_connection(include_db=True):
    """Membuka koneksi ke MySQL Server atau langsung ke database asibpap_db."""
    params = {
        "host": Config.DB_HOST,
        "port": Config.DB_PORT,
        "user": Config.DB_USER,
        "password": Config.DB_PASSWORD,
        "autocommit": False,
    }
    if include_db:
        params["database"] = Config.DB_NAME
    return mysql.connector.connect(**params)


def init_database(seed_demo=True):
    """Memastikan database asibpap_db, tabel, dan data awal sesuai skema MySQL tersedia."""
    try:
        conn_root = get_db_connection(include_db=False)
        cur_root = conn_root.cursor()
        cur_root.execute(
            f"CREATE DATABASE IF NOT EXISTS `{Config.DB_NAME}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        conn_root.commit()
        cur_root.close()
        conn_root.close()

        conn = get_db_connection(include_db=True)
        cur = conn.cursor()

        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS alat_praktikum (
                id INT AUTO_INCREMENT PRIMARY KEY,
                kode_alat VARCHAR(20) NOT NULL UNIQUE,
                nama_alat VARCHAR(100) NOT NULL,
                stok_awal INT NOT NULL DEFAULT 0 CHECK (stok_awal >= 0),
                stok_tersedia INT NOT NULL DEFAULT 0 CHECK (stok_tersedia >= 0),
                sedang_dipinjam INT NOT NULL DEFAULT 0 CHECK (sedang_dipinjam >= 0),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS riwayat_peminjaman (
                id INT AUTO_INCREMENT PRIMARY KEY,
                alat_id INT NOT NULL,
                nama_peminjam VARCHAR(100) NOT NULL,
                jumlah_pinjam INT NOT NULL CHECK (jumlah_pinjam > 0),
                waktu_pinjam DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                waktu_kembali DATETIME NULL,
                status ENUM('Dipinjam', 'Dikembalikan') NOT NULL DEFAULT 'Dipinjam',
                CONSTRAINT fk_riwayat_alat
                    FOREIGN KEY (alat_id) REFERENCES alat_praktikum(id)
                    ON UPDATE CASCADE
                    ON DELETE RESTRICT
            )
            """
        )

        if seed_demo:
            seed_items = [
                ("ALT-001", "Multimeter Digital", 5, 5, 0),
                ("ALT-002", "Oscilloscope", 2, 2, 0),
            ]
            for kode, nama, stok_awal, stok_tersedia, dipinjam in seed_items:
                cur.execute(
                    """
                    INSERT INTO alat_praktikum (kode_alat, nama_alat, stok_awal, stok_tersedia, sedang_dipinjam)
                    SELECT %s, %s, %s, %s, %s
                    WHERE NOT EXISTS (SELECT 1 FROM alat_praktikum WHERE kode_alat = %s)
                    """,
                    (kode, nama, stok_awal, stok_tersedia, dipinjam, kode),
                )

        conn.commit()
        cur.close()
        conn.close()
        return True
    except Error as err:
        print(f"[DB INIT ERROR] {err}")
        return False


def reset_data_awal():
    """Mengembalikan data tabel ke kondisi awal demo secara aman."""
    conn = get_db_connection(include_db=True)
    cur = conn.cursor()
    cur.execute("DELETE FROM riwayat_peminjaman")
    cur.execute("DELETE FROM alat_praktikum")
    cur.executemany(
        """
        INSERT INTO alat_praktikum (kode_alat, nama_alat, stok_awal, stok_tersedia, sedang_dipinjam)
        VALUES (%s, %s, %s, %s, %s)
        """,
        [
            ("ALT-001", "Multimeter Digital", 5, 5, 0),
            ("ALT-002", "Oscilloscope", 2, 2, 0),
        ],
    )
    conn.commit()
    cur.close()
    conn.close()