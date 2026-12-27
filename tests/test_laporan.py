"""Tes src/laporan.py: cek kualitas, laporan Markdown, teks bagikan."""
import pandas as pd

from src import analisis, laporan
from tests.test_analisis import kapal, pelabuhan, tabel  # noqa: F401  (fixture)


def _idx(hasil: pd.DataFrame) -> pd.DataFrame:
    return hasil.set_index("pemeriksaan")


def test_cek_kualitas_snapshot_contoh(kapal, pelabuhan):
    d = analisis.perkaya(kapal, pelabuhan)
    hasil = _idx(laporan.cek_kualitas(d))
    assert hasil.loc["Jumlah kapal", "nilai"] == "4"
    assert hasil.loc["MMSI ganda", "status"] == "ok"
    assert hasil.loc["Koordinat kosong atau di luar jangkauan", "status"] == "ok"
    assert hasil.loc["Nama kapal kosong", "nilai"] == "1 (25%)" and hasil.loc["Nama kapal kosong", "status"] == "ok"


def test_cek_kualitas_menangkap_masalah(kapal, pelabuhan):
    rusak = analisis.perkaya(kapal, pelabuhan)
    rusak.loc[1, "mmsi"] = "525000001"
    rusak.loc[2, "mmsi"] = "12345"
    rusak.loc[3, "lon"] = 200.0
    rusak.loc[0, "sog_knot"] = 75.0
    rusak.loc[[0, 1, 2], "nama"] = ""
    hasil = _idx(laporan.cek_kualitas(rusak))
    assert hasil.loc["MMSI ganda", "nilai"] == "1"
    assert hasil.loc["MMSI bukan 9 digit", "nilai"] == "1"
    assert hasil.loc["Koordinat kosong atau di luar jangkauan", "status"] == "perhatian"
    assert hasil.loc["Kecepatan negatif atau > 60 knot", "nilai"] == "1"
    assert hasil.loc["Nama kapal kosong", "nilai"] == "3 (75%)" and hasil.loc["Nama kapal kosong", "status"] == "perhatian"


def test_cek_kualitas_kosong(kapal):
    hasil = laporan.cek_kualitas(kapal.iloc[0:0])
    assert len(hasil) == 1 and hasil.iloc[0]["status"] == "perhatian"


def test_laporan_markdown_lengkap(kapal, pelabuhan):
    d = analisis.perkaya(kapal, pelabuhan)
    teks = laporan.laporan_markdown(d)
    assert teks.startswith("# Strait Watch: snapshot Selat Malaka (02 Nov 2026 17:00 WIB)")
    assert "Kapal terpantau: **4**" in teks
    assert "| Indonesia | 1 |" in teks and "| Kargo | 1 |" in teks
    assert "## Fase pelayaran" in teks


def test_laporan_markdown_kosong(kapal):
    teks = laporan.laporan_markdown(kapal.iloc[0:0])
    assert teks.startswith("# Strait Watch: snapshot Selat Malaka\n") and "Tidak ada kapal" in teks


def test_teks_bagikan_lengkap_dan_dipotong(kapal, pelabuhan):
    d = analisis.perkaya(kapal, pelabuhan)
    teks = laporan.teks_bagikan(d)
    assert teks.startswith("Strait Watch: 4 kapal terpantau di Selat Malaka, 2 tanker dan 1 kargo dari")
    assert teks.endswith("#AIS #SelatMalaka") and len(teks) <= 280
    pendek = laporan.teks_bagikan(d, batas=40)
    assert len(pendek) <= 40 and pendek.endswith("…")


def test_teks_bagikan_kosong(kapal):
    assert "tidak ada kapal" in laporan.teks_bagikan(kapal.iloc[0:0])


def test_angka_ribuan_memakai_titik(kapal, pelabuhan):
    satu = analisis.perkaya(kapal, pelabuhan).iloc[[0]]
    banyak = pd.concat([satu.assign(mmsi=str(525_000_000 + i)) for i in range(1234)], ignore_index=True)
    assert "Kapal terpantau: **1.234** dari" in laporan.laporan_markdown(banyak)
    assert laporan.teks_bagikan(banyak).startswith("Strait Watch: 1.234 kapal terpantau")
