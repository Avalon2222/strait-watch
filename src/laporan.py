"""Laporan dan pemeriksaan kualitas snapshot AIS.

Fungsi murni (tanpa Streamlit) supaya mudah diuji: memeriksa kesehatan snapshot kapal, menyusun laporan
Markdown, dan membuat teks ringkas yang siap dibagikan.
"""
from __future__ import annotations

import pandas as pd

from src import analisis
from src import mmsi as km


def cek_kualitas(df: pd.DataFrame) -> pd.DataFrame:
    """Pemeriksaan kualitas snapshot kapal: kolom pemeriksaan, nilai, status ("ok" / "perhatian")."""
    baris: list[tuple[str, str, str]] = []

    def catat(nama: str, nilai: int | float | str, bermasalah: bool) -> None:
        baris.append((nama, str(nilai), "perhatian" if bermasalah else "ok"))

    catat("Jumlah kapal", len(df), len(df) == 0)
    if df.empty:
        return pd.DataFrame(baris, columns=["pemeriksaan", "nilai", "status"])

    dobel = int(df["mmsi"].duplicated().sum())
    catat("MMSI ganda", dobel, dobel > 0)

    mmsi_pendek = int((~df["mmsi"].astype(str).str.fullmatch(r"\d{9}")).sum())
    catat("MMSI bukan 9 digit", mmsi_pendek, mmsi_pendek > 0)

    lat = pd.to_numeric(df["lat"], errors="coerce")
    lon = pd.to_numeric(df["lon"], errors="coerce")
    koordinat_aneh = int((lat.isna() | lon.isna() | (lat.abs() > 90) | (lon.abs() > 180)).sum())
    catat("Koordinat kosong atau di luar jangkauan", koordinat_aneh, koordinat_aneh > 0)

    sog = pd.to_numeric(df["sog_knot"], errors="coerce")
    sog_aneh = int(((sog < 0) | (sog > 60)).sum())
    catat("Kecepatan negatif atau > 60 knot", sog_aneh, sog_aneh > 0)

    nama_kosong = int(df["nama"].fillna("").astype(str).str.strip().eq("").sum())
    catat("Nama kapal kosong", f"{nama_kosong} ({nama_kosong / len(df) * 100:.0f}%)", nama_kosong / len(df) > 0.5)

    if "kategori" in df.columns:
        tanpa_tipe = int((df["kategori"] == km.TIDAK_DIKETAHUI).sum())
        catat("Tipe kapal tidak diketahui", f"{tanpa_tipe} ({tanpa_tipe / len(df) * 100:.0f}%)", tanpa_tipe / len(df) > 0.5)

    return pd.DataFrame(baris, columns=["pemeriksaan", "nilai", "status"])
