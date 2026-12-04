"""SeragamKu - Manajemen Inventaris Seragam (Flask + MySQL/MariaDB).

Database : gudang_seragam (import file gudang_seragam.sql lebih dulu)
Jalankan : python app.py   ->  http://127.0.0.1:5000
"""
from contextlib import contextmanager
import os
from datetime import datetime

import pymysql
import pymysql.cursors
from flask import Flask, flash, g, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "seragamku-dev-key")

DB_CONFIG = dict(
    host=os.environ.get("DB_HOST", "127.0.0.1"),
    user=os.environ.get("DB_USER", "root"),
    password=os.environ.get("DB_PASS", ""),
    database=os.environ.get("DB_NAME", "gudang_seragam"),
    charset="utf8mb4",
    cursorclass=pymysql.cursors.DictCursor,
    autocommit=True,
)

JENJANG_OPTS = ("TK", "SD", "SMP", "SMA")
KATEGORI_OPTS = ("Nasional", "Custom")
JENIS_NASIONAL_OPTS = ("TK", "Merah-Putih", "Biru-Putih", "Abu-Putih", "Putih-Hitam", "Pramuka")
JENIS_CUSTOM_OPTS = ("Batik", "Identitas", "Olahraga", "Muslim")

# Stok total sebuah seragam di bawah angka ini dianggap "Menipis" (perlu restock).
BATAS_MENIPIS = 100
UKURAN_URUT = ("XS", "S", "M", "L", "XL", "XXL", "XXXL")

# Warna ikon baju per jenis seragam: (warna badan, warna kerah).
WARNA_JENIS = {
    "TK": ("#f08a24", "#fff3e0"),
    "Merah-Putih": ("#ffffff", "#d32a2d"),
    "Biru-Putih": ("#ffffff", "#2f6fd0"),
    "Abu-Putih": ("#ffffff", "#7b8494"),
    "Putih-Hitam": ("#ffffff", "#2b2b2b"),
    "Pramuka": ("#9a6a35", "#f6e7cf"),
    "Batik": ("#9a4f1c", "#f0c26b"),
    "Identitas": ("#7c3a6b", "#f0a202"),
    "Olahraga": ("#0f9d8a", "#ffffff"),
    "Muslim": ("#2d6a4f", "#e8f5e9"),
}
WARNA_DEFAULT = ("#b01c20", "#ffffff")


def query(sql, params=None):
    """Jalankan SELECT dan kembalikan semua baris."""
    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            return cur.fetchall()
    finally:
        conn.close()


def one(sql, params=None):
    rows = query(sql, params)
    return rows[0] if rows else {}


@contextmanager
def db_transaction():
    """Context manager transaksi untuk operasi INSERT/UPDATE/DELETE."""
    cfg = {**DB_CONFIG, "autocommit": False}
    conn = pymysql.connect(**cfg)
    try:
        with conn.cursor() as cur:
            yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def format_db_error(exc):
    """Ubah MySQLError menjadi pesan ramah pengguna."""
    code = exc.args[0] if exc.args else None
    msg = exc.args[1] if len(exc.args) > 1 else str(exc)
    if code == 1062:
        return "GAGAL: Kode/ID tersebut sudah terdaftar. Gunakan kode/ID lain."
    if code == 1451:
        return "GAGAL: Data masih digunakan oleh data lain (relasi foreign key)."
    if code == 1406:
        return "GAGAL: Teks yang dimasukkan melebihi batas panjang kolom database."
    return msg if msg.startswith("GAGAL") else f"GAGAL: {msg}"


def next_code(table, col, prefix):
    """Hasilkan saran ID berikutnya seperti TKO-06, GDG-06, SRG-11."""
    rows = query(f"SELECT {col} AS kode FROM {table} WHERE {col} LIKE %s", (f"{prefix}-%",))
    nums = []
    for r in rows:
        tail = r["kode"].split("-")[-1]
        if tail.isdigit():
            nums.append(int(tail))
    nxt = (max(nums) + 1) if nums else 1
    return f"{prefix}-{nxt:02d}"


