"""Analisis murni (pandas/numpy) atas tabel kapal: bendera, kategori, pelabuhan terdekat, grid, ringkasan."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from src import mmsi as km
from src.ais import BBOX_SELAT

R_BUMI_KM = 6371.0
KNOT_KE_KMH = 1.852

# Ambang kecepatan (knot) untuk fase pelayaran.
AMBANG_DIAM = 0.5
AMBANG_LAMBAT = 5.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Jarak lingkaran besar antara dua titik, dalam km."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_BUMI_KM * math.asin(math.sqrt(a))


def haversine_vektor(lat: np.ndarray, lon: np.ndarray, lat0, lon0) -> np.ndarray:
    """Versi numpy: jarak banyak titik ke satu titik acuan, dalam km.

    lat0/lon0 boleh angka tunggal atau array sepanjang lat/lon (jarak titik ke-i ke acuan ke-i).
    """
    p1 = np.radians(np.asarray(lat, dtype=float))
    p2 = np.radians(np.asarray(lat0, dtype=float))
    dp = p2 - p1
    dl = np.radians(np.asarray(lon0, dtype=float) - np.asarray(lon, dtype=float))
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * R_BUMI_KM * np.arcsin(np.sqrt(a))


def fase_pelayaran(sog_knot, status_kode=None) -> str:
    """Fase dari kecepatan (SOG) dan, bila ada, status navigasi yang dilaporkan kapal."""
    # pd.isna menangkap None, NaN, dan pd.NA; perbandingan langsung dengan pd.NA melempar TypeError.
    if not pd.isna(status_kode):
        try:
            s = int(float(status_kode))
        # inf melempar OverflowError di int(); anggap kode tidak dikenal seperti teks rusak.
        except (TypeError, ValueError, OverflowError):
            s = 15
        if s == 1:
            return "Berlabuh jangkar"
        if s == 5:
            return "Tertambat"
        if s == 7:
            return "Menangkap ikan"
    try:
        sog_knot = float(sog_knot)
    except (TypeError, ValueError):
        return "Tidak diketahui"
    # SOG 102,3 ke atas berarti "tidak tersedia" menurut standar AIS (CSV mentah belum melewati urai_posisi);
    # negatif atau tak hingga adalah data rusak. Keduanya bukan "Berlayar".
    if not math.isfinite(sog_knot) or not 0 <= sog_knot < 102.3:
        return "Tidak diketahui"
    if sog_knot < AMBANG_DIAM:
        return "Diam"
    if sog_knot < AMBANG_LAMBAT:
        return "Lambat"
    return "Berlayar"


def pelabuhan_terdekat(df: pd.DataFrame, pelabuhan: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Nama pelabuhan terdekat dan jaraknya (km) untuk setiap baris kapal."""
    if df.empty or pelabuhan is None or pelabuhan.empty:
        kosong = pd.Series([None] * len(df), index=df.index, dtype=object)
        return kosong, pd.Series([np.nan] * len(df), index=df.index, dtype=float)
    hanya_pelabuhan = pelabuhan[pelabuhan["jenis"] == "pelabuhan"] if "jenis" in pelabuhan else pelabuhan
    if hanya_pelabuhan.empty:
        hanya_pelabuhan = pelabuhan
    # Pelabuhan tanpa koordinat dibuang: argmin menunjuk kolom NaN pertama, sehingga pelabuhan
    # itu akan jadi "terdekat" untuk semua kapal.
    hanya_pelabuhan = hanya_pelabuhan.dropna(subset=["lat", "lon"])
    if hanya_pelabuhan.empty:
        kosong = pd.Series([None] * len(df), index=df.index, dtype=object)
        return kosong, pd.Series([np.nan] * len(df), index=df.index, dtype=float)
    jarak = np.column_stack([
        haversine_vektor(df["lat"].to_numpy(), df["lon"].to_numpy(), float(p["lat"]), float(p["lon"]))
        for _, p in hanya_pelabuhan.iterrows()
    ])
    idx = jarak.argmin(axis=1)
    nama = hanya_pelabuhan["nama"].to_numpy()[idx].astype(object)
    # Kapal tanpa koordinat: argmin dari baris NaN selalu 0, jadi jangan beri nama pelabuhan pertama.
    tanpa_posisi = np.isnan(jarak).all(axis=1)
    nama[tanpa_posisi] = None
    return pd.Series(nama, index=df.index, dtype=object), pd.Series(jarak[np.arange(len(df)), idx], index=df.index).round(1)


