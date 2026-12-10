# SOLID: SRP
# Kelas Sewa memvalidasi durasi, mengatur status penyewaan, dan menghitung total biaya.
class Sewa:
    def __init__(self, penyewa, kamar, tanggal_mulai, durasi_bulan, aktif=False, id_sewa=None, harga_per_bulan=None):
        if not isinstance(durasi_bulan, int) or durasi_bulan <= 0:
            raise ValueError("Durasi sewa harus lebih dari 0 bulan.")

        self.id_sewa = id_sewa
        self.penyewa = penyewa
        self.kamar = kamar
        self.tanggal_mulai = tanggal_mulai
        self.durasi_bulan = durasi_bulan
        self._aktif = bool(aktif)
        self.harga_per_bulan = kamar.harga_per_bulan if harga_per_bulan is None else harga_per_bulan

    @property
    def aktif(self):
        return self._aktif

    def proses_sewa(self):
        if not self.kamar.tersedia():
            return False

        self.kamar.sewakan()
        self._aktif = True
        return True

    def hitung_total(self):
        return self.harga_per_bulan * self.durasi_bulan

    def proses_pengakhiran(self):
        if not self._aktif:
            raise ValueError("Sewa ini sudah selesai.")
        self.kamar.kosongkan()
        self._aktif = False