def call_procedure(sql, params):
    """Panggil stored procedure; kembalikan teks kolom `Pesan`.

    Kesalahan dari trigger (SIGNAL SQLSTATE 45000) ikut ditangkap.
    """
    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            row = cur.fetchone()
            return row["Pesan"] if row else "Tidak ada respons dari database."
    except pymysql.MySQLError as exc:
        return format_db_error(exc)
    finally:
        conn.close()


app.jinja_env.globals["batas_menipis"] = BATAS_MENIPIS


@app.template_global()
def warna_baju(kode):
    """Pasangan warna (badan, kerah) untuk ikon baju seragam `kode`; di-cache per request."""
    if "warna_baju" not in g:
        try:
            rows = query(
                "SELECT kode_seragam, COALESCE(jenis_nasional, jenis_custom) AS jenis "
                "FROM v_daftar_seragam_lengkap"
            )
            g.warna_baju = {r["kode_seragam"]: WARNA_JENIS.get(r["jenis"], WARNA_DEFAULT) for r in rows}
        except pymysql.MySQLError:
            g.warna_baju = {}
    return g.warna_baju.get(kode, WARNA_DEFAULT)


@app.template_global()
def baju_style(kode):
    c1, c2 = warna_baju(kode)
    return f"--c1:{c1};--c2:{c2}"


@app.template_filter("angka")
def angka(value):
    """1520 -> 1.520 (format Indonesia)."""
    try:
        return f"{int(value):,}".replace(",", ".")
    except (TypeError, ValueError):
        return value


@app.template_filter("persen")
def persen(value):
    """33.3 -> 33,3"""
    return f"{float(value or 0):.1f}".replace(".", ",")


@app.context_processor
def inject_globals():
    """Data yang dipakai semua halaman (lonceng notifikasi di header)."""
    try:
        penuh = query(
            "SELECT nama_gudang, persentase_terisi FROM v_kapasitas_gudang "
            "WHERE persentase_terisi >= 80 ORDER BY persentase_terisi DESC"
        )
        kap = one(
            "SELECT COALESCE(SUM(total_terisi),0) AS terisi, "
            "COALESCE(SUM(kapasitas_maksimal),0) AS maks FROM v_kapasitas_gudang"
        )
        kap_pct = round(float(kap["terisi"]) / float(kap["maks"] or 1) * 100, 1)
    except pymysql.MySQLError:
        penuh, kap, kap_pct = [], {"terisi": 0, "maks": 0}, 0
    return dict(notifikasi=penuh, q=request.args.get("q", ""), side_kap=kap, side_pct=kap_pct)


@app.errorhandler(pymysql.MySQLError)
def db_error(exc):
    return render_template("error.html", pesan=str(exc)), 500


