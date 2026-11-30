import numpy as np
import pandas as pd
import pytest

from src import analisis, muat_data


def tabel(baris):
    dasar = {"nama": "", "heading": None, "status_nav_kode": None, "kelas": "A", "waktu_pesan": None,
             "waktu_snapshot": pd.Timestamp("2026-11-02 10:00", tz="UTC"), "tipe_kode": None, "tujuan": None,
             "panjang_m": None, "lebar_m": None, "sarat_m": None, "imo": None, "callsign": None}
    return pd.DataFrame([{**dasar, **b} for b in baris])


@pytest.fixture
def pelabuhan():
    return muat_data.muat_pelabuhan()


@pytest.fixture
def kapal():
    return tabel([
        {"mmsi": "525000001", "nama": "KM INDO", "lat": 1.17, "lon": 104.02, "sog_knot": 12.0, "cog": 300.0, "tipe_kode": 70, "status_nav_kode": 0},
        {"mmsi": "563000001", "nama": "SG TANKER", "lat": 1.25, "lon": 103.70, "sog_knot": 0.1, "cog": 15.0, "heading": 90.0, "tipe_kode": 84, "status_nav_kode": 1},
        {"mmsi": "371000001", "nama": "", "lat": 2.90, "lon": 100.95, "sog_knot": 18.0, "cog": 135.0, "tipe_kode": 80},
        {"mmsi": "002570100", "nama": "COAST", "lat": 1.3, "lon": 103.8, "sog_knot": None, "cog": None},
    ])


def test_haversine_dikenal():
    # Singapura (Pasir Panjang) ke Port Klang kurang lebih 320 km
    d = analisis.haversine_km(1.27, 103.76, 3.0, 101.39)
    assert 310 < d < 335
    assert analisis.haversine_km(1.0, 100.0, 1.0, 100.0) == 0
    v = analisis.haversine_vektor(np.array([1.27]), np.array([103.76]), 3.0, 101.39)
    assert abs(v[0] - d) < 1e-6


@pytest.mark.parametrize("sog, status, fase", [
    (12.0, 0, "Berlayar"), (3.0, 0, "Lambat"), (0.2, 0, "Diam"), (0.2, 1, "Berlabuh jangkar"), (0.0, 5, "Tertambat"),
    (4.0, 7, "Menangkap ikan"), (None, None, "Tidak diketahui"), (float("nan"), 15, "Tidak diketahui"), (7.0, None, "Berlayar"),
])
def test_fase_pelayaran(sog, status, fase):
    assert analisis.fase_pelayaran(sog, status) == fase


def test_perkaya(kapal, pelabuhan):
    d = analisis.perkaya(kapal, pelabuhan)
    r = d.set_index("mmsi")
    assert r.loc["525000001", "bendera"] == "Indonesia"
    assert r.loc["525000001", "kategori"] == "Kargo"
    assert r.loc["525000001", "fase"] == "Berlayar"
    assert r.loc["525000001", "arah"] == 300.0  # bergerak: pakai COG
    assert r.loc["563000001", "arah"] == 90.0   # diam: pakai heading
    assert r.loc["563000001", "fase"] == "Berlabuh jangkar"
    assert r.loc["563000001", "kecepatan_kmh"] == pytest.approx(0.2, abs=0.05)
    assert r.loc["371000001", "label"] == "MMSI 371000001"
    assert r.loc["371000001", "bendera"] == "Panama"
    assert r.loc["525000001", "pelabuhan_terdekat"] == "Pelabuhan Batu Ampar"
    assert r.loc["525000001", "jarak_pelabuhan_km"] < 5
    assert r.loc["002570100", "jenis_mmsi"] == "Stasiun pantai"
    assert "Pelabuhan" in r.loc["371000001", "pelabuhan_terdekat"] or "Port" in r.loc["371000001", "pelabuhan_terdekat"]


def test_perkaya_kosong(pelabuhan):
    d = analisis.perkaya(pd.DataFrame(columns=["mmsi", "nama", "lat", "lon", "sog_knot", "cog", "heading", "status_nav_kode", "tipe_kode"]), pelabuhan)
    assert d.empty and "bendera" in d.columns and "fase" in d.columns


def test_hanya_kapal(kapal, pelabuhan):
    d = analisis.hanya_kapal(analisis.perkaya(kapal, pelabuhan))
    assert "002570100" not in set(d["mmsi"])
    assert len(d) == 3


