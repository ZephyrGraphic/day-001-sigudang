-- SIGUDANG — Skema Database (3NF, SQLite)
-- Prinsip: query pattern dirancang dulu, semua query aplikasi memakai
-- parameterized query, tidak ada SELECT *, list selalu LIMIT/OFFSET.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    salt          TEXT NOT NULL,
    nama          TEXT NOT NULL,
    peran         TEXT NOT NULL CHECK (peran IN ('admin','staff')),
    aktif         INTEGER NOT NULL DEFAULT 1 CHECK (aktif IN (0,1)),
    dibuat_pada   TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS gudang (
    id          INTEGER PRIMARY KEY,
    kode        TEXT NOT NULL UNIQUE,
    nama        TEXT NOT NULL,
    alamat      TEXT NOT NULL DEFAULT '',
    penanggung  TEXT NOT NULL DEFAULT '',
    dibuat_pada TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS kategori (
    id          INTEGER PRIMARY KEY,
    nama        TEXT NOT NULL UNIQUE,
    deskripsi   TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS pemasok (
    id          INTEGER PRIMARY KEY,
    kode        TEXT NOT NULL UNIQUE,
    nama        TEXT NOT NULL,
    kontak      TEXT NOT NULL DEFAULT '',
    email       TEXT NOT NULL DEFAULT '',
    alamat      TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS produk (
    id           INTEGER PRIMARY KEY,
    sku          TEXT NOT NULL UNIQUE,
    nama         TEXT NOT NULL,
    kategori_id  INTEGER NOT NULL REFERENCES kategori(id),
    pemasok_id   INTEGER REFERENCES pemasok(id),
    satuan       TEXT NOT NULL DEFAULT 'pcs',
    harga        INTEGER NOT NULL CHECK (harga >= 0),
    stok_minimum INTEGER NOT NULL DEFAULT 0 CHECK (stok_minimum >= 0),
    dibuat_pada  TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

-- Stok per produk per gudang (menghindari stok tunggal di tabel produk -> 3NF,
-- mendukung transfer antar gudang)
CREATE TABLE IF NOT EXISTS stok_gudang (
    produk_id INTEGER NOT NULL REFERENCES produk(id) ON DELETE CASCADE,
    gudang_id INTEGER NOT NULL REFERENCES gudang(id) ON DELETE CASCADE,
    jumlah    INTEGER NOT NULL DEFAULT 0 CHECK (jumlah >= 0),
    PRIMARY KEY (produk_id, gudang_id)
);

CREATE TABLE IF NOT EXISTS pergerakan_stok (
    id              INTEGER PRIMARY KEY,
    produk_id       INTEGER NOT NULL REFERENCES produk(id),
    jenis           TEXT NOT NULL CHECK (jenis IN ('masuk','keluar','transfer','penyesuaian')),
    gudang_asal_id  INTEGER REFERENCES gudang(id),
    gudang_tujuan_id INTEGER REFERENCES gudang(id),
    jumlah          INTEGER NOT NULL,
    keterangan      TEXT NOT NULL DEFAULT '',
    user_id         INTEGER NOT NULL REFERENCES users(id),
    dibuat_pada     TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    CHECK (jenis <> 'transfer' OR (gudang_asal_id IS NOT NULL AND gudang_tujuan_id IS NOT NULL AND gudang_asal_id <> gudang_tujuan_id)),
    CHECK (jenis <> 'masuk' OR gudang_tujuan_id IS NOT NULL),
    CHECK (jenis <> 'keluar' OR gudang_asal_id IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS audit_log (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER REFERENCES users(id),
    aksi        TEXT NOT NULL,
    entitas     TEXT NOT NULL,
    entitas_id  INTEGER,
    detail      TEXT NOT NULL DEFAULT '',
    dibuat_pada TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

-- Index mengikuti pola query nyata aplikasi:
-- dashboard stok menipis, daftar produk per kategori, riwayat per produk/gudang,
-- laporan pergerakan per rentang waktu, pencarian nama produk.
CREATE INDEX IF NOT EXISTS idx_produk_kategori ON produk(kategori_id);
CREATE INDEX IF NOT EXISTS idx_produk_nama ON produk(nama);
CREATE INDEX IF NOT EXISTS idx_stok_gudang_gudang ON stok_gudang(gudang_id);
CREATE INDEX IF NOT EXISTS idx_pergerakan_produk ON pergerakan_stok(produk_id, dibuat_pada);
CREATE INDEX IF NOT EXISTS idx_pergerakan_waktu ON pergerakan_stok(dibuat_pada);
CREATE INDEX IF NOT EXISTS idx_audit_user ON audit_log(user_id, dibuat_pada);