# ----------------------------------------------------------------- Dashboard
@app.route("/")
def dashboard():
    ringkas = one(
        """SELECT
             (SELECT COUNT(*) FROM seragam)                               AS total_jenis,
             (SELECT COALESCE(SUM(jumlah_stok),0) FROM stok_gudang)       AS total_stok,
             (SELECT COUNT(*) FROM gudang)                                AS total_gudang,
             (SELECT COALESCE(SUM(kapasitas_maksimal),0) FROM gudang)     AS total_kapasitas"""
    )
    total_kap = float(ringkas["total_kapasitas"] or 1)
    terpakai = round(float(ringkas["total_stok"] or 0) / total_kap * 100, 1)

    gudang = query("SELECT * FROM v_kapasitas_gudang ORDER BY id_gudang")

    komposisi = {r["kategori"]: r["jumlah"] for r in query(
        "SELECT kategori, COUNT(*) AS jumlah FROM seragam GROUP BY kategori")}
    nasional = komposisi.get("Nasional", 0)
    custom = komposisi.get("Custom", 0)
    total_kat = (nasional + custom) or 1
    pct_nasional = round(nasional / total_kat * 100)

    terbaru = query(
        """SELECT kode_seragam, nama_seragam, jenjang, kategori, ukuran, jumlah_stok
           FROM v_stok_per_toko ORDER BY kode_seragam LIMIT 5"""
    )
    ukuran = query(
        "SELECT ukuran, SUM(jumlah_stok) AS stok FROM v_stok_per_toko GROUP BY ukuran"
    )
    ukuran.sort(key=lambda r: UKURAN_URUT.index(r["ukuran"]) if r["ukuran"] in UKURAN_URUT else 99)
    maks_ukuran = max([int(r["stok"]) for r in ukuran] + [1])

    restock = query(
        """SELECT kode_seragam, nama_seragam, jenjang, ukuran,
                  total_stok_semua_gudang AS stok
           FROM v_daftar_seragam_lengkap
           WHERE total_stok_semua_gudang < %s
           ORDER BY total_stok_semua_gudang, kode_seragam""",
        (BATAS_MENIPIS,),
    )
    return render_template(
        "dashboard.html", aktif="dashboard", ringkas=ringkas, terpakai=terpakai,
        gudang=gudang, nasional=nasional, custom=custom,
        pct_nasional=pct_nasional, terbaru=terbaru,
        ukuran=ukuran, maks_ukuran=maks_ukuran, restock=restock,
    )


# ------------------------------------------------------------- Data Seragam
def _seragam_from_form():
    """Ambil & validasi payload form seragam beserta detail subtipenya."""
    data = {
        "kode_seragam": request.form.get("kode_seragam", "").strip().upper(),
        "nama_seragam": request.form.get("nama_seragam", "").strip(),
        "jenjang": request.form.get("jenjang", "").strip(),
        "kategori": request.form.get("kategori", "").strip(),
        "ukuran": request.form.get("ukuran", "").strip(),
        "jenis_nasional": request.form.get("jenis_nasional", "").strip(),
        "jenis_potongan": request.form.get("jenis_potongan", "").strip(),
        "model_lengan": request.form.get("model_lengan", "").strip(),
        "jenis_custom": request.form.get("jenis_custom", "").strip(),
        "nama_sekolah": request.form.get("nama_sekolah", "").strip(),
        "isi_paket": request.form.get("isi_paket", "").strip(),
    }
    if not all([data["kode_seragam"], data["nama_seragam"], data["ukuran"]]):
        return data, "GAGAL: Kode, nama seragam, dan ukuran wajib diisi."
    if data["jenjang"] not in JENJANG_OPTS:
        return data, "GAGAL: Jenjang tidak valid."
    if data["kategori"] not in KATEGORI_OPTS:
        return data, "GAGAL: Kategori tidak valid."
    if data["kategori"] == "Nasional":
        if data["jenis_nasional"] not in JENIS_NASIONAL_OPTS:
            return data, "GAGAL: Jenis seragam nasional tidak valid."
        if not data["jenis_potongan"] or not data["model_lengan"]:
            return data, "GAGAL: Jenis potongan dan model lengan wajib diisi."
    else:
        if data["jenis_custom"] not in JENIS_CUSTOM_OPTS:
            return data, "GAGAL: Jenis seragam custom tidak valid."
        if not data["nama_sekolah"] or not data["isi_paket"]:
            return data, "GAGAL: Nama sekolah dan isi paket wajib diisi."
    return data, None


