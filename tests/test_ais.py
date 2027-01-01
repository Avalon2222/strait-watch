import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pytest

from src import ais


def fitur(lat=1.2, lon=103.9, **p):
    """Fitur seperti jawaban Open Waters AIS; nilai None dihilangkan, sama seperti API aslinya."""
    isi = {"kind": "vessel", "mmsi": 525019001, "name": "KM SINABUNG", "sog": 12.3, "cog": 245.5, "heading": 240,
           "nav_status": 0, "type": 60, "destination": "BELAWAN", "length": 146, "beam": 22, "draught": 5.9,
           "imo": 9123456, "callsign": "YBAB2", "msg_type": "PositionReport",
           "position_at": "2026-11-02T17:00:01Z", **p}
    return {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {k: v for k, v in isi.items() if v is not None}}


def test_url_area_lintang_dulu_dan_di_bawah_batas_luas():
    assert ais.url_area() == "https://ais.openwaters.io/v1/vessels?bbox=-1.5,95,7.5,105.5&max_age=3h"
    b = ais.BBOX_SELAT
    assert (b["lamax"] - b["lamin"]) * (b["lomax"] - b["lomin"]) <= 100  # batas tanpa kunci


def test_urai_fitur_lengkap():
    b = ais.urai_fitur(fitur())
    assert b["mmsi"] == "525019001" and b["nama"] == "KM SINABUNG"
    assert (b["lat"], b["lon"]) == (1.2, 103.9)
    assert (b["sog_knot"], b["cog"], b["heading"], b["status_nav_kode"]) == (12.3, 245.5, 240, 0)
    assert b["kelas"] == "A"
    assert b["waktu_pesan"] == pd.Timestamp("2026-11-02 17:00:01", tz="UTC")
    assert (b["tipe_kode"], b["tujuan"], b["imo"], b["callsign"]) == (60, "BELAWAN", 9123456, "YBAB2")
    assert (b["panjang_m"], b["lebar_m"], b["sarat_m"]) == (146, 22, 5.9)


def test_urai_kolom_yang_tidak_dikirim_jadi_kosong():
    b = ais.urai_fitur(fitur(name=None, sog=None, cog=None, heading=None, nav_status=None, type=None, destination=None,
                             length=None, beam=None, draught=None, imo=None, callsign=None, position_at=None))
    assert b["nama"] == "" and b["tujuan"] == "" and b["callsign"] == ""
    for k in ("sog_knot", "cog", "heading", "status_nav_kode", "tipe_kode", "imo", "panjang_m", "sarat_m", "waktu_pesan"):
        assert b[k] is None, k


@pytest.mark.parametrize("ubah", [
    {"sog": 102.3, "cog": 360, "heading": 511}, {"sog": -1, "cog": -5, "heading": -10}, {"sog": "x", "cog": float("nan"), "heading": []},
])
def test_urai_nilai_di_luar_standar_dianggap_kosong(ubah):
    b = ais.urai_fitur(fitur(**ubah))
    assert b["sog_knot"] is None and b["cog"] is None and b["heading"] is None


def test_urai_nol_tetap_nol():
    b = ais.urai_fitur(fitur(sog=0, cog=0, heading=0))
    assert (b["sog_knot"], b["cog"], b["heading"]) == (0, 0, 0)


def test_urai_kelas_b():
    assert ais.urai_fitur(fitur(msg_type="StandardClassBPositionReport"))["kelas"] == "B"


@pytest.mark.parametrize("rusak", [
    fitur(lat=91), fitur(lon=181), fitur(lat=0, lon=0), fitur(lat=None), fitur(mmsi=None), fitur(mmsi=0),
    fitur(kind="aton"), {"type": "Feature", "geometry": None, "properties": {"mmsi": 1}}, {}, None, "teks",
])
def test_urai_yang_tidak_dipakai(rusak):
    assert ais.urai_fitur(rusak) is None


def test_urai_kode_teks_desimal_dan_tak_hingga():
    b = ais.urai_fitur(fitur(type="70.0", imo="9123456.0"))
    assert b["tipe_kode"] == 70 and b["imo"] == 9123456
    b = ais.urai_fitur(fitur(type=float("inf"), imo=0))
    assert b["tipe_kode"] is None and b["imo"] is None


def test_ke_dataframe_satu_baris_per_kapal_laporan_terbaru():
    df = ais.ke_dataframe([
        fitur(lat=1.3, position_at="2026-11-02T17:05:00Z"),
        fitur(lat=1.1, position_at="2026-11-02T17:01:00Z"),
        fitur(mmsi=563000001, name="LAIN", type=None, position_at="rusak"),
        fitur(lat=99),
    ], datetime(2026, 11, 2, 17, 6, tzinfo=timezone.utc))
    assert list(df.columns) == ais.KOLOM_POSISI + ais.KOLOM_STATIS[2:]
    baris = df.set_index("mmsi")
    assert len(df) == 2 and baris.loc["525019001", "lat"] == 1.3
    assert pd.isna(baris.loc["563000001", "tipe_kode"]) and pd.isna(baris.loc["563000001", "waktu_pesan"])
    assert set(df["waktu_snapshot"]) == {pd.Timestamp("2026-11-02 17:06", tz="UTC")}


def test_ke_dataframe_kosong():
    df = ais.ke_dataframe([])
    assert df.empty and "mmsi" in df.columns and "tipe_kode" in df.columns


@pytest.mark.parametrize("nilai, harapan", [
    (12, 12.0), ("3.5", 3.5), (None, None), ("abc", None), (float("nan"), None), ([1], None),
])
def test_angka_aman(nilai, harapan):
    assert ais._angka(nilai) == harapan


def test_bersihkan_teks_buang_padding_ais():
    assert ais._bersihkan_teks("SINGAPORE@@@@@@@    ") == "SINGAPORE"
    assert ais._bersihkan_teks(None) == ""
    assert ais._bersihkan_teks(525) == "525"


def test_fitur_contoh_bisa_jadi_json():
    assert json.loads(json.dumps(fitur()))["properties"]["mmsi"] == 525019001


def test_komponen_browser_ada():
    html = (Path(ais.__file__).parent / "ambil_ais" / "index.html").read_text(encoding="utf-8")
    assert "streamlit:componentReady" in html and "streamlit:setComponentValue" in html
