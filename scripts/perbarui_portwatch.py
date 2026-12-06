"""Mengunduh ulang data transit harian IMF PortWatch ke data/portwatch_harian.csv.

    python scripts/perbarui_portwatch.py            # sejak 2019
    python scripts/perbarui_portwatch.py --sejak 2023-01-01

Server PortWatch (ArcGIS) kadang menolak beberapa halaman berturut-turut. Kalau itu terjadi, data lama
tidak ditimpa dan skrip tetap selesai dengan sukses, selama data lama belum terlalu basi (lihat BATAS_HARI).
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import portwatch  # noqa: E402

DIR_DATA = Path(__file__).resolve().parent.parent / "data"
# PortWatch sendiri telat sekitar seminggu, jadi data lama yang umurnya di bawah ini masih wajar
BATAS_HARI = 30


def umur_data(path: Path, hari_ini: date | None = None) -> int | None:
    """Selisih hari antara hari ini dan tanggal terbaru di CSV harian. None bila file tidak terbaca."""
    try:
        terbaru = pd.read_csv(path, usecols=["tanggal"])["tanggal"].max()
    except (OSError, ValueError, KeyError):
        return None
    if pd.isna(terbaru):
        return None
    return ((hari_ini or date.today()) - pd.Timestamp(terbaru).date()).days


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sejak", default="2019-01-01")
    args = p.parse_args(argv)
    try:
        df = portwatch.ambil_harian(sejak=args.sejak)
        ring = portwatch.ambil_ringkasan_tahunan()
    except portwatch.PortWatchError as e:
        umur = umur_data(DIR_DATA / "portwatch_harian.csv")
        if umur is not None and umur <= BATAS_HARI:
            print(f"::warning::PortWatch lagi bermasalah ({e}). Data lama ({umur} hari) dipakai dulu.")
            return 0
        print(f"::error::PortWatch gagal dan data lama sudah {umur} hari: {e}")
        return 1
    df["tanggal"] = df["tanggal"].dt.strftime("%Y-%m-%d")
    df.to_csv(DIR_DATA / "portwatch_harian.csv", index=False)
    print(f"{len(df):,} baris, {df['selat'].nunique()} selat, {df['tanggal'].min()} s.d. {df['tanggal'].max()}")
    ring.to_csv(DIR_DATA / "portwatch_chokepoint.csv", index=False)
    print(f"Ringkasan: {len(ring)} chokepoint")
    return 0


if __name__ == "__main__":
    sys.exit(main())
