# 02 — Analisis Sistem — SIGUDANG

## 1. Masalah yang Dianalisis

1. Stok dicatat sebagai satu angka per produk, padahal barang tersebar di
   beberapa gudang → selisih stok tidak terlacak lokasinya.
2. Pencatatan manual tidak punya jejak audit → kesalahan dan kehilangan tidak
   bisa ditelusuri ke orang/waktu.
3. Tidak ada peringatan stok menipis → kehabisan barang baru diketahui saat
   permintaan datang.
4. Laporan dibuat manual dari spreadsheet → lambat dan rawan salah hitung.

## 2. Surface-Area Scan

### 2.1 Sumber Data
- Input manual pengguna (form produk, master, pergerakan) — sumber utama.
- Seed awal (stok pembukaan) — satu kali, hanya saat DB kosong.
- Tidak ada integrasi eksternal (tidak ada API pihak ketiga, tidak ada impor
  berkas massal di v1) → permukaan serangan dan kegagalan kecil.

### 2.2 Komponen Bersama
- Satu proses server (`app.py`) melayani halaman web **dan** API JSON →
  tidak ada duplikasi logika antara UI dan API.
- Satu modul koneksi SQLite dipakai semua handler; satu fungsi `audit()`
  dipakai semua mutasi → jejak audit konsisten.
- Tabel `stok_gudang` adalah satu-satunya sumber kebenaran stok; dashboard
  dan daftar produk menghitung dari tabel yang sama.

### 2.3 Freshness (Kesegaran Data)
- Data bersifat transaksional real-time: setiap pergerakan langsung mengubah
  `stok_gudang` dalam transaksi yang sama dengan pencatatannya.
- Tidak ada cache; dashboard selalu membaca keadaan terbaru.

### 2.4 Privasi & Keamanan Data
- Password tidak pernah disimpan polos (PBKDF2 + salt).
- Session cookie `HttpOnly; SameSite=Lax` — tidak bisa dibaca JavaScript.
- Semua query memakai parameter (tidak ada string interpolation dari input
  pengguna ke SQL).
- Data yang disimpan adalah data operasional gudang; tidak ada data pribadi
  sensitif selain nama dan username petugas.

### 2.5 Edge States yang Ditangani
| Keadaan tepi | Perilaku sistem |
|---|---|
| Keluar/transfer melebihi stok | Ditolak (HTTP 400), transaksi rollback, stok tidak berubah |
| Transfer ke gudang yang sama | Ditolak (validasi + CHECK di DB) |
| SKU duplikat | Ditolak (UNIQUE, HTTP 409) |
| Hapus data yang masih dipakai | Ditolak (foreign key, HTTP 409) |
| Belum login mengakses API | HTTP 401 |
| Staff menghapus data | HTTP 403 |
| Jumlah bukan angka / ≤ 0 | HTTP 400 dengan pesan Bahasa Indonesia |
| Database kosong saat start | Skema dibuat dan seed otomatis berjalan |

## 3. Diagram Alur (teks)

```
Pengguna ──login──> [Session] ──> Dashboard / Produk / Pergerakan / Master
                                        │
Form pergerakan ──> Validasi peran & input ──> Transaksi SQLite:
                                        ├─ ubah stok_gudang (cek ≥ 0)
                                        ├─ insert pergerakan_stok
                                        └─ insert audit_log
                                        └─ COMMIT (atau ROLLBACK bila gagal)
Dashboard <── agregasi stok_gudang × produk.harga <── SQLite
Ekspor CSV <── query produk / pergerakan (LIMIT 1000)
```

## 4. Keputusan Ruang Lingkup v1

Fokus pada inti inventaris multi-gudang yang benar dan teraudit. Modul
pembelian, penjualan, barcode, dan notifikasi ditunda agar v1 selesai,
teruji, dan bisa dipakai nyata.
