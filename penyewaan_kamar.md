1. app.py:
   from flask import Flask, render_template, request, redirect, url_for
   from kamar import Kamar
   from penyewa import Penyewa
   from sewa import Sewa
   from pembayaran import Pembayaran
   import database

# OOP: Route memakai objek model.

# SRP: Mengatur HTTP, tetapi validasi bisnis masih tercampur.

# OCP/DIP belum jelas: route bergantung pada modul dan kelas konkret.

# LSP/ISP belum terlihat: tidak ada pewarisan atau interface.

app = Flask(**name**)

database.buat_tabel()
pesan_hasil = ""

@app.route("/")
def index():
global pesan_hasil
pesan = pesan_hasil
pesan_hasil = ""
daftar_sewa = database.ambil_semua_sewa()
return render_template(
"index.html",
daftar_kamar=database.ambil_semua_kamar(),
daftar_penyewa=database.ambil_semua_penyewa(),
daftar_sewa=daftar_sewa,
daftar_sewa_aktif=[sewa for sewa in daftar_sewa if sewa.aktif],
daftar_pembayaran=database.ambil_semua_pembayaran(),
pesan=pesan
)

# KAMAR

@app.route("/kamar", methods=["POST"])
def tambah_kamar():
global pesan_hasil
nomor_kamar = request.form["nomor_kamar"]
tipe = request.form["tipe"]

    try:
        harga = int(request.form["harga_per_bulan"])
        kamar_baru = Kamar(nomor_kamar, tipe, harga)
    except ValueError as e:
        pesan_hasil = str(e)
        return redirect(url_for("index"))

    if database.simpan_kamar(kamar_baru):
        pesan_hasil = f"Kamar {nomor_kamar} berhasil ditambahkan."
    else:
        pesan_hasil = f"Nomor kamar {nomor_kamar} sudah ada."
    return redirect(url_for("index"))

@app.route("/kamar/edit/<nomor_kamar>", methods=["GET", "POST"])
def edit_kamar(nomor_kamar):
global pesan_hasil
kamar = database.cari_kamar(nomor_kamar)

    if not kamar:
        pesan_hasil = f"Kamar dengan nomor '{nomor_kamar}' tidak ditemukan."
        return redirect(url_for("index"))

    if request.method == "POST":
        try:
            kamar.tipe = request.form["tipe"]
            kamar.harga_per_bulan = int(request.form["harga_per_bulan"])
            database.update_kamar(kamar)
            pesan_hasil = f"Data Kamar {nomor_kamar} berhasil diubah."
        except ValueError as e:
            pesan_hasil = str(e)
        return redirect(url_for("index"))

    return render_template("edit_kamar.html", kamar=kamar)

@app.route("/kamar/hapus/<nomor_kamar>", methods=["POST"])
def hapus_kamar(nomor_kamar):
global pesan_hasil

    if database.kamar_punya_sewa(nomor_kamar):
        pesan_hasil = f"Kamar {nomor_kamar} tidak bisa dihapus karena sudah punya data sewa. Hapus data sewanya dulu."
    else:
        database.hapus_kamar(nomor_kamar)
        pesan_hasil = f"Kamar {nomor_kamar} berhasil dihapus."
    return redirect(url_for("index"))

# PENYEWA

@app.route("/penyewa", methods=["POST"])
def input_penyewa():
global pesan_hasil
id_penyewa = request.form["id_penyewa"]
nama = request.form["nama"]
no_telepon = request.form["no_telepon"]

    penyewa_baru = Penyewa(id_penyewa, nama, no_telepon)

    if database.simpan_penyewa(penyewa_baru):
        pesan_hasil = f"Data penyewa tersimpan ({penyewa_baru.info()})"
    else:
        pesan_hasil = f"ID penyewa {id_penyewa} sudah dipakai."
    return redirect(url_for("index"))

@app.route("/penyewa/edit/<id_penyewa>", methods=["GET", "POST"])
def edit_penyewa(id_penyewa):
global pesan_hasil
penyewa = database.cari_penyewa(id_penyewa)

    if not penyewa:
        pesan_hasil = f"Penyewa dengan ID '{id_penyewa}' tidak ditemukan."
        return redirect(url_for("index"))

    if request.method == "POST":
        penyewa.nama = request.form["nama"]
        penyewa.no_telepon = request.form["no_telepon"]
        database.update_penyewa(penyewa)
        pesan_hasil = f"Data penyewa berhasil diubah ({penyewa.info()})"
        return redirect(url_for("index"))

    return render_template("edit_penyewa.html", penyewa=penyewa)

