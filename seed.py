#!/usr/bin/env python3
"""Seed data SIGUDANG — dijalankan otomatis saat database kosong,
atau manual: python3 seed.py [path-db]
Data realistis Bahasa Indonesia: 2 gudang, 5 kategori, 4 pemasok, 12 produk.
"""
import os
import sqlite3
import sys

BASE = os.path.dirname(os.path.abspath(__file__))


def seed(db_path=None):
    db_path = db_path or os.environ.get("SIGUDANG_DB", os.path.join(BASE, "sigudang.db"))
    # Import di sini untuk menghindari sirkular saat app.py mengimpor seed.
    from app import hash_password, audit

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    with open(os.path.join(BASE, "schema.sql"), encoding="utf-8") as f:
        conn.executescript(f.read())

    if conn.execute("SELECT COUNT(id) AS c FROM users").fetchone()["c"] > 0:
        conn.close()
        return False

    def buat_user(username, password, nama, peran):
        h, s = hash_password(password)
        cur = conn.execute(
            "INSERT INTO users (username, password_hash, salt, nama, peran) VALUES (?,?,?,?,?)",
            (username, h, s, nama, peran))
        return cur.lastrowid

    admin_id = buat_user("admin", "admin123", "Admin Gudang", "admin")
    buat_user("staff", "staff123", "Staf Gudang", "staff")

    g1 = conn.execute("INSERT INTO gudang (kode, nama, alamat, penanggung) VALUES ('GDG-JKT','Gudang Pusat Jakarta','Jl. Raya Cakung No. 88, Jakarta Utara','Budi Santoso')").lastrowid
    g2 = conn.execute("INSERT INTO gudang (kode, nama, alamat, penanggung) VALUES ('GDG-BDG','Gudang Cabang Bandung','Jl. Soekarno Hatta No. 212, Bandung','Sari Wulandari')").lastrowid

    kategori = {}
    for nama, desk in [
        ("Elektronik", "Perangkat dan komponen elektronik"),
        ("ATK", "Alat tulis kantor dan perlengkapan kerja"),
        ("Furnitur", "Meja, kursi, dan lemari kantor"),
        ("Konsumsi", "Makanan, minuman, dan kebutuhan dapur kantor"),
        ("Kebersihan", "Peralatan dan bahan kebersihan"),
    ]:
        kategori[nama] = conn.execute("INSERT INTO kategori (nama, deskripsi) VALUES (?,?)", (nama, desk)).lastrowid

    pemasok = {}
    for kode, nama, kontak in [
        ("SUP-001", "PT Sinar Abadi Elektronik", "021-555-0101"),
        ("SUP-002", "CV Berkah Alat Tulis", "022-555-0102"),
        ("SUP-003", "PT Mega Furnindo", "021-555-0103"),
        ("SUP-004", "UD Sumber Konsumsi Nusantara", "0812-5550-104"),
    ]:
        pemasok[kode] = conn.execute("INSERT INTO pemasok (kode, nama, kontak) VALUES (?,?,?)", (kode, nama, kontak)).lastrowid

    # (sku, nama, kategori, pemasok, satuan, harga, stok_min, stok_jkt, stok_bdg)
    produk_data = [
        ("ELK-001", "Kabel HDMI 1,5 Meter", "Elektronik", "SUP-001", "pcs", 85000, 20, 120, 40),
        ("ELK-002", "Mouse Wireless Logitech M331", "Elektronik", "SUP-001", "pcs", 235000, 15, 60, 25),
        ("ELK-003", "Keyboard USB Standar", "Elektronik", "SUP-001", "pcs", 145000, 15, 45, 8),
        ("ATK-001", "Kertas A4 80gsm (1 Rim)", "ATK", "SUP-002", "rim", 58000, 50, 200, 90),
        ("ATK-002", "Pulpen Gel Hitam (Pak 12)", "ATK", "SUP-002", "pak", 36000, 30, 150, 60),
        ("ATK-003", "Map Ordner Biru", "ATK", "SUP-002", "pcs", 28000, 25, 80, 35),
        ("FRN-001", "Kursi Kantor Ergonomis", "Furnitur", "SUP-003", "unit", 1250000, 5, 18, 6),
        ("FRN-002", "Meja Kerja 120x60 cm", "Furnitur", "SUP-003", "unit", 975000, 5, 12, 4),
        ("KNS-001", "Kopi Bubuk Robusta 1 Kg", "Konsumsi", "SUP-004", "kg", 118000, 10, 35, 15),
        ("KNS-002", "Air Mineral Galon 19L", "Konsumsi", "SUP-004", "galon", 22000, 20, 9, 22),
        ("KBR-001", "Cairan Pembersih Lantai 1L", "Kebersihan", "SUP-004", "botol", 32000, 20, 55, 28),
        ("KBR-002", "Tisu Wajah 250 Lembar", "Kebersihan", "SUP-004", "kotak", 18500, 40, 110, 19),
    ]
    produk_id = {}
    for sku, nama, kat, sup, satuan, harga, smin, sj, sb in produk_data:
        pid = conn.execute(
            "INSERT INTO produk (sku, nama, kategori_id, pemasok_id, satuan, harga, stok_minimum) VALUES (?,?,?,?,?,?,?)",
            (sku, nama, kategori[kat], pemasok[sup], satuan, harga, smin)).lastrowid
        produk_id[sku] = pid
        for gid, jml in ((g1, sj), (g2, sb)):
            conn.execute("INSERT INTO stok_gudang (produk_id, gudang_id, jumlah) VALUES (?,?,?)", (pid, gid, jml))
            conn.execute(
                "INSERT INTO pergerakan_stok (produk_id, jenis, gudang_asal_id, gudang_tujuan_id, jumlah, keterangan, user_id) VALUES (?, 'masuk', NULL, ?, ?, 'Stok awal pembukaan gudang', ?)",
                (pid, gid, jml, admin_id))

    # Beberapa pergerakan lanjutan yang realistis
    gerakan = [
        ("ATK-001", "keluar", g1, None, 25, "Permintaan divisi administrasi"),
        ("ELK-002", "transfer", g1, g2, 10, "Pengiriman stok ke cabang Bandung"),
        ("KNS-002", "masuk", None, g1, 30, "Pembelian rutin dari pemasok"),
        ("KBR-002", "keluar", g2, None, 12, "Distribusi ke lantai operasional Bandung"),
    ]
    for sku, jenis, asal, tujuan, jml, ket in gerakan:
        pid = produk_id[sku]
        if jenis == "keluar":
            conn.execute("UPDATE stok_gudang SET jumlah = jumlah - ? WHERE produk_id=? AND gudang_id=?", (jml, pid, asal))
        elif jenis == "masuk":
            conn.execute("UPDATE stok_gudang SET jumlah = jumlah + ? WHERE produk_id=? AND gudang_id=?", (jml, pid, tujuan))
        elif jenis == "transfer":
            conn.execute("UPDATE stok_gudang SET jumlah = jumlah - ? WHERE produk_id=? AND gudang_id=?", (jml, pid, asal))
            conn.execute("UPDATE stok_gudang SET jumlah = jumlah + ? WHERE produk_id=? AND gudang_id=?", (jml, pid, tujuan))
        conn.execute(
            "INSERT INTO pergerakan_stok (produk_id, jenis, gudang_asal_id, gudang_tujuan_id, jumlah, keterangan, user_id) VALUES (?,?,?,?,?,?,?)",
            (pid, jenis, asal, tujuan, jml, ket, admin_id))

    audit(conn, admin_id, "seed", "sistem", None, "Seed data awal SIGUDANG")
    conn.commit()
    conn.close()
    return True


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else None
    print("Seed selesai." if seed(path) else "Database sudah berisi data, seed dilewati.")
