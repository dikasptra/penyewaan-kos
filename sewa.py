# OOP: Sewa menghubungkan Penyewa dan Kamar.
# [SOLID-SRP] Sewa hanya mengurus ATURAN sewa dan biaya (durasi harus > 0, kamar harus tersedia).
# Tidak ada print di sini, hasilnya cukup dikembalikan (True/False) ke pemanggil.
class Sewa:
    def __init__(self, penyewa, kamar, tanggal_mulai, durasi_bulan, aktif=False, id_sewa=None):
        if not isinstance(durasi_bulan, int) or durasi_bulan <= 0:
            raise ValueError("Durasi sewa harus lebih dari 0 bulan.")

        self.id_sewa = id_sewa
        self.penyewa = penyewa
        self.kamar = kamar  # bisa KamarReguler atau KamarVIP, Sewa tidak peduli
        self.tanggal_mulai = tanggal_mulai
        self.durasi_bulan = durasi_bulan
        self.aktif = aktif

    def proses_sewa(self):
        if not self.kamar.tersedia():
            return False

        # [OOP-Polymorphism] sewakan() berlaku untuk tipe kamar apa pun.
        self.kamar.sewakan()
        self.aktif = True
        return True

    def hitung_total(self):
        return self.kamar.harga_per_bulan * self.durasi_bulan

    def proses_pengakhiran(self):
        self.kamar.kosongkan()
        self.aktif = False