@app.route("/penyewa/hapus/<id_penyewa>", methods=["POST"])
def hapus_penyewa(id_penyewa):
global pesan_hasil
penyewa = database.cari_penyewa(id_penyewa)

    if not penyewa:
        pesan_hasil = f"Penyewa dengan ID '{id_penyewa}' tidak ditemukan."
    elif database.penyewa_punya_sewa(id_penyewa):
        pesan_hasil = f"{penyewa.nama} tidak bisa dihapus karena masih punya data sewa. Hapus data sewanya dulu."
    else:
        database.hapus_penyewa(id_penyewa)
        pesan_hasil = f"Data penyewa {penyewa.nama} berhasil dihapus."
    return redirect(url_for("index"))

# SEWA

@app.route("/sewa", methods=["POST"])
def sewa_kamar():
global pesan_hasil
id_penyewa = request.form["id_penyewa"]
nomor_kamar = request.form["nomor_kamar"]
tanggal_mulai = request.form["tanggal_mulai"]
try:
durasi_bulan = int(request.form.get("durasi_bulan", ""))
if durasi_bulan <= 0:
raise ValueError
except (TypeError, ValueError):
pesan_hasil = "Durasi sewa harus berupa angka bulat lebih dari 0."
return redirect(url_for("index"))

    penyewa_dipilih = database.cari_penyewa(id_penyewa)
    kamar_ditemukan = database.cari_kamar(nomor_kamar)

    if not penyewa_dipilih:
        pesan_hasil = f"Penyewa dengan ID '{id_penyewa}' tidak ditemukan."
        return redirect(url_for("index"))

    if not kamar_ditemukan:
        pesan_hasil = f"Kamar dengan nomor '{nomor_kamar}' tidak ditemukan."
        return redirect(url_for("index"))

    penyewa_dipilih.sewa_kamar(kamar_ditemukan)
    sewa_baru = Sewa(penyewa_dipilih, kamar_ditemukan, tanggal_mulai, durasi_bulan)

    # Abstraksi: objek Sewa menangani proses penyewaan.
    if sewa_baru.proses_sewa():
        database.update_kamar(kamar_ditemukan)
        database.simpan_sewa(sewa_baru)
        pesan_hasil = f"{penyewa_dipilih.nama} berhasil menyewa Kamar {nomor_kamar}. Total: Rp{sewa_baru.hitung_total():,}"
    else:
        pesan_hasil = f"Maaf, Kamar {nomor_kamar} tidak tersedia."

    return redirect(url_for("index"))

@app.route("/checkout/<int:id_sewa>", methods=["POST"])
def checkout(id_sewa):
global pesan_hasil
sewa_dipilih = database.cari_sewa(id_sewa)

    if not sewa_dipilih:
        pesan_hasil = "Data sewa tidak ditemukan."
    elif not sewa_dipilih.aktif:
        pesan_hasil = "Sewa ini sudah selesai."
    else:
        sewa_dipilih.penyewa.akhiri_sewa(sewa_dipilih)
        database.update_kamar(sewa_dipilih.kamar)
        database.update_status_sewa(sewa_dipilih)
        pesan_hasil = f"Sewa selesai, Kamar {sewa_dipilih.kamar.nomor_kamar} kembali tersedia."
    return redirect(url_for("index"))

@app.route("/sewa/hapus/<int:id_sewa>", methods=["POST"])
def hapus_sewa(id_sewa):
global pesan_hasil
sewa_dipilih = database.cari_sewa(id_sewa)

    if not sewa_dipilih:
        pesan_hasil = "Data sewa tidak ditemukan."
    elif sewa_dipilih.aktif:
        pesan_hasil = "Sewa yang masih aktif tidak bisa dihapus. Akhiri sewa terlebih dahulu."
    else:
        database.hapus_sewa(id_sewa)
        pesan_hasil = "Data sewa beserta pembayarannya berhasil dihapus."
    return redirect(url_for("index"))

# PEMBAYARAN

