# 04 — Analisis Data — SIGUDANG

## 1. Metrik Dashboard & Definisi KPI

| KPI | Definisi | Rumus (sumber tabel) |
|---|---|---|
| Total Produk | Jumlah SKU aktif yang terdaftar | `COUNT(produk.id)` |
| Total Stok | Seluruh unit di semua gudang | `SUM(stok_gudang.jumlah)` |
| Nilai Inventaris | Nilai rupiah barang yang tersimpan | `SUM(stok_gudang.jumlah × produk.harga)` |
| Jumlah Gudang | Lokasi penyimpanan aktif | `COUNT(gudang.id)` |
| Stok Menipis | Baris stok per gudang di bawah minimum produknya | `stok_gudang.jumlah < produk.stok_minimum` |
| Pergerakan Terakhir | 5 transaksi stok terbaru | `pergerakan_stok ORDER BY id DESC LIMIT 5` |

## 2. Angka Nyata dari Seed (terverifikasi saat uji asap, 8 Des 2026)

- Total produk: **12** — Total stok: **1.239 unit** — Jumlah gudang: **2**
- Nilai inventaris: **Rp125.072.500**
- Stok menipis: **3 baris** —
  Meja Kerja 120x60 di Bandung (4 dari minimum 5),
  Tisu Wajah 250 Lembar di Bandung (7 dari minimum 40),
  Keyboard USB Standar di Bandung (8 dari minimum 15).

## 3. Contoh Insight dari Data Seed

1. **Cabang Bandung kekurangan barang kecil bernilai putar cepat.**
   Ketiga stok menipis semuanya berada di Gudang Cabang Bandung, sementara
   barang yang sama di Jakarta masih cukup (mis. Tisu: Jakarta 110 vs
   Bandung 7). Tindakan termurah bukan membeli, melainkan **transfer antar
   gudang** — persis fitur yang disediakan sistem.
2. **Nilai inventaris terkonsentrasi di furnitur.**
   Kursi ergonomis (Rp1.250.000) dan meja kerja (Rp975.000) menyumbang
   porsi nilai terbesar meski unitnya sedikit; kehilangan di kategori ini
   paling mahal → prioritas opname berkala untuk Furnitur.
3. **Konsumsi bergerak paling cepat.**
   Air mineral dan kopi memiliki pergerakan masuk/keluar dalam seed;
   stok minimum kategori ini sebaiknya ditinjau mingguan, bukan bulanan.

## 4. Kualitas & Keterbatasan Data

- Harga adalah harga satuan saat ini (bukan harga perolehan historis),
  sehingga nilai inventaris adalah estimasi nilai kini, bukan HPP audit.
- Belum ada dimensi waktu kadaluarsa; produk konsumsi belum dibedakan
  per batch. Keduanya kandidat pengembangan v2.
- Laporan pergerakan (CSV) adalah sumber untuk analisis lanjutan di
  spreadsheet: frekuensi keluar per SKU = kandidat perhitungan stok
  minimum berbasis data (reorder point) di masa depan.
