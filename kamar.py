from abc import ABC, abstractmethod

# OOP: Abstraction
# Kelas dasar menetapkan kontrak umum setiap kamar.
# SOLID: SRP
# Kelas ini mengelola data dan perilaku kamar.
class Kamar(ABC):
    tipe = ""

    # OOP: Encapsulation
    # Harga dan status dikelola melalui atribut privat.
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
    # Fasilitas dipilih sesuai tipe objek kamar.
    def info(self):
        return (f"Kamar {self.nomor_kamar} ({self.tipe}) - Rp{self.harga_per_bulan:,}/bln"
                f" | Status: {self.status} | Fasilitas: {', '.join(self.fasilitas())}")


# OOP: Inheritance
# Kamar reguler mewarisi perilaku kelas dasar.
# SOLID: LSP
# Kelas ini memenuhi kontrak dasar Kamar.
class KamarReguler(Kamar):
    tipe = "Reguler"

    # OOP: Polymorphism
    # Implementasi ini menghasilkan fasilitas reguler.
    def fasilitas(self):
        return ["Kasur", "Lemari", "Kipas angin"]


# OOP: Inheritance
# Kamar VIP mewarisi perilaku kelas dasar.
# SOLID: LSP
# Kelas ini memenuhi kontrak dasar Kamar.
class KamarVIP(Kamar):
    tipe = "VIP AC"

    # OOP: Polymorphism
    # Implementasi ini menghasilkan fasilitas VIP.
    def fasilitas(self):
        return ["Kasur", "Lemari", "AC", "Kamar mandi dalam"]


# SOLID: OCP
# Tipe baru ditambahkan melalui registri ini.
JENIS_KAMAR = {
    "Reguler": KamarReguler,
    "VIP AC": KamarVIP,
}


def buat_kamar(tipe, nomor_kamar, harga_per_bulan, status="tersedia"):
    kelas = JENIS_KAMAR.get(tipe)
    if kelas is None:
        raise ValueError(f"Tipe kamar '{tipe}' tidak dikenal. Pilihan: {', '.join(JENIS_KAMAR)}.")
    return kelas(nomor_kamar, harga_per_bulan, status)