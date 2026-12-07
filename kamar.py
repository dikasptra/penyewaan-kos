from abc import ABC, abstractmethod

class Kamar(ABC):
    tipe = "" 

    def __init__(self, nomor_kamar, harga_per_bulan, status="tersedia"):
        self.nomor_kamar = nomor_kamar
        self.__status = status
        self.harga_per_bulan = harga_per_bulan

    @property
    def harga_per_bulan(self):
        return self.__harga_per_bulan

    @harga_per_bulan.setter
    def harga_per_bulan(self, harga):
        if harga <= 0:
            raise ValueError("Harga kamar harus lebih dari 0!")
        self.__harga_per_bulan = harga

    @property
    def status(self):
        return self.__status

    def tersedia(self):
        return self.__status == "tersedia"

    def sewakan(self):
        self.__status = "disewa"

    def kosongkan(self):
        self.__status = "tersedia"

    @abstractmethod
    def fasilitas(self):
        """Mengembalikan daftar fasilitas kamar (list berisi teks)."""

    def info(self):
        return (f"Kamar {self.nomor_kamar} ({self.tipe}) - Rp{self.harga_per_bulan:,}/bln"
                f" | Status: {self.status} | Fasilitas: {', '.join(self.fasilitas())}")

class KamarReguler(Kamar):
    tipe = "Reguler"

    def fasilitas(self):
        return ["Kasur", "Lemari", "Kipas angin"]


class KamarVIP(Kamar):
    tipe = "VIP AC"

    def fasilitas(self):
        return ["Kasur", "Lemari", "AC", "Kamar mandi dalam"]

JENIS_KAMAR = {
    "Reguler": KamarReguler,
    "VIP AC": KamarVIP,
}

def buat_kamar(tipe, nomor_kamar, harga_per_bulan, status="tersedia"):
    kelas = JENIS_KAMAR.get(tipe)
    if kelas is None:
        raise ValueError(f"Tipe kamar '{tipe}' tidak dikenal. Pilihan: {', '.join(JENIS_KAMAR)}.")
    return kelas(nomor_kamar, harga_per_bulan, status)