@app.route("/bayar", methods=["POST"])
def bayar_sewa():
global pesan_hasil
try:
id_sewa = int(request.form.get("id_sewa", ""))
jumlah = int(request.form.get("jumlah", ""))
except (TypeError, ValueError):
pesan_hasil = "ID sewa dan jumlah pembayaran harus berupa angka yang valid."
return redirect(url_for("index"))

    if jumlah <= 0:
        pesan_hasil = "Jumlah pembayaran harus lebih dari 0."
        return redirect(url_for("index"))

    tanggal_bayar = request.form["tanggal_bayar"]

    sewa_dipilih = database.cari_sewa(id_sewa)

    if not sewa_dipilih:
        pesan_hasil = "Data sewa tidak ditemukan."
        return redirect(url_for("index"))

    if not sewa_dipilih.aktif:
        pesan_hasil = "Pembayaran hanya dapat dicatat untuk sewa yang masih aktif."
        return redirect(url_for("index"))

    try:
        pembayaran_baru = Pembayaran(sewa_dipilih, jumlah, tanggal_bayar)
    except ValueError as e:
        pesan_hasil = str(e)
        return redirect(url_for("index"))

    database.simpan_pembayaran(pembayaran_baru)
    pembayaran_baru.total_dibayar = database.total_pembayaran(id_sewa)
    pembayaran_baru.catat_pembayaran()

    status = "Lunas" if pembayaran_baru.cek_lunas() else "Belum Lunas"
    pesan_hasil = f"Pembayaran {sewa_dipilih.penyewa.nama} sebesar Rp{jumlah:,} dicatat ({status})."
    return redirect(url_for("index"))

@app.route("/pembayaran/hapus/<int:id_pembayaran>", methods=["POST"])
def hapus_pembayaran(id_pembayaran):
global pesan_hasil
database.hapus_pembayaran(id_pembayaran)
pesan_hasil = "Data pembayaran berhasil dihapus."
return redirect(url_for("index"))

if **name** == "**main**":
app.run(debug=True)

2. database.py :
   import sqlite3
   from kamar import Kamar
   from penyewa import Penyewa
   from sewa import Sewa
   from pembayaran import Pembayaran

# SRP: Modul ini mengelola database dan pemetaan objek; semua entitas masih digabung.

NAMA_DB = "kos.db"

def koneksi():
conn = sqlite3.connect(NAMA_DB)
conn.row_factory = sqlite3.Row
return conn

def buat_tabel():
conn = koneksi()
conn.execute("""
CREATE TABLE IF NOT EXISTS kamar (
nomor_kamar TEXT PRIMARY KEY,
tipe TEXT NOT NULL,
harga_per_bulan INTEGER NOT NULL,
status TEXT NOT NULL
)
""")
conn.execute("""
CREATE TABLE IF NOT EXISTS penyewa (
id_penyewa TEXT PRIMARY KEY,
nama TEXT NOT NULL,
no_telepon TEXT NOT NULL
)
""")
conn.execute("""
CREATE TABLE IF NOT EXISTS sewa (
id_sewa INTEGER PRIMARY KEY AUTOINCREMENT,
id_penyewa TEXT NOT NULL,
nomor_kamar TEXT NOT NULL,
tanggal_mulai TEXT NOT NULL,
durasi_bulan INTEGER NOT NULL,
aktif INTEGER NOT NULL
)
""")
conn.execute("""
CREATE TABLE IF NOT EXISTS pembayaran (
id_pembayaran INTEGER PRIMARY KEY AUTOINCREMENT,
id_sewa INTEGER NOT NULL,
jumlah INTEGER NOT NULL,
tanggal_bayar TEXT NOT NULL
)
""")

    jumlah_kamar = conn.execute("SELECT COUNT(*) FROM kamar").fetchone()[0]
    if jumlah_kamar == 0:
        conn.execute("INSERT INTO kamar VALUES (?, ?, ?, ?)", ("101", "Reguler", 750000, "tersedia"))
        conn.execute("INSERT INTO kamar VALUES (?, ?, ?, ?)", ("102", "VIP AC", 1200000, "tersedia"))
        conn.execute("INSERT INTO kamar VALUES (?, ?, ?, ?)", ("103", "Reguler", 750000, "tersedia"))

    conn.execute("""
        UPDATE kamar
        SET status = CASE
            WHEN EXISTS (
                SELECT 1 FROM sewa
                WHERE sewa.nomor_kamar = kamar.nomor_kamar AND sewa.aktif = 1
            ) THEN 'disewa'
            ELSE 'tersedia'
        END
    """)

    conn.commit()
    conn.close()

# KAMAR

def buat_objek_kamar(row): # Pemetaan: baris database diubah menjadi objek Kamar.
return Kamar(row["nomor_kamar"], row["tipe"], row["harga_per_bulan"], row["status"])

