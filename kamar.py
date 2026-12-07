from abc import ABC, abstractmethod

# OOP: Abstraction
# Kamar menetapkan data dan operasi umum; tipe turunannya mengisi detail fasilitas masing-masing.
# SOLID: SRP
# Tanggung jawab kelas ini mengelola identitas, harga, status, dan operasi satu kamar.
class Kamar(ABC):
    tipe = ""

    # OOP: Encapsulation
    # Harga divalidasi melalui properti, sedangkan status dibaca lewat properti dan diubah lewat metode khusus.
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
        pass

    # OOP: Polymorphism
    # info() memanggil fasilitas() tanpa memeriksa tipe; implementasi objek yang sesuai dipilih otomatis.
    def info(self):
        return (f"Kamar {self.nomor_kamar} ({self.tipe}) - Rp{self.harga_per_bulan:,}/bln"
                f" | Status: {self.status} | Fasilitas: {', '.join(self.fasilitas())}")


# OOP: Inheritance
# KamarReguler mewarisi data dan operasi umum Kamar, lalu menentukan tipe serta fasilitasnya sendiri.
# SOLID: LSP
# KamarReguler memenuhi kontrak Kamar, sehingga bisa menggantikannya tanpa mengubah cara pemanggil menggunakannya.
class KamarReguler(Kamar):
    tipe = "Reguler"

    # OOP: Polymorphism
    # fasilitas() mengganti metode abstrak Kamar dan mengembalikan fasilitas khusus kamar reguler.
    def fasilitas(self):
        return ["Kasur", "Lemari", "Kipas angin"]


# OOP: Inheritance
# KamarVIP mewarisi data dan operasi umum Kamar, lalu menentukan tipe serta fasilitasnya sendiri.
# SOLID: LSP
# KamarVIP memenuhi kontrak Kamar, sehingga bisa menggantikannya tanpa mengubah cara pemanggil menggunakannya.
class KamarVIP(Kamar):
    tipe = "VIP AC"

    # OOP: Polymorphism
    # fasilitas() mengganti metode abstrak Kamar dan mengembalikan fasilitas khusus kamar VIP.
    def fasilitas(self):
        return ["Kasur", "Lemari", "AC", "Kamar mandi dalam"]


# SOLID: OCP
# Tipe baru cukup dibuat sebagai kelas turunan dan didaftarkan di sini; pabrik tetap memakai registri.
JENIS_KAMAR = {
    "Reguler": KamarReguler,
    "VIP AC": KamarVIP,
}


def buat_kamar(tipe, nomor_kamar, harga_per_bulan, status="tersedia"):
    kelas = JENIS_KAMAR.get(tipe)
    if kelas is None:
        raise ValueError(f"Tipe kamar '{tipe}' tidak dikenal. Pilihan: {', '.join(JENIS_KAMAR)}.")
    return kelas(nomor_kamar, harga_per_bulan, status)