def perkaya(df: pd.DataFrame, pelabuhan: pd.DataFrame | None = None) -> pd.DataFrame:
    """Menambah kolom turunan: bendera, kategori tipe, nama tipe, status, fase, km/jam, pelabuhan terdekat."""
    d = df.copy()
    if d.empty:
        for k in ("bendera", "kategori", "tipe", "status_nav", "fase", "kecepatan_kmh", "arah",
                  "pelabuhan_terdekat", "jarak_pelabuhan_km", "label"):
            d[k] = pd.Series(dtype=object)
        return d
    # astype(str) pada kolom float (ada NaN) menghasilkan "525001234.0" dan "nan"; rapikan lewat _teks_mmsi.
    d["mmsi"] = d["mmsi"].map(km._teks_mmsi)
    d["bendera"] = d["mmsi"].map(km.negara_bendera)
    d["jenis_mmsi"] = d["mmsi"].map(km.jenis_mmsi)
    d["kategori"] = d["tipe_kode"].map(km.kategori_tipe) if "tipe_kode" in d else km.TIDAK_DIKETAHUI
    d["tipe"] = d["tipe_kode"].map(km.nama_tipe) if "tipe_kode" in d else km.TIDAK_DIKETAHUI
    d["status_nav"] = d["status_nav_kode"].map(km.status_navigasi) if "status_nav_kode" in d else km.STATUS_NAVIGASI[15]
    d["fase"] = [fase_pelayaran(s, k) for s, k in zip(d["sog_knot"], d.get("status_nav_kode", pd.Series([None] * len(d))))]
    sog = pd.to_numeric(d["sog_knot"], errors="coerce")
    sog = sog.where((sog >= 0) & (sog < 102.3))
    d["kecepatan_kmh"] = (sog * KNOT_KE_KMH).round(1)
    # Arah ikon: COG (arah gerak) lebih dipercaya saat kapal bergerak; heading saat diam.
    # Di luar 0-359 berarti "tidak tersedia" (COG 360, heading 511) menurut standar AIS,
    # misalnya dari CSV mentah yang belum melewati urai_posisi; jangan dipakai sebagai arah.
    cog = pd.to_numeric(d["cog"], errors="coerce")
    cog = cog.where((cog >= 0) & (cog < 360))
    hdg = pd.to_numeric(d["heading"], errors="coerce")
    hdg = hdg.where((hdg >= 0) & (hdg < 360))
    bergerak = sog.fillna(0) >= AMBANG_DIAM
    d["arah"] = np.where(bergerak & cog.notna(), cog, hdg.where(hdg.notna(), cog))
    nama = d["nama"].fillna("").astype(str).str.strip()
    d["label"] = nama.where(nama != "", ("MMSI " + d["mmsi"]).where(d["mmsi"] != "", "Tanpa MMSI"))
    if pelabuhan is not None and not pelabuhan.empty:
        d["pelabuhan_terdekat"], d["jarak_pelabuhan_km"] = pelabuhan_terdekat(d, pelabuhan)
    else:
        d["pelabuhan_terdekat"], d["jarak_pelabuhan_km"] = None, np.nan
    return d


def hanya_kapal(df: pd.DataFrame) -> pd.DataFrame:
    """Buang stasiun pantai, pelampung navigasi, dan pemancar darurat dari tabel."""
    if df.empty or "jenis_mmsi" not in df:
        return df
    return df[df["jenis_mmsi"] == "Kapal"]


def hitung_unik(df: pd.DataFrame, kolom: str, teratas: int | None = None) -> pd.DataFrame:
    """Kapal unik (MMSI) per kategori, diurutkan menurun, dengan persentase."""
    if df.empty or kolom not in df:
        return pd.DataFrame(columns=[kolom, "kapal", "persen"])
    g = df.groupby(kolom, dropna=False)["mmsi"].nunique().reset_index(name="kapal")
    g[kolom] = g[kolom].fillna(km.TIDAK_DIKETAHUI).astype(str)
    g = g.sort_values(["kapal", kolom], ascending=[False, True]).reset_index(drop=True)
    total = max(int(df["mmsi"].nunique()), 1)
    g["persen"] = (100 * g["kapal"] / total).round(1)
    # teratas=0 berarti nol baris; hanya None yang berarti tanpa batas.
    return g if teratas is None else g.head(max(teratas, 0))