def ambil_semua_kamar():
conn = koneksi()
rows = conn.execute("SELECT \* FROM kamar ORDER BY nomor_kamar").fetchall()
conn.close()
return [buat_objek_kamar(r) for r in rows]

def cari_kamar(nomor_kamar):
conn = koneksi()
row = conn.execute("SELECT \* FROM kamar WHERE nomor_kamar = ?", (nomor_kamar,)).fetchone()
conn.close()
if row is None:
return None
return buat_objek_kamar(row)

def simpan_kamar(kamar):
conn = koneksi()
try:
conn.execute(
"INSERT INTO kamar VALUES (?, ?, ?, ?)",
(kamar.nomor_kamar, kamar.tipe, kamar.harga_per_bulan, kamar.status)
)
conn.commit()
berhasil = True
except sqlite3.IntegrityError:
berhasil = False
conn.close()
return berhasil

def update_kamar(kamar):
conn = koneksi()
conn.execute(
"UPDATE kamar SET tipe = ?, harga_per_bulan = ?, status = ? WHERE nomor_kamar = ?",
(kamar.tipe, kamar.harga_per_bulan, kamar.status, kamar.nomor_kamar)
)
conn.commit()
conn.close()

def hapus_kamar(nomor_kamar):
conn = koneksi()
conn.execute("DELETE FROM kamar WHERE nomor_kamar = ?", (nomor_kamar,))
conn.commit()
conn.close()

def kamar_punya_sewa(nomor_kamar):
conn = koneksi()
jumlah = conn.execute("SELECT COUNT(\*) FROM sewa WHERE nomor_kamar = ?", (nomor_kamar,)).fetchone()[0]
conn.close()
return jumlah > 0

# PENYEWA

def buat_objek_penyewa(row):
return Penyewa(row["id_penyewa"], row["nama"], row["no_telepon"])

def ambil_semua_penyewa():
conn = koneksi()
rows = conn.execute("SELECT \* FROM penyewa ORDER BY nama").fetchall()
conn.close()
return [buat_objek_penyewa(r) for r in rows]

def cari_penyewa(id_penyewa):
conn = koneksi()
row = conn.execute("SELECT \* FROM penyewa WHERE id_penyewa = ?", (id_penyewa,)).fetchone()
conn.close()
if row is None:
return None
return buat_objek_penyewa(row)

def simpan_penyewa(penyewa):
conn = koneksi()
try:
conn.execute(
"INSERT INTO penyewa VALUES (?, ?, ?)",
(penyewa.id_penyewa, penyewa.nama, penyewa.no_telepon)
)
conn.commit()
berhasil = True
except sqlite3.IntegrityError:
berhasil = False
conn.close()
return berhasil

def update_penyewa(penyewa):
conn = koneksi()
conn.execute(
"UPDATE penyewa SET nama = ?, no_telepon = ? WHERE id_penyewa = ?",
(penyewa.nama, penyewa.no_telepon, penyewa.id_penyewa)
)
conn.commit()
conn.close()

def hapus_penyewa(id_penyewa):
conn = koneksi()
conn.execute("DELETE FROM penyewa WHERE id_penyewa = ?", (id_penyewa,))
conn.commit()
conn.close()

def penyewa_punya_sewa(id_penyewa):
conn = koneksi()
jumlah = conn.execute("SELECT COUNT(\*) FROM sewa WHERE id_penyewa = ?", (id_penyewa,)).fetchone()[0]
conn.close()
return jumlah > 0

# SEWA

def buat_objek_sewa(row):
penyewa = cari_penyewa(row["id_penyewa"])
kamar = cari_kamar(row["nomor_kamar"])
return Sewa(penyewa, kamar, row["tanggal_mulai"], row["durasi_bulan"], bool(row["aktif"]), row["id_sewa"])

def ambil_semua_sewa():
conn = koneksi()
rows = conn.execute("SELECT \* FROM sewa ORDER BY id_sewa").fetchall()
conn.close()
return [buat_objek_sewa(r) for r in rows]

def cari_sewa(id_sewa):
conn = koneksi()
row = conn.execute("SELECT \* FROM sewa WHERE id_sewa = ?", (id_sewa,)).fetchone()
conn.close()
if row is None:
return None
return buat_objek_sewa(row)