def _simpan_subtipe_seragam(cur, data):
    kode = data["kode_seragam"]
    if data["kategori"] == "Nasional":
        cur.execute("DELETE FROM seragam_custom WHERE kode_seragam = %s", (kode,))
        cur.execute(
            """INSERT INTO seragam_nasional (kode_seragam, jenis_nasional, jenis_potongan, model_lengan)
               VALUES (%s, %s, %s, %s)
               ON DUPLICATE KEY UPDATE
                 jenis_nasional = VALUES(jenis_nasional),
                 jenis_potongan = VALUES(jenis_potongan),
                 model_lengan = VALUES(model_lengan)""",
            (kode, data["jenis_nasional"], data["jenis_potongan"], data["model_lengan"]),
        )
    else:
        cur.execute("DELETE FROM seragam_nasional WHERE kode_seragam = %s", (kode,))
        cur.execute(
            """INSERT INTO seragam_custom (kode_seragam, jenis_custom, nama_sekolah, isi_paket)
               VALUES (%s, %s, %s, %s)
               ON DUPLICATE KEY UPDATE
                 jenis_custom = VALUES(jenis_custom),
                 nama_sekolah = VALUES(nama_sekolah),
                 isi_paket = VALUES(isi_paket)""",
            (kode, data["jenis_custom"], data["nama_sekolah"], data["isi_paket"]),
        )


def _render_seragam_form(mode, item, kode_asal=None):
    return render_template(
        "seragam_form.html",
        aktif="seragam",
        mode=mode,
        item=item,
        kode_asal=kode_asal or item.get("kode_seragam", ""),
        jenjang_opts=JENJANG_OPTS,
        kategori_opts=KATEGORI_OPTS,
        jenis_nasional_opts=JENIS_NASIONAL_OPTS,
        jenis_custom_opts=JENIS_CUSTOM_OPTS,
    )


@app.route("/seragam")
def data_seragam():
    kata = request.args.get("q", "").strip()
    jenjang = request.args.get("jenjang", "")
    kategori = request.args.get("kategori", "")
    sql = "SELECT * FROM v_daftar_seragam_lengkap WHERE 1=1"
    params = []
    if kata:
        sql += " AND (kode_seragam LIKE %s OR nama_seragam LIKE %s OR nama_sekolah LIKE %s)"
        params += [f"%{kata}%"] * 3
    if jenjang:
        sql += " AND jenjang = %s"
        params.append(jenjang)
    if kategori:
        sql += " AND kategori = %s"
        params.append(kategori)
    sql += " ORDER BY kode_seragam"
    return render_template(
        "seragam.html", aktif="seragam", data=query(sql, params),
        jenjang=jenjang, kategori=kategori,
    )


@app.route("/seragam/tambah", methods=["GET", "POST"])
def tambah_seragam():
    if request.method == "POST":
        data, err = _seragam_from_form()
        if err:
            flash(err, "error")
            return _render_seragam_form("tambah", data)
        try:
            with db_transaction() as cur:
                cur.execute(
                    """INSERT INTO seragam (kode_seragam, nama_seragam, jenjang, kategori, ukuran)
                       VALUES (%s, %s, %s, %s, %s)""",
                    (data["kode_seragam"], data["nama_seragam"], data["jenjang"], data["kategori"], data["ukuran"]),
                )
                _simpan_subtipe_seragam(cur, data)
            flash(f"BERHASIL: Seragam {data['kode_seragam']} ({data['nama_seragam']}) ditambahkan.", "ok")
            return redirect(url_for("data_seragam"))
        except pymysql.MySQLError as exc:
            flash(format_db_error(exc), "error")
            return _render_seragam_form("tambah", data)

    item = {
        "kode_seragam": next_code("seragam", "kode_seragam", "SRG"),
        "jenjang": "SD",
        "kategori": "Nasional",
        "ukuran": "M",
        "jenis_nasional": "Merah-Putih",
        "jenis_potongan": "Setelan Lengkap",
        "model_lengan": "Lengan Pendek",
        "jenis_custom": "Batik",
    }
    return _render_seragam_form("tambah", item)