def ringkasan(df: pd.DataFrame) -> dict:
    """Angka KPI untuk bagian atas halaman."""
    if df.empty:
        return {"total": 0, "indonesia": 0, "persen_indonesia": 0.0, "bendera_teratas": "-", "jumlah_bendera": 0,
                "tanker": 0, "kargo": 0, "bergerak": 0, "berlabuh": 0, "kategori_teratas": "-", "tanpa_tipe": 0}
    unik = df.drop_duplicates("mmsi")
    total = len(unik)
    indo = int((unik["bendera"] == "Indonesia").sum())
    bendera = hitung_unik(unik[unik["bendera"] != km.TIDAK_DIKETAHUI], "bendera", 1)
    kategori = hitung_unik(unik[unik["kategori"] != km.TIDAK_DIKETAHUI], "kategori", 1)
    return {
        "total": total,
        "indonesia": indo,
        "persen_indonesia": round(100 * indo / total, 1) if total else 0.0,
        "bendera_teratas": bendera["bendera"].iloc[0] if not bendera.empty else "-",
        "jumlah_bendera": int(unik.loc[unik["bendera"] != km.TIDAK_DIKETAHUI, "bendera"].nunique()),
        "tanker": int((unik["kategori"] == "Tanker").sum()),
        "kargo": int((unik["kategori"] == "Kargo").sum()),
        "bergerak": int(unik["fase"].isin(["Berlayar", "Lambat"]).sum()),
        "berlabuh": int(unik["fase"].isin(["Berlabuh jangkar", "Tertambat", "Diam"]).sum()),
        "kategori_teratas": kategori["kategori"].iloc[0] if not kategori.empty else "-",
        "tanpa_tipe": int((unik["kategori"] == km.TIDAK_DIKETAHUI).sum()),
    }


def grid_kepadatan(df: pd.DataFrame, ukuran_deg: float = 0.25) -> pd.DataFrame:
    """Membagi laut menjadi sel persegi dan menghitung posisi serta kapal unik per sel."""
    # inf juga ditolak: semua titik jatuh ke satu sel dengan pusat di (inf, inf).
    if not (ukuran_deg > 0 and np.isfinite(ukuran_deg)):
        raise ValueError(f"ukuran_deg harus lebih dari 0, dapat {ukuran_deg}")
    if df.empty:
        return pd.DataFrame(columns=["lat_tengah", "lon_tengah", "titik", "kapal"])
    g = df[["lat", "lon", "mmsi"]].dropna().copy()
    # Koordinat tak hingga (data rusak) lolos dari dropna dan membuat sel dengan pusat (inf, inf).
    g = g[np.isfinite(g["lat"]) & np.isfinite(g["lon"])]
    if g.empty:
        return pd.DataFrame(columns=["lat_tengah", "lon_tengah", "titik", "kapal"])
    g["lat_sel"] = np.floor(g["lat"] / ukuran_deg)
    g["lon_sel"] = np.floor(g["lon"] / ukuran_deg)
    agg = g.groupby(["lat_sel", "lon_sel"]).agg(titik=("mmsi", "size"), kapal=("mmsi", "nunique")).reset_index()
    agg["lat_tengah"] = ((agg["lat_sel"] + 0.5) * ukuran_deg).round(4)
    agg["lon_tengah"] = ((agg["lon_sel"] + 0.5) * ukuran_deg).round(4)
    return agg.sort_values(["kapal", "titik"], ascending=False).reset_index(drop=True)[["lat_tengah", "lon_tengah", "titik", "kapal"]]