def simpan_sewa(sewa):
conn = koneksi()
conn.execute(
"INSERT INTO sewa (id_penyewa, nomor_kamar, tanggal_mulai, durasi_bulan, aktif) VALUES (?, ?, ?, ?, ?)",
(sewa.penyewa.id_penyewa, sewa.kamar.nomor_kamar, sewa.tanggal_mulai, sewa.durasi_bulan, 1 if sewa.aktif else 0)
)
conn.commit()
conn.close()

def update_status_sewa(sewa):
conn = koneksi()
conn.execute("UPDATE sewa SET aktif = ? WHERE id_sewa = ?", (1 if sewa.aktif else 0, sewa.id_sewa))
conn.commit()
conn.close()

def hapus_sewa(id_sewa):
conn = koneksi()
conn.execute("DELETE FROM pembayaran WHERE id_sewa = ?", (id_sewa,))
conn.execute("DELETE FROM sewa WHERE id_sewa = ?", (id_sewa,))
conn.commit()
conn.close()

# PEMBAYARAN

def buat_objek_pembayaran(row):
sewa = cari_sewa(row["id_sewa"])
return Pembayaran(
sewa,
row["jumlah"],
row["tanggal_bayar"],
row["id_pembayaran"],
row["total_dibayar"]
)

def ambil_semua_pembayaran():
conn = koneksi()
rows = conn.execute("""
SELECT pembayaran.\*,
(SELECT COALESCE(SUM(p2.jumlah), 0)
FROM pembayaran AS p2
WHERE p2.id_sewa = pembayaran.id_sewa) AS total_dibayar
FROM pembayaran
ORDER BY id_pembayaran
""").fetchall()
conn.close()
return [buat_objek_pembayaran(r) for r in rows]

def total_pembayaran(id_sewa):
conn = koneksi()
total = conn.execute(
"SELECT COALESCE(SUM(jumlah), 0) FROM pembayaran WHERE id_sewa = ?",
(id_sewa,)
).fetchone()[0]
conn.close()
return total

def simpan_pembayaran(pembayaran):
conn = koneksi()
conn.execute(
"INSERT INTO pembayaran (id_sewa, jumlah, tanggal_bayar) VALUES (?, ?, ?)",
(pembayaran.sewa.id_sewa, pembayaran.jumlah, pembayaran.tanggal_bayar)
)
conn.commit()
conn.close()

def hapus_pembayaran(id_pembayaran):
conn = koneksi()
conn.execute("DELETE FROM pembayaran WHERE id_pembayaran = ?", (id_pembayaran,))
conn.commit()
conn.close()

3. kamar.py:

# OOP: Kelas menggabungkan data dan perilaku kamar.

# SRP: Bertanggung jawab atas data dan aturan kamar.

class Kamar:
def **init**(self, nomor_kamar, tipe, harga_per_bulan, status="tersedia"):
self.nomor_kamar = nomor_kamar
self.tipe = tipe
self.\_\_status = status
self.harga_per_bulan = harga_per_bulan

    @property
    def harga_per_bulan(self):
        return self.__harga_per_bulan

    @harga_per_bulan.setter
    def harga_per_bulan(self, harga):
        # Enkapsulasi: harga divalidasi saat diubah.
        if harga <= 0:
            raise ValueError("Harga kamar harus lebih dari 0!")
        self.__harga_per_bulan = harga

    # Enkapsulasi: status dibaca lewat properti dan diubah lewat metode.
    @property
    def status(self):
        return self.__status

    def tersedia(self):
        return self.__status == "tersedia"

    def sewakan(self):
        self.__status = "disewa"

    def kosongkan(self):
        self.__status = "tersedia"

    def info(self):
        return f"Kamar {self.nomor_kamar} ({self.tipe}) - Rp{self.__harga_per_bulan:,}/bln | Status: {self.__status}"

4. pembayaran.py:

# OOP: Pembayaran menyimpan data dan mengecek pelunasan.

# SRP: Fokus pada pembayaran, tetapi juga mencetak pesan.

class Pembayaran:
def **init**(self, sewa, jumlah, tanggal_bayar, id_pembayaran=None, total_dibayar=None):
if not isinstance(jumlah, int) or jumlah <= 0:
raise ValueError("Jumlah pembayaran harus lebih dari 0.")

        self.id_pembayaran = id_pembayaran
        self.sewa = sewa
        self.jumlah = jumlah
        self.tanggal_bayar = tanggal_bayar
        self.total_dibayar = jumlah if total_dibayar is None else total_dibayar

    def catat_pembayaran(self):
        status = "Lunas" if self.cek_lunas() else "Belum Lunas"
        print(f"-> Hasil: Pembayaran Rp{self.jumlah:,} pada {self.tanggal_bayar} berhasil dicatat | Status: {status}")

    def cek_lunas(self):
        # Abstraksi: aturan pelunasan diperiksa di sini.
        return self.total_dibayar >= self.sewa.hitung_total()

