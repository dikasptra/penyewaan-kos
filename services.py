from dataclasses import dataclass
from datetime import date
import re

from kamar import Kamar, buat_kamar
from pembayaran import Pembayaran
from penyewa import Penyewa
from repositories import (
    KamarRepository,
    PenyewaRepository,
    RepositoryBundle,
)
from sewa import Sewa


class AturanBisnisError(ValueError):
    pass


def _angka_positif(nilai: str, pesan: str) -> int:
    try:
        hasil = int(nilai)
    except (TypeError, ValueError):
        raise AturanBisnisError(pesan)
    if hasil <= 0:
        raise AturanBisnisError(pesan)
    return hasil


def _validasi_tanggal(tanggal: str, label: str) -> None:
    try:
        parsed = date.fromisoformat(tanggal)
    except (TypeError, ValueError):
        raise AturanBisnisError(
            f"{label} harus berupa tanggal valid dengan format YYYY-MM-DD."
        )
    if parsed.isoformat() != tanggal:
        raise AturanBisnisError(
            f"{label} harus berupa tanggal valid dengan format YYYY-MM-DD."
        )


class KamarService:
    def __init__(self, repositori: KamarRepository):
        self._repositori = repositori

    def tambah(self, nomor_kamar: str, tipe: str, harga: str) -> Kamar:
        if re.fullmatch(r"[0-9]+", nomor_kamar) is None:
            raise AturanBisnisError("Nomor kamar harus berupa angka.")
        harga_per_bulan = _angka_positif(
            harga, "Harga kamar harus berupa angka bulat lebih dari 0."
        )
        try:
            kamar = buat_kamar(tipe, nomor_kamar, harga_per_bulan)
        except ValueError as exc:
            raise AturanBisnisError(str(exc)) from exc
        if not self._repositori.simpan(kamar):
            raise AturanBisnisError(f"Nomor kamar {nomor_kamar} sudah ada.")
        return kamar

    def ubah(self, nomor_kamar: str, tipe: str, harga: str) -> Kamar:
        kamar_lama = self._repositori.cari(nomor_kamar)
        if kamar_lama is None:
            raise AturanBisnisError(
                f"Kamar dengan nomor '{nomor_kamar}' tidak ditemukan."
            )
        harga_per_bulan = _angka_positif(
            harga, "Harga kamar harus berupa angka bulat lebih dari 0."
        )
        try:
            kamar_baru = buat_kamar(
                tipe, nomor_kamar, harga_per_bulan, kamar_lama.status
            )
        except ValueError as exc:
            raise AturanBisnisError(str(exc)) from exc
        self._repositori.ubah(kamar_baru)
        return kamar_baru

    def hapus(self, nomor_kamar: str) -> None:
        if self._repositori.punya_sewa(nomor_kamar):
            raise AturanBisnisError(
                f"Kamar {nomor_kamar} tidak bisa dihapus karena sudah punya data sewa. "
                "Hapus data sewanya dulu."
            )
        if not self._repositori.hapus(nomor_kamar):
            if self._repositori.punya_sewa(nomor_kamar):
                raise AturanBisnisError(
                    f"Kamar {nomor_kamar} tidak bisa dihapus karena sudah punya data sewa. "
                    "Hapus data sewanya dulu."
                )
            raise AturanBisnisError(
                f"Kamar dengan nomor '{nomor_kamar}' tidak ditemukan."
            )