def label_lokasi(lat: float, lon: float, pelabuhan: pd.DataFrame, titik_kunci: pd.DataFrame | None = None) -> str:
    """Teks seperti 'Dekat Port Klang (18 km)' untuk sebuah koordinat."""
    # inf (data rusak) membuat semua jarak NaN; argmin lalu menunjuk acuan pertama dengan "nan km".
    if lat is None or lon is None or pd.isna(lat) or pd.isna(lon) or np.isinf(lat) or np.isinf(lon):
        return "Lokasi tidak diketahui"
    acuan = pelabuhan[["nama", "lat", "lon"]]
    if titik_kunci is not None and not titik_kunci.empty:
        acuan = pd.concat([acuan, titik_kunci[["nama", "lat", "lon"]]], ignore_index=True)
    # Titik acuan tanpa koordinat dibuang; argmin menunjuk NaN pertama kalau ikut dihitung.
    acuan = acuan.dropna(subset=["lat", "lon"])
    if acuan.empty:
        return f"{lat:.2f}, {lon:.2f}"
    jarak = haversine_vektor(acuan["lat"].to_numpy(), acuan["lon"].to_numpy(), lat, lon)
    i = int(jarak.argmin())
    return f"Dekat {acuan['nama'].iloc[i]} ({jarak[i]:.0f} km)"


def kapal_di_sekitar(df: pd.DataFrame, lat: float, lon: float, radius_km: float) -> pd.DataFrame:
    """Kapal unik dalam radius tertentu dari sebuah titik (misalnya pangkalan atau chokepoint)."""
    if df.empty:
        return df
    jarak = haversine_vektor(df["lat"].to_numpy(), df["lon"].to_numpy(), lat, lon)
    # Saring pakai jarak asli, baru dibulatkan untuk tampilan (25,04 km tidak masuk radius 25 km).
    dekat = jarak <= radius_km
    hasil = df[dekat].assign(_jarak=jarak[dekat], jarak_km=np.round(jarak[dekat], 1))
    # Urutkan dengan jarak asli (bukan yang sudah dibulatkan): dua posisi 1,24 km dan 1,16 km sama-sama
    # "1,2 km", dan posisi yang benar-benar terdekat harus menang saat duplikat MMSI dibuang.
    hasil = hasil.sort_values("_jarak", kind="mergesort").drop_duplicates("mmsi")
    return hasil.drop(columns="_jarak")


def sibuk_per_titik(df: pd.DataFrame, titik: pd.DataFrame, radius_km: float = 25.0) -> pd.DataFrame:
    """Jumlah kapal unik di sekitar setiap pelabuhan/titik kunci."""
    baris = []
    for _, t in titik.iterrows():
        sekitar = kapal_di_sekitar(df, float(t["lat"]), float(t["lon"]), radius_km)
        baris.append({"nama": t["nama"], "negara": t.get("negara", ""), "kapal": int(len(sekitar)),
                      "tanker": int((sekitar.get("kategori", pd.Series(dtype=object)) == "Tanker").sum()) if not sekitar.empty else 0})
    hasil = pd.DataFrame(baris, columns=["nama", "negara", "kapal", "tanker"])
    # Titik dengan jumlah kapal sama diurutkan menurut nama supaya tabel tidak berubah-ubah.
    return hasil.sort_values(["kapal", "nama"], ascending=[False, True], kind="mergesort").reset_index(drop=True)


def panjang_jejak_km(jejak: pd.DataFrame, teratas: int = 10) -> pd.DataFrame:
    """Total jarak yang ditempuh setiap kapal sepanjang rekaman (jumlah segmen antar snapshot)."""
    if jejak.empty or jejak["waktu_snapshot"].nunique() < 2:
        return pd.DataFrame(columns=["mmsi", "label", "kategori", "segmen", "km"])
    j = jejak.sort_values(["mmsi", "waktu_snapshot"]).reset_index(drop=True)
    # Semua segmen dihitung sekaligus: posisi sekarang vs posisi sebelumnya dari kapal yang sama.
    sebelum = j.groupby("mmsi")[["lat", "lon"]].shift(1)
    j["km"] = haversine_vektor(j["lat"], j["lon"], sebelum["lat"], sebelum["lon"])
    seg = j.dropna(subset=["km"])
    if seg.empty:
        return pd.DataFrame(columns=["mmsi", "label", "kategori", "segmen", "km"])
    hasil = seg.groupby("mmsi").agg(label=("label", "last"), kategori=("kategori", "last"),
                                    segmen=("km", "size"), km=("km", "sum")).reset_index()
    hasil["km"] = hasil["km"].round(1)
    # head(-n) justru membuang n baris terakhir; batas negatif dianggap nol. Banyak kapal diam punya
    # jarak sama (0,0 km); urutan seri dikunci dengan MMSI supaya daftar teratas tidak berganti tiap dihitung.
    hasil = hasil.sort_values(["km", "mmsi"], ascending=[False, True], kind="mergesort")
    return hasil.head(max(teratas, 0)).reset_index(drop=True)


