"""Membaca posisi kapal dari Open Waters AIS (openwaters.io) menjadi satu baris per kapal.

Open Waters AIS mengumpulkan pesan AIS dari penerima sukarelawan dan membuka posisi terakhir setiap kapal lewat
satu permintaan HTTP: minta sebuah kotak, jawabannya GeoJSON berisi posisi sekaligus data statis (nama, tipe,
tujuan, ukuran). Tidak perlu kunci; kotaknya maksimal 100 derajat persegi dan 20 permintaan per menit per alamat.

Permintaannya dikirim browser pengunjung (``src/ais_browser.py``). Modul ini menyusun alamatnya dan merapikan
jawabannya, sehingga bisa diuji tanpa internet.

Sampai akhir 2026 aplikasi ini memakai aliran WebSocket aisstream.io, yang tutup permanen 31 Desember 2026.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone

import pandas as pd

URL_API = "https://ais.openwaters.io/v1/vessels"
NAMA_SUMBER = "Open Waters AIS"

# Kotak batas Selat Malaka dan Selat Singapura: dari Sabang (ujung utara Sumatera) sampai
# pintu timur Selat Singapura. Luasnya 94,5 derajat persegi, masih di bawah batas 100.
BBOX_SELAT = {"lamin": -1.5, "lamax": 7.5, "lomin": 95.0, "lomax": 105.5}

# Kapal diam tetap dikirim sampai 7 hari kalau tidak dibatasi; yang melaju dibatasi API 30 menit.
UMUR_MAKS = "3h"

KOLOM_POSISI = ["mmsi", "nama", "lat", "lon", "sog_knot", "cog", "heading", "status_nav_kode",
                "kelas", "waktu_pesan", "waktu_snapshot"]
KOLOM_STATIS = ["mmsi", "nama_statis", "callsign", "imo", "tipe_kode", "tujuan", "panjang_m", "lebar_m", "sarat_m"]


class AisError(RuntimeError):
    """Gagal mengambil data, atau jawabannya tidak berisi kapal."""


def url_area(bbox: dict = BBOX_SELAT, umur_maks: str = UMUR_MAKS) -> str:
    """Alamat permintaan satu kotak. Urutan API: selatan, barat, utara, timur (lintang dulu)."""
    kotak = ",".join(f"{bbox[k]:g}" for k in ("lamin", "lomin", "lamax", "lomax"))
    return f"{URL_API}?bbox={kotak}&max_age={umur_maks}"


def _angka(v, default=None):
    try:
        if v is None:
            return default
        f = float(v)
        return default if f != f else f
    except (TypeError, ValueError):
        return default


def _bulat(v, nol_kosong: bool = False) -> int | None:
    """Kode AIS sebagai int. Teks "70.0" diterima; inf/teks rusak jadi None, bukan menggagalkan seluruh jawaban."""
    f = _angka(v)
    if f is None or not math.isfinite(f) or (nol_kosong and f == 0):
        return None
    return int(f)


def _rentang(v, batas: float) -> float | None:
    """Nilai 0 sampai sebelum ``batas``. Di luar itu kode "tidak tersedia" menurut standar AIS, atau data rusak."""
    f = _angka(v)
    return None if f is None or not 0 <= f < batas else f


def _bersihkan_teks(v) -> str:
    """Nama/tujuan AIS diisi dengan '@' atau spasi sampai 20 karakter; buang semuanya."""
    return str(v or "").replace("@", "").strip()


def _waktu(v) -> pd.Timestamp | None:
    waktu = pd.to_datetime(v, utc=True, errors="coerce") if isinstance(v, str) else None
    return None if waktu is None or pd.isna(waktu) else waktu


def urai_fitur(fitur: dict) -> dict | None:
    """Satu fitur GeoJSON menjadi satu baris kapal; None jika bukan kapal atau posisinya tidak masuk akal.

    API sudah membuang nilai "tidak tersedia" (SOG 102,3; COG 360; heading 511), tetapi tetap diperiksa di sini
    supaya satu nilai rusak tidak merusak peta dan statistik.
    """
    if not isinstance(fitur, dict):
        return None
    p = fitur.get("properties") or {}
    titik = (fitur.get("geometry") or {}).get("coordinates") or []
    mmsi = _bulat(p.get("mmsi"), nol_kosong=True)
    if mmsi is None or len(titik) < 2 or p.get("kind", "vessel") != "vessel":
        return None
    lon, lat = _angka(titik[0]), _angka(titik[1])
    if lat is None or lon is None or abs(lat) > 90 or abs(lon) > 180:
        return None
    if lat == 0 and lon == 0:  # "Null Island": transponder belum dapat GPS, bukan posisi sungguhan
        return None
    return {
        "mmsi": str(mmsi),
        "nama": _bersihkan_teks(p.get("name")),
        "lat": lat,
        "lon": lon,
        "sog_knot": _rentang(p.get("sog"), 102.3),
        "cog": _rentang(p.get("cog"), 360),
        "heading": _rentang(p.get("heading"), 360),
        "status_nav_kode": _angka(p.get("nav_status")),
        "kelas": "B" if "ClassB" in str(p.get("msg_type") or "") else "A",
        "waktu_pesan": _waktu(p.get("position_at")),
        "callsign": _bersihkan_teks(p.get("callsign")),
        "imo": _bulat(p.get("imo"), nol_kosong=True),
        "tipe_kode": _bulat(p.get("type")),
        "tujuan": _bersihkan_teks(p.get("destination")),
        "panjang_m": _angka(p.get("length")) or None,
        "lebar_m": _angka(p.get("beam")) or None,
        "sarat_m": _angka(p.get("draught")) or None,
    }


def ke_dataframe(fitur: list[dict], waktu_snapshot: datetime | None = None) -> pd.DataFrame:
    """Jawaban API menjadi satu baris per kapal; MMSI yang muncul dua kali memakai laporan terbaru."""
    kolom = KOLOM_POSISI + KOLOM_STATIS[2:]
    baris = [b for b in map(urai_fitur, fitur) if b]
    if not baris:
        return pd.DataFrame(columns=kolom)
    df = pd.DataFrame(baris)
    df["waktu_pesan"] = pd.to_datetime(df["waktu_pesan"], utc=True, errors="coerce")
    waktu = pd.Timestamp(waktu_snapshot or datetime.now(timezone.utc))
    df["waktu_snapshot"] = waktu.tz_convert("UTC") if waktu.tzinfo else waktu.tz_localize("UTC")
    df = df.sort_values("waktu_pesan", kind="mergesort", na_position="first").drop_duplicates("mmsi", keep="last")
    return df.sort_index()[kolom].reset_index(drop=True)
