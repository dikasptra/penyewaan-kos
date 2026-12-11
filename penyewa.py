import re
import phonenumbers
from phonenumbers import PhoneNumberFormat


# SOLID: SRP
# Kelas Penyewa menyimpan identitas serta kontak, dan menyediakan operasi yang terkait dengan penyewa.
class Penyewa:
    def __init__(self, id_penyewa, nama, no_telepon):
        id_penyewa = self.normalisasi_id(id_penyewa)
        nama = nama.strip() if isinstance(nama, str) else nama
        no_telepon = self.normalisasi_no_telepon(no_telepon)
        self.validasi_id(id_penyewa)
        self.validasi_nama(nama)
        self.validasi_no_telepon(no_telepon)
        self._id_penyewa = id_penyewa
        self._nama = nama
        self._no_telepon = no_telepon

    @classmethod
    def dari_penyimpanan(cls, id_penyewa, nama, no_telepon):
        """Muat data lama tanpa mengubah identifier yang sudah tersimpan."""
        penyewa = cls.__new__(cls)
        penyewa._id_penyewa = id_penyewa
        penyewa._nama = nama
        penyewa._no_telepon = no_telepon
        return penyewa

    @property
    def id_penyewa(self):
        return self._id_penyewa

    @property
    def nama(self):
        return self._nama

    @nama.setter
    def nama(self, nama):
        self.validasi_nama(nama)
        self._nama = nama

    @property
    def no_telepon(self):
        return self._no_telepon

    @no_telepon.setter
    def no_telepon(self, no_telepon):
        self.validasi_no_telepon(no_telepon)
        self._no_telepon = no_telepon

    def ubah_data(self, nama, no_telepon):
        nama = nama.strip() if isinstance(nama, str) else nama
        no_telepon = self.normalisasi_no_telepon(no_telepon)
        self.validasi_nama(nama)
        self.validasi_no_telepon(no_telepon)
        self._nama = nama
        self._no_telepon = no_telepon

    @staticmethod
    def normalisasi_id(id_penyewa):
        return id_penyewa.strip().upper() if isinstance(id_penyewa, str) else id_penyewa

    @staticmethod
    def normalisasi_no_telepon(no_telepon):
        if not isinstance(no_telepon, str):
            return no_telepon
        try:
            nomor = phonenumbers.parse(no_telepon.strip(), None)
        except phonenumbers.NumberParseException:
            return no_telepon.strip()
        if not phonenumbers.is_valid_number(nomor):
            return no_telepon.strip()
        return phonenumbers.format_number(nomor, PhoneNumberFormat.E164)

    @staticmethod
    def validasi_nama(nama):
        if not isinstance(nama, str) or not nama.strip():
            raise ValueError("Nama wajib diisi.")
        if any(karakter.isdigit() for karakter in nama):
            raise ValueError("Nama tidak boleh mengandung angka.")

    @staticmethod
    def validasi_id(id_penyewa):
        if not isinstance(id_penyewa, str) or re.fullmatch(r"P[0-9]+", id_penyewa, re.IGNORECASE) is None:
            raise ValueError("ID penyewa harus diawali huruf P dan diikuti angka.")

    @staticmethod
    def validasi_no_telepon(no_telepon):
        if not isinstance(no_telepon, str) or not no_telepon.startswith("+"):
            raise ValueError(
                "Nomor telepon harus menggunakan tanda + dan kode negara yang valid."
            )
        try:
            nomor = phonenumbers.parse(no_telepon, None)
        except phonenumbers.NumberParseException as exc:
            raise ValueError(
                "Nomor telepon internasional tidak valid. Periksa kode negara dan nomornya."
            ) from exc
        if not phonenumbers.is_valid_number(nomor):
            raise ValueError(
                "Nomor telepon tidak sesuai dengan format nomor yang berlaku di negara tersebut."
            )

    def info(self):
        return f"ID: {self.id_penyewa} | Nama: {self.nama} | Telp: {self.no_telepon}"