def test_hitung_unik_dan_ringkasan(kapal, pelabuhan):
    d = analisis.hanya_kapal(analisis.perkaya(kapal, pelabuhan))
    jejak = pd.concat([d, d.assign(waktu_snapshot=pd.Timestamp("2026-11-02 10:01", tz="UTC"))])
    per = analisis.hitung_unik(jejak, "kategori")
    assert per.set_index("kategori").loc["Tanker", "kapal"] == 2  # unik, bukan baris
    assert per["persen"].sum() == pytest.approx(100, abs=0.2)
    r = analisis.ringkasan(jejak)
    assert r["total"] == 3 and r["indonesia"] == 1 and r["tanker"] == 2 and r["kargo"] == 1
    assert r["persen_indonesia"] == pytest.approx(33.3, abs=0.1)
    assert r["bergerak"] == 2 and r["berlabuh"] == 1
    assert analisis.ringkasan(d.iloc[0:0])["total"] == 0


def test_grid_kepadatan(kapal, pelabuhan):
    d = analisis.hanya_kapal(analisis.perkaya(kapal, pelabuhan))
    g = analisis.grid_kepadatan(d, 0.5)
    assert g["titik"].sum() == 3
    assert g.iloc[0]["kapal"] >= g.iloc[-1]["kapal"]
    # dua kapal di sekitar Singapura jatuh ke sel 1.0-1.5 / 103.5-104.0 dan 104.0-104.5
    assert set(g["lat_tengah"]) == {1.25, 2.75}


def test_label_lokasi_dan_sekitar(kapal, pelabuhan):
    titik = muat_data.muat_titik_kunci()
    d = analisis.hanya_kapal(analisis.perkaya(kapal, pelabuhan))
    assert analisis.label_lokasi(2.9, 100.95, pelabuhan, titik).startswith("Dekat One Fathom Bank")
    sekitar = analisis.kapal_di_sekitar(d, 2.88, 100.98, 10)
    assert list(sekitar["mmsi"]) == ["371000001"]
    sibuk = analisis.sibuk_per_titik(d, titik, 25)
    assert sibuk.iloc[0]["kapal"] >= 1 and {"nama", "kapal", "tanker"} <= set(sibuk.columns)


def test_panjang_jejak(kapal, pelabuhan):
    d = analisis.hanya_kapal(analisis.perkaya(kapal, pelabuhan))
    d2 = d.copy()
    d2["waktu_snapshot"] = pd.Timestamp("2026-11-02 10:01", tz="UTC")
    d2.loc[d2["mmsi"] == "525000001", "lon"] += 0.1  # sekitar 11 km ke timur
    pj = analisis.panjang_jejak_km(pd.concat([d, d2]))
    assert pj.iloc[0]["mmsi"] == "525000001"
    assert 10 < pj.iloc[0]["km"] < 12
    assert analisis.panjang_jejak_km(d).empty


def test_di_dalam_kotak():
    df = pd.DataFrame({"lat": [1.0, 20.0], "lon": [100.0, 100.0], "mmsi": ["1", "2"]})
    assert list(analisis.di_dalam_kotak(df)["mmsi"]) == ["1"]



def test_pusat_dan_zoom():
    from src import peta
    df = pd.DataFrame({"lat": [1.2, 1.3, 1.25], "lon": [103.7, 103.9, 103.8]})
    (la, lo), z = peta.pusat_dan_zoom(df)
    assert 1.2 < la < 1.3 and 103.7 < lo < 103.9
    assert 8 <= z <= 11  # kawasan Singapura: dekat
    seluruh = pd.DataFrame({"lat": [5.8, 1.2], "lon": [95.3, 104.0]})
    assert peta.pusat_dan_zoom(seluruh)[1] < z  # seluruh selat: lebih jauh
    assert peta.pusat_dan_zoom(df.iloc[0:0]) == (peta.PUSAT_SELAT, peta.ZOOM_AWAL)


def test_pusat_dan_zoom_lon_kosong():
    from src import peta
    df = pd.DataFrame({"lat": [1.2, 1.3], "lon": [float("nan"), float("nan")]})
    assert peta.pusat_dan_zoom(df) == (peta.PUSAT_SELAT, peta.ZOOM_AWAL)
    campur = pd.DataFrame({"lat": [1.2, float("nan"), 1.3], "lon": [103.7, 103.8, float("nan")]})
    (la, lo), _ = peta.pusat_dan_zoom(campur)
    assert (la, lo) == (1.2, 103.7)


