"""Klien IMF PortWatch: jumlah kapal yang transit per hari di selat-selat strategis.

PortWatch (IMF dan University of Oxford) menghitung transit harian dari data AIS satelit, sehingga
cakupannya merata di tengah laut, tidak bergantung pada penerima darat seperti aliran live.
Data dibuka lewat ArcGIS REST API tanpa kunci. Server kadang menjawab "Invalid URL" secara acak
(beberapa node di belakang load balancer gagal), sehingga setiap permintaan diulang beberapa kali.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd

from src.angka_singkat import ribuan

URL_HARIAN = ("https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/"
              "Daily_Chokepoints_Data/FeatureServer/0/query")
URL_CHOKEPOINT = ("https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/"
                  "PortWatch_chokepoints_database/FeatureServer/0/query")

# Selat di perairan Indonesia (empat di antaranya jalur ALKI) dan beberapa pembanding dunia.
SELAT: dict[str, dict] = {
    "chokepoint5": {"nama": "Selat Malaka", "grup": "Indonesia", "alki": "Selat internasional"},
    "chokepoint19": {"nama": "Selat Sunda", "grup": "Indonesia", "alki": "ALKI I"},
    "chokepoint15": {"nama": "Selat Lombok", "grup": "Indonesia", "alki": "ALKI II"},
    "chokepoint20": {"nama": "Selat Makassar", "grup": "Indonesia", "alki": "ALKI II"},
    "chokepoint16": {"nama": "Selat Ombai", "grup": "Indonesia", "alki": "ALKI III"},
    "chokepoint6": {"nama": "Selat Hormuz", "grup": "Pembanding", "alki": "-"},
    "chokepoint1": {"nama": "Terusan Suez", "grup": "Pembanding", "alki": "-"},
    "chokepoint11": {"nama": "Selat Taiwan", "grup": "Pembanding", "alki": "-"},
}

KOLOM_JENIS = {
    "n_tanker": "Tanker",
    "n_container": "Kontainer",
    "n_dry_bulk": "Curah kering",
    "n_general_cargo": "Kargo umum",
    "n_roro": "Ro-Ro",
}
KOLOM = ["tanggal", "portid", "selat", *KOLOM_JENIS, "n_total", "capacity", "capacity_tanker"]


class PortWatchError(RuntimeError):
    """Gagal mengambil data PortWatch setelah beberapa kali percobaan."""


def _minta(url: str, params: dict, percobaan: int = 30, jeda: float = 1.0) -> dict:
    alamat = url + "?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    terakhir = ""
    for _ in range(percobaan):
        try:
            with urllib.request.urlopen(alamat, timeout=40) as r:
                data = json.load(r)
            if "error" not in data:
                return data
            terakhir = str(data["error"].get("message"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            terakhir = f"{type(exc).__name__}: {exc}"
        time.sleep(jeda)
    raise PortWatchError(f"PortWatch tidak menjawab setelah {percobaan} percobaan ({terakhir}).")


def ambil_halaman(portid: str, offset: int, ukuran: int = 1000, percobaan: int = 30) -> dict:
    """Satu halaman baris harian untuk satu selat."""
    kolom = ",".join(["date", "portid", "portname", *KOLOM_JENIS, "n_total", "capacity", "capacity_tanker"])
    return _minta(URL_HARIAN, {
        "where": f"portid='{portid}'", "outFields": kolom, "resultOffset": offset,
        "resultRecordCount": ukuran, "returnGeometry": "false", "f": "json",
    }, percobaan=percobaan)


def ambil_harian(portids=None, sejak: str = "2019-01-01", ukuran_halaman: int = 1000, putaran: int = 6) -> pd.DataFrame:
    """Seluruh baris harian untuk selat terpilih sejak tanggal tertentu.

    Klausa ``where`` sengaja ditulis tanpa spasi (``portid='chokepoint5'``) dan tanpa ``orderByFields``:
    permintaan seperti itu lebih jarang ditolak server. Server tetap kadang menolak beruntun, sehingga
    halaman yang gagal dicoba lagi pada putaran berikutnya (sampai ``putaran`` kali) tanpa mengulang
    halaman yang sudah berhasil. Pengurutan dan filter tanggal dilakukan setelah data diterima.
    """
    halaman: dict[tuple[str, int], list] = {}
    antre = [(p, 0) for p in list(portids or SELAT)]
    for _ in range(putaran):
        gagal = []
        while antre:
            portid, offset = antre.pop(0)
            try:
                data = ambil_halaman(portid, offset, ukuran_halaman, percobaan=10)
            except PortWatchError:
                gagal.append((portid, offset))
                continue
            fitur = data.get("features", [])
            halaman[(portid, offset)] = [f["attributes"] for f in fitur]
            if fitur and data.get("exceededTransferLimit"):
                antre.append((portid, offset + len(fitur)))
        if not gagal:
            break
        antre = gagal
        time.sleep(10)
    if antre:
        raise PortWatchError(f"{len(antre)} halaman PortWatch tetap gagal: {antre[:4]}")
    baris = [b for isi in halaman.values() for b in isi]
    df = rapikan(pd.DataFrame(baris))
    return df[df["tanggal"] >= pd.Timestamp(sejak)].reset_index(drop=True)


def rapikan(df: pd.DataFrame) -> pd.DataFrame:
    """Nama kolom Indonesia, tanggal sebagai datetime, nama selat dari kamus ``SELAT``."""
    if df.empty:
        return pd.DataFrame(columns=KOLOM)
    d = df.rename(columns={"date": "tanggal"}).copy()
    # Field Date ArcGIS dikirim sebagai epoch milidetik; tanpa unit="ms" angka itu dibaca sebagai
    # nanodetik dan semua tanggal jatuh di 1970 (lalu terbuang oleh filter `sejak`).
    angka = pd.to_numeric(d["tanggal"], errors="coerce")
    # Satu tanggal kosong tidak boleh membuat epoch lainnya ikut dibaca sebagai teks (lalu jatuh di 1970).
    if angka.notna().any() and (angka.notna() | d["tanggal"].isna()).all():
        d["tanggal"] = pd.to_datetime(angka, unit="ms")
    else:
        d["tanggal"] = pd.to_datetime(d["tanggal"])
    # portid berspasi (" chokepoint5") tidak cocok dengan kamus SELAT dan tidak lolos filter tren/komposisi.
    d["portid"] = d["portid"].map(lambda p: p.strip() if isinstance(p, str) else p)
    d["selat"] = d["portid"].map(lambda p: SELAT.get(p, {}).get("nama"))
    if "portname" in d:  # respons tanpa portname: fillna(None) akan melempar ValueError
        d["selat"] = d["selat"].fillna(d["portname"])
    d["selat"] = d["selat"].fillna(d["portid"])
    for k in [*KOLOM_JENIS, "n_total", "capacity", "capacity_tanker"]:
        # Respons yang tidak membawa satu kolom (mis. n_roro) jangan sampai KeyError; isi NaN.
        # inf (sel rusak) juga dianggap kosong; kalau lolos, rata-rata harian & tren ikut tak hingga.
        d[k] = pd.to_numeric(d[k], errors="coerce").replace([np.inf, -np.inf], np.nan) if k in d else float("nan")
    return d[KOLOM].sort_values(["tanggal", "portid"]).drop_duplicates(["tanggal", "portid"]).reset_index(drop=True)


def ambil_ringkasan_tahunan() -> pd.DataFrame:
    """Ringkasan setahun per chokepoint dari basis data PortWatch (28 selat dunia)."""
    data = _minta(URL_CHOKEPOINT, {"where": "1=1", "outFields": "*", "returnGeometry": "false",
                                   "resultRecordCount": 100, "f": "json"})
    df = pd.DataFrame([f["attributes"] for f in data.get("features", [])])
    kolom = ["portid", "portname", "lat", "lon", "vessel_count_total", "vessel_count_tanker", "vessel_count_container",
             "vessel_count_dry_bulk", "vessel_count_general_cargo", "vessel_count_RoRo", "industry_top1"]
    return df[[k for k in kolom if k in df.columns]]


# ------------------------------------------------------------------ analisis murni
def tren(df: pd.DataFrame, portid: str, jendela: int = 30) -> pd.DataFrame:
    """Deret harian satu selat dengan rata-rata bergerak ``jendela`` hari."""
    # Jendela 0 diam-diam menghasilkan "rata-rata" yang sama dengan nilai harian itu sendiri.
    if jendela < 1:
        raise ValueError("jendela minimal 1 hari")
    # Baris tanpa tanggal tidak bisa ditempatkan di deret waktu; rolling berbasis kalender menolak NaT.
    d = df[(df["portid"] == portid) & df["tanggal"].notna()].sort_values("tanggal").copy()
    # Jendela berbasis kalender ("30D"), bukan 30 baris: bila ada hari yang bolong di data,
    # 30 baris bisa mencakup jauh lebih dari 30 hari dan rata-ratanya tidak lagi "30 hari".
    rata = d.set_index("tanggal")["n_total"].rolling(f"{jendela}D", min_periods=max(1, jendela // 2)).mean()
    d["rata_bergerak"] = rata.to_numpy()
    return d


def per_tahun(df: pd.DataFrame) -> pd.DataFrame:
    """Rata-rata transit per hari menurut selat dan tahun (tahun berjalan ikut, ditandai jumlah hari)."""
    if df.empty:
        return pd.DataFrame(columns=["selat", "tahun", "rata_harian", "hari"])
    # Tanggal kosong (NaT) membuat kolom tahun jadi float sehingga tabel menampilkan "2024.0";
    # baris itu toh dibuang groupby, jadi buang dulu lalu simpan tahun sebagai bilangan bulat.
    d = df[df["tanggal"].notna()]
    d = d.assign(tahun=d["tanggal"].dt.year.astype(int))
    g = d.groupby(["selat", "tahun"]).agg(rata_harian=("n_total", "mean"), hari=("n_total", "size")).reset_index()
    g["rata_harian"] = g["rata_harian"].round(1)
    return g


def komposisi(df: pd.DataFrame, portid: str, hari_terakhir: int = 365) -> pd.DataFrame:
    """Porsi jenis kapal di satu selat selama N hari terakhir dalam data."""
    if hari_terakhir < 1:
        raise ValueError("hari_terakhir minimal 1")
    d = df[df["portid"] == portid]
    if d.empty:
        return pd.DataFrame(columns=["jenis", "kapal", "persen"])
    batas = d["tanggal"].max() - pd.Timedelta(days=hari_terakhir - 1)
    d = d[d["tanggal"] >= batas]
    # inf di satu sel membuat astype(int) menghasilkan angka sampah (-9223372036854775808); anggap kosong.
    total = d[list(KOLOM_JENIS)].replace([np.inf, -np.inf], np.nan).sum()
    hasil = pd.DataFrame({"jenis": [KOLOM_JENIS[k] for k in total.index], "kapal": total.values.astype(int)})
    hasil["persen"] = (100 * hasil["kapal"] / max(int(hasil["kapal"].sum()), 1)).round(1)
    return hasil.sort_values("kapal", ascending=False).reset_index(drop=True)


def bandingkan(df: pd.DataFrame, hari_terakhir: int = 365) -> pd.DataFrame:
    """Rata-rata transit harian dan porsi tanker setiap selat selama N hari terakhir."""
    if hari_terakhir < 1:
        raise ValueError("hari_terakhir minimal 1")
    if df.empty:
        return pd.DataFrame(columns=["portid", "selat", "rata_harian", "tanker_harian", "persen_tanker", "grup", "alki"])
    batas = df["tanggal"].max() - pd.Timedelta(days=hari_terakhir - 1)
    d = df[df["tanggal"] >= batas]
    g = d.groupby(["portid", "selat"]).agg(rata_harian=("n_total", "mean"), tanker_harian=("n_tanker", "mean")).reset_index()
    # Selat yang sedang sepi total (rata 0) jangan menghasilkan inf/NaN di tabel.
    g["persen_tanker"] = (100 * g["tanker_harian"] / g["rata_harian"].where(g["rata_harian"] > 0)).round(1)
    g["rata_harian"] = g["rata_harian"].round(1)
    g["tanker_harian"] = g["tanker_harian"].round(1)
    g["grup"] = g["portid"].map(lambda p: SELAT.get(p, {}).get("grup", "-"))
    g["alki"] = g["portid"].map(lambda p: SELAT.get(p, {}).get("alki", "-"))
    # Selat dengan rata-rata sama diurutkan menurut nama, bukan menurut kode portid.
    return g.sort_values(["rata_harian", "selat"], ascending=[False, True], kind="mergesort").reset_index(drop=True)


def anomali(df: pd.DataFrame, portid: str, jendela: int = 28, ambang: float = 2.5) -> pd.DataFrame:
    """Hari yang jumlah transitnya menyimpang jauh dari kebiasaan (z-score terhadap 28 hari sebelumnya)."""
    # Jendela 0 tidak punya acuan sama sekali, negatif membuat rolling melempar pesan yang membingungkan.
    if jendela < 2:
        raise ValueError("jendela minimal 2 hari")
    d = df[df["portid"] == portid].sort_values("tanggal").copy()
    if len(d) < jendela + 1:
        return d.iloc[0:0].assign(z=pd.Series(dtype=float))
    acuan = d["n_total"].shift(1).rolling(jendela, min_periods=jendela)
    # Kalau 28 hari acuan isinya sama persis, std = 0 dan z jadi tak hingga (tampil "inf" di tabel).
    # Jumlah kapal adalah bilangan bulat, jadi simpangan minimal dianggap 1 kapal.
    std = acuan.std().clip(lower=1.0)
    d["z"] = ((d["n_total"] - acuan.mean()) / std).round(2)
    return d[d["z"].abs() >= ambang][["tanggal", "selat", "n_total", "n_tanker", "z"]].reset_index(drop=True)


NAMA_HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def pola_mingguan(df: pd.DataFrame, portid: str, hari_terakhir: int = 365) -> pd.DataFrame:
    """Rata-rata transit per hari dalam seminggu (Senin–Minggu) untuk satu selat, N hari terakhir.

    Kolom ``selisih_persen`` membandingkan tiap hari dengan rata-rata seluruh pekan. Selalu tujuh baris;
    hari tanpa data bernilai NaN.
    """
    if hari_terakhir < 1:
        raise ValueError("hari_terakhir minimal 1")
    d = df[(df["portid"] == portid) & df["tanggal"].notna()]
    if not d.empty:
        d = d[d["tanggal"] >= d["tanggal"].max() - pd.Timedelta(days=hari_terakhir - 1)]
    n = pd.to_numeric(d["n_total"], errors="coerce").replace([np.inf, -np.inf], np.nan)
    rata = n.groupby(d["tanggal"].dt.dayofweek).mean().reindex(range(7))
    keseluruhan = n.mean()
    selisih = (rata / keseluruhan - 1) * 100 if keseluruhan and pd.notna(keseluruhan) else rata * np.nan
    return pd.DataFrame({"hari": NAMA_HARI, "rata_harian": rata.round(1).to_numpy(),
                         "selisih_persen": selisih.round(1).to_numpy()})


def bandingkan_dua_selat(df: pd.DataFrame, portid_a: str, portid_b: str, hari_terakhir: int = 365) -> dict:
    """Dua selat berdampingan selama N hari terakhir: rata-rata, porsi tanker, rasio, dan korelasi harian.

    ``korelasi`` = Pearson antara deret harian kedua selat pada tanggal yang sama (NaN bila < 10 hari bersama).
    """
    if hari_terakhir < 1:
        raise ValueError("hari_terakhir minimal 1")
    d = df[df["tanggal"].notna()]
    if not d.empty:
        d = d[d["tanggal"] >= d["tanggal"].max() - pd.Timedelta(days=hari_terakhir - 1)]

    def ringkas(portid: str) -> dict:
        s = d[d["portid"] == portid]
        total = s["n_total"].sum()
        return {
            "selat": SELAT.get(portid, {}).get("nama", portid),
            "rata_harian": round(float(s["n_total"].mean()), 1) if len(s) else float("nan"),
            "persen_tanker": round(float(100 * s["n_tanker"].sum() / total), 1) if total else float("nan"),
        }

    a, b = ringkas(portid_a), ringkas(portid_b)
    deret = d[d["portid"].isin([portid_a, portid_b])].pivot_table(index="tanggal", columns="portid", values="n_total")
    bersama = deret.dropna() if {portid_a, portid_b} <= set(deret.columns) else deret.iloc[0:0]
    korelasi = float(bersama[portid_a].corr(bersama[portid_b])) if len(bersama) >= 10 and portid_a != portid_b else float("nan")
    rasio = a["rata_harian"] / b["rata_harian"] if b["rata_harian"] and pd.notna(b["rata_harian"]) else float("nan")
    return {"a": a, "b": b, "rasio": rasio, "korelasi": korelasi, "hari_bersama": int(len(bersama))}


def temuan_cepat(df: pd.DataFrame) -> list[str]:
    """Kalimat temuan singkat dari data PortWatch: selat tersibuk, jalur ALKI teramai, dan tren Malaka setahun.

    Kalimat yang datanya tidak cukup dilewati; data kosong menghasilkan list kosong.
    """
    if df.empty or df["tanggal"].notna().sum() == 0:
        return []
    kalimat = []
    bd = bandingkan(df, 365)
    if not bd.empty:
        kalimat.append(f"Selat tersibuk setahun terakhir: {bd.iloc[0]['selat']} dengan {ribuan(bd.iloc[0]['rata_harian'])} kapal per hari.")
    alki = bd[bd["alki"].astype(str).str.startswith("ALKI")]
    malaka = bd[bd["portid"] == "chokepoint5"]
    if not alki.empty and not malaka.empty and malaka.iloc[0]["rata_harian"] > 0:
        r = alki.iloc[0]
        porsi = r["rata_harian"] / malaka.iloc[0]["rata_harian"] * 100
        kalimat.append(f"Jalur ALKI teramai: {r['selat']} ({r['alki']}), sekitar {porsi:.0f}% lalu lintas Selat Malaka.")
    m = df[(df["portid"] == "chokepoint5") & df["tanggal"].notna()]
    if not m.empty:
        akhir = m["tanggal"].max()
        kini = m[m["tanggal"] > akhir - pd.Timedelta(days=30)]["n_total"].mean()
        lalu = m[m["tanggal"].between(akhir - pd.Timedelta(days=395), akhir - pd.Timedelta(days=366))]["n_total"].mean()
        if pd.notna(kini) and pd.notna(lalu) and lalu > 0:
            arah = "naik" if kini >= lalu else "turun"
            kalimat.append(f"Selat Malaka 30 hari terakhir {arah} {abs(kini / lalu - 1) * 100:.1f}% dibanding periode yang sama tahun lalu.")
    return kalimat
