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


def _beri_pesan(pesan: str, kategori: str = "success") -> None:
    flash(pesan, kategori)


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
    application.add_url_rule("/kamar", "kamar_page", kamar_page, methods=["GET"])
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
    application.add_url_rule(
        "/penyewa", "penyewa_page", penyewa_page, methods=["GET"]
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
    application.add_url_rule("/sewa", "sewa_page", sewa_page, methods=["GET"])
    application.add_url_rule("/sewa", "sewa_kamar", sewa_kamar, methods=["POST"])
    application.add_url_rule(
        "/checkout/<int:id_sewa>", "checkout", checkout, methods=["POST"]
    )
    application.add_url_rule(
        "/sewa/hapus/<int:id_sewa>", "hapus_sewa", hapus_sewa, methods=["POST"]
    )
    application.add_url_rule(
        "/pembayaran",
        "pembayaran_page",
        pembayaran_page,
        methods=["GET"],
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


def _kelompokkan_riwayat_pembayaran(daftar_grup_pembayaran):
    kelompok = []
    for pembayaran_sewa in daftar_grup_pembayaran:
        pembayaran_sewa.sort(key=lambda pembayaran: pembayaran.id_pembayaran)
        total_dibayar = sum(pembayaran.jumlah for pembayaran in pembayaran_sewa)
        sewa = pembayaran_sewa[0].sewa
        nomor_angsuran = {
            pembayaran.id_pembayaran: nomor
            for nomor, pembayaran in enumerate(pembayaran_sewa, start=1)
        }
        kelompok.append(
            {
                "id_sewa": sewa.id_sewa,
                "sewa": sewa,
                "total_tagihan": sewa.hitung_total(),
                "total_dibayar": total_dibayar,
                "sisa_tagihan": max(0, sewa.hitung_total() - total_dibayar),
                "lunas": total_dibayar >= sewa.hitung_total(),
                "jumlah_angsuran": len(pembayaran_sewa),
                "pembayaran_terbaru": pembayaran_sewa[-1],
                "rincian": [
                    {
                        "pembayaran": pembayaran,
                        "nomor_angsuran": nomor_angsuran[
                            pembayaran.id_pembayaran
                        ],
                    }
                    for pembayaran in reversed(pembayaran_sewa)
                ],
            }
        )
    return kelompok


def _konteks_pesan():
    kategori, pesan = next(
        iter(get_flashed_messages(with_categories=True)), ("", "")
    )
    return {"pesan": pesan, "jenis_pesan": kategori}


def index():
    repositories = _repositories()
    daftar_kamar = repositories.kamar.ambil_semua()
    daftar_penyewa = repositories.penyewa.ambil_semua()
    daftar_sewa_aktif = repositories.sewa.ambil_aktif()
    return render_template(
        "index.html",
        jumlah_kamar=len(daftar_kamar),
        kamar_tersedia=sum(kamar.tersedia() for kamar in daftar_kamar),
        jumlah_penyewa=len(daftar_penyewa),
        jumlah_sewa_aktif=len(daftar_sewa_aktif),
        jumlah_riwayat_pembayaran=repositories.pembayaran.jumlah(),
        **_konteks_pesan(),
    )


def kamar_page():
    return render_template(
        "kamar.html",
        daftar_tipe=list(JENIS_KAMAR),
        daftar_kamar=_repositories().kamar.ambil_semua(),
        **_konteks_pesan(),
    )


def penyewa_page():
    return render_template(
        "penyewa.html",
        daftar_penyewa=_repositories().penyewa.ambil_semua(),
        **_konteks_pesan(),
    )


def sewa_page():
    repositories = _repositories()
    jumlah_sewa = repositories.sewa.jumlah()
    halaman, total_halaman = _siapkan_paginasi(
        jumlah_sewa, request.args.get("page", 1, type=int)
    )
    daftar_kamar = repositories.kamar.ambil_semua()
    daftar_penyewa = repositories.penyewa.ambil_semua()
    id_penyewa_aktif = {
        sewa.penyewa.id_penyewa.casefold()
        for sewa in repositories.sewa.ambil_aktif()
    }
    daftar_sewa = repositories.sewa.ambil_halaman(
        BATAS_RIWAYAT, (halaman - 1) * BATAS_RIWAYAT
    )
    return render_template(
        "sewa.html",
        daftar_penyewa=daftar_penyewa,
        daftar_penyewa_bisa_sewa=[
            penyewa
            for penyewa in daftar_penyewa
            if penyewa.id_penyewa.casefold() not in id_penyewa_aktif
        ],
        kamar_kosong=[
            kamar for kamar in daftar_kamar if kamar.status == "tersedia"
        ],
        daftar_sewa=daftar_sewa,
        total_pembayaran_per_sewa={
            sewa.id_sewa: repositories.pembayaran.total_untuk_sewa(sewa.id_sewa)
            for sewa in daftar_sewa
        },
        halaman=halaman,
        total_halaman=total_halaman,
        **_konteks_pesan(),
    )


def pembayaran_page():
    repositories = _repositories()
    jumlah_grup = repositories.pembayaran.jumlah_grup()
    halaman, total_halaman = _siapkan_paginasi(
        jumlah_grup, request.args.get("page", 1, type=int)
    )
    awal = (halaman - 1) * BATAS_RIWAYAT
    riwayat_pembayaran = _kelompokkan_riwayat_pembayaran(
        repositories.pembayaran.ambil_grup_halaman(BATAS_RIWAYAT, awal)
    )
    daftar_sewa_aktif = repositories.sewa.ambil_aktif()
    sisa_tagihan = {
        sewa.id_sewa: sewa.hitung_total()
        - repositories.pembayaran.total_untuk_sewa(sewa.id_sewa)
        for sewa in daftar_sewa_aktif
    }
    return render_template(
        "pembayaran.html",
        ada_sewa_aktif=bool(daftar_sewa_aktif),
        daftar_sewa_aktif=[
            sewa for sewa in daftar_sewa_aktif if sisa_tagihan[sewa.id_sewa] > 0
        ],
        sisa_tagihan=sisa_tagihan,
        daftar_pembayaran=riwayat_pembayaran[awal : awal + BATAS_RIWAYAT],
        halaman=halaman,
        total_halaman=total_halaman,
        **_konteks_pesan(),
    )


def tambah_kamar():
    try:
        kamar = _services().kamar.tambah(
            request.form.get("nomor_kamar", ""),
            request.form.get("tipe", ""),
            request.form.get("harga_per_bulan", ""),
        )
    except AturanBisnisError as e:
        _beri_pesan(str(e), "error")
    else:
        _beri_pesan(f"Kamar {kamar.nomor_kamar} berhasil ditambahkan.")
    return redirect(url_for("kamar_page"))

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
            _beri_pesan(str(e), "error")
        return redirect(url_for("kamar_page"))

    kamar = repositories.kamar.cari(nomor_kamar)
    if kamar is None:
        _beri_pesan(f"Kamar dengan nomor '{nomor_kamar}' tidak ditemukan.", "error")
        return redirect(url_for("kamar_page"))
    return render_template(
        "edit_kamar.html", kamar=kamar, daftar_tipe=list(JENIS_KAMAR)
    )

def hapus_kamar(nomor_kamar):
    try:
        _services().kamar.hapus(nomor_kamar)
        _beri_pesan(f"Kamar {nomor_kamar} berhasil dihapus.")
    except AturanBisnisError as e:
        _beri_pesan(str(e), "error")
    return redirect(url_for("kamar_page"))

def input_penyewa():
    id_penyewa = request.form.get("id_penyewa", "")
    nama = request.form.get("nama", "")
    no_telepon = request.form.get("no_telepon", "")

    try:
        penyewa = _services().penyewa.tambah(id_penyewa, nama, no_telepon)
    except AturanBisnisError as e:
        _beri_pesan(str(e), "error")
    else:
        _beri_pesan(f"Data penyewa tersimpan ({penyewa.info()})")
    return redirect(url_for("penyewa_page"))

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
            _beri_pesan(str(e), "error")
            return redirect(url_for("penyewa_page"))
        _beri_pesan(f"Data penyewa berhasil diubah ({penyewa.info()})")
        return redirect(url_for("penyewa_page"))

    penyewa = repositories.penyewa.cari(id_penyewa)
    if penyewa is None:
        _beri_pesan(f"Penyewa dengan ID '{id_penyewa}' tidak ditemukan.", "error")
        return redirect(url_for("penyewa_page"))
    return render_template("edit_penyewa.html", penyewa=penyewa)

def hapus_penyewa(id_penyewa):
    try:
        penyewa = _services().penyewa.hapus(id_penyewa)
        _beri_pesan(f"Data penyewa {penyewa.nama} berhasil dihapus.")
    except AturanBisnisError as e:
        _beri_pesan(str(e), "error")
    return redirect(url_for("penyewa_page"))

def sewa_kamar():
    try:
        sewa = _services().sewa.buat(
            request.form.get("id_penyewa", ""),
            request.form.get("nomor_kamar", ""),
            request.form.get("tanggal_mulai", ""),
            request.form.get("durasi_bulan", ""),
        )
    except AturanBisnisError as e:
        _beri_pesan(str(e), "error")
    else:
        _beri_pesan(
            f"{sewa.penyewa.nama} berhasil menyewa Kamar "
            f"{sewa.kamar.nomor_kamar}. Total: Rp{sewa.hitung_total():,}"
        )
    return redirect(url_for("sewa_page"))

def checkout(id_sewa):
    try:
        sewa = _services().sewa.checkout(id_sewa)
        _beri_pesan(
            f"Sewa selesai, Kamar {sewa.kamar.nomor_kamar} kembali tersedia."
        )
    except AturanBisnisError as e:
        _beri_pesan(str(e), "error")
    return redirect(url_for("sewa_page"))

def hapus_sewa(id_sewa):
    try:
        _services().sewa.hapus(id_sewa)
        _beri_pesan("Data sewa berhasil dihapus.")
    except AturanBisnisError as e:
        _beri_pesan(str(e), "error")
    return redirect(url_for("sewa_page"))

def bayar_sewa():
    try:
        pembayaran, lunas = _services().pembayaran.catat(
            request.form.get("id_sewa", ""),
            request.form.get("jumlah", ""),
            request.form.get("tanggal_bayar", ""),
        )
    except AturanBisnisError as e:
        _beri_pesan(str(e), "error")
    else:
        status = "Lunas" if lunas else "Belum Lunas"
        _beri_pesan(
            f"Pembayaran {pembayaran.sewa.penyewa.nama} sebesar "
            f"Rp{pembayaran.jumlah:,} dicatat ({status})."
        )
    return redirect(url_for("pembayaran_page"))

def hapus_pembayaran(id_pembayaran):
    try:
        _services().pembayaran.hapus(id_pembayaran)
        _beri_pesan("Data pembayaran berhasil dihapus.")
    except AturanBisnisError as e:
        _beri_pesan(str(e), "error")
    return redirect(url_for("pembayaran_page"))


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)