def di_dalam_kotak(df: pd.DataFrame, bbox: dict = BBOX_SELAT) -> pd.DataFrame:
    """Buang posisi di luar kotak pantau (aisstream kadang meloloskan pesan di tepi)."""
    if df.empty:
        return df
    return df[df["lat"].between(bbox["lamin"], bbox["lamax"]) & df["lon"].between(bbox["lomin"], bbox["lomax"])]


# Kode labuh jangkar pelabuhan Singapura yang sering diketik awak kapal sebagai tujuan.
_ANCHORAGE_SG = ("PEBG", "PWBG", "AEPA", "AEPB", "AEW", "AWPB", "AEBC", "AESPA", "EBGA")
_ALIAS_TUJUAN = {
    "Singapura": ("SGSIN", "SINGAPORE", "SINGAPURA", "SPORE", "SG"),
    "Batam": ("IDBTM", "BATAM"),
    "Port Klang": ("MYPKG", "PORTKLANG", "PTKLANG", "PORTKELANG"),
    "Tanjung Pelepas": ("MYTPP", "TANJUNGPELEPAS", "TGPELEPAS", "PTP"),
    "Penang": ("MYPEN", "PENANG"),
    "Dumai": ("IDDUM", "DUMAI"),
}


def rapikan_tujuan(teks) -> str | None:
    """Samakan ejaan tujuan AIS yang diketik manual: "SG SIN", "S'PORE", "CNXMN>SGSIN", "PEBGA" -> "Singapura".

    Rute "asal>tujuan" diambil bagian tujuannya. "FOR ORDERS" berarti kapal menunggu perintah pemilik.
    Ejaan yang tidak dikenal dikembalikan dalam huruf besar tanpa spasi ganda; teks kosong -> None.
    """
    if teks is None or (isinstance(teks, float) and np.isnan(teks)):
        return None
    t = str(teks).upper().strip()
    if ">" in t:
        t = t.rsplit(">", 1)[1].lstrip("=").strip()
    t = " ".join(t.replace("_", " ").split())
    if not t:
        return None
    if t in ("FOR ORDERS", "FOR ORDER", "ORDERS"):
        return "Menunggu perintah"
    padat = "".join(ch for ch in t if ch.isalnum())
    kata_pertama = "".join(ch for ch in t.split(" ")[0] if ch.isalnum())
    for nama, alias in _ALIAS_TUJUAN.items():
        if padat in alias or kata_pertama in alias or any(padat.startswith(a) for a in alias if len(a) >= 5):
            return nama
    if any(padat.startswith(kode) for kode in _ANCHORAGE_SG):
        return "Singapura"
    return t


def cari_kapal(df: pd.DataFrame, teks: str) -> pd.DataFrame:
    """Saring kapal menurut potongan nama, MMSI, IMO, callsign, atau tujuan (tidak peka huruf besar-kecil).

    Semua kata harus cocok: "tanker sgsin" hanya menampilkan baris yang memuat keduanya.
    IMO dari CSV (9836799.0) dicocokkan sebagai angka bulat.
    """
    kata = str(teks or "").lower().split()
    if not kata:
        return df.copy()
    bagian = []
    for kolom in ("nama", "label", "mmsi", "callsign", "tujuan", "kategori"):
        if kolom in df.columns:
            bagian.append(df[kolom].fillna("").astype(str))
    if "imo" in df.columns:
        imo = pd.to_numeric(df["imo"], errors="coerce")
        bagian.append(imo.map(lambda v: "" if pd.isna(v) else str(int(v))))
    if not bagian:
        return df.iloc[0:0].copy()
    gabung = pd.concat(bagian, axis=1).agg(" ".join, axis=1).str.lower()
    topeng = pd.Series(True, index=df.index)
    for k in kata:
        topeng &= gabung.str.contains(k, regex=False)
    return df[topeng].copy()
