import numpy as np
import pandas as pd
import pytest

from src import muat_data, portwatch


def data_buatan(hari=400):
    tanggal = pd.date_range("2025-01-01", periods=hari, freq="D")
    baris = []
    for i, t in enumerate(tanggal):
        malaka = 220 + (60 if i == hari - 10 else 0)  # satu lonjakan
        for portid, nama, total in [("chokepoint5", "Malacca Strait", malaka), ("chokepoint19", "Sunda Strait", 30)]:
            baris.append({"date": t.strftime("%Y-%m-%d"), "portid": portid, "portname": nama,
                          "n_tanker": total * 0.4, "n_container": total * 0.25, "n_dry_bulk": total * 0.25,
                          "n_general_cargo": total * 0.08, "n_roro": total * 0.02, "n_total": total,
                          "capacity": total * 40000, "capacity_tanker": total * 20000})
    return portwatch.rapikan(pd.DataFrame(baris))


def test_rapikan():
    d = data_buatan(10)
    assert list(d.columns) == portwatch.KOLOM
    assert set(d["selat"]) == {"Selat Malaka", "Selat Sunda"}
    assert pd.api.types.is_datetime64_any_dtype(d["tanggal"])
    assert d["tanggal"].is_monotonic_increasing
    assert portwatch.rapikan(pd.DataFrame()).empty


def test_rapikan_tanpa_portname_untuk_port_tak_dikenal():
    baris = [{"date": "2025-01-01", "portid": "chokepoint99", "n_tanker": 1, "n_container": 0,
              "n_dry_bulk": 0, "n_general_cargo": 0, "n_roro": 0, "n_total": 1,
              "capacity": 1, "capacity_tanker": 1}]
    d = portwatch.rapikan(pd.DataFrame(baris))
    assert d.iloc[0]["selat"] == "chokepoint99"


def test_rapikan_buang_duplikat():
    d = data_buatan(3)
    dobel = pd.concat([d, d]).rename(columns={"tanggal": "date"})
    assert len(portwatch.rapikan(dobel)) == len(d)


def test_semua_selat_punya_nama_dan_grup():
    for info in portwatch.SELAT.values():
        assert info["nama"] and info["grup"] in ("Indonesia", "Pembanding")


def test_tren_dan_per_tahun():
    d = data_buatan()
    t = portwatch.tren(d, "chokepoint5", 30)
    assert len(t) == 400 and t["rata_bergerak"].iloc[14:].notna().all()
    pt = portwatch.per_tahun(d)
    assert set(pt["tahun"]) == {2025, 2026}
    sunda = pt[(pt["selat"] == "Selat Sunda") & (pt["tahun"] == 2025)].iloc[0]
    assert sunda["rata_harian"] == 30 and sunda["hari"] == 365


def test_komposisi_jumlah_100_persen():
    k = portwatch.komposisi(data_buatan(), "chokepoint5", 365)
    assert k.iloc[0]["jenis"] == "Tanker"
    assert k["persen"].sum() == pytest.approx(100, abs=0.5)
    assert portwatch.komposisi(data_buatan(), "chokepointX").empty


def test_bandingkan():
    b = portwatch.bandingkan(data_buatan(), 365)
    assert list(b["selat"]) == ["Selat Malaka", "Selat Sunda"]
    assert b.iloc[0]["persen_tanker"] == pytest.approx(40, abs=0.1)
    assert b.set_index("selat").loc["Selat Sunda", "alki"] == "ALKI I"


def test_bandingkan_selat_sepi_tidak_inf():
    d = data_buatan(30)
    d.loc[d["portid"] == "chokepoint19", ["n_total", "n_tanker"]] = 0
    b = portwatch.bandingkan(d, 30).set_index("selat")
    assert pd.isna(b.loc["Selat Sunda", "persen_tanker"])
    assert not np.isinf(b["persen_tanker"].fillna(0)).any()


def test_anomali_menemukan_lonjakan():
    a = portwatch.anomali(data_buatan(), "chokepoint5")
    assert len(a) == 1
    assert a.iloc[0]["n_total"] == 280
    # Deret yang benar-benar konstan tidak punya simpangan: tidak boleh ada anomali palsu
    assert portwatch.anomali(data_buatan(), "chokepoint19").empty


def test_snapshot_repo_valid():
    df = muat_data.muat_portwatch()
    if df.empty:
        pytest.skip("snapshot PortWatch belum diunduh")
    assert set(df["portid"]) <= set(portwatch.SELAT)
    assert (df["n_total"] >= 0).all()
    assert not df.duplicated(["portid", "tanggal"]).any()


def test_anomali_tidak_menghasilkan_z_tak_hingga():
    a = portwatch.anomali(data_buatan(), "chokepoint5")
    assert np.isfinite(a["z"]).all()
    assert a.iloc[0]["z"] == 60.0


