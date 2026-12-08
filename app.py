#!/usr/bin/env python3
"""SIGUDANG — Sistem Informasi Inventaris & Gudang Enterprise.
Python 3.12 standard library saja: http.server + sqlite3.
Jalankan: python3 app.py  (PORT env, default 8000; SIGUDANG_DB env untuk path DB)
"""
import csv
import hashlib
import hmac
import io
import json
import os
import secrets
import sqlite3
import threading
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("SIGUDANG_DB", os.path.join(BASE, "sigudang.db"))
PBKDF2_ITER = 200_000
SESSIONS = {}  # token -> user dict
LOCK = threading.Lock()


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), PBKDF2_ITER)
    return dk.hex(), salt


def verify_password(password, stored_hash, salt):
    dk, _ = hash_password(password, salt)
    return hmac.compare_digest(dk, stored_hash)


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    from seed import seed
    conn = connect()
    with open(os.path.join(BASE, "schema.sql"), encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()
    n = conn.execute("SELECT COUNT(id) AS c FROM users").fetchone()["c"]
    conn.close()
    if n == 0:
        seed(DB_PATH)


def audit(conn, user_id, aksi, entitas, entitas_id=None, detail=""):
    conn.execute(
        "INSERT INTO audit_log (user_id, aksi, entitas, entitas_id, detail) VALUES (?,?,?,?,?)",
        (user_id, aksi, entitas, entitas_id, detail),
    )


# ---------------------------------------------------------------- seed import guard
try:
    init_db()
except Exception as e:  # DB akan di-init lagi saat server start
    print("init_db tertunda:", e)


HTML = r"""<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SIGUDANG — Sistem Informasi Inventaris & Gudang</title>
<style>
:root{--biru:#0f4c81;--biru2:#1668ad;--abu:#f4f6f8;--teks:#1c2733;--muted:#68707d;--merah:#c0392b;--hijau:#1e8449;--garis:#dde3e8}
*{box-sizing:border-box}body{margin:0;font-family:Segoe UI,system-ui,sans-serif;background:var(--abu);color:var(--teks)}
header{background:var(--biru);color:#fff;padding:14px 22px;display:flex;justify-content:space-between;align-items:center}
header h1{font-size:19px;margin:0;letter-spacing:.5px}header small{opacity:.85}
button{background:var(--biru2);color:#fff;border:0;padding:8px 14px;border-radius:6px;cursor:pointer;font-size:14px}
button.bahaya{background:var(--merah)}button.sekunder{background:#fff;color:var(--biru);border:1px solid var(--garis)}
main{max-width:1180px;margin:0 auto;padding:20px}
.kartu-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin-bottom:18px}
.kartu{background:#fff;border:1px solid var(--garis);border-radius:10px;padding:16px}
.kartu .angka{font-size:28px;font-weight:700;color:var(--biru)} .kartu .label{color:var(--muted);font-size:13px}
.panel{background:#fff;border:1px solid var(--garis);border-radius:10px;padding:16px;margin-bottom:18px}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:8px;border-bottom:1px solid var(--garis);text-align:left}
th{background:#eef3f7}input,select{padding:8px;border:1px solid var(--garis);border-radius:6px;font-size:14px}
.bar{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px;align-items:center}
.peringatan{color:var(--merah);font-weight:600}.ok{color:var(--hijau)}
#login{max-width:380px;margin:9vh auto;background:#fff;padding:28px;border-radius:12px;border:1px solid var(--garis)}
#login input{width:100%;margin-bottom:12px}#login button{width:100%}
.pesan{min-height:20px;color:var(--merah);font-size:14px}.sembunyi{display:none}
nav{display:flex;gap:8px;margin-bottom:16px;flex-wrap:wrap}nav button{background:#fff;color:var(--biru);border:1px solid var(--garis)}nav button.aktif{background:var(--biru);color:#fff}
</style></head><body>
<div id="login">
  <h2 style="color:var(--biru);margin-top:0">SIGUDANG</h2>
  <p style="color:var(--muted)">Sistem Informasi Inventaris &amp; Gudang Enterprise</p>
  <div class="pesan" id="pesan-login"></div>
  <input id="u" placeholder="Username" autocomplete="username">
  <input id="p" type="password" placeholder="Password" autocomplete="current-password">
  <button onclick="login()">Masuk</button>
  <p style="font-size:13px;color:var(--muted)">Demo: admin/admin123 &middot; staff/staff123</p>
</div>
<div id="app" class="sembunyi">
<header><div><h1>SIGUDANG</h1><small>Sistem Informasi Inventaris &amp; Gudang Enterprise</small></div>
<div><span id="siapa"></span> <button class="sekunder" onclick="logout()">Keluar</button></div></header>
<main>
<nav>
 <button data-tab="dashboard" class="aktif" onclick="tab('dashboard')">Dashboard</button>
 <button data-tab="produk" onclick="tab('produk')">Produk</button>
 <button data-tab="pergerakan" onclick="tab('pergerakan')">Pergerakan Stok</button>
 <button data-tab="master" onclick="tab('master')">Data Master</button>
</nav>
<section id="tab-dashboard">
 <div class="kartu-grid">
  <div class="kartu"><div class="angka" id="d-produk">-</div><div class="label">Total Produk</div></div>
  <div class="kartu"><div class="angka" id="d-stok">-</div><div class="label">Total Stok (semua gudang)</div></div>
  <div class="kartu"><div class="angka" id="d-nilai">-</div><div class="label">Nilai Inventaris (Rp)</div></div>
  <div class="kartu"><div class="angka" id="d-gudang">-</div><div class="label">Jumlah Gudang</div></div>
 </div>
 <div class="panel"><h3>Stok Menipis</h3><table><thead><tr><th>SKU</th><th>Produk</th><th>Gudang</th><th>Stok</th><th>Minimum</th></tr></thead><tbody id="d-menipis"></tbody></table></div>
 <div class="panel"><h3>5 Pergerakan Terakhir</h3><table><thead><tr><th>Waktu</th><th>Jenis</th><th>Produk</th><th>Jumlah</th><th>Keterangan</th></tr></thead><tbody id="d-gerakan"></tbody></table></div>
</section>
<section id="tab-produk" class="sembunyi">
 <div class="panel"><div class="bar">
   <input id="cari" placeholder="Cari nama / SKU..." oninput="muatProduk()">
   <select id="fkat" onchange="muatProduk()"><option value="">Semua Kategori</option></select>
   <button onclick="unduh('/api/export/produk.csv')">Ekspor CSV Produk</button>
 </div>
 <table><thead><tr><th>SKU</th><th>Nama</th><th>Kategori</th><th>Satuan</th><th>Harga</th><th>Total Stok</th><th>Min</th><th>Aksi</th></tr></thead><tbody id="tabel-produk"></tbody></table></div>
 <div class="panel"><h3>Tambah Produk</h3><div class="bar">
   <input id="np-sku" placeholder="SKU"><input id="np-nama" placeholder="Nama produk">
   <select id="np-kat"></select><select id="np-pem"></select>
   <input id="np-satuan" placeholder="Satuan" value="pcs" size="6">
   <input id="np-harga" type="number" placeholder="Harga" min="0">
   <input id="np-min" type="number" placeholder="Stok min" value="10" min="0" style="width:90px">
   <button onclick="tambahProduk()">Simpan</button></div><div class="pesan" id="pesan-produk"></div></div>
</section>
<section id="tab-pergerakan" class="sembunyi">
 <div class="panel"><h3>Catat Pergerakan Stok</h3><div class="bar">
   <select id="pg-jenis"><option value="masuk">Masuk</option><option value="keluar">Keluar</option><option value="transfer">Transfer</option><option value="penyesuaian">Penyesuaian</option></select>
   <select id="pg-produk"></select>
   <select id="pg-asal"></select><select id="pg-tujuan"></select>
   <input id="pg-jumlah" type="number" placeholder="Jumlah" style="width:100px">
   <input id="pg-ket" placeholder="Keterangan">
   <button onclick="catatGerakan()">Catat</button>
   <button class="sekunder" onclick="unduh('/api/export/pergerakan.csv')">Ekspor CSV Pergerakan</button>
 </div><div class="pesan" id="pesan-gerakan"></div>
 <p style="font-size:13px;color:var(--muted)">Masuk: isi gudang tujuan. Keluar: isi gudang asal. Transfer: isi keduanya. Penyesuaian: isi gudang asal, jumlah boleh negatif.</p></div>
 <div class="panel"><h3>Riwayat Pergerakan</h3><table><thead><tr><th>Waktu</th><th>Jenis</th><th>Produk</th><th>Dari</th><th>Ke</th><th>Jumlah</th><th>Oleh</th></tr></thead><tbody id="tabel-gerakan"></tbody></table></div>
</section>
<section id="tab-master" class="sembunyi">
 <div class="panel"><h3>Gudang</h3><div class="bar"><input id="mg-kode" placeholder="Kode"><input id="mg-nama" placeholder="Nama gudang"><input id="mg-alamat" placeholder="Alamat"><button onclick="tambahMaster('gudang')">Tambah</button></div><table><thead><tr><th>Kode</th><th>Nama</th><th>Alamat</th><th>Aksi</th></tr></thead><tbody id="tabel-gudang"></tbody></table></div>
 <div class="panel"><h3>Kategori</h3><div class="bar"><input id="mk-nama" placeholder="Nama kategori"><input id="mk-desk" placeholder="Deskripsi"><button onclick="tambahMaster('kategori')">Tambah</button></div><table><thead><tr><th>Nama</th><th>Deskripsi</th><th>Aksi</th></tr></thead><tbody id="tabel-kategori"></tbody></table></div>
 <div class="panel"><h3>Pemasok</h3><div class="bar"><input id="mp-kode" placeholder="Kode"><input id="mp-nama" placeholder="Nama pemasok"><input id="mp-kontak" placeholder="Kontak"><button onclick="tambahMaster('pemasok')">Tambah</button></div><table><thead><tr><th>Kode</th><th>Nama</th><th>Kontak</th><th>Aksi</th></tr></thead><tbody id="tabel-pemasok"></tbody></table></div>
 <div class="pesan" id="pesan-master"></div>
</section>
</main></div>
<script>
let SAYA=null;
async function api(m,u,b){const r=await fetch(u,{method:m,headers:{'Content-Type':'application/json'},body:b?JSON.stringify(b):undefined});const d=await r.json().catch(()=>({}));if(!r.ok)throw new Error(d.error||('HTTP '+r.status));return d;}
const $=id=>document.getElementById(id);
const rp=n=>'Rp '+Number(n).toLocaleString('id-ID');
async function login(){try{const d=await api('POST','/api/login',{username:$('u').value,password:$('p').value});SAYA=d.user;mulai();}catch(e){$('pesan-login').textContent=e.message;}}
async function logout(){await api('POST','/api/logout');location.reload();}
function tab(t){document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('aktif',b.dataset.tab===t));['dashboard','produk','pergerakan','master'].forEach(x=>$('tab-'+x).classList.toggle('sembunyi',x!==t));if(t==='dashboard')muatDashboard();if(t==='produk')muatProduk();if(t==='pergerakan')muatGerakan();if(t==='master')muatMaster();}
function unduh(u){location.href=u;}
async function mulai(){$('login').classList.add('sembunyi');$('app').classList.remove('sembunyi');$('siapa').textContent=SAYA.nama+' ('+SAYA.peran+')';await muatReferensi();muatDashboard();}
async function muatReferensi(){
 const [g,k,p,pr]=await Promise.all([api('GET','/api/gudang'),api('GET','/api/kategori'),api('GET','/api/pemasok'),api('GET','/api/produk?limit=100')]);
 const opt=(el,items,txt)=>{el.innerHTML=items.map(i=>`<option value="${i.id}">${txt(i)}</option>`).join('');};
 opt($('fkat'),[{id:'',nama:'Semua Kategori'},...k.data],i=>i.nama);
 opt($('np-kat'),k.data,i=>i.nama); opt($('np-pem'),p.data,i=>i.nama);
 opt($('pg-produk'),pr.data,i=>i.sku+' — '+i.nama);
 const go=(el,ph)=>{el.innerHTML=`<option value="">${ph}</option>`+g.data.map(i=>`<option value="${i.id}">${i.nama}</option>`).join('');};
 go($('pg-asal'),'Gudang asal'); go($('pg-tujuan'),'Gudang tujuan');
 window._g=g.data;window._k=k.data;window._p=p.data;
}
async function muatDashboard(){const d=await api('GET','/api/dashboard');
 $('d-produk').textContent=d.total_produk;$('d-stok').textContent=d.total_stok;$('d-nilai').textContent=rp(d.nilai_inventaris);$('d-gudang').textContent=d.jumlah_gudang;
 $('d-menipis').innerHTML=d.stok_menipis.map(r=>`<tr><td>${r.sku}</td><td>${r.nama}</td><td>${r.gudang}</td><td class="peringatan">${r.jumlah}</td><td>${r.stok_minimum}</td></tr>`).join('')||'<tr><td colspan="5" class="ok">Tidak ada stok menipis.</td></tr>';
 $('d-gerakan').innerHTML=d.pergerakan_terakhir.map(r=>`<tr><td>${r.dibuat_pada}</td><td>${r.jenis}</td><td>${r.produk}</td><td>${r.jumlah}</td><td>${r.keterangan||''}</td></tr>`).join('');
}
async function muatProduk(){const q=encodeURIComponent($('cari').value||'');const k=$('fkat').value;
 const d=await api('GET',`/api/produk?q=${q}&kategori_id=${k}&limit=100`);
 $('tabel-produk').innerHTML=d.data.map(r=>`<tr><td>${r.sku}</td><td>${r.nama}</td><td>${r.kategori}</td><td>${r.satuan}</td><td>${rp(r.harga)}</td><td>${r.total_stok}</td><td>${r.stok_minimum}</td><td>${SAYA.peran==='admin'?`<button class="bahaya" onclick="hapus('produk',${r.id},muatProduk)">Hapus</button>`:''}</td></tr>`).join('');
}
async function tambahProduk(){try{await api('POST','/api/produk',{sku:$('np-sku').value,nama:$('np-nama').value,kategori_id:+$('np-kat').value,pemasok_id:+$('np-pem').value||null,satuan:$('np-satuan').value,harga:+$('np-harga').value,stok_minimum:+$('np-min').value});$('pesan-produk').textContent='';muatProduk();muatReferensi();}catch(e){$('pesan-produk').textContent=e.message;}}
async function muatGerakan(){const d=await api('GET','/api/pergerakan?limit=100');
 $('tabel-gerakan').innerHTML=d.data.map(r=>`<tr><td>${r.dibuat_pada}</td><td>${r.jenis}</td><td>${r.produk}</td><td>${r.gudang_asal||'-'}</td><td>${r.gudang_tujuan||'-'}</td><td>${r.jumlah}</td><td>${r.oleh}</td></tr>`).join('');}
async function catatGerakan(){try{await api('POST','/api/pergerakan',{jenis:$('pg-jenis').value,produk_id:+$('pg-produk').value,gudang_asal_id:+$('pg-asal').value||null,gudang_tujuan_id:+$('pg-tujuan').value||null,jumlah:+$('pg-jumlah').value,keterangan:$('pg-ket').value});$('pesan-gerakan').textContent='';muatGerakan();}catch(e){$('pesan-gerakan').textContent=e.message;}}
async function muatMaster(){
 const [g,k,p]=await Promise.all([api('GET','/api/gudang'),api('GET','/api/kategori'),api('GET','/api/pemasok')]);
 const del=(e,id)=>SAYA.peran==='admin'?`<button class="bahaya" onclick="hapus('${e}',${id},muatMaster)">Hapus</button>`:'';
 $('tabel-gudang').innerHTML=g.data.map(r=>`<tr><td>${r.kode}</td><td>${r.nama}</td><td>${r.alamat}</td><td>${del('gudang',r.id)}</td></tr>`).join('');
 $('tabel-kategori').innerHTML=k.data.map(r=>`<tr><td>${r.nama}</td><td>${r.deskripsi}</td><td>${del('kategori',r.id)}</td></tr>`).join('');
 $('tabel-pemasok').innerHTML=p.data.map(r=>`<tr><td>${r.kode}</td><td>${r.nama}</td><td>${r.kontak}</td><td>${del('pemasok',r.id)}</td></tr>`).join('');
}
async function tambahMaster(e){try{
 if(e==='gudang')await api('POST','/api/gudang',{kode:$('mg-kode').value,nama:$('mg-nama').value,alamat:$('mg-alamat').value});
 if(e==='kategori')await api('POST','/api/kategori',{nama:$('mk-nama').value,deskripsi:$('mk-desk').value});
 if(e==='pemasok')await api('POST','/api/pemasok',{kode:$('mp-kode').value,nama:$('mp-nama').value,kontak:$('mp-kontak').value});
 $('pesan-master').textContent='';muatMaster();muatReferensi();}catch(x){$('pesan-master').textContent=x.message;}}
async function hapus(e,id,cb){if(!confirm('Hapus data ini?'))return;try{await api('DELETE','/api/'+e+'/'+id);cb();}catch(x){alert(x.message);}}
(async()=>{try{const d=await api('GET','/api/me');SAYA=d.user;mulai();}catch(e){}})();
</script></body></html>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    # ---------- util ----------
    def kirim_json(self, obj, status=200, cookie=None):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)

    def kirim_teks(self, teks, status=200, ctype="text/html; charset=utf-8", nama_file=None):
        body = teks.encode() if isinstance(teks, str) else teks
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        if nama_file:
            self.send_header("Content-Disposition", f'attachment; filename="{nama_file}"')
        self.end_headers()
        self.wfile.write(body)

    def baca_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n == 0:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode())
        except Exception:
            return {}

    def user_saat_ini(self):
        ck = SimpleCookie(self.headers.get("Cookie") or "")
        if "sigudang_session" in ck:
            with LOCK:
                return SESSIONS.get(ck["sigudang_session"].value)
        return None

    def wajib_login(self):
        u = self.user_saat_ini()
        if not u:
            self.kirim_json({"error": "Belum login. Silakan masuk dulu."}, 401)
        return u

    def wajib_admin(self):
        u = self.wajib_login()
        if u and u["peran"] != "admin":
            self.kirim_json({"error": "Akses ditolak: hanya admin yang boleh melakukan ini."}, 403)
            return None
        return u

    # ---------- routing ----------
    def do_GET(self):
        p = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(p.query).items()}
        path = p.path
        if path in ("/", "/index.html"):
            return self.kirim_teks(HTML)
        if path == "/api/me":
            u = self.wajib_login()
            if u:
                return self.kirim_json({"user": u})
            return
        if not path.startswith("/api/"):
            return self.kirim_json({"error": "Tidak ditemukan."}, 404)
        u = self.wajib_login()
        if not u:
            return
        conn = connect()
        try:
            if path == "/api/dashboard":
                return self.api_dashboard(conn)
            if path == "/api/produk":
                return self.api_produk_list(conn, q)
            if path == "/api/pergerakan":
                return self.api_pergerakan_list(conn, q)
            if path in ("/api/gudang", "/api/kategori", "/api/pemasok"):
                return self.api_master_list(conn, path.split("/")[2])
            if path == "/api/export/produk.csv":
                return self.api_export_produk(conn)
            if path == "/api/export/pergerakan.csv":
                return self.api_export_pergerakan(conn)
            return self.kirim_json({"error": "Endpoint tidak ditemukan."}, 404)
        finally:
            conn.close()

    def do_POST(self):
        p = urlparse(self.path)
        path = p.path
        data = self.baca_json()
        if path == "/api/login":
            return self.api_login(data)
        if path == "/api/logout":
            ck = SimpleCookie(self.headers.get("Cookie") or "")
            if "sigudang_session" in ck:
                with LOCK:
                    SESSIONS.pop(ck["sigudang_session"].value, None)
            return self.kirim_json({"ok": True}, cookie="sigudang_session=; HttpOnly; Path=/; Max-Age=0")
        u = self.wajib_login()
        if not u:
            return
        conn = connect()
        try:
            if path == "/api/produk":
                return self.api_produk_buat(conn, u, data)
            if path == "/api/pergerakan":
                return self.api_pergerakan_buat(conn, u, data)
            if path in ("/api/gudang", "/api/kategori", "/api/pemasok"):
                return self.api_master_buat(conn, u, path.split("/")[2], data)
            return self.kirim_json({"error": "Endpoint tidak ditemukan."}, 404)
        finally:
            conn.close()

    def do_PUT(self):
        p = urlparse(self.path)
        data = self.baca_json()
        u = self.wajib_login()
        if not u:
            return
        if p.path.startswith("/api/produk/"):
            pid = p.path.split("/")[3]
            conn = connect()
            try:
                cur = conn.execute(
                    "UPDATE produk SET nama=?, kategori_id=?, pemasok_id=?, satuan=?, harga=?, stok_minimum=? WHERE id=?",
                    (data.get("nama"), data.get("kategori_id"), data.get("pemasok_id"),
                     data.get("satuan", "pcs"), data.get("harga"), data.get("stok_minimum", 0), pid))
                if cur.rowcount == 0:
                    return self.kirim_json({"error": "Produk tidak ditemukan."}, 404)
                audit(conn, u["id"], "ubah", "produk", int(pid), data.get("nama", ""))
                conn.commit()
                return self.kirim_json({"ok": True})
            finally:
                conn.close()
        return self.kirim_json({"error": "Endpoint tidak ditemukan."}, 404)

    def do_DELETE(self):
        p = urlparse(self.path)
        u = self.wajib_admin()
        if not u:
            return
        bagian = p.path.strip("/").split("/")
        if len(bagian) == 3 and bagian[0] == "api" and bagian[1] in ("produk", "gudang", "kategori", "pemasok", "users"):
            tabel = bagian[1]
            conn = connect()
            try:
                cur = conn.execute(f"DELETE FROM {tabel} WHERE id=?", (bagian[2],))
                if cur.rowcount == 0:
                    return self.kirim_json({"error": "Data tidak ditemukan."}, 404)
                audit(conn, u["id"], "hapus", tabel, int(bagian[2]))
                conn.commit()
                return self.kirim_json({"ok": True})
            except sqlite3.IntegrityError:
                conn.rollback()
                return self.kirim_json({"error": "Data masih dipakai oleh data lain, tidak bisa dihapus."}, 409)
            finally:
                conn.close()
        return self.kirim_json({"error": "Endpoint tidak ditemukan."}, 404)

    # ---------- API ----------
    def api_login(self, data):
        conn = connect()
        try:
            row = conn.execute(
                "SELECT id, username, password_hash, salt, nama, peran, aktif FROM users WHERE username=?",
                (data.get("username", ""),)).fetchone()
            if not row or not row["aktif"] or not verify_password(data.get("password", ""), row["password_hash"], row["salt"]):
                return self.kirim_json({"error": "Username atau password salah."}, 401)
            user = {"id": row["id"], "username": row["username"], "nama": row["nama"], "peran": row["peran"]}
            token = secrets.token_urlsafe(32)
            with LOCK:
                SESSIONS[token] = user
            audit(conn, user["id"], "login", "users", user["id"])
            conn.commit()
            return self.kirim_json({"user": user}, cookie=f"sigudang_session={token}; HttpOnly; Path=/; SameSite=Lax")
        finally:
            conn.close()

    def api_dashboard(self, conn):
        total_produk = conn.execute("SELECT COUNT(id) AS c FROM produk").fetchone()["c"]
        total_stok = conn.execute("SELECT COALESCE(SUM(sg.jumlah),0) AS c FROM stok_gudang sg").fetchone()["c"]
        nilai = conn.execute(
            "SELECT COALESCE(SUM(sg.jumlah * p.harga),0) AS c FROM stok_gudang sg JOIN produk p ON p.id = sg.produk_id").fetchone()["c"]
        jumlah_gudang = conn.execute("SELECT COUNT(id) AS c FROM gudang").fetchone()["c"]
        menipis = [dict(r) for r in conn.execute(
            "SELECT p.sku AS sku, p.nama AS nama, g.nama AS gudang, sg.jumlah AS jumlah, p.stok_minimum AS stok_minimum "
            "FROM stok_gudang sg JOIN produk p ON p.id=sg.produk_id JOIN gudang g ON g.id=sg.gudang_id "
            "WHERE sg.jumlah < p.stok_minimum ORDER BY sg.jumlah ASC LIMIT 20")]
        terakhir = [dict(r) for r in conn.execute(
            "SELECT ps.jenis AS jenis, p.nama AS produk, ps.jumlah AS jumlah, ps.keterangan AS keterangan, ps.dibuat_pada AS dibuat_pada "
            "FROM pergerakan_stok ps JOIN produk p ON p.id=ps.produk_id ORDER BY ps.id DESC LIMIT 5")]
        return self.kirim_json({"total_produk": total_produk, "total_stok": total_stok,
                                "nilai_inventaris": nilai, "jumlah_gudang": jumlah_gudang,
                                "stok_menipis": menipis, "pergerakan_terakhir": terakhir})

    def api_produk_list(self, conn, q):
        limit = min(int(q.get("limit", 50)), 200)
        offset = int(q.get("offset", 0))
        cari = "%" + q.get("q", "") + "%"
        kat = q.get("kategori_id") or None
        rows = [dict(r) for r in conn.execute(
            "SELECT p.id AS id, p.sku AS sku, p.nama AS nama, k.nama AS kategori, p.kategori_id AS kategori_id, "
            "p.pemasok_id AS pemasok_id, p.satuan AS satuan, p.harga AS harga, p.stok_minimum AS stok_minimum, "
            "COALESCE((SELECT SUM(sg.jumlah) FROM stok_gudang sg WHERE sg.produk_id=p.id),0) AS total_stok "
            "FROM produk p JOIN kategori k ON k.id=p.kategori_id "
            "WHERE (p.nama LIKE ? OR p.sku LIKE ?) AND (? IS NULL OR p.kategori_id=?) "
            "ORDER BY p.nama ASC LIMIT ? OFFSET ?",
            (cari, cari, kat, kat, limit, offset))]
        return self.kirim_json({"data": rows, "limit": limit, "offset": offset})

    def api_produk_buat(self, conn, u, d):
        if not d.get("sku") or not d.get("nama") or not d.get("kategori_id"):
            return self.kirim_json({"error": "SKU, nama, dan kategori wajib diisi."}, 400)
        try:
            cur = conn.execute(
                "INSERT INTO produk (sku, nama, kategori_id, pemasok_id, satuan, harga, stok_minimum) VALUES (?,?,?,?,?,?,?)",
                (d["sku"], d["nama"], d["kategori_id"], d.get("pemasok_id"), d.get("satuan", "pcs"),
                 int(d.get("harga", 0)), int(d.get("stok_minimum", 0))))
            audit(conn, u["id"], "buat", "produk", cur.lastrowid, d["sku"])
            conn.commit()
            return self.kirim_json({"id": cur.lastrowid}, 201)
        except sqlite3.IntegrityError as e:
            conn.rollback()
            return self.kirim_json({"error": f"Gagal menyimpan produk: {e}"}, 409)

    def api_master_list(self, conn, tabel):
        kolom = {"gudang": "id, kode, nama, alamat, penanggung",
                 "kategori": "id, nama, deskripsi",
                 "pemasok": "id, kode, nama, kontak, email, alamat"}[tabel]
        rows = [dict(r) for r in conn.execute(f"SELECT {kolom} FROM {tabel} ORDER BY nama ASC LIMIT 200")]
        return self.kirim_json({"data": rows})

    def api_master_buat(self, conn, u, tabel, d):
        if not d.get("nama"):
            return self.kirim_json({"error": "Nama wajib diisi."}, 400)
        try:
            if tabel == "gudang":
                cur = conn.execute("INSERT INTO gudang (kode, nama, alamat, penanggung) VALUES (?,?,?,?)",
                                   (d.get("kode", ""), d["nama"], d.get("alamat", ""), d.get("penanggung", "")))
            elif tabel == "kategori":
                cur = conn.execute("INSERT INTO kategori (nama, deskripsi) VALUES (?,?)",
                                   (d["nama"], d.get("deskripsi", "")))
            else:
                cur = conn.execute("INSERT INTO pemasok (kode, nama, kontak, email, alamat) VALUES (?,?,?,?,?)",
                                   (d.get("kode", ""), d["nama"], d.get("kontak", ""), d.get("email", ""), d.get("alamat", "")))
            audit(conn, u["id"], "buat", tabel, cur.lastrowid, d["nama"])
            conn.commit()
            return self.kirim_json({"id": cur.lastrowid}, 201)
        except sqlite3.IntegrityError as e:
            conn.rollback()
            return self.kirim_json({"error": f"Gagal menyimpan: {e}"}, 409)

    def api_pergerakan_list(self, conn, q):
        limit = min(int(q.get("limit", 50)), 200)
        rows = [dict(r) for r in conn.execute(
            "SELECT ps.id AS id, ps.jenis AS jenis, p.nama AS produk, p.sku AS sku, ps.produk_id AS produk_id, "
            "ga.nama AS gudang_asal, gt.nama AS gudang_tujuan, ps.jumlah AS jumlah, ps.keterangan AS keterangan, "
            "u.nama AS oleh, ps.dibuat_pada AS dibuat_pada "
            "FROM pergerakan_stok ps JOIN produk p ON p.id=ps.produk_id JOIN users u ON u.id=ps.user_id "
            "LEFT JOIN gudang ga ON ga.id=ps.gudang_asal_id LEFT JOIN gudang gt ON gt.id=ps.gudang_tujuan_id "
            "ORDER BY ps.id DESC LIMIT ?", (limit,))]
        return self.kirim_json({"data": rows})

    def _ubah_stok(self, conn, produk_id, gudang_id, delta):
        row = conn.execute("SELECT jumlah FROM stok_gudang WHERE produk_id=? AND gudang_id=?",
                           (produk_id, gudang_id)).fetchone()
        sekarang = row["jumlah"] if row else 0
        baru = sekarang + delta
        if baru < 0:
            raise ValueError(f"Stok tidak mencukupi: stok saat ini {sekarang}, diminta keluar {abs(delta)}.")
        if row:
            conn.execute("UPDATE stok_gudang SET jumlah=? WHERE produk_id=? AND gudang_id=?",
                         (baru, produk_id, gudang_id))
        else:
            conn.execute("INSERT INTO stok_gudang (produk_id, gudang_id, jumlah) VALUES (?,?,?)",
                         (produk_id, gudang_id, baru))
        return baru

    def api_pergerakan_buat(self, conn, u, d):
        jenis = d.get("jenis")
        pid = d.get("produk_id")
        asal = d.get("gudang_asal_id")
        tujuan = d.get("gudang_tujuan_id")
        try:
            jumlah = int(d.get("jumlah"))
        except (TypeError, ValueError):
            return self.kirim_json({"error": "Jumlah harus berupa angka."}, 400)
        if jenis not in ("masuk", "keluar", "transfer", "penyesuaian"):
            return self.kirim_json({"error": "Jenis pergerakan tidak dikenal."}, 400)
        if not pid:
            return self.kirim_json({"error": "Produk wajib dipilih."}, 400)
        if jenis in ("masuk", "keluar", "transfer") and jumlah <= 0:
            return self.kirim_json({"error": "Jumlah harus lebih dari 0."}, 400)
        try:
            if jenis == "masuk":
                if not tujuan:
                    return self.kirim_json({"error": "Pergerakan masuk wajib memilih gudang tujuan."}, 400)
                self._ubah_stok(conn, pid, tujuan, jumlah)
            elif jenis == "keluar":
                if not asal:
                    return self.kirim_json({"error": "Pergerakan keluar wajib memilih gudang asal."}, 400)
                self._ubah_stok(conn, pid, asal, -jumlah)
            elif jenis == "transfer":
                if not asal or not tujuan or asal == tujuan:
                    return self.kirim_json({"error": "Transfer wajib memilih gudang asal dan tujuan yang berbeda."}, 400)
                self._ubah_stok(conn, pid, asal, -jumlah)
                self._ubah_stok(conn, pid, tujuan, jumlah)
            else:  # penyesuaian: jumlah = delta bertanda, gudang di asal
                if not asal:
                    return self.kirim_json({"error": "Penyesuaian wajib memilih gudang."}, 400)
                self._ubah_stok(conn, pid, asal, jumlah)
            cur = conn.execute(
                "INSERT INTO pergerakan_stok (produk_id, jenis, gudang_asal_id, gudang_tujuan_id, jumlah, keterangan, user_id) "
                "VALUES (?,?,?,?,?,?,?)",
                (pid, jenis, asal if jenis != "masuk" else None,
                 tujuan if jenis != "keluar" else None, jumlah, d.get("keterangan", ""), u["id"]))
            audit(conn, u["id"], "pergerakan_" + jenis, "pergerakan_stok", cur.lastrowid,
                  f"produk {pid} jumlah {jumlah}")
            conn.commit()
            return self.kirim_json({"id": cur.lastrowid}, 201)
        except ValueError as e:
            conn.rollback()
            return self.kirim_json({"error": str(e)}, 400)
        except sqlite3.IntegrityError as e:
            conn.rollback()
            return self.kirim_json({"error": f"Gagal mencatat pergerakan: {e}"}, 409)

    def _csv_response(self, header, rows, nama):
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(header)
        w.writerows(rows)
        return self.kirim_teks(buf.getvalue(), ctype="text/csv; charset=utf-8", nama_file=nama)

    def api_export_produk(self, conn):
        rows = conn.execute(
            "SELECT p.sku, p.nama, k.nama, p.satuan, p.harga, p.stok_minimum, "
            "COALESCE((SELECT SUM(sg.jumlah) FROM stok_gudang sg WHERE sg.produk_id=p.id),0) "
            "FROM produk p JOIN kategori k ON k.id=p.kategori_id ORDER BY p.nama ASC LIMIT 1000").fetchall()
        return self._csv_response(["sku", "nama", "kategori", "satuan", "harga", "stok_minimum", "total_stok"],
                                  [tuple(r) for r in rows], "produk.csv")

    def api_export_pergerakan(self, conn):
        rows = conn.execute(
            "SELECT ps.dibuat_pada, ps.jenis, p.sku, p.nama, ga.nama, gt.nama, ps.jumlah, ps.keterangan, u.nama "
            "FROM pergerakan_stok ps JOIN produk p ON p.id=ps.produk_id JOIN users u ON u.id=ps.user_id "
            "LEFT JOIN gudang ga ON ga.id=ps.gudang_asal_id LEFT JOIN gudang gt ON gt.id=ps.gudang_tujuan_id "
            "ORDER BY ps.id ASC LIMIT 1000").fetchall()
        return self._csv_response(["waktu", "jenis", "sku", "produk", "gudang_asal", "gudang_tujuan", "jumlah", "keterangan", "oleh"],
                                  [tuple(r) for r in rows], "pergerakan.csv")


def main():
    init_db()
    port = int(os.environ.get("PORT", "8000"))
    srv = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"SIGUDANG berjalan di http://localhost:{port}  (DB: {DB_PATH})")
    srv.serve_forever()


if __name__ == "__main__":
    main()
