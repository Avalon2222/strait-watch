"""Smoke test aplikasi: setiap halaman berjalan tanpa error dan setiap grafik punya ringkasan teks."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


@pytest.fixture(scope="module")
def per_halaman():
    """Jalankan app sekali, lalu buka setiap halaman lewat kontrol navigasi."""
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    hasil = {}
    for halaman in at.get("button_group")[0].options:
        at.get("button_group")[0].set_value(halaman).run()
        hasil[halaman] = {
            "error": [e.value for e in at.exception],
            "grafik": len(at.get("plotly_chart")),
            "ringkasan": [c.value for c in at.caption if c.value.startswith("♿")],
        }
    return hasil


def test_semua_halaman_jalan_tanpa_error(per_halaman):
    assert len(per_halaman) >= 5
    for halaman, isi in per_halaman.items():
        assert not isi["error"], (halaman, isi["error"])


def test_setiap_grafik_punya_ringkasan_teks(per_halaman):
    assert sum(isi["grafik"] for isi in per_halaman.values()) > 0
    for halaman, isi in per_halaman.items():
        assert len(isi["ringkasan"]) == isi["grafik"], halaman


def test_halaman_lalu_lintas_merangkum_transit(per_halaman):
    teks = " ".join(per_halaman["📈 Strait traffic"]["ringkasan"])
    assert "Transit harian Selat Malaka" in teks