def test_rapikan_tanggal_epoch_milidetik_arcgis():
    baris = [{"date": 1735689600000, "portid": "chokepoint5", "portname": "Malacca Strait", "n_tanker": 1,
              "n_container": 2, "n_dry_bulk": 0, "n_general_cargo": 0, "n_roro": 0, "n_total": 3,
              "capacity": 0, "capacity_tanker": 0}]
    d = portwatch.rapikan(pd.DataFrame(baris))
    assert d.loc[0, "tanggal"] == pd.Timestamp("2025-01-01")


def test_tren_jendela_berbasis_kalender_saat_ada_hari_bolong():
    tanggal = list(pd.date_range("2025-01-01", periods=4, freq="D")) + list(pd.date_range("2025-03-01", periods=2, freq="D"))
    df = pd.DataFrame({"tanggal": tanggal, "portid": "chokepoint5", "n_total": [100.0] * 4 + [10.0] * 2})
    t = portwatch.tren(df, "chokepoint5", jendela=4)
    # 2 Maret hanya dirata-rata dengan 1-2 Maret, bukan dengan hari-hari Januari (dulu hasilnya 55).
    assert t["rata_bergerak"].iloc[-1] == 10.0


def test_rapikan_kolom_jenis_hilang_diisi_nan():
    d = portwatch.rapikan(pd.DataFrame([{"date": "2025-01-01", "portid": "chokepoint5", "n_tanker": 5, "n_total": 9}]))
    assert list(d.columns) == portwatch.KOLOM
    assert d.loc[0, "n_tanker"] == 5 and d.loc[0, "n_total"] == 9
    assert np.isnan(d.loc[0, "n_roro"]) and np.isnan(d.loc[0, "capacity"])


def test_bandingkan_seri_diurutkan_menurut_nama_selat():
    tanggal = pd.Timestamp("2025-01-01")
    baris = [{"tanggal": tanggal, "portid": p, "selat": n, "n_total": 50.0, "n_tanker": 10.0}
             for p, n in [("chokepoint5", "Selat Malaka"), ("chokepoint15", "Selat Lombok"), ("chokepoint19", "Selat Sunda")]]
    hasil = portwatch.bandingkan(pd.DataFrame(baris), 30)
    assert hasil["selat"].tolist() == ["Selat Lombok", "Selat Malaka", "Selat Sunda"]


@pytest.mark.parametrize("hari", [0, -5])
def test_jendela_hari_kurang_dari_satu_ditolak(hari):
    d = data_buatan(10)
    with pytest.raises(ValueError):
        portwatch.komposisi(d, "chokepoint5", hari)
    with pytest.raises(ValueError):
        portwatch.bandingkan(d, hari)


def test_rapikan_epoch_dengan_satu_tanggal_kosong():
    dasar = {"portid": "chokepoint5", "n_tanker": 1, "n_container": 0, "n_dry_bulk": 0, "n_general_cargo": 0,
             "n_roro": 0, "n_total": 1, "capacity": 1, "capacity_tanker": 1}
    epoch = int(pd.Timestamp("2025-03-01").timestamp() * 1000)
    d = portwatch.rapikan(pd.DataFrame([{**dasar, "date": epoch}, {**dasar, "date": None}]))
    assert d["tanggal"].dropna().tolist() == [pd.Timestamp("2025-03-01")]


def test_tren_melewati_tanggal_kosong():
    df = pd.DataFrame({
        "tanggal": pd.to_datetime(["2025-01-01", None, "2025-01-02"]),
        "portid": "chokepoint5", "n_total": [10.0, 99.0, 20.0],
    })
    t = portwatch.tren(df, "chokepoint5", jendela=2)
    assert len(t) == 2
    assert t["rata_bergerak"].tolist() == [10.0, 15.0]


def test_komposisi_mengabaikan_inf():
    d = data_buatan(5)
    d.loc[d.index[d["portid"] == "chokepoint5"][0], "n_tanker"] = np.inf
    k = portwatch.komposisi(d, "chokepoint5").set_index("jenis")
    assert (k["kapal"] >= 0).all()
    assert k.loc["Kontainer", "kapal"] == 275
    assert k["persen"].sum() == pytest.approx(100, abs=0.2)


def test_rapikan_jumlah_tak_hingga_jadi_kosong():
    baris = [{"date": "2025-01-01", "portid": "chokepoint5", "n_tanker": "inf", "n_total": 9},
             {"date": "2025-01-02", "portid": "chokepoint5", "n_tanker": 4, "n_total": float("-inf")}]
    d = portwatch.rapikan(pd.DataFrame(baris))
    assert np.isnan(d.loc[0, "n_tanker"]) and np.isnan(d.loc[1, "n_total"])
    assert portwatch.per_tahun(d)["rata_harian"].tolist() == [9.0]


def test_per_tahun_tanggal_kosong_tahun_tetap_bulat():
    d = pd.DataFrame({
        "tanggal": [pd.Timestamp("2024-01-01"), pd.NaT, pd.Timestamp("2025-01-01")],
        "portid": "chokepoint5", "selat": "Selat Malaka", "n_total": [10.0, 99.0, 20.0],
    })
    hasil = portwatch.per_tahun(d)
    assert pd.api.types.is_integer_dtype(hasil["tahun"])
    assert hasil["tahun"].tolist() == [2024, 2025]
    assert hasil["rata_harian"].tolist() == [10.0, 20.0]


