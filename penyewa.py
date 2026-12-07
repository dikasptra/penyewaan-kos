# SOLID: SRP
# Kelas Penyewa menyimpan identitas serta kontak, dan menyediakan operasi yang terkait dengan penyewa.
class Penyewa:
    def __init__(self, id_penyewa, nama, no_telepon):
        self.id_penyewa = id_penyewa
        self.nama = nama
        self.no_telepon = no_telepon

    def akhiri_sewa(self, sewa):
        sewa.proses_pengakhiran()

    def info(self):
        return f"ID: {self.id_penyewa} | Nama: {self.nama} | Telp: {self.no_telepon}"