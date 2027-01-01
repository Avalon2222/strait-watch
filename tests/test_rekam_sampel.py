"""Tes perekam sampel offline (scripts/rekam_sampel.py), tanpa koneksi internet."""

import importlib.util
from datetime import datetime, timezone
from pathlib import Path

import pytest

from src import muat_data
from tests.test_ais import fitur

PATH = Path(__file__).resolve().parents[1] / "scripts" / "rekam_sampel.py"
spec = importlib.util.spec_from_file_location("rekam_sampel", PATH)
rs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rs)

T0 = datetime(2026, 11, 13, 15, 0, tzinfo=timezone.utc)
T1 = datetime(2026, 11, 13, 15, 1, tzinfo=timezone.utc)


def test_rapikan_posisi_saring_kotak_urut_dan_bulatkan():
    baris = [
        {"mmsi": "2", "lat": 1.2345678, "lon": 103.9, "waktu_snapshot": T1},
        {"mmsi": "1", "lat": 2.0, "lon": 101.123456789, "waktu_snapshot": T1},
        {"mmsi": "3", "lat": 1.3, "lon": 103.8, "waktu_snapshot": T0},
        {"mmsi": "9", "lat": -6.1, "lon": 106.8, "waktu_snapshot": T0},   # Jakarta, di luar kotak Selat
    ]
    df = rs.rapikan_posisi(baris)
    assert df["mmsi"].tolist() == ["3", "1", "2"]
    assert df.loc[2, "lat"] == 1.23457 and df.loc[1, "lon"] == 101.12346


def test_rapikan_posisi_rekaman_kosong_tetap_berkolom():
    df = rs.rapikan_posisi([])
    assert df.empty
    assert {"mmsi", "lat", "lon", "waktu_snapshot"} <= set(df.columns)


def test_rekam_dengan_jawaban_tiruan(tmp_path, monkeypatch):
    jawaban = [[fitur(lat=1.2), fitur(mmsi=533000001, lat=-6.1, lon=106.8)], OSError("putus"), [fitur(lat=1.3)]]
    jeda = []

    def palsu(kontak):
        assert kontak == "kontak-uji"
        isi = jawaban.pop(0)
        if isinstance(isi, Exception):
            raise isi
        return isi

    monkeypatch.setattr(rs, "ambil", palsu)
    monkeypatch.setattr(rs.time, "sleep", jeda.append)
    df_pos, df_stat = rs.rekam("kontak-uji", 180, 60, tmp_path)
    assert jeda == [60, 60]
    assert sorted(df_pos["lat"]) == [1.2, 1.3]          # Jakarta di luar kotak, snapshot kedua gagal
    assert set(df_stat["mmsi"]) == {"525019001", "533000001"}
    assert (tmp_path / "posisi.csv").exists() and (tmp_path / "kapal_statis.csv").exists()


def test_rekam_gagal_total_tidak_menimpa_sampel(tmp_path, monkeypatch):
    (tmp_path / "posisi.csv").write_text("lama")
    monkeypatch.setattr(rs, "ambil", lambda kontak: [])
    with pytest.raises(SystemExit):
        rs.rekam("kontak-uji", 1, 60, tmp_path)
    assert (tmp_path / "posisi.csv").read_text() == "lama"


def test_rekaman_bisa_dibaca_sebagai_sampel(tmp_path, monkeypatch):
    monkeypatch.setattr(rs, "ambil", lambda kontak: [fitur()])
    rs.rekam("kontak-uji", 1, 60, tmp_path)
    df = muat_data.muat_sampel(tmp_path / "posisi.csv", tmp_path / "kapal_statis.csv")
    assert list(df["nama"]) == ["KM SINABUNG"] and df.loc[0, "tipe_kode"] == 60