@pytest.mark.parametrize("fungsi", ["tren", "anomali"])
@pytest.mark.parametrize("jendela", [0, -3])
def test_jendela_tidak_masuk_akal_ditolak(fungsi, jendela):
    d = pd.DataFrame({
        "tanggal": pd.date_range("2024-01-01", periods=40), "portid": "chokepoint5",
        "selat": "Selat Malaka", "n_total": np.arange(40.0), "n_tanker": 1.0,
    })
    with pytest.raises(ValueError, match="jendela minimal"):
        getattr(portwatch, fungsi)(d, "chokepoint5", jendela)


def test_rapikan_portid_berspasi():
    mentah = pd.DataFrame({
        "date": [1704067200000, 1704153600000], "portid": [" chokepoint5 ", "chokepoint5"],
        "portname": ["Malacca Strait", "Malacca Strait"], "n_total": [100, 110],
    })
    d = portwatch.rapikan(mentah)
    assert d["portid"].tolist() == ["chokepoint5", "chokepoint5"]
    assert d["selat"].tolist() == ["Selat Malaka", "Selat Malaka"]
    assert len(portwatch.tren(d, "chokepoint5", 1)) == 2


def test_pola_mingguan_tujuh_hari_dan_selisih():
    df = data_buatan(28)
    # Jadikan semua hari Minggu (dayofweek 6) dua kali lebih ramai di Selat Sunda.
    minggu = (df["portid"] == "chokepoint19") & (df["tanggal"].dt.dayofweek == 6)
    df.loc[minggu, "n_total"] = 60
    hasil = portwatch.pola_mingguan(df, "chokepoint19")
    assert list(hasil["hari"]) == portwatch.NAMA_HARI
    assert hasil.loc[6, "rata_harian"] == pytest.approx(60.0)
    assert hasil.loc[0, "rata_harian"] == pytest.approx(30.0)
    # Rata-rata pekan = (6*30 + 60)/7; Minggu di atasnya, Senin di bawahnya.
    assert hasil.loc[6, "selisih_persen"] > 0 > hasil.loc[0, "selisih_persen"]


def test_pola_mingguan_selat_tanpa_data():
    hasil = portwatch.pola_mingguan(data_buatan(10), "chokepoint6")
    assert len(hasil) == 7 and hasil["rata_harian"].isna().all()
    with pytest.raises(ValueError):
        portwatch.pola_mingguan(data_buatan(10), "chokepoint5", hari_terakhir=0)


def test_bandingkan_dua_selat_rasio_dan_korelasi():
    df = data_buatan(60)
    # Buat Sunda ikut naik-turun bersama Malaka supaya korelasinya positif kuat.
    goyang = np.sin(np.arange(60) / 3) * 10
    df["n_total"] = df["n_total"].astype(float)
    df.loc[df["portid"] == "chokepoint5", "n_total"] = 220 + goyang
    df.loc[df["portid"] == "chokepoint19", "n_total"] = 30 + goyang / 5
    hasil = portwatch.bandingkan_dua_selat(df, "chokepoint5", "chokepoint19", 365)
    assert hasil["a"]["selat"] == "Selat Malaka" and hasil["b"]["selat"] == "Selat Sunda"
    assert hasil["rasio"] == pytest.approx(220 / 30, rel=0.02)
    assert hasil["korelasi"] > 0.99
    assert hasil["a"]["persen_tanker"] == pytest.approx(40.0, abs=1.0)


def test_bandingkan_dua_selat_data_pendek_tanpa_korelasi():
    hasil = portwatch.bandingkan_dua_selat(data_buatan(5), "chokepoint5", "chokepoint19")
    assert hasil["hari_bersama"] == 5 and np.isnan(hasil["korelasi"])
    kosong = portwatch.bandingkan_dua_selat(data_buatan(5), "chokepoint5", "chokepoint6")
    assert np.isnan(kosong["rasio"])


def test_temuan_cepat_portwatch():
    df = data_buatan(400)
    # 30 hari terakhir Malaka dibuat 10% lebih ramai dari tahun lalu.
    df["n_total"] = df["n_total"].astype(float)
    akhir = df["tanggal"].max()
    baru = (df["portid"] == "chokepoint5") & (df["tanggal"] > akhir - pd.Timedelta(days=30))
    df.loc[baru, "n_total"] = 242.0
    kalimat = portwatch.temuan_cepat(df)
    assert kalimat[0].startswith("Selat tersibuk setahun terakhir: Selat Malaka")
    assert kalimat[1].startswith("Jalur ALKI teramai: Selat Sunda (ALKI I)")
    assert kalimat[2] == "Selat Malaka 30 hari terakhir naik 10.0% dibanding periode yang sama tahun lalu."


def test_temuan_cepat_kosong():
    assert portwatch.temuan_cepat(data_buatan(1).iloc[0:0]) == []
