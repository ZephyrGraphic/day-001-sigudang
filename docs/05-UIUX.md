# 05 — UI/UX — SIGUDANG

## 1. Persona Pengguna

| Persona | Ciri | Kebutuhan utama |
|---|---|---|
| Budi — Kepala Gudang (admin) | 40-an, desktop di kantor gudang, sibuk | Lihat angka penting dalam 5 detik; hapus/koreksi data |
| Sari — Staf Penerimaan (staff) | 20-an, mencatat barang sambil berdiri | Form pergerakan cepat, pesan error yang jelas, tanpa menu berbelit |
| Pak Haji — Pemilik/Manajemen | Membuka dashboard sesekali | Nilai inventaris & stok menipis tanpa perlu bertanya |

## 2. Prinsip Desain

1. **Satu layar, satu tugas** — navigasi 4 tab saja: Dashboard, Produk,
   Pergerakan Stok, Data Master.
2. **Angka dulu, tabel kemudian** — dashboard membuka dengan 4 kartu KPI.
3. **Error dalam Bahasa Indonesia yang menyebut sebabnya** — contoh:
   "Stok tidak mencukupi: stok saat ini 8, diminta keluar 999999."
4. **Aksi berbahaya terlihat berbeda** — tombol hapus berwarna merah dan
   meminta konfirmasi; tombol hapus **tidak dirender sama sekali** untuk
   staff (bukan hanya dinonaktifkan).
5. **Tanpa dependensi** — CSS/JS vanilla sebaris di halaman; halaman tetap
   ringan dan bisa dibuka dari jaringan lokal gudang yang lambat.

## 3. Palet & Tipografi

- Biru enterprise `#0f4c81` (header & KPI), biru aksi `#1668ad`,
  latar `#f4f6f8`, teks `#1c2733`, merah bahaya `#c0392b`,
  hijau status baik `#1e8449`.
- Font sistem (Segoe UI / system-ui) — tidak mengunduh font eksternal.
- Kartu bersudut 10px, garis halus `#dde3e8`, kontras teks memenuhi
  keterbacaan untuk penggunaan di ruangan terang.

## 4. Layout Dashboard

```
[Header: SIGUDANG ................. Nama (peran) | Keluar]
[Tab: Dashboard | Produk | Pergerakan Stok | Data Master]
[KPI: Total Produk][Total Stok][Nilai Inventaris][Jumlah Gudang]
[Panel: Stok Menipis — tabel SKU/Produk/Gudang/Stok/Minimum]
[Panel: 5 Pergerakan Terakhir]
```

## 5. Hasil Audit UI/UX Singkat

| Aspek | Temuan | Status |
|---|---|---|
| Konsistensi | Satu gaya tombol/kartu/tabel di semua tab | Baik |
| Umpan balik | Pesan error per form; sukses = tabel langsung termuat ulang | Baik |
| Pencegahan salah | Konfirmasi sebelum hapus; validasi jumlah di server | Baik |
| Akses peran | Tombol hapus disembunyikan untuk staff | Baik |
| Responsif | Grid KPI `auto-fit`; tabel masih lebar di layar sangat kecil | Cukup — perbaikan v2: tabel gulir horizontal |
| Aksesibilitas | Label form memakai placeholder, belum `<label>` eksplisit | Cukup — kandidat perbaikan v2 |
