# 01 — Software Requirements Specification (SRS) — SIGUDANG

**Dokumen:** SRS v1.0 — Hari ke-1 Program 365 Aplikasi Enterprise
**Sistem:** SIGUDANG — Sistem Informasi Inventaris & Gudang Enterprise
**Tanggal:** 8 Desember 2026

## 1. Pendahuluan

Perusahaan dengan lebih dari satu gudang sering kehilangan jejak stok: catatan
tersebar di spreadsheet, stok fisik tidak sama dengan catatan, dan tidak ada
jejak siapa mengubah apa. SIGUDANG adalah sistem informasi inventaris yang
mencatat stok **per produk per gudang**, setiap pergerakan stok tercatat dan
teraudit, dan manajemen mendapat dashboard ringkas untuk keputusan pembelian.

## 2. Aktor

| Aktor | Deskripsi | Hak utama |
|---|---|---|
| Admin Gudang | Pengelola penuh sistem | Semua CRUD, hapus data, kelola master |
| Staf Gudang | Petugas operasional harian | Lihat data, tambah produk/master, catat pergerakan; **tidak bisa menghapus** |
| Manajemen (pembaca dashboard) | Melihat KPI lewat akun staf/admin | Dashboard, ekspor CSV |

## 3. Kebutuhan Fungsional

| Kode | Kebutuhan | Status |
|---|---|---|
| FR-01 | Login/logout dengan password ter-hash dan session cookie HttpOnly | Terpenuhi |
| FR-02 | RBAC dua peran (admin, staff); staff ditolak saat menghapus data | Terpenuhi |
| FR-03 | Dashboard: total produk, total stok, nilai inventaris, jumlah gudang, stok menipis, 5 pergerakan terakhir | Terpenuhi |
| FR-04 | CRUD Gudang, Kategori, Pemasok, Produk (SKU unik) | Terpenuhi |
| FR-05 | Pergerakan stok: masuk, keluar, transfer antar gudang, penyesuaian | Terpenuhi |
| FR-06 | Stok tidak boleh negatif; pelanggaran ditolak dengan pesan jelas | Terpenuhi |
| FR-07 | Setiap pergerakan menulis `pergerakan_stok` dan `audit_log` | Terpenuhi |
| FR-08 | Pencarian produk (nama/SKU) dan filter kategori | Terpenuhi |
| FR-09 | Ekspor CSV daftar produk dan laporan pergerakan | Terpenuhi |
| FR-10 | API JSON untuk produk, pergerakan, master, dan dashboard | Terpenuhi |
| FR-11 | Seed data awal realistis + akun demo | Terpenuhi |

## 4. Kebutuhan Non-Fungsional

| Kode | Kebutuhan | Cara dipenuhi |
|---|---|---|
| NFR-01 | Berjalan tanpa dependensi eksternal | Python 3.12 standard library saja |
| NFR-02 | Keamanan kata sandi | PBKDF2-HMAC-SHA256, 200.000 iterasi, salt acak per pengguna, perbandingan `hmac.compare_digest` |
| NFR-03 | Integritas data | Foreign key aktif, CHECK constraint (stok ≥ 0, jenis pergerakan valid), transaksi rollback saat gagal |
| NFR-04 | Kinerja wajar untuk skala UKM–menengah | Index pada kolom WHERE/JOIN, list selalu LIMIT/OFFSET |
| NFR-05 | Portabilitas | SQLite satu berkas; Dockerfile python:3.12-slim |
| NFR-06 | Bahasa antarmuka & data contoh | Bahasa Indonesia |

## 5. Use Case Utama

1. **Mencatat penerimaan barang** — Staf memilih jenis *masuk*, produk, gudang
   tujuan, jumlah → stok bertambah, pergerakan + audit tertulis.
2. **Mengeluarkan barang** — Staf memilih *keluar* → sistem memeriksa stok
   cukup; bila tidak, transaksi ditolak dan stok tidak berubah.
3. **Transfer antar gudang** — Admin/staf memilih gudang asal & tujuan →
   stok asal berkurang dan tujuan bertambah dalam satu transaksi atomik.
4. **Memantau stok menipis** — Manajemen membuka dashboard → daftar produk di
   bawah stok minimum muncul untuk pemesanan ulang.
5. **Menghapus data master** — Hanya admin; staff menerima penolakan 403.

## 6. Batasan

- Satu server, satu berkas database SQLite (belum multi-server/cluster).
- Session disimpan di memori server; restart server mengakhiri semua sesi.
- Belum ada modul pembelian/penjualan, barcode, dan multi-mata-uang.