5. penyewa.py:

# OOP: Penyewa adalah objek yang menyimpan data dan aksi penyewa.

# SRP: Fokus pada penyewa, meski beberapa metode juga mencetak pesan.

class Penyewa:
def **init**(self, id_penyewa, nama, no_telepon):
self.id_penyewa = id_penyewa
self.nama = nama
self.no_telepon = no_telepon

    def sewa_kamar(self, kamar):
        print(f"-> {self.nama} memilih Kamar {kamar.nomor_kamar} ({kamar.tipe}).")

    def akhiri_sewa(self, sewa):
        print(f"-> {self.nama} mengakhiri sewa kamar.")
        sewa.proses_pengakhiran()

    def info(self):
        return f"ID: {self.id_penyewa} | Nama: {self.nama} | Telp: {self.no_telepon}"

6. sewa.py:

# OOP: Sewa menghubungkan Penyewa dan Kamar.

# SRP: Mengatur proses dan biaya sewa, tetapi juga mencetak pesan.

class Sewa:
def **init**(self, penyewa, kamar, tanggal_mulai, durasi_bulan, aktif=False, id_sewa=None):
if not isinstance(durasi_bulan, int) or durasi_bulan <= 0:
raise ValueError("Durasi sewa harus lebih dari 0 bulan.")

        self.id_sewa = id_sewa
        self.penyewa = penyewa
        self.kamar = kamar
        self.tanggal_mulai = tanggal_mulai
        self.durasi_bulan = durasi_bulan
        self.aktif = aktif

    def proses_sewa(self):
        if not self.kamar.tersedia():
            print(f"-> Hasil: Maaf, Kamar {self.kamar.nomor_kamar} tidak tersedia.")
            return False

        # Abstraksi: objek Sewa mengatur status sewa dan kamar.
        self.kamar.sewakan()
        self.aktif = True
        print(f"-> Hasil: {self.penyewa.nama} berhasil menyewa Kamar {self.kamar.nomor_kamar} selama {self.durasi_bulan} bulan.")
        print(f"-> Total biaya sewa: Rp{self.hitung_total():,}")
        return True

    def hitung_total(self):
        return self.kamar.harga_per_bulan * self.durasi_bulan

    def proses_pengakhiran(self):
        self.kamar.kosongkan()
        self.aktif = False
        print(f"-> Hasil: Sewa selesai, Kamar {self.kamar.nomor_kamar} kembali tersedia.")

- folder "templates":

1.  edit_kamar.html
    <!DOCTYPE html>
    <html lang="id">
    <head>
        <meta charset="UTF-8">
        <title>Edit Kamar</title>
        <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
    </head>
    <body>

        <h1>Edit Data Kamar</h1>

        <div class="box">
            <form action="/kamar/edit/{{ kamar.nomor_kamar }}" method="POST">
                <label>Nomor Kamar</label>
                <input type="text" value="{{ kamar.nomor_kamar }}" disabled>

                <label>Tipe</label>
                <input type="text" name="tipe" value="{{ kamar.tipe }}" required>

                <label>Harga / Bulan</label>
                <input type="number" name="harga_per_bulan" value="{{ kamar.harga_per_bulan }}" required>

                <button type="submit">Simpan Perubahan</button>
            </form>
            <p><a href="/">Kembali ke halaman utama</a></p>
        </div>

</body>
</html>

2.  edit_penyewa.html
    <!DOCTYPE html>
    <html lang="id">
    <head>
        <meta charset="UTF-8">
        <title>Edit Penyewa</title>
        <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
    </head>
    <body>

        <h1>Edit Data Penyewa</h1>

        <div class="box">
            <form action="/penyewa/edit/{{ penyewa.id_penyewa }}" method="POST">
                <label>ID Penyewa</label>
                <input type="text" value="{{ penyewa.id_penyewa }}" disabled>

                <label>Nama</label>
                <input type="text" name="nama" value="{{ penyewa.nama }}" required>

                <label>No. Telepon</label>
                <input type="text" name="no_telepon" value="{{ penyewa.no_telepon }}" required>

                <button type="submit">Simpan Perubahan</button>
            </form>
            <p><a href="/">Kembali ke halaman utama</a></p>
        </div>

