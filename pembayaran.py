# OOP: Pembayaran menyimpan data dan mengecek pelunasan.
# [SOLID-SRP] Hanya data dan aturan pembayaran. Method catat_pembayaran() yang
# mencetak pesan dihapus, karena pesan untuk pengguna dibuat di app.py.
class Pembayaran:
    def __init__(self, sewa, jumlah, tanggal_bayar, id_pembayaran=None, total_dibayar=None):
        if not isinstance(jumlah, int) or jumlah <= 0:
            raise ValueError("Jumlah pembayaran harus lebih dari 0.")

        self.id_pembayaran = id_pembayaran
        self.sewa = sewa
        self.jumlah = jumlah
        self.tanggal_bayar = tanggal_bayar
        self.total_dibayar = jumlah if total_dibayar is None else total_dibayar

    def cek_lunas(self):
        # [OOP-Abstraction] Pemakai cukup memanggil cek_lunas(), rumusnya disembunyikan di sini.
        return self.total_dibayar >= self.sewa.hitung_total()