@app.route("/seragam/<kode>/edit", methods=["GET", "POST"])
def edit_seragam(kode):
    existing = one("SELECT * FROM v_daftar_seragam_lengkap WHERE kode_seragam = %s", (kode,))
    if not existing:
        flash(f"GAGAL: Seragam {kode} tidak ditemukan.", "error")
        return redirect(url_for("data_seragam"))

    if request.method == "POST":
        data, err = _seragam_from_form()
        if err:
            flash(err, "error")
            return _render_seragam_form("edit", data, kode_asal=kode)
        try:
            with db_transaction() as cur:
                cur.execute(
                    """UPDATE seragam
                       SET kode_seragam = %s, nama_seragam = %s, jenjang = %s, kategori = %s, ukuran = %s
                       WHERE kode_seragam = %s""",
                    (
                        data["kode_seragam"], data["nama_seragam"], data["jenjang"],
                        data["kategori"], data["ukuran"], kode,
                    ),
                )
                _simpan_subtipe_seragam(cur, data)
            flash(f"BERHASIL: Data seragam {data['kode_seragam']} diperbarui.", "ok")
            return redirect(url_for("data_seragam"))
        except pymysql.MySQLError as exc:
            flash(format_db_error(exc), "error")
            return _render_seragam_form("edit", data, kode_asal=kode)

    return _render_seragam_form("edit", existing, kode_asal=kode)


@app.route("/seragam/<kode>/hapus", methods=["POST"])
def hapus_seragam(kode):
    try:
        with db_transaction() as cur:
            cur.execute("DELETE FROM seragam WHERE kode_seragam = %s", (kode,))
            if cur.rowcount == 0:
                flash(f"GAGAL: Seragam {kode} tidak ditemukan.", "error")
            else:
                flash(f"BERHASIL: Seragam {kode} berhasil dihapus.", "ok")
    except pymysql.MySQLError as exc:
        flash(format_db_error(exc), "error")
    return redirect(url_for("data_seragam"))


# --------------------------------------------------------------- Stok Gudang
@app.route("/stok")
def stok_gudang():
    kata = request.args.get("q", "").strip()
    sql = "SELECT * FROM v_stok_per_toko"
    params = []
    if kata:
        sql += " WHERE kode_seragam LIKE %s OR nama_seragam LIKE %s OR nama_gudang LIKE %s"
        params = [f"%{kata}%"] * 3
    sql += " ORDER BY id_gudang, kode_seragam"
    data = query(sql, params)
    per_gudang = {}
    for r in data:
        per_gudang.setdefault(r["id_gudang"], []).append(r)
    # Semua gudang ditampilkan (rak kosong tetap terlihat); saat mencari, hanya yang cocok.
    rak = [
        {**g_, "items": per_gudang.get(g_["id_gudang"], [])}
        for g_ in query("SELECT * FROM v_kapasitas_gudang ORDER BY id_gudang")
        if per_gudang.get(g_["id_gudang"]) or not kata
    ]
    return render_template("stok.html", aktif="stok", data=data, rak=rak, kata=kata)


# ------------------------------------------------- Barang Masuk / Keluar
def _form_data():
    stok = {}
    for r in query("SELECT id_gudang, kode_seragam, jumlah_stok FROM stok_gudang"):
        stok.setdefault(r["id_gudang"], {})[r["kode_seragam"]] = int(r["jumlah_stok"])
    kap_js = {
        r["id_gudang"]: {"nama": r["nama_gudang"], "maks": int(r["kapasitas_maksimal"]), "terisi": int(r["total_terisi"])}
        for r in query("SELECT * FROM v_kapasitas_gudang")
    }
    return dict(
        stok_js=stok, kap_js=kap_js,
        gudang=query("SELECT id_gudang, nama_gudang FROM v_kapasitas_gudang ORDER BY id_gudang"),
        kapasitas={r["id_gudang"]: r for r in query("SELECT * FROM v_kapasitas_gudang ORDER BY id_gudang")},
        seragam=query("SELECT kode_seragam, nama_seragam, ukuran FROM seragam ORDER BY kode_seragam"),
    )


