# OOP: Penyewa adalah objek yang menyimpan data penyewa.
# [SOLID-SRP] Kelas ini hanya mengurus data penyewa.
# Mencetak pesan (print) bukan tugasnya, jadi dihapus. Pesan untuk pengguna dibuat di app.py.
class Penyewa:
    def __init__(self, id_penyewa, nama, no_telepon):
        self.id_penyewa = id_penyewa
        self.nama = nama
        self.no_telepon = no_telepon

    def akhiri_sewa(self, sewa):
        sewa.proses_pengakhiran()

    def info(self):
        return f"ID: {self.id_penyewa} | Nama: {self.nama} | Telp: {self.no_telepon}"