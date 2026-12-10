import os
import secrets
from threading import Lock
from typing import Optional
from flask import (
    Flask,
    current_app,
    flash,
    get_flashed_messages,
    render_template,
    request,
    redirect,
    url_for,
)
from kamar import JENIS_KAMAR
import database
from database import KamarRepo, PenyewaRepo, SewaRepo, PembayaranRepo
from repositories import RepositoryBundle
from services import AturanBisnisError, buat_services


BATAS_RIWAYAT = 25
_DATABASE_INIT_LOCK = Lock()


def _repositories() -> RepositoryBundle:
    return current_app.extensions["kos_repositories"]


def _services():
    return current_app.extensions["kos_services"]


def _beri_pesan(pesan: str) -> None:
    flash(pesan)


def create_app(repositories: Optional[RepositoryBundle] = None) -> Flask:
    application = Flask(__name__)
    application.config["SECRET_KEY"] = os.environ.get(
        "FLASK_SECRET_KEY", secrets.token_hex(32)
    )

    perlu_inisialisasi_database = repositories is None
    if repositories is None:
        repositories = RepositoryBundle(
            KamarRepo(),
            PenyewaRepo(),
            SewaRepo(),
            PembayaranRepo(),
        )

    application.extensions["kos_repositories"] = repositories
    application.extensions["kos_services"] = buat_services(repositories)
    application.extensions["kos_database_needs_init"] = perlu_inisialisasi_database

    @application.before_request
    def _inisialisasi_database_jika_diperlukan():
        if not application.extensions["kos_database_needs_init"]:
            return
        with _DATABASE_INIT_LOCK:
            if application.extensions["kos_database_needs_init"]:
                database.buat_tabel()
                application.extensions["kos_database_needs_init"] = False

    application.add_url_rule("/", "index", index)
    application.add_url_rule("/kamar", "tambah_kamar", tambah_kamar, methods=["POST"])
    application.add_url_rule(
        "/kamar/edit/<nomor_kamar>",
        "edit_kamar",
        edit_kamar,
        methods=["GET", "POST"],
    )
    application.add_url_rule(
        "/kamar/hapus/<nomor_kamar>",
        "hapus_kamar",
        hapus_kamar,
        methods=["POST"],
    )
    application.add_url_rule("/penyewa", "input_penyewa", input_penyewa, methods=["POST"])
    application.add_url_rule(
        "/penyewa/edit/<id_penyewa>",
        "edit_penyewa",
        edit_penyewa,
        methods=["GET", "POST"],
    )
    application.add_url_rule(
        "/penyewa/hapus/<id_penyewa>",
        "hapus_penyewa",
        hapus_penyewa,
        methods=["POST"],
    )
    application.add_url_rule("/sewa", "sewa_kamar", sewa_kamar, methods=["POST"])
    application.add_url_rule(
        "/checkout/<int:id_sewa>", "checkout", checkout, methods=["POST"]
    )
    application.add_url_rule(
        "/sewa/hapus/<int:id_sewa>", "hapus_sewa", hapus_sewa, methods=["POST"]
    )
    application.add_url_rule("/bayar", "bayar_sewa", bayar_sewa, methods=["POST"])
    application.add_url_rule(
        "/pembayaran/hapus/<int:id_pembayaran>",
        "hapus_pembayaran",
        hapus_pembayaran,
        methods=["POST"],
    )
    return application


