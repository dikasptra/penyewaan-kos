from abc import ABC, abstractmethod

# [OOP-Abstraction] Kamar sekarang kelas abstrak: hanya menetapkan APA yang harus
# dimiliki setiap kamar (lihat @abstractmethod), bukan BAGAIMANA caranya.
# Karena itu Kamar(...) tidak bisa dibuat langsung, harus lewat KamarReguler / KamarVIP.
# [OOP-Class&Object] Kelas = cetakan, setiap kamar nyata (mis. Kamar 101) = objek.
class Kamar(ABC):
    tipe = ""  # diisi oleh kelas turunan (Reguler / VIP AC)

    def __init__(self, nomor_kamar, harga_per_bulan, status="tersedia"):
        self.nomor_kamar = nomor_kamar
        self.__status = status
        self.harga_per_bulan = harga_per_bulan

    @property
    def harga_per_bulan(self):
        return self.__harga_per_bulan

    @harga_per_bulan.setter
    def harga_per_bulan(self, harga):
        # [OOP-Encapsulation] Harga disimpan private dan divalidasi saat diisi/diubah.
        if harga <= 0:
            raise ValueError("Harga kamar harus lebih dari 0!")
        self.__harga_per_bulan = harga

    # [OOP-Encapsulation] Status hanya bisa dibaca dari luar.
    # Mengubahnya wajib lewat sewakan() / kosongkan().
    @property
    def status(self):
        return self.__status

    def tersedia(self):
        return self.__status == "tersedia"

    def sewakan(self):
        self.__status = "disewa"

    def kosongkan(self):
        self.__status = "tersedia"

    # [OOP-Abstraction] Metode abstrak: setiap tipe kamar WAJIB menjawabnya sendiri.
    @abstractmethod
    def fasilitas(self):
        """Mengembalikan daftar fasilitas kamar (list berisi teks)."""

    # [OOP-Polymorphism] info() hanya memanggil self.fasilitas().
    # Python otomatis memilih versi milik tipe kamar yang sebenarnya.
    def info(self):
        return (f"Kamar {self.nomor_kamar} ({self.tipe}) - Rp{self.harga_per_bulan:,}/bln"
                f" | Status: {self.status} | Fasilitas: {', '.join(self.fasilitas())}")


# [OOP-Inheritance] KamarReguler mewarisi semua data & perilaku Kamar,
# lalu hanya menambah yang berbeda: tipe dan fasilitasnya.
# [SOLID-LSP] KamarReguler dan KamarVIP bisa dipakai di mana pun Kamar dipakai
# (disewakan, dikosongkan, disimpan ke database) tanpa mengubah aturan Kamar.
class KamarReguler(Kamar):
    tipe = "Reguler"

    # [OOP-Polymorphism] Nama method sama, isi berbeda tiap tipe kamar.
    def fasilitas(self):
        return ["Kasur", "Lemari", "Kipas angin"]


class KamarVIP(Kamar):
    tipe = "VIP AC"

    def fasilitas(self):
        return ["Kasur", "Lemari", "AC", "Kamar mandi dalam"]


# [SOLID-OCP] Daftar tipe kamar. Terbuka untuk ditambah, tertutup untuk diubah:
# tipe baru = buat 1 kelas baru + tambah 1 baris di sini.
# Kelas Kamar, database.py, dan app.py tidak perlu diedit.
JENIS_KAMAR = {
    "Reguler": KamarReguler,
    "VIP AC": KamarVIP,
}


# Pabrik kamar: membuat objek dari teks tipe (dari form atau database).
# Tidak ada if/elif per tipe, jadi tipe baru otomatis ikut.
def buat_kamar(tipe, nomor_kamar, harga_per_bulan, status="tersedia"):
    kelas = JENIS_KAMAR.get(tipe)
    if kelas is None:
        raise ValueError(f"Tipe kamar '{tipe}' tidak dikenal. Pilihan: {', '.join(JENIS_KAMAR)}.")
    return kelas(nomor_kamar, harga_per_bulan, status)