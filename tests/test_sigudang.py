"""Test SIGUDANG — unittest stdlib, menjalankan server sungguhan di port acak
dengan database SQLite sementara."""
import http.cookiejar
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.request
import urllib.error

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

TMP = tempfile.mkdtemp(prefix="sigudang-test-")
os.environ["SIGUDANG_DB"] = os.path.join(TMP, "test.db")

import app as sigudang  # noqa: E402


def buat_klien():
    cj = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))


class Klien:
    def __init__(self):
        self.opener = buat_klien()

    def panggil(self, metode, path, data=None):
        url = f"http://127.0.0.1:{PORT}{path}"
        body = json.dumps(data).encode() if data is not None else None
        req = urllib.request.Request(url, data=body, method=metode,
                                     headers={"Content-Type": "application/json"})
        try:
            with self.opener.open(req) as r:
                teks = r.read().decode()
                return r.status, teks
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def json(self, metode, path, data=None):
        status, teks = self.panggil(metode, path, data)
        return status, json.loads(teks) if teks.strip().startswith("{") else teks


PORT = None
SERVER = None


def setUpModule():
    global PORT, SERVER
    sigudang.init_db()
    SERVER = sigudang.ThreadingHTTPServer(("127.0.0.1", 0), sigudang.Handler)
    PORT = SERVER.server_address[1]
    threading.Thread(target=SERVER.serve_forever, daemon=True).start()


def tearDownModule():
    if SERVER:
        SERVER.shutdown()


def login(username, password):
    k = Klien()
    status, hasil = k.json("POST", "/api/login", {"username": username, "password": password})
    return k, status, hasil


class TestLogin(unittest.TestCase):
    def test_login_benar(self):
        _, status, hasil = login("admin", "admin123")
        self.assertEqual(status, 200)
        self.assertEqual(hasil["user"]["peran"], "admin")

    def test_login_salah_ditolak(self):
        _, status, hasil = login("admin", "password-salah")
        self.assertEqual(status, 401)
        self.assertIn("salah", hasil["error"])

    def test_tanpa_login_ditolak(self):
        k = Klien()
        status, _ = k.json("GET", "/api/produk")
        self.assertEqual(status, 401)


class TestStok(unittest.TestCase):
    def setUp(self):
        self.k, _, _ = login("admin", "admin123")
        _, produk = self.k.json("GET", "/api/produk?q=HDMI")
        self.produk = produk["data"][0]
        _, gudang = self.k.json("GET", "/api/gudang")
        self.g1, self.g2 = gudang["data"][0]["id"], gudang["data"][1]["id"]

    def stok_di(self, gudang_id):
        import sqlite3
        conn = sqlite3.connect(os.environ["SIGUDANG_DB"])
        row = conn.execute("SELECT jumlah FROM stok_gudang WHERE produk_id=? AND gudang_id=?",
                           (self.produk["id"], gudang_id)).fetchone()
        conn.close()
        return row[0] if row else 0

    def test_stok_tidak_bisa_negatif(self):
        status, hasil = self.k.json("POST", "/api/pergerakan", {
            "jenis": "keluar", "produk_id": self.produk["id"],
            "gudang_asal_id": self.g1, "jumlah": 999999, "keterangan": "uji negatif"})
        self.assertEqual(status, 400)
        self.assertIn("tidak mencukupi", hasil["error"])

    def test_transfer_memindah_stok_dua_gudang(self):
        sebelum_asal = self.stok_di(self.g1)
        sebelum_tujuan = self.stok_di(self.g2)
        status, _ = self.k.json("POST", "/api/pergerakan", {
            "jenis": "transfer", "produk_id": self.produk["id"],
            "gudang_asal_id": self.g1, "gudang_tujuan_id": self.g2,
            "jumlah": 5, "keterangan": "uji transfer"})
        self.assertEqual(status, 201)
        self.assertEqual(self.stok_di(self.g1), sebelum_asal - 5)
        self.assertEqual(self.stok_di(self.g2), sebelum_tujuan + 5)

    def test_masuk_menambah_stok(self):
        sebelum = self.stok_di(self.g2)
        status, _ = self.k.json("POST", "/api/pergerakan", {
            "jenis": "masuk", "produk_id": self.produk["id"],
            "gudang_tujuan_id": self.g2, "jumlah": 7, "keterangan": "uji masuk"})
        self.assertEqual(status, 201)
        self.assertEqual(self.stok_di(self.g2), sebelum + 7)


class TestRBAC(unittest.TestCase):
    def test_staff_tidak_bisa_menghapus(self):
        staff, status, hasil = login("staff", "staff123")
        self.assertEqual(status, 200)
        self.assertEqual(hasil["user"]["peran"], "staff")
        admin, _, _ = login("admin", "admin123")
        status, dibuat = admin.json("POST", "/api/kategori", {"nama": "Kategori Uji RBAC", "deskripsi": "sementara"})
        self.assertEqual(status, 201)
        status, hasil = staff.json("DELETE", f"/api/kategori/{dibuat['id']}")
        self.assertEqual(status, 403)
        # admin bisa menghapusnya (bersih-bersih)
        status, _ = admin.json("DELETE", f"/api/kategori/{dibuat['id']}")
        self.assertEqual(status, 200)

    def test_staff_bisa_mencatat_pergerakan(self):
        staff, _, _ = login("staff", "staff123")
        _, produk = staff.json("GET", "/api/produk?q=HDMI")
        _, gudang = staff.json("GET", "/api/gudang")
        status, _ = staff.json("POST", "/api/pergerakan", {
            "jenis": "masuk", "produk_id": produk["data"][0]["id"],
            "gudang_tujuan_id": gudang["data"][0]["id"], "jumlah": 1, "keterangan": "uji staff"})
        self.assertEqual(status, 201)


class TestEkspor(unittest.TestCase):
    def test_ekspor_csv_produk_terbentuk(self):
        k, _, _ = login("admin", "admin123")
        status, teks = k.panggil("GET", "/api/export/produk.csv")
        self.assertEqual(status, 200)
        baris = teks.strip().splitlines()
        self.assertEqual(baris[0], "sku,nama,kategori,satuan,harga,stok_minimum,total_stok")
        self.assertGreaterEqual(len(baris), 13)  # header + 12 produk seed

    def test_ekspor_csv_pergerakan_terbentuk(self):
        k, _, _ = login("admin", "admin123")
        status, teks = k.panggil("GET", "/api/export/pergerakan.csv")
        self.assertEqual(status, 200)
        self.assertTrue(teks.startswith("waktu,jenis,sku,produk"))


class TestDashboard(unittest.TestCase):
    def test_dashboard_angka_seed(self):
        k, _, _ = login("admin", "admin123")
        status, d = k.json("GET", "/api/dashboard")
        self.assertEqual(status, 200)
        self.assertEqual(d["total_produk"], 12)
        self.assertEqual(d["jumlah_gudang"], 2)
        self.assertGreater(d["total_stok"], 0)
        self.assertGreater(d["nilai_inventaris"], 0)
        self.assertLessEqual(len(d["pergerakan_terakhir"]), 5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