class PenyewaService:
    def __init__(self, repositori: PenyewaRepository):
        self._repositori = repositori

    def tambah(self, id_penyewa: str, nama: str, no_telepon: str) -> Penyewa:
        try:
            penyewa = Penyewa(id_penyewa, nama, no_telepon)
        except ValueError as exc:
            raise AturanBisnisError(str(exc)) from exc
        if not self._repositori.simpan(penyewa):
            raise AturanBisnisError(
                f"ID penyewa {penyewa.id_penyewa} sudah dipakai."
            )
        return penyewa

    def ubah(self, id_penyewa: str, nama: str, no_telepon: str) -> Penyewa:
        id_penyewa = Penyewa.normalisasi_id(id_penyewa)
        penyewa = self._repositori.cari(id_penyewa)
        if penyewa is None:
            raise AturanBisnisError(
                f"Penyewa dengan ID '{id_penyewa}' tidak ditemukan."
            )
        try:
            penyewa.ubah_data(nama, no_telepon)
        except ValueError as exc:
            raise AturanBisnisError(str(exc)) from exc
        self._repositori.ubah(penyewa)
        return penyewa

    def hapus(self, id_penyewa: str) -> Penyewa:
        penyewa = self._repositori.cari(id_penyewa)
        if penyewa is None:
            raise AturanBisnisError(
                f"Penyewa dengan ID '{id_penyewa}' tidak ditemukan."
            )
        if self._repositori.punya_sewa(id_penyewa):
            raise AturanBisnisError(
                f"{penyewa.nama} tidak bisa dihapus karena masih punya data sewa. "
                "Hapus data sewanya dulu."
            )
        if not self._repositori.hapus(id_penyewa):
            if self._repositori.punya_sewa(id_penyewa):
                raise AturanBisnisError(
                    f"{penyewa.nama} tidak bisa dihapus karena masih punya data sewa. "
                    "Hapus data sewanya dulu."
                )
            raise AturanBisnisError(
                f"Penyewa dengan ID '{id_penyewa}' tidak ditemukan."
            )
        return penyewa


class SewaService:
    def __init__(self, repositori: RepositoryBundle):
        self._kamar = repositori.kamar
        self._penyewa = repositori.penyewa
        self._sewa = repositori.sewa
        self._pembayaran = repositori.pembayaran

    def _penyewa_sedang_menyewa(self, id_penyewa: str) -> bool:
        return any(
            sewa.penyewa.id_penyewa.casefold() == id_penyewa.casefold()
            for sewa in self._sewa.ambil_aktif()
        )

    def buat(
        self,
        id_penyewa: str,
        nomor_kamar: str,
        tanggal_mulai: str,
        durasi_bulan: str,
    ) -> Sewa:
        _validasi_tanggal(tanggal_mulai, "Tanggal mulai")
        try:
            durasi = int(durasi_bulan)
        except (TypeError, ValueError):
            raise AturanBisnisError(
                "Durasi sewa harus berupa angka bulat lebih dari 0."
            )
        if durasi <= 0:
            raise AturanBisnisError("Durasi sewa harus lebih dari 0 bulan.")

        penyewa = self._penyewa.cari(id_penyewa)
        if penyewa is None:
            raise AturanBisnisError(
                f"Penyewa dengan ID '{id_penyewa}' tidak ditemukan."
            )
        if self._penyewa_sedang_menyewa(penyewa.id_penyewa):
            raise AturanBisnisError(
                f"{penyewa.nama} sudah memiliki sewa yang masih aktif."
            )
        kamar = self._kamar.cari(nomor_kamar)
        if kamar is None:
            raise AturanBisnisError(
                f"Kamar dengan nomor '{nomor_kamar}' tidak ditemukan."
            )

        try:
            sewa = Sewa(penyewa, kamar, tanggal_mulai, durasi)
        except ValueError as exc:
            raise AturanBisnisError(str(exc)) from exc
        if not sewa.proses_sewa():
            raise AturanBisnisError(f"Maaf, Kamar {nomor_kamar} tidak tersedia.")
        if not self._sewa.simpan(sewa):
            if self._penyewa_sedang_menyewa(penyewa.id_penyewa):
                raise AturanBisnisError(
                    f"{penyewa.nama} sudah memiliki sewa yang masih aktif."
                )
            raise AturanBisnisError(
                f"Maaf, Kamar {nomor_kamar} baru saja disewa. Muat ulang halaman."
            )
        return sewa

    def checkout(self, id_sewa: int) -> Sewa:
        sewa = self._sewa.cari(id_sewa)
        if sewa is None:
            raise AturanBisnisError("Data sewa tidak ditemukan.")
        if not sewa.aktif:
            raise AturanBisnisError("Sewa ini sudah selesai.")
        sewa.proses_pengakhiran()
        if not self._sewa.akhiri(sewa):
            raise AturanBisnisError(
                "Sewa baru saja diakhiri. Muat ulang halaman."
            )
        return sewa

    def hapus(self, id_sewa: int) -> None:
        sewa = self._sewa.cari(id_sewa)
        if sewa is None:
            raise AturanBisnisError("Data sewa tidak ditemukan.")
        if sewa.aktif:
            raise AturanBisnisError(
                "Sewa yang masih aktif tidak bisa dihapus. "
                "Akhiri sewa terlebih dahulu."
            )
        if self._pembayaran.total_untuk_sewa(id_sewa) > 0:
            raise AturanBisnisError(
                "Data sewa tidak bisa dihapus karena memiliki riwayat pembayaran."
            )
        if not self._sewa.hapus(id_sewa):
            if self._pembayaran.total_untuk_sewa(id_sewa) > 0:
                raise AturanBisnisError(
                    "Data sewa tidak bisa dihapus karena memiliki riwayat pembayaran."
                )
            raise AturanBisnisError(
                "Sewa baru saja berubah dan tidak dapat dihapus. Muat ulang halaman."
            )