def test_haversine_vektor_acuan_berupa_array():
    lat = np.array([1.0, 2.0, 3.0])
    lon = np.array([100.0, 101.0, 102.0])
    lat0 = np.array([1.5, 2.5, 3.5])
    lon0 = np.array([100.5, 101.5, 102.5])
    hasil = analisis.haversine_vektor(lat, lon, lat0, lon0)
    satu_satu = [analisis.haversine_km(a, b, c, d) for a, b, c, d in zip(lat, lon, lat0, lon0)]
    assert hasil == pytest.approx(satu_satu)


def test_panjang_jejak_banyak_segmen_dan_kapal_satu_titik():
    t = pd.to_datetime(["2026-11-02 10:00", "2026-11-02 10:05", "2026-11-02 10:10"], utc=True)
    jejak = pd.DataFrame({
        "mmsi": ["A", "A", "A", "B"],
        "waktu_snapshot": [t[2], t[0], t[1], t[0]],          # sengaja tidak urut
        "lat": [1.2, 1.0, 1.1, 2.0],
        "lon": [100.0, 100.0, 100.0, 101.0],
        "label": ["Kapal A", "Kapal A", "Kapal A", "Kapal B"],
        "kategori": ["Tanker", "Tanker", "Tanker", "Kargo"],
    })
    pj = analisis.panjang_jejak_km(jejak)
    assert list(pj["mmsi"]) == ["A"]                         # B cuma satu titik, tidak punya segmen
    assert pj.iloc[0]["segmen"] == 2
    assert pj.iloc[0]["km"] == pytest.approx(analisis.haversine_km(1.0, 100.0, 1.2, 100.0), abs=0.1)


def test_kapal_di_sekitar_tepat_di_luar_radius_tidak_masuk():
    # 0,2249 derajat lintang ~ 25,01 km: dulu lolos karena dibulatkan dulu jadi 25,0
    df = pd.DataFrame({"mmsi": ["1", "2"], "lat": [0.2249, 0.1], "lon": [100.0, 100.0]})
    jarak = analisis.haversine_km(0, 100, 0.2249, 100)
    assert 25.0 < jarak < 25.05
    sekitar = analisis.kapal_di_sekitar(df, 0.0, 100.0, 25)
    assert list(sekitar["mmsi"]) == ["2"]


def test_fase_pelayaran_pd_na_dan_teks():
    assert analisis.fase_pelayaran(pd.NA, None) == "Tidak diketahui"
    assert analisis.fase_pelayaran(3.0, pd.NA) == "Lambat"
    assert analisis.fase_pelayaran("12.5", "0") == "Berlayar"
    assert analisis.fase_pelayaran("x", None) == "Tidak diketahui"
    assert analisis.fase_pelayaran(0.0, "1.0") == "Berlabuh jangkar"


def test_pelabuhan_terdekat_abaikan_pelabuhan_tanpa_koordinat():
    kapal = pd.DataFrame({"lat": [1.26], "lon": [103.84]})
    pelabuhan = pd.DataFrame({"nama": ["Rusak", "Singapura", "Port Klang"], "jenis": ["pelabuhan"] * 3,
                              "lat": [np.nan, 1.26, 3.0], "lon": [np.nan, 103.84, 101.4]})
    nama, jarak = analisis.pelabuhan_terdekat(kapal, pelabuhan)
    assert nama.iloc[0] == "Singapura" and jarak.iloc[0] == 0.0
    nama, jarak = analisis.pelabuhan_terdekat(kapal, pelabuhan.iloc[[0]])
    assert nama.iloc[0] is None and np.isnan(jarak.iloc[0])


def test_hitung_unik_teratas_nol_kosong():
    df = pd.DataFrame({"mmsi": ["1", "2", "3"], "bendera": ["Indonesia", "Singapura", "Indonesia"]})
    assert analisis.hitung_unik(df, "bendera", 0).empty
    assert len(analisis.hitung_unik(df, "bendera")) == 2


def test_panjang_jejak_teratas_negatif(kapal, pelabuhan):
    d = analisis.hanya_kapal(analisis.perkaya(kapal, pelabuhan))
    d2 = d.copy()
    d2["waktu_snapshot"] = pd.Timestamp("2026-11-02 10:01", tz="UTC")
    d2["lon"] += 0.1
    assert analisis.panjang_jejak_km(pd.concat([d, d2]), teratas=-1).empty


