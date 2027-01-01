"""Merekam sampel offline dari Open Waters AIS ke data/sample/.

Contoh (10 menit, satu posisi per kapal per 60 detik):
    python scripts/rekam_sampel.py --kontak https://contoh.id/kontak --durasi 600 --interval 60

Skrip ini berjalan di luar browser, dan Open Waters mewajibkan program seperti itu menyebut cara menghubungi
pembuatnya di User-Agent. Isi ``--kontak`` dengan alamat milik sendiri; tidak ada nilai bawaan.

Hasil:
- data/sample/posisi.csv       satu baris = satu kapal pada satu snapshot
- data/sample/kapal_statis.csv satu baris = satu kapal (nama, tipe, tujuan, dimensi) yang data statisnya diketahui
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import ais  # noqa: E402

DIR_SAMPEL = Path(__file__).resolve().parent.parent / "data" / "sample"


def rapikan_posisi(baris: list[dict]) -> pd.DataFrame:
    """Buang posisi di luar kotak Selat, urutkan per snapshot, dan bulatkan koordinat ke 5 desimal (±1 m).

    Rekaman tanpa satu pun posisi (server sepi) tetap menghasilkan tabel berkolom lengkap.
    """
    df = pd.DataFrame(baris, columns=None if baris else ais.KOLOM_POSISI)
    df = df[df["lat"].between(ais.BBOX_SELAT["lamin"], ais.BBOX_SELAT["lamax"])
            & df["lon"].between(ais.BBOX_SELAT["lomin"], ais.BBOX_SELAT["lomax"])]
    df = df.sort_values(["waktu_snapshot", "mmsi"])
    for k in ("lat", "lon"):
        df[k] = df[k].astype(float).round(5)
    return df.reset_index(drop=True)


def ambil(kontak: str) -> list[dict]:
    """Satu permintaan: semua fitur di kotak Selat saat ini."""
    permintaan = urllib.request.Request(ais.url_area(), headers={"User-Agent": f"rekam-sampel/1.0 ({kontak})"})
    with urllib.request.urlopen(permintaan, timeout=30) as jawaban:
        return json.load(jawaban).get("features") or []


def rekam(kontak: str, durasi: int, interval: int, keluaran: Path = DIR_SAMPEL) -> tuple[pd.DataFrame, pd.DataFrame]:
    posisi: list[dict] = []
    statis: dict[str, dict] = {}
    jumlah = max(1, durasi // interval)
    for i in range(jumlah):
        if i:
            time.sleep(interval)
        try:
            fitur = ambil(kontak)
        except (OSError, ValueError) as exc:
            # Satu permintaan gagal tidak menghentikan rekaman; snapshot berikutnya tetap dicoba.
            print(f"  snapshot {i + 1} gagal ({type(exc).__name__}: {exc})", flush=True)
            continue
        df = ais.ke_dataframe(fitur, datetime.now(timezone.utc).replace(microsecond=0))
        posisi += df[ais.KOLOM_POSISI].to_dict("records")
        for b in df.rename(columns={"nama": "nama_statis"})[ais.KOLOM_STATIS].to_dict("records"):
            if pd.notna(b["tipe_kode"]) or b["tujuan"]:
                statis[b["mmsi"]] = b
        print(f"  snapshot {i + 1}/{jumlah}: {len(df)} kapal, {len(statis)} data statis", flush=True)

    if not posisi:
        raise SystemExit("Tidak ada posisi yang terekam; sampel lama tidak diubah.")
    keluaran.mkdir(parents=True, exist_ok=True)
    df_pos = rapikan_posisi(posisi)
    df_stat = pd.DataFrame(list(statis.values()), columns=ais.KOLOM_STATIS)
    df_pos.to_csv(keluaran / "posisi.csv", index=False)
    df_stat.to_csv(keluaran / "kapal_statis.csv", index=False)
    print(f"Selesai: {len(df_pos):,} baris posisi, {df_pos['mmsi'].nunique()} kapal unik, "
          f"{len(df_stat)} kapal dengan data statis → {keluaran}")
    return df_pos, df_stat


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--kontak", required=True, help="cara menghubungi perekam, dikirim ke Open Waters di User-Agent")
    p.add_argument("--durasi", type=int, default=600, help="lama merekam, detik (default 600)")
    p.add_argument("--interval", type=int, default=60, help="jarak antar snapshot, detik (default 60, minimal 10)")
    args = p.parse_args()
    rekam(args.kontak, args.durasi, max(10, args.interval))
