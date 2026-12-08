# 03 — Arsitektur Database — SIGUDANG

Database: **SQLite**, skema di `schema.sql`, ternormalisasi sampai **3NF**.

## 1. ERD (Mermaid)

```mermaid
erDiagram
    USERS ||--o{ PERGERAKAN_STOK : mencatat
    USERS ||--o{ AUDIT_LOG : melakukan
    KATEGORI ||--o{ PRODUK : mengelompokkan
    PEMASOK ||--o{ PRODUK : memasok
    PRODUK ||--o{ STOK_GUDANG : tersimpan
    GUDANG ||--o{ STOK_GUDANG : menyimpan
    PRODUK ||--o{ PERGERAKAN_STOK : bergerak
    GUDANG ||--o{ PERGERAKAN_STOK : "asal/tujuan"
```

## 2. Tabel & Relasi

| Tabel | Kunci | Relasi / catatan |
|---|---|---|
| `users` | PK `id`, UNIQUE `username` | `peran` CHECK in (admin, staff); password = hash PBKDF2 + `salt` |
| `gudang` | PK `id`, UNIQUE `kode` | Gudang fisik |
| `kategori` | PK `id`, UNIQUE `nama` | Kelompok produk |
| `pemasok` | PK `id`, UNIQUE `kode` | Supplier produk |
| `produk` | PK `id`, UNIQUE `sku`, FK `kategori_id`, FK `pemasok_id` | Harga & stok minimum di sini; **stok aktual tidak di sini** |
| `stok_gudang` | PK gabungan (`produk_id`, `gudang_id`), CHECK `jumlah >= 0` | Satu baris per produk per gudang |
| `pergerakan_stok` | PK `id`, FK produk/gudang asal/gudang tujuan/users | CHECK khusus transfer & arah gudang per jenis |
| `audit_log` | PK `id`, FK `user_id` | Jejak semua mutasi + login + seed |

## 3. Keputusan Normalisasi

- **1NF** — semua nilai atomik; tidak ada daftar stok per gudang dalam satu
  kolom produk.
- **2NF** — `stok_gudang` memakai PK gabungan; `jumlah` bergantung pada
  pasangan (produk, gudang) secara penuh.
- **3NF** — nama kategori/pemasok tidak diduplikasi di produk (hanya FK);
  nama gudang tidak diduplikasi di pergerakan (hanya FK).
- Keputusan kunci: stok **tidak** disimpan sebagai kolom di `produk`, karena
  stok adalah fakta per lokasi. Ini membuat transfer antar gudang menjadi
  dua perubahan baris `stok_gudang` dalam satu transaksi.
- Denormalisasi yang disengaja: **tidak ada**. Nilai inventaris dan total
  stok dihitung agregasi saat dibaca agar tidak ada angka turunan yang basi.

## 4. Pola Query Dulu, Baru Index

Index dibuat mengikuti query nyata aplikasi (bukan asal index):

| Query nyata | Index pendukung |
|---|---|
| Produk per kategori + total stok | `idx_produk_kategori` |
| Pencarian nama produk | `idx_produk_nama` |
| Stok per gudang (dashboard menipis) | `idx_stok_gudang_gudang` |
| Riwayat pergerakan per produk & waktu | `idx_pergerakan_produk`, `idx_pergerakan_waktu` |
| Jejak audit per pengguna | `idx_audit_user` |

## 5. Aturan Query di Kode Aplikasi

- Semua query **parameterized** (`?` placeholder) — tanpa pengecualian.
- Tidak ada `SELECT *` di kode aplikasi; kolom selalu disebut eksplisit.
- Semua list memakai `LIMIT` (dan `OFFSET` untuk paginasi produk).
- Mutasi stok + pencatatan pergerakan + audit berjalan dalam **satu
  transaksi**; kegagalan apa pun memicu rollback.
- `PRAGMA foreign_keys = ON` di setiap koneksi.