def _proses_mutasi(jenis):
    id_gudang = request.form.get("id_gudang", "")
    kode = request.form.get("kode_seragam", "")
    try:
        jumlah = int(request.form.get("jumlah", "0"))
    except ValueError:
        jumlah = 0
    if jumlah <= 0:
        flash("GAGAL: Jumlah harus lebih besar dari 0.", "error")
        return
    proc = "SP_BarangMasuk" if jenis == "masuk" else "SP_BarangKeluar"
    pesan = call_procedure(f"CALL {proc}(%s, %s, %s)", (id_gudang, kode, jumlah))
    flash(pesan, "ok" if pesan.startswith("BERHASIL") else "error")


@app.route("/barang-masuk", methods=["GET", "POST"])
def barang_masuk():
    if request.method == "POST":
        _proses_mutasi("masuk")
        return redirect(url_for("barang_masuk"))
    return render_template("mutasi.html", aktif="masuk", jenis="masuk", **_form_data())


@app.route("/barang-keluar", methods=["GET", "POST"])
def barang_keluar():
    if request.method == "POST":
        _proses_mutasi("keluar")
        return redirect(url_for("barang_keluar"))
    return render_template("mutasi.html", aktif="keluar", jenis="keluar", **_form_data())


# --------------------------------------------------- Data Gudang / Data Toko
def _gudang_from_form():
    try:
        kap = int(request.form.get("kapasitas_maksimal", "0"))
    except ValueError:
        kap = 0
    data = {
        "id_gudang": request.form.get("id_gudang", "").strip().upper(),
        "id_toko": request.form.get("id_toko", "").strip(),
        "nama_gudang": request.form.get("nama_gudang", "").strip(),
        "kapasitas_maksimal": kap,
    }
    if not all([data["id_gudang"], data["id_toko"], data["nama_gudang"]]):
        return data, "GAGAL: ID gudang, toko, dan nama gudang wajib diisi."
    if kap <= 0:
        return data, "GAGAL: Kapasitas maksimal harus lebih besar dari 0."
    return data, None


def _render_gudang_form(mode, item, id_asal=None, total_terisi=0):
    toko_list = query("SELECT id_toko, nama_toko, kota FROM toko ORDER BY id_toko")
    return render_template(
        "gudang_form.html",
        aktif="gudang",
        mode=mode,
        item=item,
        id_asal=id_asal or item.get("id_gudang", ""),
        total_terisi=total_terisi,
        toko_list=toko_list,
    )


@app.route("/gudang")
def data_gudang():
    data = query(
        """SELECT k.*, g.id_toko, t.kota
           FROM v_kapasitas_gudang k
           JOIN gudang g ON g.id_gudang = k.id_gudang
           JOIN toko t   ON t.id_toko = g.id_toko
           ORDER BY k.id_gudang"""
    )
    return render_template("gudang.html", aktif="gudang", data=data)


@app.route("/gudang/tambah", methods=["GET", "POST"])
def tambah_gudang():
    if request.method == "POST":
        data, err = _gudang_from_form()
        if err:
            flash(err, "error")
            return _render_gudang_form("tambah", data)
        try:
            with db_transaction() as cur:
                cur.execute(
                    """INSERT INTO gudang (id_gudang, id_toko, nama_gudang, kapasitas_maksimal)
                       VALUES (%s, %s, %s, %s)""",
                    (data["id_gudang"], data["id_toko"], data["nama_gudang"], data["kapasitas_maksimal"]),
                )
            flash(f"BERHASIL: Gudang {data['id_gudang']} ({data['nama_gudang']}) ditambahkan.", "ok")
            return redirect(url_for("data_gudang"))
        except pymysql.MySQLError as exc:
            flash(format_db_error(exc), "error")
            return _render_gudang_form("tambah", data)

    item = {
        "id_gudang": next_code("gudang", "id_gudang", "GDG"),
        "kapasitas_maksimal": 1000,
    }
    return _render_gudang_form("tambah", item)