def test_kapal_di_sekitar_ambil_posisi_terdekat_sebelum_pembulatan():
    derajat_per_km = 1 / 111.195
    df = pd.DataFrame({
        "mmsi": ["525000001", "525000001"],
        "lat": [1.24 * derajat_per_km, 1.16 * derajat_per_km],
        "lon": [104.0, 104.0],
        "posisi": ["jauh", "dekat"],
    })
    hasil = analisis.kapal_di_sekitar(df, 0.0, 104.0, 25)
    assert hasil["posisi"].tolist() == ["dekat"]
    assert hasil["jarak_km"].tolist() == [1.2]
    assert "_jarak" not in hasil


def test_sibuk_per_titik_seri_diurutkan_menurut_nama():
    nama = [f"Titik {i:02d}" for i in range(60)][::-1]
    titik = pd.DataFrame({"nama": nama, "negara": "ID", "lat": [10.0 + i * 0.01 for i in range(60)], "lon": 120.0})
    kapal = pd.DataFrame({"mmsi": ["525000001"], "lat": [0.0], "lon": [104.0]})
    hasil = analisis.sibuk_per_titik(kapal, titik, 25)
    assert hasil["nama"].tolist() == sorted(nama)


def test_panjang_jejak_seri_diurutkan_menurut_mmsi():
    # 200 kapal, sebagian besar diam (0 km): urutan seri dulu ikut acak dari quicksort
    t = pd.to_datetime(["2026-11-02 10:00", "2026-11-02 10:05"], utc=True)
    baris = []
    for i in range(200):
        geser = 0.01 * (i % 3 == 0)
        for k, w in enumerate(t):
            baris.append({"mmsi": f"{i:09d}", "waktu_snapshot": w, "lat": 1.0 + k * geser, "lon": 100.0,
                          "label": f"Kapal {i}", "kategori": "Kargo"})
    pj = analisis.panjang_jejak_km(pd.DataFrame(baris)[::-1], teratas=200)
    for _, grup in pj.groupby("km", sort=False):
        assert list(grup["mmsi"]) == sorted(grup["mmsi"])
    assert list(pj["km"]) == sorted(pj["km"], reverse=True)


def test_fase_pelayaran_status_tak_hingga():
    # status inf dulu membuat int() melempar OverflowError dan seluruh tabel gagal diperkaya
    assert analisis.fase_pelayaran(12.0, float("inf")) == "Berlayar"
    assert analisis.fase_pelayaran(0.0, float("-inf")) == "Diam"


@pytest.mark.parametrize("mentah, hasil", [
    ("SGSIN", "Singapura"), ("SG SIN", "Singapura"), ("S'PORE", "Singapura"), ("singapore- aew", "Singapura"),
    ("CNXMN>SGSIN", "Singapura"), ("CNZOS=>SGSIN", "Singapura"), ("PEBG\"C\"", "Singapura"), ("SG_PEBGA", "Singapura"),
    ("AWPB", "Singapura"), ("id btm", "Batam"), ("PORT KLANG", "Port Klang"), ("MYTPP", "Tanjung Pelepas"),
    ("FOR ORDERS", "Menunggu perintah"), ("  mina  al fahl ", "MINA AL FAHL"), ("", None), (None, None),
])
def test_rapikan_tujuan(mentah, hasil):
    assert analisis.rapikan_tujuan(mentah) == hasil


def test_rapikan_tujuan_tidak_menelan_kata_mirip():
    # "SGP" bukan alias; "SEMARANG" diawali "S" tapi bukan Singapura
    assert analisis.rapikan_tujuan("SEMARANG") == "SEMARANG"
    assert analisis.rapikan_tujuan("AEGEAN SEA") == "AEGEAN SEA"


def test_cari_kapal_nama_mmsi_imo(kapal):
    df = kapal.assign(imo=[None, 9836799.0, None, None], tujuan=[None, "SGSIN", "PEBGA", None])
    assert list(analisis.cari_kapal(df, "sg tanker")["mmsi"]) == ["563000001"]
    assert list(analisis.cari_kapal(df, "9836799")["mmsi"]) == ["563000001"]
    assert list(analisis.cari_kapal(df, "371000")["mmsi"]) == ["371000001"]
    assert list(analisis.cari_kapal(df, "PEBGA")["mmsi"]) == ["371000001"]
    assert len(analisis.cari_kapal(df, "")) == len(df)
    assert analisis.cari_kapal(df, "indo sgsin").empty