</body>
</html>

3.  index.html:
    <!DOCTYPE html>
    <html lang="id">
    <head>
        <meta charset="UTF-8">
        <title>Sistem Penyewaan Kos</title>
        <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
    </head>
    <body>

        <h1>Sistem Penyewaan Kos (OOP Python)</h1>

        {% if pesan %}
        <div class="alert">-> Hasil: {{ pesan }}</div>
        {% endif %}

        <div class="box">
            <h2>Daftar Kamar Kos</h2>
            <form action="/kamar" method="POST">
                <input type="text" name="nomor_kamar" placeholder="Nomor kamar baru" required>
                <input type="text" name="tipe" placeholder="Tipe kamar (contoh: Reguler)" required>
                <input type="number" name="harga_per_bulan" placeholder="Harga per bulan" required>
                <button type="submit">Tambah Kamar</button>
            </form>

            <table>
                <tr>
                    <th>Nomor Kamar</th>
                    <th>Tipe</th>
                    <th>Harga / Bulan</th>
                    <th>Status</th>
                    <th>Aksi</th>
                </tr>
                {% for k in daftar_kamar %}
                <tr>
                    <td>{{ k.nomor_kamar }}</td>
                    <td>{{ k.tipe }}</td>
                    <td>Rp{{ "{:,}".format(k.harga_per_bulan) }}</td>
                    <td class="{{ k.status }}">{{ k.status }}</td>
                    <td class="aksi">
                        <a href="/kamar/edit/{{ k.nomor_kamar }}" class="btn-edit">Edit</a>
                        <form action="/kamar/hapus/{{ k.nomor_kamar }}" method="POST"
                              onsubmit="return confirm('Yakin hapus Kamar {{ k.nomor_kamar }}?')">
                            <button type="submit" class="btn-merah">Hapus</button>
                        </form>
                    </td>
                </tr>
                {% else %}
                <tr><td colspan="5">Belum ada data kamar.</td></tr>
                {% endfor %}
            </table>
        </div>

        <div class="box">
            <h2>Input Data Penyewa</h2>
            <form action="/penyewa" method="POST">
                <input type="text" name="id_penyewa" placeholder="Masukkan ID penyewa" required>
                <input type="text" name="nama" placeholder="Masukkan nama penyewa" required>
                <input type="text" name="no_telepon" placeholder="Masukkan no telepon" required>
                <button type="submit">Simpan Penyewa</button>
            </form>

            <table>
                <tr>
                    <th>ID</th>
                    <th>Nama</th>
                    <th>No. Telepon</th>
                    <th>Aksi</th>
                </tr>
                {% for p in daftar_penyewa %}
                <tr>
                    <td>{{ p.id_penyewa }}</td>
                    <td>{{ p.nama }}</td>
                    <td>{{ p.no_telepon }}</td>
                    <td class="aksi">
                        <a href="/penyewa/edit/{{ p.id_penyewa }}" class="btn-edit">Edit</a>
                        <form action="/penyewa/hapus/{{ p.id_penyewa }}" method="POST"
                              onsubmit="return confirm('Yakin hapus penyewa {{ p.nama }}?')">
                            <button type="submit" class="btn-merah">Hapus</button>
                        </form>
                    </td>
                </tr>
                {% else %}
                <tr><td colspan="4">Belum ada data penyewa.</td></tr>
                {% endfor %}
            </table>
        </div>

        <div class="box">
            <h2>Proses Sewa Kamar</h2>
            {% if daftar_penyewa and daftar_kamar %}
            <form action="/sewa" method="POST">
                <select name="id_penyewa">
                    {% for p in daftar_penyewa %}
                    <option value="{{ p.id_penyewa }}">{{ p.nama }} ({{ p.id_penyewa }})</option>
                    {% endfor %}
                </select>

                <select name="nomor_kamar">
                    {% for k in daftar_kamar %}
                    <option value="{{ k.nomor_kamar }}">
                        Kamar {{ k.nomor_kamar }} ({{ k.tipe }}) - {{ k.status }}
                    </option>
                    {% endfor %}
                </select>

                <input type="date" name="tanggal_mulai" required>
                <input type="number" name="durasi_bulan" min="1" value="1" placeholder="Durasi sewa (bulan)" required>
                <button type="submit">Proses Sewa</button>
            </form>
            {% else %}
            <p>Input data penyewa dan kamar terlebih dahulu.</p>
            {% endif %}
        </div>

        <div class="box">
            <h2>Pembayaran Sewa</h2>
            {% if daftar_sewa_aktif %}
            <form action="/bayar" method="POST">
                <select name="id_sewa">
                    {% for s in daftar_sewa_aktif %}
                    <option value="{{ s.id_sewa }}">
                        {{ s.penyewa.nama }} - Kamar {{ s.kamar.nomor_kamar }} (Tagihan: Rp{{ "{:,}".format(s.hitung_total()) }})
                    </option>
                    {% endfor %}
                </select>

                <input type="number" name="jumlah" placeholder="Masukkan jumlah bayar" required>
                <input type="date" name="tanggal_bayar" required>
                <button type="submit">Catat Pembayaran</button>
            </form>
            {% endif %}

            <table>
                <tr>
                    <th>Penyewa</th>
                    <th>Kamar</th>
                    <th>Tanggal Bayar</th>
                    <th>Jumlah Dibayar</th>
                    <th>Status</th>
                    <th>Aksi</th>
                </tr>
                {% for p in daftar_pembayaran %}
                <tr>
                    <td>{{ p.sewa.penyewa.nama }}</td>
                    <td>Kamar {{ p.sewa.kamar.nomor_kamar }}</td>
                    <td>{{ p.tanggal_bayar }}</td>
                    <td>Rp{{ "{:,}".format(p.jumlah) }}</td>
                    <td><strong>{{ "Lunas" if p.cek_lunas() else "Belum Lunas" }}</strong></td>
                    <td class="aksi">
                        <form action="/pembayaran/hapus/{{ p.id_pembayaran }}" method="POST"
                              onsubmit="return confirm('Yakin hapus data pembayaran ini?')">
                            <button type="submit" class="btn-merah">Hapus</button>
                        </form>
                    </td>
                </tr>
                {% else %}
                <tr><td colspan="6">Belum ada data pembayaran.</td></tr>
                {% endfor %}
            </table>
        </div>

        <div class="box">
            <h2>Pengakhiran Sewa</h2>
            <table>
                <tr>
                    <th>Penyewa</th>
                    <th>Kamar</th>
                    <th>Mulai & Durasi</th>
                    <th>Total Biaya</th>
                    <th>Status Sewa</th>
                    <th>Aksi</th>
                </tr>
                {% for s in daftar_sewa %}
                <tr>
                    <td>{{ s.penyewa.nama }}</td>
                    <td>Kamar {{ s.kamar.nomor_kamar }}</td>
                    <td>{{ s.tanggal_mulai }} ({{ s.durasi_bulan }} bln)</td>
                    <td>Rp{{ "{:,}".format(s.hitung_total()) }}</td>
                    <td>{{ "Aktif" if s.aktif else "Selesai" }}</td>
                    <td class="aksi">
                        {% if s.aktif %}
                        <form action="/checkout/{{ s.id_sewa }}" method="POST">
                            <button type="submit" class="btn-merah">Akhiri Sewa</button>
                        </form>
                        {% else %}
                        <form action="/sewa/hapus/{{ s.id_sewa }}" method="POST"
                              onsubmit="return confirm('Yakin hapus data sewa ini beserta pembayarannya?')">
                            <button type="submit" class="btn-merah">Hapus</button>
                        </form>
                        {% endif %}
                    </td>
                </tr>
                {% else %}
                <tr><td colspan="6">Belum ada transaksi sewa.</td></tr>
                {% endfor %}
            </table>
        </div>

</body>
</html>

- folder static

1. style.css:
   body { font-family: Arial, sans-serif; max-width: 850px; margin: 20px auto; padding: 0 15px; color: #333; }
   h1, h2 { color: #2c3e50; }
   .box { border: 1px solid #ccc; padding: 15px; border-radius: 6px; margin-bottom: 20px; background: #fafafa; }
   .alert { padding: 12px; background: #e8f4fd; border-left: 5px solid #2980b9; margin-bottom: 20px; font-weight: bold; }
   table { width: 100%; border-collapse: collapse; margin-top: 10px; background: white; }
   th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
   th { background: #2c3e50; color: white; }
   input, select, button { padding: 8px; margin: 5px 0; width: 100%; box-sizing: border-box; }
   button { background: #2980b9; color: white; border: none; border-radius: 4px; cursor: pointer; }
   button:hover { background: #1f6391; }
   .btn-merah { background: #c0392b; }
   .tersedia { color: green; font-weight: bold; }
   .disewa { color: red; font-weight: bold; }
