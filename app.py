from flask import Flask, render_template, request, redirect, url_for
from kamar import buat_kamar, JENIS_KAMAR
from penyewa import Penyewa
from sewa import Sewa
from pembayaran import Pembayaran
import database
from database import KamarRepo, PenyewaRepo, SewaRepo, PembayaranRepo

app = Flask(__name__)

database.buat_tabel()
pesan_hasil = ""

# [SOLID-DIP] Dependency Inversion: route di bawah memakai repo_kamar, repo_sewa, dst.
# lewat method umumnya (ambil_semua, cari, simpan, ...), TANPA tahu itu SQLite.
# Inilah SATU-SATUNYA tempat yang memilih kelas konkret. Ingin ganti sumber data
# (mis. MySQL)? Cukup ganti 4 baris ini, route tidak perlu diubah.
repo_kamar = KamarRepo()
repo_penyewa = PenyewaRepo()
repo_sewa = SewaRepo()
repo_pembayaran = PembayaranRepo()

@app.route("/")
def index():
    global pesan_hasil
    pesan = pesan_hasil
    pesan_hasil = ""
    daftar_sewa = repo_sewa.ambil_semua()
    return render_template(
        "index.html",
        daftar_tipe=list(JENIS_KAMAR),  
        daftar_kamar=repo_kamar.ambil_semua(),
        daftar_penyewa=repo_penyewa.ambil_semua(),
        daftar_sewa=daftar_sewa,
        daftar_sewa_aktif=[sewa for sewa in daftar_sewa if sewa.aktif],
        daftar_pembayaran=repo_pembayaran.ambil_semua(),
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
        kamar_baru = buat_kamar(tipe, nomor_kamar, harga)
    except ValueError as e:
        pesan_hasil = str(e)
        return redirect(url_for("index"))

    if repo_kamar.simpan(kamar_baru):
        pesan_hasil = f"Kamar {nomor_kamar} berhasil ditambahkan."
    else:
        pesan_hasil = f"Nomor kamar {nomor_kamar} sudah ada."
    return redirect(url_for("index"))

@app.route("/kamar/edit/<nomor_kamar>", methods=["GET", "POST"])
def edit_kamar(nomor_kamar):
    global pesan_hasil
    kamar = repo_kamar.cari(nomor_kamar)

    if not kamar:
        pesan_hasil = f"Kamar dengan nomor '{nomor_kamar}' tidak ditemukan."
        return redirect(url_for("index"))

    if request.method == "POST":
        try:
            harga = int(request.form["harga_per_bulan"])
            kamar_baru = buat_kamar(request.form["tipe"], nomor_kamar, harga, kamar.status)
            repo_kamar.ubah(kamar_baru)
            pesan_hasil = f"Data Kamar {nomor_kamar} berhasil diubah."
        except ValueError as e:
            pesan_hasil = str(e)
        return redirect(url_for("index"))
        return render_template("edit_kamar.html", kamar=kamar, daftar_tipe=list(JENIS_KAMAR))

@app.route("/kamar/hapus/<nomor_kamar>", methods=["POST"])
def hapus_kamar(nomor_kamar):
    global pesan_hasil

    if repo_kamar.punya_sewa(nomor_kamar):
        pesan_hasil = f"Kamar {nomor_kamar} tidak bisa dihapus karena sudah punya data sewa. Hapus data sewanya dulu."
    else:
        repo_kamar.hapus(nomor_kamar)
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

    if repo_penyewa.simpan(penyewa_baru):
        pesan_hasil = f"Data penyewa tersimpan ({penyewa_baru.info()})"
    else:
        pesan_hasil = f"ID penyewa {id_penyewa} sudah dipakai."
    return redirect(url_for("index"))

@app.route("/penyewa/edit/<id_penyewa>", methods=["GET", "POST"])
def edit_penyewa(id_penyewa):
    global pesan_hasil
    penyewa = repo_penyewa.cari(id_penyewa)

    if not penyewa:
        pesan_hasil = f"Penyewa dengan ID '{id_penyewa}' tidak ditemukan."
        return redirect(url_for("index"))

    if request.method == "POST":
        penyewa.nama = request.form["nama"]
        penyewa.no_telepon = request.form["no_telepon"]
        repo_penyewa.ubah(penyewa)
        pesan_hasil = f"Data penyewa berhasil diubah ({penyewa.info()})"
        return redirect(url_for("index"))

    return render_template("edit_penyewa.html", penyewa=penyewa)

@app.route("/penyewa/hapus/<id_penyewa>", methods=["POST"])
def hapus_penyewa(id_penyewa):
    global pesan_hasil
    penyewa = repo_penyewa.cari(id_penyewa)

    if not penyewa:
        pesan_hasil = f"Penyewa dengan ID '{id_penyewa}' tidak ditemukan."
    elif repo_penyewa.punya_sewa(id_penyewa):
        pesan_hasil = f"{penyewa.nama} tidak bisa dihapus karena masih punya data sewa. Hapus data sewanya dulu."
    else:
        repo_penyewa.hapus(id_penyewa)
        pesan_hasil = f"Data penyewa {penyewa.nama} berhasil dihapus."
    return redirect(url_for("index"))

# SEWA
@app.route("/sewa", methods=["POST"])
def sewa_kamar():
    global pesan_hasil
    id_penyewa = request.form["id_penyewa"]
    nomor_kamar = request.form["nomor_kamar"]
    tanggal_mulai = request.form["tanggal_mulai"]
    # BERUBAH: route hanya mengubah teks menjadi angka (urusan HTTP).
    # Aturan "durasi harus > 0" kini dijaga oleh kelas Sewa sendiri.
    try:
        durasi_bulan = int(request.form.get("durasi_bulan", ""))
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

    # BERUBAH: baris penyewa_dipilih.sewa_kamar(...) dihapus (isinya hanya print),
    # dan pembuatan Sewa dibungkus try agar aturan di dalam Sewa tampil sebagai pesan.
    try:
        sewa_baru = Sewa(penyewa_dipilih, kamar_ditemukan, tanggal_mulai, durasi_bulan)
    except ValueError as e:
        pesan_hasil = str(e)
        return redirect(url_for("index"))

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
    sewa_dipilih = repo_sewa.cari(id_sewa)

    if not sewa_dipilih:
        pesan_hasil = "Data sewa tidak ditemukan."
    elif not sewa_dipilih.aktif:
        pesan_hasil = "Sewa ini sudah selesai."
    else:
        sewa_dipilih.penyewa.akhiri_sewa(sewa_dipilih)
        repo_kamar.ubah(sewa_dipilih.kamar)
        repo_sewa.ubah(sewa_dipilih)
        pesan_hasil = f"Sewa selesai, Kamar {sewa_dipilih.kamar.nomor_kamar} kembali tersedia."
    return redirect(url_for("index"))

@app.route("/sewa/hapus/<int:id_sewa>", methods=["POST"])
def hapus_sewa(id_sewa):
    global pesan_hasil
    sewa_dipilih = repo_sewa.cari(id_sewa)

    if not sewa_dipilih:
        pesan_hasil = "Data sewa tidak ditemukan."
    elif sewa_dipilih.aktif:
        pesan_hasil = "Sewa yang masih aktif tidak bisa dihapus. Akhiri sewa terlebih dahulu."
    else:
        repo_sewa.hapus(id_sewa)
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
    
    status = "Lunas" if pembayaran_baru.cek_lunas() else "Belum Lunas"
    pesan_hasil = f"Pembayaran {sewa_dipilih.penyewa.nama} sebesar Rp{jumlah:,} dicatat ({status})."
    return redirect(url_for("index"))

@app.route("/pembayaran/hapus/<int:id_pembayaran>", methods=["POST"])
def hapus_pembayaran(id_pembayaran):
    global pesan_hasil
    repo_pembayaran.hapus(id_pembayaran)
    pesan_hasil = "Data pembayaran berhasil dihapus."
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)