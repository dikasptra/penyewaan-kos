import re


# SOLID: SRP
# Kelas Penyewa menyimpan identitas serta kontak, dan menyediakan operasi yang terkait dengan penyewa.
class Penyewa:
    def __init__(self, id_penyewa, nama, no_telepon):
        self.validasi_id(id_penyewa)
        self.validasi_nama(nama)
        self.validasi_no_telepon(no_telepon)
        self._id_penyewa = id_penyewa
        self._nama = nama
        self._no_telepon = no_telepon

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
        self.validasi_nama(nama)
        self.validasi_no_telepon(no_telepon)
        self._nama = nama
        self._no_telepon = no_telepon

    @staticmethod
    def validasi_nama(nama):
        if not isinstance(nama, str) or not nama.strip():
            raise ValueError("Nama wajib diisi.")
        if any(karakter.isdigit() for karakter in nama):
            raise ValueError("Nama tidak boleh mengandung angka.")

    @staticmethod
    def validasi_id(id_penyewa):
        if not isinstance(id_penyewa, str) or re.fullmatch(r"P[0-9]+", id_penyewa) is None:
            raise ValueError("ID penyewa harus diawali huruf P dan diikuti angka.")

    @staticmethod
    def validasi_no_telepon(no_telepon):
        if not isinstance(no_telepon, str) or re.fullmatch(r"\+62[0-9]+", no_telepon) is None:
            raise ValueError("Nomor telepon harus diawali +62 dan diikuti angka.")

    def info(self):
        return f"ID: {self.id_penyewa} | Nama: {self.nama} | Telp: {self.no_telepon}"