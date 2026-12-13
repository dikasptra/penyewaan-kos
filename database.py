import sqlite3
from kamar import buat_kamar
from penyewa import Penyewa
from sewa import Sewa
from pembayaran import Pembayaran

NAMA_DB = "kos.db"

def koneksi():
    conn = sqlite3.connect(NAMA_DB)
    conn.row_factory = sqlite3.Row
    return conn

def buat_tabel():
    conn = koneksi()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS kamar (
            nomor_kamar TEXT PRIMARY KEY,
            tipe TEXT NOT NULL,
            harga_per_bulan INTEGER NOT NULL,
            status TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS penyewa (
            id_penyewa TEXT PRIMARY KEY,
            nama TEXT NOT NULL,
            no_telepon TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sewa (
            id_sewa INTEGER PRIMARY KEY AUTOINCREMENT,
            id_penyewa TEXT NOT NULL,
            nomor_kamar TEXT NOT NULL,
            tanggal_mulai TEXT NOT NULL,
            durasi_bulan INTEGER NOT NULL,
            aktif INTEGER NOT NULL,
            harga_per_bulan INTEGER NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pembayaran (
            id_pembayaran INTEGER PRIMARY KEY AUTOINCREMENT,
            id_sewa INTEGER NOT NULL,
            jumlah INTEGER NOT NULL,
            tanggal_bayar TEXT NOT NULL
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sewa_id_penyewa ON sewa(id_penyewa)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sewa_nomor_kamar ON sewa(nomor_kamar)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_pembayaran_id_sewa ON pembayaran(id_sewa)")
    conn.execute("""
        CREATE TRIGGER IF NOT EXISTS pembayaran_tidak_boleh_dihapus
        BEFORE DELETE ON pembayaran
        BEGIN
            SELECT RAISE(ABORT, 'Riwayat pembayaran tidak dapat dihapus.');
        END
    """)
    conn.execute("""
        CREATE TRIGGER IF NOT EXISTS sewa_dengan_pembayaran_tidak_boleh_dihapus
        BEFORE DELETE ON sewa
        WHEN EXISTS (
            SELECT 1 FROM pembayaran
            WHERE pembayaran.id_sewa = OLD.id_sewa
        )
        BEGIN
            SELECT RAISE(ABORT, 'Sewa dengan riwayat pembayaran tidak dapat dihapus.');
        END
    """)

    jumlah_kamar = conn.execute("SELECT COUNT(*) FROM kamar").fetchone()[0]
    if jumlah_kamar == 0:
        conn.execute("INSERT INTO kamar VALUES (?, ?, ?, ?)", ("101", "Reguler", 750000, "tersedia"))
        conn.execute("INSERT INTO kamar VALUES (?, ?, ?, ?)", ("102", "VIP AC", 1200000, "tersedia"))
        conn.execute("INSERT INTO kamar VALUES (?, ?, ?, ?)", ("103", "Reguler", 750000, "tersedia"))

    kolom_sewa = {row["name"] for row in conn.execute("PRAGMA table_info(sewa)")}
    if "harga_per_bulan" not in kolom_sewa:
        conn.execute("ALTER TABLE sewa ADD COLUMN harga_per_bulan INTEGER")
    conn.execute("""
        UPDATE sewa
        SET harga_per_bulan = (
            SELECT kamar.harga_per_bulan
            FROM kamar
            WHERE kamar.nomor_kamar = sewa.nomor_kamar
        )
        WHERE harga_per_bulan IS NULL
    """)

    conn.execute("""
        UPDATE kamar
        SET status = CASE
            WHEN EXISTS (
                SELECT 1 FROM sewa
                WHERE sewa.nomor_kamar = kamar.nomor_kamar AND sewa.aktif = 1
            ) THEN 'disewa'
            ELSE 'tersedia'
        END
    """)

    conn.commit()
    conn.close()

def buat_objek_kamar(row):
    return buat_kamar(row["tipe"], row["nomor_kamar"], row["harga_per_bulan"], row["status"])

def ambil_semua_kamar():
    conn = koneksi()
    rows = conn.execute("SELECT * FROM kamar ORDER BY nomor_kamar").fetchall()
    conn.close()
    return [buat_objek_kamar(r) for r in rows]

def cari_kamar(nomor_kamar):
    conn = koneksi()
    row = conn.execute("SELECT * FROM kamar WHERE nomor_kamar = ?", (nomor_kamar,)).fetchone()
    conn.close()
    if row is None:
        return None
    return buat_objek_kamar(row)

def simpan_kamar(kamar):
    conn = koneksi()
    try:
        conn.execute(
            "INSERT INTO kamar VALUES (?, ?, ?, ?)",
            (kamar.nomor_kamar, kamar.tipe, kamar.harga_per_bulan, kamar.status)
        )
        conn.commit()
        berhasil = True
    except sqlite3.IntegrityError:
        berhasil = False
    conn.close()
    return berhasil

def update_kamar(kamar):
    conn = koneksi()
    conn.execute(
        "UPDATE kamar SET tipe = ?, harga_per_bulan = ? WHERE nomor_kamar = ?",
        (kamar.tipe, kamar.harga_per_bulan, kamar.nomor_kamar)
    )
    conn.commit()
    conn.close()

def hapus_kamar(nomor_kamar):
    conn = koneksi()
    cursor = conn.execute(
        """
        DELETE FROM kamar
        WHERE nomor_kamar = ?
          AND NOT EXISTS (
              SELECT 1 FROM sewa
              WHERE sewa.nomor_kamar = kamar.nomor_kamar
          )
        """,
        (nomor_kamar,),
    )
    conn.commit()
    conn.close()
    return cursor.rowcount > 0

def kamar_punya_sewa(nomor_kamar):
    conn = koneksi()
    jumlah = conn.execute("SELECT COUNT(*) FROM sewa WHERE nomor_kamar = ?", (nomor_kamar,)).fetchone()[0]
    conn.close()
    return jumlah > 0

def buat_objek_penyewa(row):
    return Penyewa.dari_penyimpanan(
        row["id_penyewa"], row["nama"], row["no_telepon"]
    )

def ambil_semua_penyewa():
    conn = koneksi()
    rows = conn.execute("SELECT * FROM penyewa ORDER BY nama").fetchall()
    conn.close()
    return [buat_objek_penyewa(r) for r in rows]

def cari_penyewa(id_penyewa):
    conn = koneksi()
    row = conn.execute(
        "SELECT * FROM penyewa WHERE id_penyewa = ? COLLATE NOCASE",
        (id_penyewa,),
    ).fetchone()
    conn.close()
    if row is None:
        return None
    return buat_objek_penyewa(row)

def simpan_penyewa(penyewa):
    conn = koneksi()
    try:
        conn.execute("BEGIN IMMEDIATE")
        sudah_ada = conn.execute(
            "SELECT 1 FROM penyewa WHERE id_penyewa = ? COLLATE NOCASE",
            (penyewa.id_penyewa,),
        ).fetchone()
        if sudah_ada:
            conn.rollback()
            return False
        conn.execute(
            "INSERT INTO penyewa VALUES (?, ?, ?)",
            (penyewa.id_penyewa, penyewa.nama, penyewa.no_telepon)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.rollback()
        return False
    finally:
        conn.close()
    return True

def update_penyewa(penyewa):
    conn = koneksi()
    conn.execute(
        "UPDATE penyewa SET nama = ?, no_telepon = ? WHERE id_penyewa = ?",
        (penyewa.nama, penyewa.no_telepon, penyewa.id_penyewa)
    )
    conn.commit()
    conn.close()

def hapus_penyewa(id_penyewa):
    conn = koneksi()
    cursor = conn.execute(
        """
        DELETE FROM penyewa
        WHERE id_penyewa = ?
          AND NOT EXISTS (
              SELECT 1 FROM sewa
              WHERE sewa.id_penyewa = penyewa.id_penyewa
          )
        """,
        (id_penyewa,),
    )
    conn.commit()
    conn.close()
    return cursor.rowcount > 0

def penyewa_punya_sewa(id_penyewa):
    conn = koneksi()
    jumlah = conn.execute("SELECT COUNT(*) FROM sewa WHERE id_penyewa = ?", (id_penyewa,)).fetchone()[0]
    conn.close()
    return jumlah > 0

SEWA_SELECT = """
    SELECT sewa.*,
           penyewa.nama AS nama_penyewa,
           penyewa.no_telepon AS telepon_penyewa,
           kamar.tipe AS tipe_kamar,
           kamar.harga_per_bulan AS harga_kamar,
           kamar.status AS status_kamar
    FROM sewa
    JOIN penyewa ON penyewa.id_penyewa = sewa.id_penyewa
    JOIN kamar ON kamar.nomor_kamar = sewa.nomor_kamar
"""

def buat_objek_sewa(row):
    penyewa = Penyewa.dari_penyimpanan(
        row["id_penyewa"], row["nama_penyewa"], row["telepon_penyewa"]
    )
    kamar = buat_kamar(
        row["tipe_kamar"],
        row["nomor_kamar"],
        row["harga_kamar"],
        row["status_kamar"]
    )
    return Sewa(
        penyewa,
        kamar,
        row["tanggal_mulai"],
        row["durasi_bulan"],
        bool(row["aktif"]),
        row["id_sewa"],
        row["harga_per_bulan"]
    )

def _ambil_sewa(query, parameter=()):
    conn = koneksi()
    rows = conn.execute(query, parameter).fetchall()
    conn.close()
    return [buat_objek_sewa(row) for row in rows]

def ambil_semua_sewa():
    return _ambil_sewa(SEWA_SELECT + " ORDER BY sewa.id_sewa DESC")

def ambil_halaman_sewa(batas, offset):
    return _ambil_sewa(
        SEWA_SELECT + " ORDER BY sewa.id_sewa DESC LIMIT ? OFFSET ?",
        (batas, offset)
    )

def ambil_sewa_aktif():
    return _ambil_sewa(SEWA_SELECT + " WHERE sewa.aktif = 1 ORDER BY sewa.id_sewa DESC")

def jumlah_sewa():
    conn = koneksi()
    jumlah = conn.execute("SELECT COUNT(*) FROM sewa").fetchone()[0]
    conn.close()
    return jumlah

def cari_sewa(id_sewa):
    hasil = _ambil_sewa(SEWA_SELECT + " WHERE sewa.id_sewa = ?", (id_sewa,))
    return hasil[0] if hasil else None

def simpan_sewa(sewa):
    conn = koneksi()
    try:
        conn.execute("BEGIN IMMEDIATE")
        kamar_cursor = conn.execute(
            """
            UPDATE kamar
            SET status = 'disewa'
            WHERE nomor_kamar = ?
              AND status = 'tersedia'
              AND EXISTS (
                  SELECT 1 FROM penyewa
                  WHERE penyewa.id_penyewa = ?
              )
              AND NOT EXISTS (
                  SELECT 1 FROM sewa
                  WHERE sewa.id_penyewa = ? COLLATE NOCASE
                    AND sewa.aktif = 1
              )
              AND NOT EXISTS (
                  SELECT 1 FROM sewa
                  WHERE sewa.nomor_kamar = kamar.nomor_kamar
                    AND sewa.aktif = 1
              )
            """,
            (
                sewa.kamar.nomor_kamar,
                sewa.penyewa.id_penyewa,
                sewa.penyewa.id_penyewa,
            ),
        )
        if kamar_cursor.rowcount != 1:
            conn.rollback()
            return False

        cursor = conn.execute(
            """
            INSERT INTO sewa (
                id_penyewa, nomor_kamar, tanggal_mulai, durasi_bulan, aktif,
                harga_per_bulan
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                sewa.penyewa.id_penyewa,
                sewa.kamar.nomor_kamar,
                sewa.tanggal_mulai,
                sewa.durasi_bulan,
                1 if sewa.aktif else 0,
                sewa.harga_per_bulan,
            ),
        )
        sewa.id_sewa = cursor.lastrowid
        conn.commit()
        return True
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()

def update_status_sewa(sewa):
    conn = koneksi()
    try:
        conn.execute("BEGIN IMMEDIATE")
        cursor = conn.execute(
            "UPDATE sewa SET aktif = 0 WHERE id_sewa = ? AND aktif = 1",
            (sewa.id_sewa,),
        )
        if cursor.rowcount != 1:
            conn.rollback()
            return False
        conn.execute(
            """
            UPDATE kamar
            SET status = CASE
                WHEN EXISTS (
                    SELECT 1 FROM sewa
                    WHERE sewa.nomor_kamar = kamar.nomor_kamar
                      AND sewa.aktif = 1
                ) THEN 'disewa'
                ELSE 'tersedia'
            END
            WHERE nomor_kamar = ?
            """,
            (sewa.kamar.nomor_kamar,),
        )
        conn.commit()
        return True
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()

def hapus_sewa(id_sewa):
    conn = koneksi()
    try:
        conn.execute("BEGIN IMMEDIATE")
        cursor = conn.execute(
            """
            DELETE FROM sewa
            WHERE id_sewa = ?
              AND aktif = 0
              AND NOT EXISTS (
                  SELECT 1 FROM pembayaran
                  WHERE pembayaran.id_sewa = sewa.id_sewa
              )
            """,
            (id_sewa,),
        )
        if cursor.rowcount != 1:
            conn.rollback()
            return False
        conn.commit()
        return True
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()

PEMBAYARAN_SELECT = """
    SELECT pembayaran.*,
           totals.total_dibayar AS total_dibayar
    FROM pembayaran
    JOIN (
        SELECT id_sewa, SUM(jumlah) AS total_dibayar
        FROM pembayaran
        GROUP BY id_sewa
    ) AS totals ON totals.id_sewa = pembayaran.id_sewa
"""

def buat_objek_pembayaran(row, sewa):
    return Pembayaran(sewa, row["jumlah"], row["tanggal_bayar"], row["id_pembayaran"], row["total_dibayar"])

def _ambil_pembayaran(query, parameter=()):
    conn = koneksi()
    rows = conn.execute(query, parameter).fetchall()
    id_sewa = list(dict.fromkeys(row["id_sewa"] for row in rows))
    if id_sewa:
        parameter_sql = ", ".join("?" for _ in id_sewa)
        sewa_rows = conn.execute(
            SEWA_SELECT + " WHERE sewa.id_sewa IN (" + parameter_sql + ")",
            id_sewa
        ).fetchall()
    else:
        sewa_rows = []
    conn.close()
    sewa_by_id = {row["id_sewa"]: buat_objek_sewa(row) for row in sewa_rows}
    return [buat_objek_pembayaran(row, sewa_by_id[row["id_sewa"]]) for row in rows]

def ambil_semua_pembayaran():
    return _ambil_pembayaran(PEMBAYARAN_SELECT + " ORDER BY pembayaran.id_pembayaran DESC")

def ambil_halaman_pembayaran(batas, offset):
    return _ambil_pembayaran(
        PEMBAYARAN_SELECT + " ORDER BY pembayaran.id_pembayaran DESC LIMIT ? OFFSET ?",
        (batas, offset)
    )

def ambil_grup_pembayaran_halaman(batas, offset):
    conn = koneksi()
    rows = conn.execute(
        """
        SELECT id_sewa
        FROM pembayaran
        GROUP BY id_sewa
        ORDER BY MAX(id_pembayaran) DESC
        LIMIT ? OFFSET ?
        """,
        (batas, offset),
    ).fetchall()
    conn.close()
    id_sewa = [row["id_sewa"] for row in rows]
    if not id_sewa:
        return []

    placeholders = ", ".join("?" for _ in id_sewa)
    pembayaran = _ambil_pembayaran(
        PEMBAYARAN_SELECT
        + f" WHERE pembayaran.id_sewa IN ({placeholders})"
        + " ORDER BY pembayaran.id_pembayaran DESC",
        id_sewa,
    )
    pembayaran_per_sewa = {}
    for transaksi in pembayaran:
        pembayaran_per_sewa.setdefault(transaksi.sewa.id_sewa, []).append(
            transaksi
        )
    return [pembayaran_per_sewa[sewa_id] for sewa_id in id_sewa]

def jumlah_pembayaran():
    conn = koneksi()
    jumlah = conn.execute("SELECT COUNT(*) FROM pembayaran").fetchone()[0]
    conn.close()
    return jumlah

def jumlah_grup_pembayaran():
    conn = koneksi()
    jumlah = conn.execute(
        "SELECT COUNT(DISTINCT id_sewa) FROM pembayaran"
    ).fetchone()[0]
    conn.close()
    return jumlah

def cari_pembayaran(id_pembayaran):
    hasil = _ambil_pembayaran(
        PEMBAYARAN_SELECT + " WHERE pembayaran.id_pembayaran = ?",
        (id_pembayaran,)
    )
    return hasil[0] if hasil else None

def total_pembayaran(id_sewa):
    conn = koneksi()
    total = conn.execute(
        "SELECT COALESCE(SUM(jumlah), 0) FROM pembayaran WHERE id_sewa = ?",
        (id_sewa,)
    ).fetchone()[0]
    conn.close()
    return total

def simpan_pembayaran_jika_tagihan_cukup(pembayaran):
    conn = koneksi()
    try:
        conn.execute("BEGIN IMMEDIATE")
        sewa_row = conn.execute(
            """
            SELECT aktif, harga_per_bulan * durasi_bulan AS total_tagihan
            FROM sewa
            WHERE id_sewa = ?
            """,
            (pembayaran.sewa.id_sewa,),
        ).fetchone()
        if sewa_row is None or not sewa_row["aktif"]:
            conn.rollback()
            return None

        total_sebelumnya = conn.execute(
            "SELECT COALESCE(SUM(jumlah), 0) FROM pembayaran WHERE id_sewa = ?",
            (pembayaran.sewa.id_sewa,),
        ).fetchone()[0]
        total_baru = total_sebelumnya + pembayaran.jumlah
        if total_baru > sewa_row["total_tagihan"]:
            conn.rollback()
            return None

        conn.execute(
            """
            INSERT INTO pembayaran (id_sewa, jumlah, tanggal_bayar)
            VALUES (?, ?, ?)
            """,
            (
                pembayaran.sewa.id_sewa,
                pembayaran.jumlah,
                pembayaran.tanggal_bayar,
            ),
        )
        conn.commit()
        return total_baru
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()

class KamarRepo:
    def ambil_semua(self):
        return ambil_semua_kamar()

    def cari(self, nomor_kamar):
        return cari_kamar(nomor_kamar)

    def simpan(self, kamar):
        return simpan_kamar(kamar)

    def ubah(self, kamar):
        update_kamar(kamar)

    def hapus(self, nomor_kamar):
        return hapus_kamar(nomor_kamar)

    def punya_sewa(self, nomor_kamar):
        return kamar_punya_sewa(nomor_kamar)


class PenyewaRepo:
    def ambil_semua(self):
        return ambil_semua_penyewa()

    def cari(self, id_penyewa):
        return cari_penyewa(id_penyewa)

    def simpan(self, penyewa):
        return simpan_penyewa(penyewa)

    def ubah(self, penyewa):
        update_penyewa(penyewa)

    def hapus(self, id_penyewa):
        return hapus_penyewa(id_penyewa)

    def punya_sewa(self, id_penyewa):
        return penyewa_punya_sewa(id_penyewa)


class SewaRepo:
    def ambil_semua(self):
        return ambil_semua_sewa()

    def ambil_halaman(self, batas, offset):
        return ambil_halaman_sewa(batas, offset)

    def ambil_aktif(self):
        return ambil_sewa_aktif()

    def jumlah(self):
        return jumlah_sewa()

    def cari(self, id_sewa):
        return cari_sewa(id_sewa)

    def simpan(self, sewa):
        return simpan_sewa(sewa)

    def akhiri(self, sewa):
        return update_status_sewa(sewa)

    def hapus(self, id_sewa):
        return hapus_sewa(id_sewa)


class PembayaranRepo:
    def ambil_semua(self):
        return ambil_semua_pembayaran()

    def ambil_grup_halaman(self, batas, offset):
        return ambil_grup_pembayaran_halaman(batas, offset)

    def ambil_halaman(self, batas, offset):
        return ambil_halaman_pembayaran(batas, offset)

    def jumlah(self):
        return jumlah_pembayaran()

    def jumlah_grup(self):
        return jumlah_grup_pembayaran()

    def cari(self, id_pembayaran):
        return cari_pembayaran(id_pembayaran)

    def simpan_jika_tagihan_cukup(self, pembayaran):
        return simpan_pembayaran_jika_tagihan_cukup(pembayaran)

    def total_untuk_sewa(self, id_sewa):
        return total_pembayaran(id_sewa)