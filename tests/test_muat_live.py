"""Jalur cadangan ``muat_live_atau_sampel``: live berhasil, live kosong, dan live gagal."""

from src import ais_browser, muat_data
from tests.test_ais import fitur


def test_live_berhasil():
    df, sumber, pesan = muat_data.muat_live_atau_sampel({"nomor": 1, "fitur": [fitur()], "galat": []})
    assert sumber == "live"
    assert list(df["mmsi"]) == ["525019001"]
    assert "1 kapal" in pesan and "Open Waters AIS" in pesan


def test_live_di_luar_kotak_jatuh_ke_sampel():
    df, sumber, pesan = muat_data.muat_live_atau_sampel({"fitur": [fitur(lat=-30.0, lon=20.0)], "galat": []})
    assert sumber == "sampel" and not df.empty
    assert "tidak ada posisi" in pesan and "sampel offline" in pesan


def test_live_gagal_jatuh_ke_sampel():
    df, sumber, pesan = muat_data.muat_live_atau_sampel({"fitur": [], "galat": ["HTTP 429"]})
    assert sumber == "sampel" and not df.empty
    assert "HTTP 429" in pesan and "sampel offline" in pesan


def test_jawaban_browser_hanya_untuk_nomor_yang_diminta(monkeypatch):
    jawaban = {"nomor": 1, "fitur": [], "galat": []}
    monkeypatch.setattr(ais_browser, "_komponen", lambda **kw: jawaban)
    assert ais_browser.ambil(["u"], 1) == jawaban
    assert ais_browser.ambil(["u"], 2) is None  # Refresh ditekan, jawaban lama belum diganti
    monkeypatch.setattr(ais_browser, "_komponen", lambda **kw: None)
    assert ais_browser.ambil(["u"], 1) is None