def _siapkan_paginasi(total, halaman_diminta):
    total_halaman = max(1, (total + BATAS_RIWAYAT - 1) // BATAS_RIWAYAT)
    halaman = min(max(halaman_diminta, 1), total_halaman)
    return halaman, total_halaman

def index():
    pesan = next(iter(get_flashed_messages()), "")
    repositories = _repositories()
    total_sewa = repositories.sewa.jumlah()
    total_pembayaran = repositories.pembayaran.jumlah()
    halaman_sewa, total_halaman_sewa = _siapkan_paginasi(
        total_sewa, request.args.get("sewa_page", 1, type=int)
    )
    halaman_pembayaran, total_halaman_pembayaran = _siapkan_paginasi(
        total_pembayaran, request.args.get("pembayaran_page", 1, type=int)
    )

    return render_template(
        "index.html",
        daftar_tipe=list(JENIS_KAMAR),  
        daftar_kamar=repositories.kamar.ambil_semua(),
        daftar_penyewa=repositories.penyewa.ambil_semua(),
        daftar_sewa=repositories.sewa.ambil_halaman(BATAS_RIWAYAT, (halaman_sewa - 1) * BATAS_RIWAYAT),
        daftar_sewa_aktif=repositories.sewa.ambil_aktif(),
        daftar_pembayaran=repositories.pembayaran.ambil_halaman(BATAS_RIWAYAT, (halaman_pembayaran - 1) * BATAS_RIWAYAT),
        halaman_sewa=halaman_sewa,
        total_halaman_sewa=total_halaman_sewa,
        halaman_pembayaran=halaman_pembayaran,
        total_halaman_pembayaran=total_halaman_pembayaran,
        pesan=pesan
    )

def tambah_kamar():
    try:
        kamar = _services().kamar.tambah(
            request.form.get("nomor_kamar", ""),
            request.form.get("tipe", ""),
            request.form.get("harga_per_bulan", ""),
        )
    except AturanBisnisError as e:
        _beri_pesan(str(e))
    else:
        _beri_pesan(f"Kamar {kamar.nomor_kamar} berhasil ditambahkan.")
    return redirect(url_for("index"))

def edit_kamar(nomor_kamar):
    repositories = _repositories()
    if request.method == "POST":
        try:
            kamar = _services().kamar.ubah(
                nomor_kamar,
                request.form.get("tipe", ""),
                request.form.get("harga_per_bulan", ""),
            )
            _beri_pesan(f"Data Kamar {nomor_kamar} berhasil diubah.")
        except ValueError as e:
            _beri_pesan(str(e))
        return redirect(url_for("index"))

    kamar = repositories.kamar.cari(nomor_kamar)
    if kamar is None:
        _beri_pesan(f"Kamar dengan nomor '{nomor_kamar}' tidak ditemukan.")
        return redirect(url_for("index"))
    return render_template("edit_kamar.html", kamar=kamar, daftar_tipe=list(JENIS_KAMAR))

def hapus_kamar(nomor_kamar):
    try:
        _services().kamar.hapus(nomor_kamar)
        _beri_pesan(f"Kamar {nomor_kamar} berhasil dihapus.")
    except AturanBisnisError as e:
        _beri_pesan(str(e))
    return redirect(url_for("index"))

def input_penyewa():
    id_penyewa = request.form.get("id_penyewa", "")
    nama = request.form.get("nama", "")
    no_telepon = request.form.get("no_telepon", "")

    try:
        penyewa = _services().penyewa.tambah(id_penyewa, nama, no_telepon)
    except AturanBisnisError as e:
        _beri_pesan(str(e))
    else:
        _beri_pesan(f"Data penyewa tersimpan ({penyewa.info()})")
    return redirect(url_for("index"))

def edit_penyewa(id_penyewa):
    repositories = _repositories()
    if request.method == "POST":
        try:
            penyewa = _services().penyewa.ubah(
                id_penyewa,
                request.form.get("nama", ""),
                request.form.get("no_telepon", ""),
            )
        except ValueError as e:
            _beri_pesan(str(e))
            return redirect(url_for("index"))
        _beri_pesan(f"Data penyewa berhasil diubah ({penyewa.info()})")
        return redirect(url_for("index"))

    penyewa = repositories.penyewa.cari(id_penyewa)
    if penyewa is None:
        _beri_pesan(f"Penyewa dengan ID '{id_penyewa}' tidak ditemukan.")
        return redirect(url_for("index"))
    return render_template("edit_penyewa.html", penyewa=penyewa)

def hapus_penyewa(id_penyewa):
    try:
        penyewa = _services().penyewa.hapus(id_penyewa)
        _beri_pesan(f"Data penyewa {penyewa.nama} berhasil dihapus.")
    except AturanBisnisError as e:
        _beri_pesan(str(e))
    return redirect(url_for("index"))

def sewa_kamar():
    try:
        sewa = _services().sewa.buat(
            request.form.get("id_penyewa", ""),
            request.form.get("nomor_kamar", ""),
            request.form.get("tanggal_mulai", ""),
            request.form.get("durasi_bulan", ""),
        )
    except AturanBisnisError as e:
        _beri_pesan(str(e))
    else:
        _beri_pesan(
            f"{sewa.penyewa.nama} berhasil menyewa Kamar "
            f"{sewa.kamar.nomor_kamar}. Total: Rp{sewa.hitung_total():,}"
        )
    return redirect(url_for("index"))

def checkout(id_sewa):
    try:
        sewa = _services().sewa.checkout(id_sewa)
        _beri_pesan(
            f"Sewa selesai, Kamar {sewa.kamar.nomor_kamar} kembali tersedia."
        )
    except AturanBisnisError as e:
        _beri_pesan(str(e))
    return redirect(url_for("index"))

def hapus_sewa(id_sewa):
    try:
        _services().sewa.hapus(id_sewa)
        _beri_pesan("Data sewa beserta pembayarannya berhasil dihapus.")
    except AturanBisnisError as e:
        _beri_pesan(str(e))
    return redirect(url_for("index"))

def bayar_sewa():
    try:
        pembayaran, lunas = _services().pembayaran.catat(
            request.form.get("id_sewa", ""),
            request.form.get("jumlah", ""),
            request.form.get("tanggal_bayar", ""),
        )
    except AturanBisnisError as e:
        _beri_pesan(str(e))
    else:
        status = "Lunas" if lunas else "Belum Lunas"
        _beri_pesan(
            f"Pembayaran {pembayaran.sewa.penyewa.nama} sebesar "
            f"Rp{pembayaran.jumlah:,} dicatat ({status})."
        )
    return redirect(url_for("index"))

def hapus_pembayaran(id_pembayaran):
    try:
        _services().pembayaran.hapus(id_pembayaran)
        _beri_pesan("Data pembayaran berhasil dihapus.")
    except AturanBisnisError as e:
        _beri_pesan(str(e))
    return redirect(url_for("index"))


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)