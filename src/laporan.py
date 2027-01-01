"""Laporan dan pemeriksaan kualitas snapshot AIS.

Fungsi murni (tanpa Streamlit) supaya mudah diuji: memeriksa kesehatan snapshot kapal, menyusun laporan
Markdown, dan membuat teks ringkas yang siap dibagikan.
"""
from __future__ import annotations

import pandas as pd

from src import analisis
from src import mmsi as km
from src.angka_singkat import ribuan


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


def laporan_markdown(df: pd.DataFrame, n_teratas: int = 5) -> str:
    """Laporan Markdown: angka utama, bendera teratas, kategori kapal, dan fase pelayaran (butuh kolom hasil perkaya)."""
    waktu = pd.to_datetime(df["waktu_snapshot"], errors="coerce", utc=True).max() if "waktu_snapshot" in df.columns and len(df) else pd.NaT
    judul_waktu = f" ({waktu.tz_convert('Asia/Jakarta'):%d %b %Y %H:%M} WIB)" if pd.notna(waktu) else ""
    baris = [f"# Strait Watch: snapshot Selat Malaka{judul_waktu}", ""]
    if df.empty:
        baris.append("_Tidak ada kapal yang cocok dengan filter._")
        return "\n".join(baris)
    r = analisis.ringkasan(df)
    baris += [
        f"- Kapal terpantau: **{ribuan(r['total'])}** dari **{r['jumlah_bendera']}** bendera",
        f"- Bendera Indonesia: **{ribuan(r['indonesia'])}** ({r['persen_indonesia']:.0f}%)",
        f"- Tanker **{r['tanker']}**, kargo **{r['kargo']}**; bergerak **{r['bergerak']}**, berlabuh **{r['berlabuh']}**",
        f"- Bendera teratas: **{r['bendera_teratas']}**; kategori teratas: **{r['kategori_teratas']}**",
    ]
    unik = df.drop_duplicates("mmsi")
    bendera = analisis.hitung_unik(unik[unik["bendera"] != km.TIDAK_DIKETAHUI], "bendera", n_teratas)
    baris += ["", "## Bendera teratas", "", "| Bendera | Kapal | Persen |", "|---|---|---|"]
    baris += [f"| {b.bendera} | {int(b.kapal)} | {b.persen:.0f}% |" for b in bendera.itertuples()]
    kategori = analisis.hitung_unik(unik, "kategori", n_teratas)
    baris += ["", "## Kategori kapal", "", "| Kategori | Kapal | Persen |", "|---|---|---|"]
    baris += [f"| {b.kategori} | {int(b.kapal)} | {b.persen:.0f}% |" for b in kategori.itertuples()]
    fase = unik.groupby("fase")["mmsi"].nunique().sort_values(ascending=False, kind="mergesort")
    baris += ["", "## Fase pelayaran", "", "| Fase | Kapal |", "|---|---|"]
    baris += [f"| {nama} | {int(jumlah)} |" for nama, jumlah in fase.items()]
    baris += ["", "_Sumber: Open Waters AIS (https://openwaters.io/ais/); diolah di Strait Watch._"]
    return "\n".join(baris)


def teks_bagikan(df: pd.DataFrame, batas: int = 280) -> str:
    """Satu paragraf pendek (maks. `batas` karakter) yang merangkum snapshot saat ini, siap ditempel ke media sosial."""
    if df.empty:
        return "Strait Watch: tidak ada kapal yang cocok dengan filter saat ini."
    r = analisis.ringkasan(df)
    teks = (
        f"Strait Watch: {ribuan(r['total'])} kapal terpantau di Selat Malaka, {r['tanker']} tanker dan {r['kargo']} kargo dari "
        f"{r['jumlah_bendera']} bendera. Bendera Indonesia {r['persen_indonesia']:.0f}%, teratas {r['bendera_teratas']}. "
        f"#AIS #SelatMalaka"
    )
    if len(teks) > batas:
        teks = teks[: batas - 1].rstrip() + "…"
    return teks