@app.route("/gudang/<id_gudang>/edit", methods=["GET", "POST"])
def edit_gudang(id_gudang):
    existing = one(
        """SELECT g.*, k.total_terisi
           FROM gudang g
           JOIN v_kapasitas_gudang k ON k.id_gudang = g.id_gudang
           WHERE g.id_gudang = %s""",
        (id_gudang,),
    )
    if not existing:
        flash(f"GAGAL: Gudang {id_gudang} tidak ditemukan.", "error")
        return redirect(url_for("data_gudang"))

    total_terisi = int(existing["total_terisi"] or 0)
    if request.method == "POST":
        data, err = _gudang_from_form()
        if not err and data["kapasitas_maksimal"] < total_terisi:
            err = (
                f"GAGAL: Kapasitas maksimal ({data['kapasitas_maksimal']} pcs) tidak boleh "
                f"lebih kecil dari stok terisi saat ini ({total_terisi} pcs)."
            )
        if err:
            flash(err, "error")
            return _render_gudang_form("edit", data, id_asal=id_gudang, total_terisi=total_terisi)
        try:
            with db_transaction() as cur:
                cur.execute(
                    """UPDATE gudang
                       SET id_gudang = %s, id_toko = %s, nama_gudang = %s, kapasitas_maksimal = %s
                       WHERE id_gudang = %s""",
                    (
                        data["id_gudang"], data["id_toko"], data["nama_gudang"],
                        data["kapasitas_maksimal"], id_gudang,
                    ),
                )
            flash(f"BERHASIL: Data gudang {data['id_gudang']} diperbarui.", "ok")
            return redirect(url_for("data_gudang"))
        except pymysql.MySQLError as exc:
            flash(format_db_error(exc), "error")
            return _render_gudang_form("edit", data, id_asal=id_gudang, total_terisi=total_terisi)

    return _render_gudang_form("edit", existing, id_asal=id_gudang, total_terisi=total_terisi)


@app.route("/gudang/<id_gudang>/hapus", methods=["POST"])
def hapus_gudang(id_gudang):
    try:
        with db_transaction() as cur:
            cur.execute("DELETE FROM gudang WHERE id_gudang = %s", (id_gudang,))
            if cur.rowcount == 0:
                flash(f"GAGAL: Gudang {id_gudang} tidak ditemukan.", "error")
            else:
                flash(f"BERHASIL: Gudang {id_gudang} berhasil dihapus.", "ok")
    except pymysql.MySQLError as exc:
        flash(format_db_error(exc), "error")
    return redirect(url_for("data_gudang"))


def _toko_from_form():
    data = {
        "id_toko": request.form.get("id_toko", "").strip().upper(),
        "nama_toko": request.form.get("nama_toko", "").strip(),
        "alamat": request.form.get("alamat", "").strip(),
        "kota": request.form.get("kota", "").strip(),
    }
    if not all([data["id_toko"], data["nama_toko"], data["alamat"], data["kota"]]):
        return data, "GAGAL: Semua kolom toko wajib diisi."
    return data, None


@app.route("/toko")
def data_toko():
    data = query(
        """SELECT t.*,
                  COUNT(DISTINCT g.id_gudang) AS jumlah_gudang,
                  GROUP_CONCAT(DISTINCT g.nama_gudang ORDER BY g.id_gudang SEPARATOR ', ') AS nama_gudang,
                  COALESCE(SUM(sg.jumlah_stok),0) AS total_stok
           FROM toko t
           LEFT JOIN gudang g       ON g.id_toko = t.id_toko
           LEFT JOIN stok_gudang sg ON sg.id_gudang = g.id_gudang
           GROUP BY t.id_toko, t.nama_toko, t.alamat, t.kota
           ORDER BY t.id_toko"""
    )
    return render_template("toko.html", aktif="toko", data=data)


