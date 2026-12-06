"""Tes skrip scripts/perbarui_portwatch.py saat server PortWatch bermasalah, tanpa internet."""

import importlib.util
from datetime import date
from pathlib import Path

import pandas as pd

PATH = Path(__file__).resolve().parents[1] / "scripts" / "perbarui_portwatch.py"
spec = importlib.util.spec_from_file_location("perbarui_portwatch", PATH)
pp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pp)


def _csv(tmp_path, tanggal):
    pd.DataFrame({"tanggal": tanggal, "selat": "Selat Malaka"}).to_csv(tmp_path / "portwatch_harian.csv", index=False)
    return tmp_path / "portwatch_harian.csv"


def test_umur_data_dari_tanggal_terbaru(tmp_path):
    p = _csv(tmp_path, ["2026-11-01", "2026-11-15", "2026-11-10"])
    assert pp.umur_data(p, date(2026, 12, 6)) == 21


def test_umur_data_none_bila_file_tidak_ada(tmp_path):
    assert pp.umur_data(tmp_path / "kosong.csv") is None


def _gagal(*args, **kwargs):
    raise pp.portwatch.PortWatchError("1 halaman PortWatch tetap gagal")


def test_server_gagal_data_lama_segar_tetap_sukses_dan_tidak_ditimpa(tmp_path, monkeypatch):
    p = _csv(tmp_path, [date.today().isoformat()])
    isi = p.read_text()
    monkeypatch.setattr(pp, "DIR_DATA", tmp_path)
    monkeypatch.setattr(pp.portwatch, "ambil_harian", _gagal)
    assert pp.main([]) == 0
    assert p.read_text() == isi


def test_server_gagal_data_lama_basi_tetap_merah(tmp_path, monkeypatch):
    _csv(tmp_path, ["2020-01-01"])
    monkeypatch.setattr(pp, "DIR_DATA", tmp_path)
    monkeypatch.setattr(pp.portwatch, "ambil_harian", _gagal)
    assert pp.main([]) == 1