class PembayaranService:
    def __init__(self, repositori: RepositoryBundle):
        self._repositori = repositori

    def catat(
        self, id_sewa: str, jumlah: str, tanggal_bayar: str
    ) -> tuple[Pembayaran, bool]:
        try:
            id_sewa_int = int(id_sewa)
            jumlah_int = int(jumlah)
        except (TypeError, ValueError):
            raise AturanBisnisError(
                "ID sewa dan jumlah pembayaran harus berupa angka yang valid."
            )
        _validasi_tanggal(tanggal_bayar, "Tanggal pembayaran")

        sewa = self._repositori.sewa.cari(id_sewa_int)
        if sewa is None:
            raise AturanBisnisError("Data sewa tidak ditemukan.")
        if not sewa.aktif:
            raise AturanBisnisError(
                "Pembayaran hanya dapat dicatat untuk sewa yang masih aktif."
            )
        if jumlah_int <= 0:
            raise AturanBisnisError("Jumlah pembayaran harus lebih dari 0.")

        sisa_tagihan = sewa.hitung_total() - self._repositori.pembayaran.total_untuk_sewa(
            id_sewa_int
        )
        if sisa_tagihan <= 0:
            raise AturanBisnisError("Tagihan sewa ini sudah lunas.")
        if jumlah_int > sisa_tagihan:
            raise AturanBisnisError(
                f"Jumlah pembayaran melebihi sisa tagihan Rp{sisa_tagihan:,}."
            )

        try:
            pembayaran = Pembayaran(sewa, jumlah_int, tanggal_bayar)
        except ValueError as exc:
            raise AturanBisnisError(str(exc)) from exc
        total_dibayar = self._repositori.pembayaran.simpan_jika_tagihan_cukup(
            pembayaran
        )
        if total_dibayar is None:
            raise AturanBisnisError(
                "Tagihan berubah atau sewa sudah tidak aktif. Muat ulang halaman."
            )
        return pembayaran, pembayaran.cek_lunas(total_dibayar)

    def hapus(self, id_pembayaran: int) -> None:
        raise AturanBisnisError(
            "Riwayat pembayaran tidak dapat dihapus agar bukti transaksi tetap utuh."
        )


@dataclass(frozen=True)
class ServiceBundle:
    kamar: KamarService
    penyewa: PenyewaService
    sewa: SewaService
    pembayaran: PembayaranService


def buat_services(repositori: RepositoryBundle) -> ServiceBundle:
    return ServiceBundle(
        kamar=KamarService(repositori.kamar),
        penyewa=PenyewaService(repositori.penyewa),
        sewa=SewaService(repositori),
        pembayaran=PembayaranService(repositori),
    )