@app.route("/toko/tambah", methods=["GET", "POST"])
def tambah_toko():
    if request.method == "POST":
        data, err = _toko_from_form()
        if err:
            flash(err, "error")
            return render_template("toko_form.html", aktif="toko", mode="tambah", item=data, id_asal="")
        try:
            with db_transaction() as cur:
                cur.execute(
                    "INSERT INTO toko (id_toko, nama_toko, alamat, kota) VALUES (%s, %s, %s, %s)",
                    (data["id_toko"], data["nama_toko"], data["alamat"], data["kota"]),
                )
            flash(f"BERHASIL: Toko {data['id_toko']} ({data['nama_toko']}) ditambahkan.", "ok")
            return redirect(url_for("data_toko"))
        except pymysql.MySQLError as exc:
            flash(format_db_error(exc), "error")
            return render_template("toko_form.html", aktif="toko", mode="tambah", item=data, id_asal="")

    item = {"id_toko": next_code("toko", "id_toko", "TKO")}
    return render_template("toko_form.html", aktif="toko", mode="tambah", item=item, id_asal="")


@app.route("/toko/<id_toko>/edit", methods=["GET", "POST"])
def edit_toko(id_toko):
    existing = one("SELECT * FROM toko WHERE id_toko = %s", (id_toko,))
    if not existing:
        flash(f"GAGAL: Toko {id_toko} tidak ditemukan.", "error")
        return redirect(url_for("data_toko"))

    if request.method == "POST":
        data, err = _toko_from_form()
        if err:
            flash(err, "error")
            return render_template("toko_form.html", aktif="toko", mode="edit", item=data, id_asal=id_toko)
        try:
            with db_transaction() as cur:
                cur.execute(
                    """UPDATE toko
                       SET id_toko = %s, nama_toko = %s, alamat = %s, kota = %s
                       WHERE id_toko = %s""",
                    (data["id_toko"], data["nama_toko"], data["alamat"], data["kota"], id_toko),
                )
            flash(f"BERHASIL: Data toko {data['id_toko']} diperbarui.", "ok")
            return redirect(url_for("data_toko"))
        except pymysql.MySQLError as exc:
            flash(format_db_error(exc), "error")
            return render_template("toko_form.html", aktif="toko", mode="edit", item=data, id_asal=id_toko)

    return render_template("toko_form.html", aktif="toko", mode="edit", item=existing, id_asal=id_toko)


@app.route("/toko/<id_toko>/hapus", methods=["POST"])
def hapus_toko(id_toko):
    try:
        with db_transaction() as cur:
            cur.execute("DELETE FROM toko WHERE id_toko = %s", (id_toko,))
            if cur.rowcount == 0:
                flash(f"GAGAL: Toko {id_toko} tidak ditemukan.", "error")
            else:
                flash(f"BERHASIL: Toko {id_toko} berhasil dihapus.", "ok")
    except pymysql.MySQLError as exc:
        if exc.args and exc.args[0] == 1451:
            flash("GAGAL: Toko tidak bisa dihapus karena masih memiliki gudang terkait.", "error")
        else:
            flash(format_db_error(exc), "error")
    return redirect(url_for("data_toko"))


# ------------------------------------------------------------------- Laporan
@app.route("/laporan")
def laporan():
    jenjang = request.args.get("jenjang", "")
    if jenjang in ("TK", "SD", "SMP", "SMA"):
        detail = query("CALL SP_CekStokJenjang(%s)", (jenjang,))
    else:
        jenjang = ""
        detail = query("SELECT * FROM v_stok_per_toko ORDER BY jenjang, kode_seragam")

    per_jenjang = query(
        """SELECT s.jenjang, COUNT(DISTINCT s.kode_seragam) AS jenis,
                  COALESCE(SUM(sg.jumlah_stok),0) AS stok
           FROM seragam s LEFT JOIN stok_gudang sg ON sg.kode_seragam = s.kode_seragam
           GROUP BY s.jenjang ORDER BY FIELD(s.jenjang,'TK','SD','SMP','SMA')"""
    )
    maks = max([r["stok"] for r in per_jenjang] + [1])
    return render_template(
        "laporan.html", aktif="laporan", per_jenjang=per_jenjang,
        maks=maks, detail=detail, jenjang=jenjang,
        sekarang=datetime.now().strftime("%d/%m/%Y %H:%M"),
    )


if __name__ == "__main__":
    app.run(debug=True)
