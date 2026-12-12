# SIGUDANG — Sistem Informasi Inventaris & Gudang Enterprise

Aplikasi Hari ke-1 dari program **365 Aplikasi Enterprise**: satu aplikasi
sistem informasi berbeda setiap hari, dibangun lengkap dari analisis sampai
audit.

SIGUDANG mengelola inventaris **multi-gudang**: stok tercatat per produk per
gudang, setiap pergerakan stok (masuk, keluar, transfer, penyesuaian)
tercatat dan teraudit, stok tidak pernah bisa negatif, dan manajemen
mendapat dashboard KPI serta peringatan stok menipis.

## Screenshot

**Halaman login**

![Halaman login](docs/screenshots/login.png)

**Dashboard KPI, stok menipis, dan pergerakan terakhir**

![Dashboard KPI, stok menipis, dan pergerakan terakhir](docs/screenshots/dashboard.png)

**Daftar produk dengan stok per produk**

![Daftar produk dengan stok per produk](docs/screenshots/produk.png)

## Cara Menjalankan

Tanpa instal apa pun — cukup Python 3.12:

```bash
python3 app.py
```

Lalu buka http://localhost:8000

- Port bisa diganti: `PORT=9000 python3 app.py`
- Path database bisa diganti: `SIGUDANG_DB=/data/sigudang.db python3 app.py`
- Database dibuat dan di-seed otomatis saat pertama kali jalan.
- Seed manual: `python3 seed.py`

### Docker

```bash
docker build -t sigudang .
docker run -p 8000:8000 sigudang
```

## Akun Demo

| Username | Password | Peran |
|---|---|---|
| `admin` | `admin123` | Admin — semua hak, termasuk hapus data |
| `staff` | `staff123` | Staf — operasional harian, tidak bisa menghapus |

## Fitur

- Login/logout, password ter-hash PBKDF2, session cookie HttpOnly, RBAC 2 peran
- Dashboard: total produk, total stok, nilai inventaris, jumlah gudang,
  daftar stok menipis, 5 pergerakan terakhir
- CRUD Gudang, Kategori, Pemasok, Produk (SKU unik)
- Pergerakan stok: masuk, keluar, transfer antar gudang, penyesuaian —
  stok per gudang di tabel `stok_gudang`, setiap pergerakan menulis
  `pergerakan_stok` + `audit_log`, stok negatif ditolak
- Pencarian & filter produk, paginasi
- Ekspor CSV produk dan laporan pergerakan
- API JSON: `/api/login`, `/api/me`, `/api/dashboard`, `/api/produk`,
  `/api/gudang`, `/api/kategori`, `/api/pemasok`, `/api/pergerakan`,
  `/api/export/produk.csv`, `/api/export/pergerakan.csv`
- Seed realistis Bahasa Indonesia: 2 gudang, 5 kategori, 4 pemasok, 12 produk

## Teknologi

Python 3.12 **standard library saja** (`http.server`, `sqlite3`, `hashlib`,
`hmac`, `secrets`, `csv`, `unittest`) + SQLite + frontend vanilla
HTML/CSS/JS yang diserve aplikasi yang sama. Tanpa `pip install`.

## Struktur

```
app.py          Server + API + halaman web (entrypoint)
schema.sql      DDL database ternormalisasi 3NF + index
seed.py         Data awal (akun demo, master, produk, stok, pergerakan)
tests/          Test unittest (login, stok, transfer, RBAC, ekspor, dashboard)
docs/           01 SRS · 02 Analisis Sistem · 03 Arsitektur Database ·
                04 Analisis Data · 05 UI/UX · 06 Audit
Dockerfile      python:3.12-slim
```

## Test

```bash
python3 -m unittest discover -s tests -v
```

Hasil terakhir: **11 test, semua lulus** (detail di `docs/06-AUDIT.md`).

## Tampilan (teks)

```
SIGUDANG — Dashboard
[Kartu] Total Produk 12 · Total Stok 1.239 · Nilai Inventaris Rp125.072.500 · Gudang 2
[Panel] Stok Menipis: Tisu Wajah (Bandung) 7/40 · Keyboard USB (Bandung) 8/15 · Meja Kerja (Bandung) 4/5
[Panel] 5 Pergerakan Terakhir: keluar Tisu 12 · masuk Air Mineral 30 · transfer Mouse 10 · ...
```

## Lisensi

MIT — lihat `LICENSE`.
