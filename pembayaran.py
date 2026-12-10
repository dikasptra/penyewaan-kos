# SOLID: SRP
# Kelas Pembayaran memvalidasi jumlah transaksi dan memeriksa apakah total pembayaran sudah melunasi biaya sewa.
class Pembayaran:
    def __init__(self, sewa, jumlah, tanggal_bayar, id_pembayaran=None, total_dibayar=None):
        if not isinstance(jumlah, int) or jumlah <= 0:
            raise ValueError("Jumlah pembayaran harus lebih dari 0.")

        self.id_pembayaran = id_pembayaran
        self.sewa = sewa
        self.jumlah = jumlah
        self.tanggal_bayar = tanggal_bayar
        self._total_dibayar = jumlah if total_dibayar is None else total_dibayar

    @property
    def total_dibayar(self):
        return self._total_dibayar

    def cek_lunas(self, total_dibayar=None):
        total = self._total_dibayar if total_dibayar is None else total_dibayar
        return total >= self.sewa.hitung_total()