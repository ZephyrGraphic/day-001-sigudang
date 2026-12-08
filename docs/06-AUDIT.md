# 06 — Audit — SIGUDANG

Tanggal audit: 8 Desember 2026. Semua angka di bawah adalah hasil jalan
sungguhan di VM ini, bukan karangan.

## 1. Checklist Audit Kode

| # | Pemeriksaan | Hasil |
|---|---|---|
| 1 | Tidak ada `SELECT *` di kode aplikasi | Lolos — semua query menyebut kolom eksplisit |
| 2 | Semua query parameterized | Lolos — placeholder `?` di seluruh query; satu-satunya f-string SQL adalah nama tabel/kolom dari daftar tetap internal pada endpoint master & hapus |
| 3 | List selalu LIMIT/OFFSET | Lolos |
| 4 | Transaksi: stok + pergerakan + audit atomik, rollback saat gagal | Lolos — dibuktikan test stok negatif (stok tidak berubah) |
| 5 | Foreign key aktif di setiap koneksi | Lolos — `PRAGMA foreign_keys = ON` di `connect()` dan seed |
| 6 | Tidak ada dependensi di luar stdlib | Lolos — import hanya modul standard library Python 3.12 |
| 7 | Penanganan error mengembalikan pesan jelas (Bahasa Indonesia) | Lolos |

## 2. Audit Keamanan

| Aspek | Implementasi | Hasil |
|---|---|---|
| Hash password | PBKDF2-HMAC-SHA256, 200.000 iterasi, salt acak 16 byte per pengguna | Lolos |
| Perbandingan hash | `hmac.compare_digest` (tahan timing attack) | Lolos |
| Session | Token `secrets.token_urlsafe(32)`, cookie `HttpOnly; SameSite=Lax; Path=/` | Lolos |
| RBAC | Hapus data & kelola user hanya admin; staff menerima HTTP 403 | Lolos — teruji |
| SQL injection | Parameterized query di semua input pengguna | Lolos |
| Proteksi stok negatif | Cek aplikasi + CHECK constraint database (pertahanan berlapis) | Lolos — teruji |

## 3. Hasil Test Otomatis

Perintah: `python3 -m unittest discover -s tests -v`

```
Ran 11 tests in 1.858s
OK
```

11 test yang lulus: login benar, login salah ditolak, tanpa login ditolak,
stok tidak bisa negatif, transfer mengubah stok dua gudang dengan benar,
masuk menambah stok, staff tidak bisa menghapus (403), staff bisa mencatat
pergerakan, ekspor CSV produk terbentuk (header + 12 produk), ekspor CSV
pergerakan terbentuk, dashboard angka seed benar (12 produk, 2 gudang).

## 4. Hasil Uji Asap Manual (server sungguhan, port 8124, DB segar)

| Langkah | Hasil nyata |
|---|---|
| GET `/` (halaman login) | HTTP **200** |
| POST `/api/login` admin/admin123 | 200 — `{"user": {"id": 1, "username": "admin", "nama": "Admin Gudang", "peran": "admin"}}` |
| POST `/api/login` password salah | 401 — "Username atau password salah." |
| GET `/api/produk?limit=100` | **12** produk |
| GET `/api/dashboard` | total_produk **12**, total_stok **1.239**, nilai_inventaris **Rp125.072.500**, jumlah_gudang **2**, stok menipis **3** baris |
| POST `/api/pergerakan` masuk 10 unit ELK-001 ke Gudang Pusat | 201, id pergerakan **29**; stok ELK-001 di gudang 1 berubah 120 → **130** |
| Isi tabel setelah uji asap | `pergerakan_stok` **29** baris (28 seed + 1 uji), `audit_log` **3** baris (seed, login, pergerakan) |
| GET `/api/export/produk.csv` | Terbentuk, header `sku,nama,kategori,satuan,harga,stok_minimum,total_stok` |

Bug yang ditemukan & diperbaiki selama pembangunan: seed awal membuat stok
Tisu Wajah di Bandung negatif (stok awal 7, keluar 12) dan ditolak CHECK
constraint — data seed diperbaiki (stok awal 19, sisa 7 = contoh stok
menipis yang sah).

## 5. Sisa Risiko (jujur)

1. **Session di memori** — restart server mengeluarkan semua pengguna;
   belum ada batas waktu sesi dan belum ada rate-limit login (brute force
   dimitigasi sebagian oleh PBKDF2 yang lambat).
2. **Belum HTTPS** — cookie belum berflag `Secure`; di produksi harus di
   belakang reverse proxy HTTPS.
3. **Belum ada CSRF token** — mitigasi saat ini: `SameSite=Lax` + API JSON;
   untuk pemakaian internet terbuka perlu token CSRF.
4. **SQLite satu penulis** — cocok untuk satu lokasi/UKM; beban tulis
   bersamaan tinggi perlu migrasi ke PostgreSQL (skema 3NF memudahkan).
5. **Belum ada UI kelola user** — endpoint hapus user ada, pembuatan user
   baru masih lewat seed/skrip.
6. Nilai inventaris memakai harga kini, bukan harga perolehan (lihat
   dokumen 04).
