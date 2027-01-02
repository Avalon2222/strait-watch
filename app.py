"""Strait Watch — peta kapal live di Selat Malaka dan Selat Singapura dari data AIS publik (Open Waters AIS).

Jalankan: streamlit run app.py
Struktur file ini dibaca dari atas ke bawah: konfigurasi → data → sidebar → KPI → halaman.
"""

from __future__ import annotations

from datetime import timezone, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import st_folium

from src import (
    ais, ais_browser, aksesibel, analisis, cuplikan, dua_periode, ekspor_excel, gabung_berkas, glosarium,
    halaman_cetak, kamus_data, kesegaran, klasemen, konsentrasi, laporan, muat_data, mulai_cepat, paket_data,
    panduan, pencarian, penyaring, peta, portwatch, sitasi, tabel_silang, tautan, tren_periode,
)
from src import mmsi as km
from src.angka_singkat import ribuan

# ------------------------------------------------------------------ konfigurasi
st.set_page_config(page_title="Strait Watch", page_icon="🚢", layout="wide")

WIB = timezone(timedelta(hours=7))
TEAL = "#2ec4b6"
MERAH = "#ff4d6d"
ABU = "#6c7a89"
TEMPLATE = "plotly_dark"
MAKS_SNAPSHOT_SESI = 90  # batas jejak yang disimpan di memori pada mode live
JENDELA_MENIT = 30  # mode live: peta menampilkan posisi terakhir setiap kapal yang terdengar 30 menit terakhir


def fmt_wib(ts) -> str:
    """Timestamp UTC → teks WIB, misalnya '02 Nov 2026 20:15:00 WIB'."""
    if ts is None or pd.isna(ts):
        return "-"
    return pd.Timestamp(ts).tz_convert(WIB).strftime("%d %b %Y %H:%M:%S WIB")


def grafik_batang(df: pd.DataFrame, x: str, y: str, judul: str, warna=None, hover: str | None = None,
                  satuan: str = "kapal") -> go.Figure:
    """Batang horizontal; ``warna`` boleh satu warna, daftar warna, atau None (teal)."""
    fig = go.Figure(
        go.Bar(
            x=df[x], y=df[y], orientation="h", marker_color=warna or TEAL, marker_line_width=0,
            text=df[x], textposition="outside", cliponaxis=False,
            customdata=df[hover] if hover else None,
            hovertemplate="<b>%{y}</b><br>%{x} " + satuan + ("<br>%{customdata}%" if hover else "") + "<extra></extra>",
        )
    )
    fig.update_layout(
        template=TEMPLATE, title=judul, height=max(300, 28 * len(df) + 90),
        margin=dict(l=10, r=40, t=50, b=10), yaxis=dict(autorange="reversed", title=""),
        xaxis=dict(title=f"{satuan} unik", showgrid=True, gridcolor="#223"),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


# ------------------------------------------------------------------ data
@st.cache_data(show_spinner="Memuat semua berkas data…")
def muat_tabel_pencarian():
    """Semua berkas tabel di data/ sebagai teks, dimuat sekali untuk kotak 🔍 Cari di semua data."""
    return pencarian.muat_semua()


@st.cache_data(show_spinner="Memuat berkas data berwaktu…")
def muat_tabel_periode():
    """Berkas data yang punya kolom waktu, dimuat sekali untuk 📆 Bandingkan dua periode dan 📈 Tren per periode."""
    return dua_periode.muat_berkas_waktu()

@st.cache_data(show_spinner="Memuat berkas data berkategori…")
def muat_tabel_klasemen():
    """Berkas data yang punya kolom kategori, dimuat sekali untuk 🏆 Klasemen."""
    return klasemen.muat_berkas_kategori()


@st.cache_data(show_spinner="Memuat berkas data untuk disaring…")
def muat_tabel_penyaring():
    """Berkas data yang punya kolom yang bisa disaring, dimuat sekali untuk 🎛️ Saring tabel per kolom."""
    return penyaring.muat_berkas_tabel()

@st.cache_data(show_spinner="Memuat berkas data untuk tabel silang…")
def muat_tabel_silang():
    """Berkas data yang punya minimal dua sumbu kategori, dimuat sekali untuk 🧮 Tabel silang."""
    return tabel_silang.muat_berkas_silang()


@st.cache_data(show_spinner="Menyiapkan paket data…")
def muat_paket_data(tanda: tuple) -> tuple[list, bytes]:
    """Daftar isi + ZIP paket data; dihitung ulang hanya kalau ``paket_data.tanda_isi()`` berubah."""
    isi = paket_data.daftar_isi()
    return isi, paket_data.buat_zip(isi)


@st.cache_data(show_spinner="Memuat berkas data…")
def muat_tabel_cetak(tanda: tuple) -> dict[str, pd.DataFrame]:
    """Semua berkas tabel di data/ untuk 🖨️ Halaman cetak dan 🧩 Gabung; ``tanda`` berubah begitu isi foldernya berubah."""
    return ekspor_excel.muat_tabel_semua()


@st.cache_data(show_spinner="Mencari kolom yang cocok…", max_entries=50)
def saran_kunci_gabung(tanda: tuple, utama: str, pelengkap: str) -> list:
    """Pasangan kolom yang isinya cocok di dua berkas, untuk 🧩 Gabung dua berkas."""
    tabel = muat_tabel_cetak(tanda)
    return gabung_berkas.saran_kunci(tabel[utama], tabel[pelengkap])


@st.cache_data(show_spinner="Menggabungkan berkas…", max_entries=10)
def susun_gabungan(tanda: tuple, utama: str, pelengkap: str, kolom_utama: str, kolom_pelengkap: str, cara: str) -> tuple:
    """Hasil gabungan dua berkas beserta CSV-nya, supaya tidak dihitung ulang di setiap klik."""
    tabel = muat_tabel_cetak(tanda)
    hasil = gabung_berkas.gabung(tabel[utama], tabel[pelengkap], kolom_utama, kolom_pelengkap, cara, pelengkap)
    return hasil, gabung_berkas.csv_gabungan(hasil)


@st.cache_data(show_spinner="Menyusun halaman cetak…", max_entries=20)
def susun_halaman_cetak(tanda: tuple, berkas: str, kolom: tuple[str, ...], baris: int, tanggal) -> str:
    """HTML halaman cetak; disimpan supaya ringkasan kolomnya tidak dihitung ulang di setiap klik."""
    return halaman_cetak.buat_html(berkas, muat_tabel_cetak(tanda)[berkas], list(kolom), baris, tanggal)


@st.cache_data(show_spinner="Menyusun buku kerja Excel…")
def muat_ekspor_excel(tanda: tuple) -> tuple[list, bytes]:
    """Daftar isi + buku kerja Excel semua tabel; dihitung ulang hanya kalau ``paket_data.tanda_isi()`` berubah."""
    tabel = ekspor_excel.muat_tabel_semua()
    return ekspor_excel.daftar_isi(tabel), ekspor_excel.buat_excel(tabel)


@st.cache_data(show_spinner="Menyusun kamus data…")
def muat_kamus_data():
    """Ringkasan setiap kolom di semua berkas data, dibuat sekali untuk 📒 Kamus data."""
    return kamus_data.buat_kamus()


@st.cache_data(show_spinner=False)
def pelabuhan_df() -> pd.DataFrame:
    return muat_data.muat_pelabuhan()


@st.cache_data(show_spinner=False)
def titik_kunci_df() -> pd.DataFrame:
    return muat_data.muat_titik_kunci()


@st.cache_data(show_spinner=False)
def portwatch_df() -> pd.DataFrame:
    return muat_data.muat_portwatch()


@st.cache_data(show_spinner=False)
def portwatch_ringkas_df() -> pd.DataFrame:
    return muat_data.muat_portwatch_ringkas()


@st.cache_data(show_spinner=False)
def sampel_df() -> pd.DataFrame:
    return analisis.perkaya(muat_data.muat_sampel(), pelabuhan_df())


def ambil_live(refresh: bool) -> tuple[pd.DataFrame, str, str]:
    """Snapshot live terakhir. Permintaannya dikirim browser pengunjung, jadi jawabannya tiba pada rerun berikutnya;
    selama menunggu, sampel offline yang tampil. Hasilnya disimpan di session_state agar pergantian filter tidak
    memicu permintaan ulang; tekan Refresh untuk snapshot baru."""
    ss = st.session_state
    ss["nomor_live"] = ss.get("nomor_live", 1) + int(refresh)
    jawaban = ais_browser.ambil([ais.url_area()], ss["nomor_live"])
    if jawaban is not None and ss.get("nomor_diolah") != ss["nomor_live"]:
        df, sumber, pesan = muat_data.muat_live_atau_sampel(jawaban)
        df = analisis.perkaya(df, pelabuhan_df())
        ss["nomor_diolah"] = ss["nomor_live"]
        ss["snapshot_live"] = (df, sumber, pesan)
        if sumber == "live":
            tambah_ke_jejak_sesi(df)
    if "snapshot_live" not in ss:
        return sampel_df(), "sampel", (f"Mengambil posisi kapal terbaru dari {ais.NAMA_SUMBER}... "
                                       "Sementara ini sampel offline yang tampil.")
    return ss["snapshot_live"]


def tambah_ke_jejak_sesi(snapshot: pd.DataFrame) -> pd.DataFrame:
    """Mode live: kumpulkan snapshot yang pernah dilihat agar heatmap punya jejak."""
    jejak = st.session_state.get("jejak_live")
    if jejak is None or jejak.empty:
        jejak = snapshot
    elif snapshot["waktu_snapshot"].iloc[0] not in set(jejak["waktu_snapshot"].unique()):
        jejak = pd.concat([jejak, snapshot], ignore_index=True)
        waktu = sorted(jejak["waktu_snapshot"].unique())
        if len(waktu) > MAKS_SNAPSHOT_SESI:
            jejak = jejak[jejak["waktu_snapshot"].isin(waktu[-MAKS_SNAPSHOT_SESI:])]
    st.session_state["jejak_live"] = jejak
    return jejak


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    # APA: nilai awal filter bisa datang dari URL, dibaca sekali per sesi. MENGAPA: tautan yang dibagikan
    # membuka tampilan yang sama, dan URL rusak cukup diabaikan.
    if "params_awal" not in st.session_state:
        st.session_state.params_awal = st.query_params.to_dict()
    params_url = st.session_state.params_awal

    st.title("🚢 Strait Watch")
    st.caption("The world's busiest chokepoint, live.")

    sumber_pilihan = st.radio(
        "Data source",
        ["Live (Open Waters AIS)", "Offline sample"],
        index=1 if tautan.baca_pilihan(params_url, "sumber", ["live", "sampel"], "live") == "sampel" else 0,
        help="Live mengambil posisi terakhir setiap kapal dari Open Waters AIS, tanpa kunci. "
             "Sampel offline adalah rekaman yang disertakan dalam repositori.",
    )
    kol_a, kol_b = st.columns(2)
    refresh = kol_a.button("🔄 Refresh", width="stretch", help="Ambil posisi kapal terbaru.")
    if kol_b.button("🧹 Clear trail", width="stretch", help="Kosongkan jejak yang terkumpul di mode live."):
        st.session_state.pop("jejak_live", None)

    pelabuhan = pelabuhan_df()
    titik_kunci = titik_kunci_df()
    if sumber_pilihan.startswith("Live"):
        terkini, sumber, pesan = ambil_live(refresh)
        if sumber == "live":
            jejak = st.session_state.get("jejak_live", terkini)
            terkini = muat_data.posisi_terakhir(jejak, JENDELA_MENIT)
        else:
            jejak = sampel_df()
            terkini = muat_data.posisi_terakhir(jejak)
    else:
        jejak = sampel_df()
        terkini = muat_data.posisi_terakhir(jejak)
        sumber, pesan = "sampel", "Sampel offline dari repositori."

    terkini = analisis.hanya_kapal(terkini)
    jejak = analisis.hanya_kapal(jejak)

    st.divider()
    st.subheader("Filter")
    kategori_opsi = [k for k in km.URUTAN_KATEGORI if k in set(terkini["kategori"])]
    kategori_pilih = st.multiselect("Ship type", kategori_opsi,
                                    default=tautan.baca_daftar(params_url, "tipe", kategori_opsi, []))
    bendera_opsi = analisis.hitung_unik(terkini, "bendera")["bendera"].tolist()
    bendera_pilih = st.multiselect("Flag state", bendera_opsi,
                                   default=tautan.baca_daftar(params_url, "bendera", bendera_opsi, []))
    hanya_indonesia = st.checkbox("Indonesian flag only", value=tautan.baca_saklar(params_url, "indonesia", False))
    sembunyikan_diam = st.checkbox("Hide anchored / moored ships", value=False)
    sog_maks = int(max(25, (terkini["sog_knot"].max() if terkini["sog_knot"].notna().any() else 25)) + 1)
    rentang_sog = st.slider("Speed (knot)", 0, sog_maks, (0, sog_maks))

    st.divider()
    # APA: filter aktif ditulis ke URL. MENGAPA: alamat halaman bisa disalin untuk membagikan tampilan ini;
    # nilai bawaan tidak ditulis supaya tautan tetap pendek.
    nilai_url = {"sumber": "live" if sumber_pilihan.startswith("Live") else "sampel", "tipe": kategori_pilih,
                 "bendera": bendera_pilih, "indonesia": hanya_indonesia}
    bawaan_url = {"sumber": "live", "tipe": [], "bendera": [], "indonesia": False}
    tautan.terapkan(st.query_params, tautan.buat_params(nilai_url, bawaan_url), list(bawaan_url))
    st.caption("🔗 Filter tersimpan di alamat halaman. Salin URL untuk membagikan tampilan ini.")

    mode_belajar = st.toggle("🎓 Learning mode", value=False, help="Tampilkan penjelasan konsep di setiap bagian.")
    st.caption(
        "Data: [Open Waters AIS](https://openwaters.io/ais/) · peta dasar Esri. Posisi kapal berasal dari penerima AIS "
        "sukarelawan; kapal tanpa AIS (sebagian kapal perang, kapal kecil) tidak terlihat."
    )


def terapkan_filter(df: pd.DataFrame) -> pd.DataFrame:
    hasil = df
    if kategori_pilih:
        hasil = hasil[hasil["kategori"].isin(kategori_pilih)]
    if bendera_pilih:
        hasil = hasil[hasil["bendera"].isin(bendera_pilih)]
    if hanya_indonesia:
        hasil = hasil[hasil["bendera"] == "Indonesia"]
    if sembunyikan_diam:
        hasil = hasil[~hasil["fase"].isin(["Berlabuh jangkar", "Tertambat", "Diam"])]
    lo, hi = rentang_sog
    if (lo, hi) != (0, sog_maks):
        hasil = hasil[pd.to_numeric(hasil["sog_knot"], errors="coerce").fillna(0).between(lo, hi)]
    return hasil


terkini_f = terapkan_filter(terkini)
jejak_f = terapkan_filter(jejak)

# ------------------------------------------------------------------ judul & KPI
st.title("Strait Watch")
st.markdown(
    "Sekitar **seperempat perdagangan dunia** dan sebagian besar impor minyak Asia Timur melewati "
    "Selat Malaka, jalur sempit antara Sumatera dan Semenanjung Malaya. Setiap ikon di bawah adalah satu "
    "kapal yang memancarkan sinyal AIS dan tertangkap jaringan penerima publik. Warna menunjukkan jenis kapal, "
    "arah ikon mengikuti haluan, garis tepi teal menandai bendera Indonesia."
)

info = muat_data.info_sampel(jejak)
if sumber == "live":
    st.success(f"🟢 {pesan} Peta menampilkan posisi terakhir {len(terkini)} kapal (paling lama 3 jam), "
               f"diambil {fmt_wib(info['selesai'])}; tekan Refresh untuk memperbarui.")
elif sumber_pilihan.startswith("Live"):
    st.warning(f"🟠 {pesan}")
else:
    st.info(
        f"📼 Sampel offline: posisi terakhir {info['kapal']} kapal dari {info['snapshot']} snapshot per menit, "
        f"{fmt_wib(info['mulai'])} sampai {fmt_wib(info['selesai'])}."
    )
st.caption("ℹ️ Penerima AIS darat Open Waters di kawasan ini masih jarang, sehingga peta live terutama menangkap kapal di "
           "sekitar Singapura dan Batam. Untuk lalu lintas seluruh selat, buka halaman **📈 Strait traffic** (AIS satelit).")

ringkas = analisis.ringkasan(terkini_f)
k1, k2, k3, k4, k5, k6 = st.columns([1, 1.2, 1, 1, 1.3, 1.3])
k1.metric("Kapal terdeteksi", ringkas["total"])
k2.metric("Bendera Indonesia", f"{ringkas['persen_indonesia']}%", f"{ringkas['indonesia']} kapal", delta_color="off")
k3.metric("Tanker", ringkas["tanker"])
k4.metric("Kargo", ringkas["kargo"])
k5.metric("Bergerak / berlabuh", f"{ringkas['bergerak']} / {ringkas['berlabuh']}")
k6.metric("Bendera teratas", ringkas["bendera_teratas"], f"{ringkas['jumlah_bendera']} negara", delta_color="off")

if mode_belajar:
    with st.expander("🎓 Apa itu AIS dan dari mana angka ini berasal?", expanded=True):
        st.markdown(
            """
            **AIS** (Automatic Identification System) adalah pemancar radio VHF yang wajib dipasang pada kapal
            niaga di atas 300 GT dan semua kapal penumpang (konvensi SOLAS). Setiap 2–10 detik kapal yang bergerak
            menyiarkan posisi GPS, kecepatan (SOG), haluan (COG), dan status navigasi; setiap 6 menit ia menyiarkan
            data statis: nama, tipe kapal, tujuan, dan ukuran. Sinyalnya tidak terenkripsi, sehingga penerima
            murah di pantai dapat menangkapnya.

            **Open Waters AIS** mengumpulkan sinyal dari penerima sukarelawan dan menyimpan posisi terakhir setiap
            kapal. Browser meminta semua kapal di dalam kotak selat, lalu aplikasi:

            1. merapikan jawabannya menjadi satu baris per kapal (`ke_dataframe` di `src/ais.py`),
            2. menebak **negara bendera** dari tiga digit pertama MMSI (`src/mmsi.py`, standar ITU-R M.585),
            3. mengelompokkan **tipe kapal** dari kode AIS 0–99 (kargo 70–79, tanker 80–89, dan seterusnya),
            4. menandai **fase** dari kecepatan dan status navigasi (`src/analisis.py`).

            Pesan statis hanya dikirim tiap 6 menit, jadi kapal yang baru terdengar bisa masih "Tidak diketahui"
            tipenya. Kalau permintaan gagal, aplikasi memakai sampel offline.
            """
        )

# APA: tanggal terakhir tiap dataset + umurnya, ringkasannya tampil di sidebar.
# MENGAPA: pembaca langsung tahu seberapa baru data yang dilihat, dan pipeline pembaruan
# yang macet cepat terlihat.
KESEGARAN = [
    kesegaran.ringkas_dataset("Posisi kapal AIS" + ("" if sumber == "live" else " (sampel offline)"), jejak["waktu_snapshot"],
                              "langsung" if sumber == "live" else "statis"),
    kesegaran.ringkas_dataset("Transit harian PortWatch", portwatch_df()["tanggal"], "mingguan"),
]
st.sidebar.caption(kesegaran.teks_lencana(KESEGARAN[0]))
tampil_tips = st.sidebar.toggle("💡 Tips per tab", value=True,
                                 help="Satu tips singkat di atas setiap tab, berganti setiap hari.")


def tampilkan_tip(label: str) -> None:
    """Satu tips singkat di atas tab, berganti setiap hari (lihat src/panduan.py)."""
    tip = panduan.tip_hari_ini(label) if tampil_tips else None
    if tip:
        st.caption(panduan.teks_tip(tip))


# Navigasi memakai segmented control, bukan st.tabs: tab tersembunyi berukuran 0 piksel
# membuat Leaflet (terutama HeatMap) gagal menggambar peta kedua. Hanya satu halaman dirender.
HALAMAN = ["🚢 Live map", "📈 Strait traffic", "🔥 Traffic heatmap", "👑 Who rules the strait", "⚓ Chokepoints & bases",
           "📋 Data & sources", "🧭 How it works"]
H_PETA, H_TRANSIT, H_HEAT, H_SIAPA, H_CHOKE, H_DATA, H_CARA = HALAMAN
# APA: tiga langkah pertama untuk pengunjung baru (lihat src/mulai_cepat.py). MENGAPA: aplikasi ini punya
# banyak halaman; pengunjung yang baru datang langsung tahu harus mulai dari mana.
with st.expander(mulai_cepat.JUDUL, expanded=False):
    st.markdown(mulai_cepat.teks_mulai(HALAMAN))
halaman = st.segmented_control("Halaman", HALAMAN, default=HALAMAN[0], label_visibility="collapsed")
if halaman is None:
    halaman = H_PETA
tampilkan_tip(halaman)

# ------------------------------------------------------------------ halaman peta
if halaman == H_PETA:
    if terkini_f.empty:
        st.warning("Tidak ada kapal yang lolos filter.")
    else:
        pusat, zoom = peta.pusat_dan_zoom(terkini_f)
        m = peta.peta_kapal(terkini_f, pelabuhan, titik_kunci, pusat=pusat, zoom=zoom)
        st_folium(m, use_container_width=True, height=580, returned_objects=[], key="peta_kapal", center=pusat, zoom=zoom)
        legenda = " · ".join(
            f"<span style='color:{w};font-weight:700'>■</span> {k}"
            for k, w in peta.WARNA_KATEGORI.items() if k in set(terkini_f["kategori"])
        )
        st.markdown(
            f"<div style='font-size:13px'>{legenda} · <span style='color:#fff'>●</span> pelabuhan · "
            f"<span style='color:{TEAL}'>◉</span> pangkalan AL · <span style='color:#f2b705'>◌</span> titik kunci selat · "
            f"garis tepi <span style='color:{TEAL}'>teal</span> = bendera Indonesia</div>",
            unsafe_allow_html=True,
        )
        st.caption("Klik ikon untuk detail: nama, MMSI, tipe, tujuan, kecepatan, status, pelabuhan terdekat. "
                   "Ikon bulat = kapal tanpa data haluan (biasanya sedang berlabuh).")

    if mode_belajar:
        with st.expander("🎓 Bagaimana ikon kapal diputar sesuai haluan?"):
            st.markdown(
                """
                Folium tidak punya marker berbentuk kapal, jadi `src/peta.py` membuat **DivIcon**: potongan HTML
                berisi SVG lambung kapal dengan gaya `transform: rotate(<arah>deg)`. Kolom `arah` dipilih di
                `analisis.perkaya`: **COG** (course over ground, arah gerak sebenarnya) saat kapal bergerak,
                dan **heading** (arah haluan kapal) saat ia diam, karena COG kapal yang berlabuh berubah-ubah
                mengikuti arus dan angin.

                ```python
                svg = f'<svg ... style="transform: rotate({arah:.0f}deg)"><path d="M12 1.5 L17.5 9 ..." fill="{warna}"/></svg>'
                folium.DivIcon(html=svg, icon_size=(16, 16), icon_anchor=(8, 8))
                ```
                Nilai khusus AIS perlu dibuang lebih dulu: COG 360 dan heading 511 berarti "tidak tersedia",
                bukan arah. Kapal tanpa arah digambar sebagai lingkaran.
                """
            )

# ------------------------------------------------------------------ halaman transit harian
if halaman == H_TRANSIT:
    pw = portwatch_df()
    if pw.empty:
        st.warning("Data PortWatch belum tersedia. Jalankan `python scripts/perbarui_portwatch.py`.")
    else:
        st.markdown(
            "Peta live hanya melihat kapal yang tertangkap penerima darat. Untuk gambaran utuh, halaman ini memakai "
            "**IMF PortWatch**: hitungan kapal yang melintasi setiap selat per hari, dari AIS **satelit**, sejak 2019. "
            f"Data terakhir: **{pw['tanggal'].max():%d %b %Y}** (PortWatch terbit dengan jeda beberapa hari)."
        )
        temuan = portwatch.temuan_cepat(pw)
        if temuan:
            st.markdown("**Temuan cepat:**\n" + "\n".join(f"- {k}" for k in temuan))
        id_ke_nama = {k: v["nama"] for k, v in portwatch.SELAT.items() if k in set(pw["portid"])}
        t1, t2, t3 = st.columns([1.4, 1, 1])
        pilih_id = t1.selectbox("Strait", list(id_ke_nama), format_func=lambda k: f"{id_ke_nama[k]} · {portwatch.SELAT[k]['alki']}"
                                if portwatch.SELAT[k]["grup"] == "Indonesia" else id_ke_nama[k])
        jendela = t2.select_slider("Moving average (days)", [7, 14, 30, 60, 90], value=30)
        rentang = t3.selectbox("Range", ["1 tahun", "2 tahun", "Semua (sejak 2019)"], index=2)
        tr = portwatch.tren(pw, pilih_id, jendela)
        if rentang != "Semua (sejak 2019)":
            tahun = int(rentang.split()[0])
            tr = tr[tr["tanggal"] >= tr["tanggal"].max() - pd.DateOffset(years=tahun)]

        akhir = tr.tail(30)
        setahun_lalu = pw[(pw["portid"] == pilih_id)
                          & pw["tanggal"].between(tr["tanggal"].max() - pd.Timedelta(days=394), tr["tanggal"].max() - pd.Timedelta(days=365))]
        m1, m2, m3, m4 = st.columns(4)
        rata30 = akhir["n_total"].mean()
        m1.metric("Kapal per hari (30 hari)", ribuan(rata30),
                  f"{(rata30 / setahun_lalu['n_total'].mean() - 1) * 100:+.1f}% vs tahun lalu".replace(".", ",") if not setahun_lalu.empty else None)
        m2.metric("Tanker per hari", ribuan(akhir['n_tanker'].mean()), f"{100 * akhir['n_tanker'].sum() / max(akhir['n_total'].sum(), 1):.0f}% dari total", delta_color="off")
        m3.metric("Kapasitas per hari", f"{ribuan(akhir['capacity'].mean() / 1e6, 1)} jt DWT")
        m4.metric("Rekor harian", ribuan(tr['n_total'].max()), f"{tr.loc[tr['n_total'].idxmax(), 'tanggal']:%d %b %Y}", delta_color="off")

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=tr["tanggal"], y=tr["n_total"], mode="lines", name="Harian",
                                 line=dict(color="#3a4a5e", width=1), hovertemplate="%{x|%d %b %Y}: %{y} kapal<extra></extra>"))
        fig.add_trace(go.Scatter(x=tr["tanggal"], y=tr["rata_bergerak"], mode="lines", name=f"Rata-rata {jendela} hari",
                                 line=dict(color=TEAL, width=2.5), hovertemplate="%{x|%d %b %Y}: %{y:.0f} kapal<extra></extra>"))
        tanker_rb = tr["n_tanker"].rolling(jendela, min_periods=max(1, jendela // 2)).mean()
        fig.add_trace(go.Scatter(x=tr["tanggal"], y=tanker_rb, mode="lines", name=f"Tanker ({jendela} hari)",
                                 line=dict(color=MERAH, width=2), hovertemplate="%{x|%d %b %Y}: %{y:.0f} tanker<extra></extra>"))
        fig.update_layout(template=TEMPLATE, title=f"Transit harian {id_ke_nama[pilih_id]}", height=420,
                          margin=dict(l=10, r=10, t=50, b=10), legend=dict(orientation="h", y=1.08, x=1, xanchor="right"),
                          yaxis_title="kapal per hari", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        aksesibel.tampilkan_grafik(st, "g1", fig, width="stretch")
        if pilih_id == "chokepoint5":
            st.caption("⚠️ Angka Selat Malaka naik sekitar 30% dalam satu bulan pada November 2021, sementara selat lain tidak. "
                       "Lompatan setajam itu lebih mungkin berasal dari perubahan cakupan atau cara penghitungan PortWatch "
                       "daripada lonjakan lalu lintas sungguhan, jadi perbandingan sebelum dan sesudah 2022 perlu dibaca hati-hati.")

        c1, c2 = st.columns(2)
        bd = portwatch.bandingkan(pw, 365)
        warna_bd = [TEAL if g == "Indonesia" else ABU for g in bd["grup"]]
        bd["label"] = [f"{s_} · {a}" if g == "Indonesia" else s_ for s_, g, a in zip(bd["selat"], bd["grup"], bd["alki"])]
        fig_bd = grafik_batang(bd, "rata_harian", "label", "Rata-rata kapal per hari, 365 hari terakhir", warna=warna_bd,
                               hover="persen_tanker", satuan="kapal/hari")
        fig_bd.update_traces(hovertemplate="<b>%{y}</b><br>%{x} kapal per hari<br>tanker %{customdata}%<extra></extra>")
        fig_bd.update_xaxes(title="kapal per hari")
        aksesibel.tampilkan_grafik(c1, "g2", fig_bd, width="stretch")
        kp = portwatch.komposisi(pw, pilih_id, 365)
        warna_jenis = {"Tanker": MERAH, "Kontainer": "#4cc9f0", "Curah kering": "#f2b705", "Kargo umum": "#c77dff", "Ro-Ro": "#80ed99"}
        fig_kp = grafik_batang(kp, "kapal", "jenis", f"Jenis kapal di {id_ke_nama[pilih_id]}, 365 hari terakhir",
                               warna=[warna_jenis.get(j, ABU) for j in kp["jenis"]], hover="persen", satuan="transit")
        aksesibel.tampilkan_grafik(c2, "g3", fig_kp, width="stretch")
        st.caption("Teal = selat di perairan Indonesia. Selat Malaka bukan ALKI: ia selat internasional yang dikelola bersama "
                   "Indonesia, Malaysia, dan Singapura. Sunda (ALKI I), Lombok dan Makassar (ALKI II), serta Ombai (ALKI III) "
                   "adalah jalur alternatif yang ditetapkan Indonesia.")

        st.subheader("Bandingkan dengan selat lain")
        lain = [k for k in id_ke_nama if k != pilih_id] or list(id_ke_nama)
        pembanding = st.selectbox("Pembanding", lain, format_func=id_ke_nama.get, key="selat_pembanding")
        dua = portwatch.bandingkan_dua_selat(pw, pilih_id, pembanding, 365)
        b1, b2, b3, b4 = st.columns(4)
        b1.metric(dua["a"]["selat"], f"{ribuan(dua['a']['rata_harian'])} kapal/hari", f"tanker {dua['a']['persen_tanker']:.0f}%", delta_color="off")
        b2.metric(dua["b"]["selat"], f"{ribuan(dua['b']['rata_harian'])} kapal/hari", f"tanker {dua['b']['persen_tanker']:.0f}%", delta_color="off")
        b3.metric("Rasio", "-" if pd.isna(dua["rasio"]) else f"{ribuan(dua['rasio'], 1)}x")
        b4.metric("Korelasi harian", "-" if pd.isna(dua["korelasi"]) else ribuan(dua["korelasi"], 2),
                  help="Mendekati 1: kedua selat ramai dan sepi bersamaan. Mendekati 0: tidak saling terkait.")
        st.caption("365 hari terakhir dalam data PortWatch.")

        c3, c4 = st.columns(2)
        with c3:
            st.subheader("Unusual days")
            an = portwatch.anomali(pw, pilih_id)
            if an.empty:
                st.write("Tidak ada hari yang menyimpang ≥ 2,5 simpangan baku dari 28 hari sebelumnya.")
            else:
                an = an.sort_values("tanggal", ascending=False).head(12)
                an["tanggal"] = an["tanggal"].dt.strftime("%d %b %Y")
                st.dataframe(an.rename(columns={"tanggal": "Tanggal", "n_total": "Kapal", "n_tanker": "Tanker", "z": "z-score"})
                             [["Tanggal", "Kapal", "Tanker", "z-score"]], width="stretch", hide_index=True)
        with c4:
            st.subheader("Hari tersibuk dalam seminggu")
            pm = portwatch.pola_mingguan(pw, pilih_id, 365)
            fig_pm = go.Figure(go.Bar(
                x=pm["hari"], y=pm["rata_harian"], marker_color=TEAL, customdata=pm["selisih_persen"],
                hovertemplate="%{x}: %{y:.0f} kapal/hari<br>%{customdata:+.1f}% dari rata-rata pekan<extra></extra>",
            ))
            fig_pm.update_layout(template=TEMPLATE, height=260, margin=dict(l=10, r=10, t=10, b=10),
                                 yaxis_title="kapal per hari", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            aksesibel.tampilkan_grafik(st, "g4", fig_pm, width="stretch")
            st.subheader("Average per year")
            pt = portwatch.per_tahun(pw[pw["portid"] == pilih_id])
            st.dataframe(pt.rename(columns={"tahun": "Tahun", "rata_harian": "Kapal/hari", "hari": "Hari data"})
                         [["Tahun", "Kapal/hari", "Hari data"]], width="stretch", hide_index=True)

    if mode_belajar:
        with st.expander("🎓 AIS darat vs AIS satelit, dan apa itu 'transit'"):
            st.markdown(
                """
                Penerima AIS di darat hanya menjangkau 40–70 km dari pantai, dan jumlahnya tidak merata. **Satelit**
                menangkap sinyal AIS dari orbit, sehingga cakupannya merata di tengah laut, tetapi datanya mahal dan
                biasanya tidak dibuka secara live. IMF PortWatch membeli data satelit tersebut lalu membuka
                **hasil olahannya**: berapa kapal yang **melintasi** garis batas setiap selat per hari.

                Satu "transit" = satu kapal yang masuk dari satu sisi dan keluar dari sisi lain. Kapal yang berlabuh di
                selat tidak dihitung, jadi angka ini mengukur **lalu lintas lewat**, bukan kepadatan.

                Hari yang tidak biasa dicari dengan z-score yang sama seperti mendeteksi lonjakan harga:

                ```python
                acuan = d["n_total"].shift(1).rolling(28)          # 28 hari sebelumnya, tanpa hari ini
                d["z"] = (d["n_total"] - acuan.mean()) / acuan.std()
                ```
                `shift(1)` penting: tanpa itu, hari yang sedang diuji ikut membentuk "kebiasaan"-nya sendiri.
                """
            )

# ------------------------------------------------------------------ halaman heatmap
if halaman == H_HEAT:
    info_jejak = muat_data.info_sampel(jejak_f)
    if sumber == "live" and info_jejak["snapshot"] < 3:
        st.info(
            f"Jejak live baru {info_jejak['snapshot']} snapshot. Tekan **Refresh** beberapa kali agar jejak terkumpul, "
            "atau beralih ke **Offline sample** untuk melihat heatmap dari rekaman penuh."
        )
    kh1, kh2, kh3 = st.columns(3)
    ukuran_sel = kh1.select_slider("Ukuran sel kepadatan (derajat)", [0.1, 0.25, 0.5], value=0.25)
    radius_heat = kh2.slider("Radius heatmap", 4, 24, 9)
    jumlah_sel = kh3.slider("Sel terpadat ditandai", 0, 10, 5)
    grid = analisis.grid_kepadatan(jejak_f, ukuran_sel)
    teratas = grid.head(jumlah_sel).copy()
    if not teratas.empty:
        teratas["label"] = [analisis.label_lokasi(a, b, pelabuhan, titik_kunci)
                            for a, b in zip(teratas["lat_tengah"], teratas["lon_tengah"])]
    if jejak_f.empty:
        st.warning("Tidak ada jejak yang lolos filter.")
    else:
        pusat2, zoom2 = peta.pusat_dan_zoom(jejak_f)
        m2 = peta.peta_heatmap(jejak_f, pelabuhan, titik_kunci, teratas if jumlah_sel else None,
                               radius=radius_heat, blur=radius_heat + 4, pusat=pusat2, zoom=zoom2)
        st_folium(m2, use_container_width=True, height=580, returned_objects=[], key="peta_heatmap", center=pusat2, zoom=zoom2)
    st.caption(
        f"Heatmap dibangun dari {ribuan(info_jejak['baris'])} posisi, {info_jejak['snapshot']} snapshot, "
        f"{info_jejak['kapal']} kapal unik ({fmt_wib(info_jejak['mulai'])} – {fmt_wib(info_jejak['selesai'])})."
    )

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Busiest grid cells")
        if teratas.empty:
            st.write("-")
        else:
            tampil = teratas.rename(columns={"label": "Lokasi", "kapal": "Kapal unik", "titik": "Posisi terekam",
                                             "lat_tengah": "Lat", "lon_tengah": "Lon"})
            st.dataframe(tampil[["Lokasi", "Kapal unik", "Posisi terekam", "Lat", "Lon"]],
                         width="stretch", hide_index=True)
    with c2:
        st.subheader("Longest trails")
        pj = analisis.panjang_jejak_km(jejak_f)
        if pj.empty:
            st.write("Perlu minimal 2 snapshot.")
        else:
            st.dataframe(pj.rename(columns={"label": "Kapal", "kategori": "Tipe", "segmen": "Segmen", "km": "Jarak (km)"})
                         [["Kapal", "Tipe", "Segmen", "Jarak (km)"]], width="stretch", hide_index=True)

    if mode_belajar:
        with st.expander("🎓 Mengapa heatmap bisa menggambar 'jalur' padahal datanya hanya titik?"):
            st.markdown(
                """
                Satu snapshot hanya berisi **posisi sesaat**. Namun jika snapshot direkam setiap 60 detik selama
                10 menit, sebuah kapal kontainer berkecepatan 20 knot (37 km/jam) meninggalkan 10 titik sepanjang
                sekitar 6 km. Ratusan kapal yang melakukan hal yang sama menggambar **traffic separation scheme**
                (jalur satu arah ke tenggara dan ke barat laut) dengan sendirinya; heatmap hanya "menyalakan" tempat
                yang banyak titiknya.

                **Grid kepadatan** (`grid_kepadatan` di `src/analisis.py`) bekerja lebih sederhana lagi: koordinat
                dibulatkan ke bawah ke kelipatan ukuran sel, lalu dihitung per sel.

                ```python
                g["lat_sel"] = np.floor(g["lat"] / ukuran_deg)
                g["lon_sel"] = np.floor(g["lon"] / ukuran_deg)
                agg = g.groupby(["lat_sel", "lon_sel"]).agg(titik=("mmsi", "size"), kapal=("mmsi", "nunique"))
                ```
                Dua ukuran berbeda: `titik` menghitung semua posisi (kapal yang berlabuh berbulan-bulan akan
                menumpuk), sedangkan `kapal` menghitung kapal unik (MMSI). Area labuh jangkar di Singapura
                menang di `titik`, jalur pelayaran menang di `kapal`.
                """
            )

# ------------------------------------------------------------------ halaman siapa yang menguasai
if halaman == H_SIAPA:
    if terkini_f.empty:
        st.warning("Tidak ada kapal yang lolos filter.")
    else:
        g1, g2 = st.columns(2)
        per_bendera = analisis.hitung_unik(terkini_f, "bendera", 14)
        warna_b = [TEAL if b == "Indonesia" else (ABU if b == km.TIDAK_DIKETAHUI else "#4cc9f0") for b in per_bendera["bendera"]]
        aksesibel.tampilkan_grafik(g1, "g5", grafik_batang(per_bendera, "kapal", "bendera", "Negara bendera (snapshot terkini)",
                                      warna=warna_b, hover="persen"), width="stretch")
        per_kategori = analisis.hitung_unik(terkini_f, "kategori")
        aksesibel.tampilkan_grafik(g2, "g6", grafik_batang(per_kategori, "kapal", "kategori", "Jenis kapal (snapshot terkini)",
                                      warna=[peta.warna_kategori(k) for k in per_kategori["kategori"]], hover="persen"),
                        width="stretch")
        st.caption("Teal = Indonesia. Bendera ditebak dari tiga digit pertama MMSI, jadi 'Panama', 'Liberia', dan "
                   "'Kepulauan Marshall' adalah bendera kemudahan: pemiliknya bisa dari negara mana saja.")

        g3, g4 = st.columns(2)
        per_fase = analisis.hitung_unik(terkini_f, "fase")
        aksesibel.tampilkan_grafik(g3, "g7", grafik_batang(per_fase, "kapal", "fase", "Fase pelayaran", hover="persen"), width="stretch")
        sog = pd.to_numeric(terkini_f.drop_duplicates("mmsi")["sog_knot"], errors="coerce").dropna()
        fig_sog = px.histogram(sog, nbins=25, template=TEMPLATE, title="Sebaran kecepatan (knot)",
                               color_discrete_sequence=[TEAL])
        fig_sog.update_layout(showlegend=False, xaxis_title="knot", yaxis_title="kapal", bargap=0.08,
                              margin=dict(l=10, r=10, t=50, b=10), paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)", height=360)
        fig_sog.update_traces(hovertemplate="%{x} knot<br>%{y} kapal<extra></extra>")
        aksesibel.tampilkan_grafik(g4, "g8", fig_sog, width="stretch")

        g5, g6 = st.columns(2)
        tujuan = terkini_f.drop_duplicates("mmsi")
        tujuan = tujuan.assign(tujuan=tujuan["tujuan"].map(analisis.rapikan_tujuan)).dropna(subset=["tujuan"])
        per_tujuan = analisis.hitung_unik(tujuan, "tujuan", 12)
        if per_tujuan.empty:
            g5.info("Belum ada kapal yang mengirim tujuan (pesan statis datang tiap 6 menit).")
        else:
            aksesibel.tampilkan_grafik(g5, "g9", grafik_batang(per_tujuan, "kapal", "tujuan", "Tujuan yang dilaporkan (AIS)", hover="persen"),
                            width="stretch")
        indo = terkini_f[terkini_f["bendera"] == "Indonesia"]
        per_kat_indo = analisis.hitung_unik(indo, "kategori")
        if per_kat_indo.empty:
            g6.info("Tidak ada kapal berbendera Indonesia yang lolos filter.")
        else:
            aksesibel.tampilkan_grafik(g6, "g10", grafik_batang(per_kat_indo, "kapal", "kategori", "Kapal berbendera Indonesia menurut jenis",
                                          warna=[peta.warna_kategori(k) for k in per_kat_indo["kategori"]], hover="persen"),
                            width="stretch")
        st.caption("Tujuan diketik manual oleh awak kapal, sehingga ejaannya beragam (SINGAPORE, SG SIN, S'PORE). "
                   "Ejaan umum dan kode labuh jangkar Singapura (PEBGA, AEW, ...) sudah disamakan.")

    if mode_belajar:
        with st.expander("🎓 Mengapa menghitung kapal unik, bukan baris, dan apa itu bendera kemudahan?"):
            st.markdown(
                """
                Dalam jejak, satu kapal muncul di banyak snapshot. Jika yang dihitung adalah **baris**, kapal yang
                berlabuh berminggu-minggu akan terlihat seperti puluhan kapal. Karena itu seluruh grafik memakai
                `groupby(...)["mmsi"].nunique()`: MMSI unik per kapal, sehingga hitungannya benar-benar jumlah kapal.

                **Bendera kemudahan** (flag of convenience): pemilik kapal mendaftarkan kapalnya di negara dengan pajak
                dan aturan yang longgar. Itulah sebabnya Panama, Liberia, dan Kepulauan Marshall, tiga negara kecil
                tanpa industri pelayaran besar, hampir selalu memuncaki grafik bendera. "Siapa yang menguasai selat"
                menurut bendera bukan berarti siapa pemiliknya; data kepemilikan sebenarnya tidak ada di AIS.
                """
            )

# ------------------------------------------------------------------ halaman chokepoint & pangkalan
if halaman == H_CHOKE:
    st.markdown(
        "Siapa yang sedang berada di **titik tersempit** selat, dan apa yang ada di depan **pangkalan TNI AL**? "
        "Radius dihitung dari posisi pada snapshot terkini (setelah filter)."
    )
    radius_km = st.slider("Radius pantau (km)", 5, 60, 25, 5)
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Chokepoints")
        sibuk_titik = analisis.sibuk_per_titik(terkini_f, titik_kunci, radius_km)
        st.dataframe(sibuk_titik.rename(columns={"nama": "Titik", "kapal": "Kapal", "tanker": "Tanker"})[["Titik", "Kapal", "Tanker"]],
                     width="stretch", hide_index=True)
    with c2:
        st.subheader("Ports & naval bases")
        sibuk_pel = analisis.sibuk_per_titik(terkini_f, pelabuhan, radius_km)
        sibuk_pel = sibuk_pel.merge(pelabuhan[["nama", "jenis"]], on="nama", how="left")
        sibuk_pel["jenis"] = sibuk_pel["jenis"].map({"pelabuhan": "Pelabuhan", "pangkalan_al": "Pangkalan AL"})
        st.dataframe(sibuk_pel.rename(columns={"nama": "Lokasi", "negara": "Negara", "jenis": "Jenis", "kapal": "Kapal", "tanker": "Tanker"})
                     [["Lokasi", "Negara", "Jenis", "Kapal", "Tanker"]].head(15), width="stretch", hide_index=True)

    st.subheader("Military & law enforcement broadcasting AIS")
    militer = terkini_f[terkini_f["kategori"] == "Militer & penegak hukum"].drop_duplicates("mmsi")
    if militer.empty:
        st.write("Tidak ada kapal yang melaporkan tipe militer/penegak hukum pada snapshot ini.")
    else:
        st.dataframe(militer[["label", "bendera", "tipe", "fase", "sog_knot", "pelabuhan_terdekat", "jarak_pelabuhan_km", "mmsi"]]
                     .rename(columns={"label": "Kapal", "bendera": "Bendera", "tipe": "Tipe", "fase": "Fase", "sog_knot": "Knot",
                                      "pelabuhan_terdekat": "Dekat", "jarak_pelabuhan_km": "km", "mmsi": "MMSI"}),
                     width="stretch", hide_index=True)
    st.caption(
        "Kapal perang tidak wajib memancarkan AIS dan umumnya mematikannya saat operasi; yang terlihat di sini "
        "hanya kapal patroli, SAR, dan penegak hukum yang memilih untuk tampil. Tidak terlihat bukan berarti tidak ada."
    )

    if mode_belajar:
        with st.expander("🎓 Rumus haversine untuk 'kapal dalam radius X km'"):
            st.markdown(
                r"""
                Jarak lingkaran besar antara dua titik di permukaan bola berjari-jari $R$:

                $$a = \sin^2\!\left(\frac{\Delta\varphi}{2}\right) + \cos\varphi_1 \cos\varphi_2 \sin^2\!\left(\frac{\Delta\lambda}{2}\right),
                \qquad d = 2R \arcsin\sqrt{a}$$

                dengan $\varphi$ lintang dan $\lambda$ bujur dalam radian, $R = 6.371$ km. `haversine_vektor` di
                `src/analisis.py` menghitung jarak ribuan kapal ke satu titik sekaligus dengan numpy, lalu
                `kapal_di_sekitar` menyaring yang di bawah radius. Di dekat khatulistiwa 1° lintang ≈ 111 km,
                jadi radius 25 km ≈ 0,22°.
                """
            )

# ------------------------------------------------------------------ halaman data
if halaman == H_DATA:
    st.subheader("Latest snapshot")
    kolom_tampil = ["label", "mmsi", "bendera", "kategori", "tipe", "tujuan", "fase", "status_nav", "sog_knot",
                    "kecepatan_kmh", "cog", "heading", "lat", "lon", "pelabuhan_terdekat", "jarak_pelabuhan_km",
                    "panjang_m", "lebar_m", "sarat_m", "imo", "callsign", "kelas", "waktu_pesan"]
    kolom_tampil = [k for k in kolom_tampil if k in terkini_f.columns]
    teks_cari = st.text_input("🔎 Cari nama, MMSI, IMO, callsign, atau tujuan", placeholder="mis. tanker, 563, SGSIN")
    tabel_cari = analisis.cari_kapal(terkini_f, teks_cari)
    if teks_cari.strip():
        st.caption(f"{len(tabel_cari)} dari {len(terkini_f)} baris cocok.")
    st.dataframe(tabel_cari[kolom_tampil].sort_values("label"), width="stretch", hide_index=True, height=420)
    d1, d2 = st.columns(2)
    d1.download_button("⬇️ Download snapshot terkini (CSV)", terkini_f.to_csv(index=False).encode("utf-8"),
                       "snapshot_terkini.csv", "text/csv", width="stretch")
    d2.download_button("⬇️ Download seluruh jejak (CSV)", jejak_f.to_csv(index=False).encode("utf-8"),
                       "jejak.csv", "text/csv", width="stretch")
    st.download_button("📝 Unduh laporan Markdown", laporan.laporan_markdown(terkini_f).encode("utf-8"),
                       "laporan_selat_malaka.md", "text/markdown",
                       help="Angka utama, bendera, kategori kapal, dan fase pelayaran sesuai filter dalam format Markdown.")
    with st.expander("📣 Teks ringkas untuk dibagikan"):
        st.caption("Satu paragraf (maks. 280 karakter) yang merangkum snapshot saat ini. Salin dari kotak di bawah.")
        st.code(laporan.teks_bagikan(terkini_f), language=None)
    with st.expander("🩺 Cek kualitas data (snapshot sesuai filter)"):
        st.caption("Pemeriksaan otomatis: MMSI ganda atau bukan 9 digit, koordinat di luar jangkauan, kecepatan tidak wajar, "
                   "nama atau tipe kapal kosong. Baris berstatus *perhatian* perlu dicek sebelum angka dikutip.")
        st.dataframe(laporan.cek_kualitas(terkini_f), width="stretch", hide_index=True)

    st.subheader("Reference points")
    r1, r2 = st.columns([2, 1])
    r1.dataframe(pelabuhan, width="stretch", hide_index=True, height=300)
    r2.dataframe(titik_kunci[["nama", "lat", "lon"]], width="stretch", hide_index=True, height=300)

    st.subheader("Sources & limitations")
    st.markdown(
        f"""
        - **Posisi kapal**: [Open Waters AIS](https://openwaters.io/ais/), `{ais.URL_API}`, kotak batas lintang
          {ais.BBOX_SELAT['lamin']} s.d. {ais.BBOX_SELAT['lamax']}, bujur {ais.BBOX_SELAT['lomin']} s.d. {ais.BBOX_SELAT['lomax']}.
          Posisi yang lebih tua dari 3 jam tidak diambil. Tanpa kunci; gratis untuk penggunaan non-komersial.
        - **Negara bendera**: dari Maritime Identification Digits (3 digit pertama MMSI), standar ITU-R M.585 (`src/mmsi.py`).
          MID yang tidak ada dalam daftar menjadi "Tidak diketahui".
        - **Tipe kapal**: kode AIS 0–99 (ITU-R M.1371) yang diisi sendiri oleh operator kapal; bisa salah atau kosong.
        - **Pelabuhan, pangkalan, titik kunci**: koordinat dari Wikipedia dan peta umum, dibulatkan (`data/pelabuhan.csv`,
          `data/titik_kunci.csv`). Daftar tidak lengkap; pelabuhan kecil tidak dihitung.
        - **Cakupan tidak merata.** Penerima AIS darat menjangkau sekitar 40–70 km dari pantai. Selat Singapura dan
          pantai Malaysia tercakup sangat baik; pantai timur Sumatera dan laut lepas di utara lebih tipis. Area yang
          terlihat kosong belum tentu kosong.
        - **Kapal tanpa AIS tidak terlihat**: kapal kecil di bawah 300 GT tanpa AIS kelas B, sebagian kapal perang,
          dan kapal yang sengaja mematikan pemancar ("dark ships").
        - **Disclaimer.** Seluruh data berasal dari sumber publik dan bersifat edukatif; bukan data operasional
          pelayaran dan tidak boleh dipakai untuk navigasi, pengawasan, atau keputusan keselamatan. Proyek ini
          merupakan portofolio pribadi dan tidak berafiliasi dengan Open Waters, otoritas pelabuhan, TNI AL, atau
          operator kapal mana pun.
        """
    )

# ------------------------------------------------------------------ halaman cara kerja
if halaman == H_CARA:
    # APA: cakupan dan umur setiap dataset. MENGAPA: rincian dari lencana 🕒 di sidebar.
    with st.expander("📅 Cakupan & kesegaran data"):
        st.caption("Tanggal terakhir tiap dataset dibanding hari ini. Status mengikuti jadwal pembaruan sumbernya: "
                   "🟢 sesuai jadwal, 🟡 mulai terlambat, 🔴 jauh lewat jadwal, ⚪ arsip yang memang tidak diperbarui.")
        st.dataframe(kesegaran.tabel_kesegaran(KESEGARAN), hide_index=True, width="stretch")
    # APA: kamus data per berkas dan kolom. MENGAPA: jenis, isi kosong, dan rentang tiap kolom kelihatan tanpa membuka
    # berkasnya; dokumen Markdown-nya bisa diunduh.
    with st.expander(kamus_data.JUDUL):
        st.caption(kamus_data.PENGANTAR)
        kamus = muat_kamus_data()
        if not kamus:
            st.info(kamus_data.TANPA_DATA)
        else:
            st.caption(kamus_data.teks_ringkasan(kamus))
            st.dataframe(pd.DataFrame(kamus_data.tabel_berkas(kamus)), hide_index=True, width="stretch")
            pilihan_kamus = st.selectbox("Berkas", [b.nama for b in kamus], key="kamus_berkas")
            berkas_kamus = next(b for b in kamus if b.nama == pilihan_kamus)
            st.dataframe(pd.DataFrame(kamus_data.tabel_kolom(berkas_kamus)), hide_index=True, width="stretch")
            st.download_button("⬇️ Unduh kamus data (.md)", kamus_data.teks_markdown(kamus),
                               kamus_data.NAMA_BERKAS, "text/markdown", key="unduh_kamus")
    # APA: tabel silang dua kolom kategori. MENGAPA: "berapa per X per Y?" butuh dua sumbu sekaligus, dan di spreadsheet
    # ini berarti pivot table manual yang mudah salah; di sini jumlah di tepi selalu utuh walau kategorinya dilipat.
    with st.expander(tabel_silang.JUDUL):
        st.caption(tabel_silang.PENGANTAR)
        ts_tabel = muat_tabel_silang()
        if not ts_tabel:
            st.info(tabel_silang.TANPA_DATA)
        else:
            ts_nama = list(ts_tabel)
            ts_berkas = st.selectbox(
                "Berkas data", ts_nama, key="silang_berkas",
                index=ts_nama.index(tabel_silang.BERKAS_CONTOH) if tabel_silang.BERKAS_CONTOH in ts_nama else 0,
            )
            ts_df = ts_tabel[ts_berkas]
            ts_baris_awal, ts_kolom_awal, ts_ukuran_awal, ts_angka_awal = tabel_silang.bawaan(ts_df)
            ts_sumbu = tabel_silang.kolom_silang(ts_df)
            ts_kiri, ts_kanan = st.columns(2)
            ts_baris = ts_kiri.selectbox("Baris", ts_sumbu, key="silang_baris", index=ts_sumbu.index(ts_baris_awal))
            ts_opsi_kolom = [s for s in ts_sumbu if s != ts_baris]
            ts_kolom = ts_kanan.selectbox("Kolom", ts_opsi_kolom, key="silang_kolom",
                                          index=ts_opsi_kolom.index(ts_kolom_awal) if ts_kolom_awal in ts_opsi_kolom else 0)
            ts_opsi_ukuran = tabel_silang.ukuran_tersedia(ts_df)
            ts_ukuran = ts_kiri.selectbox("Isi sel", ts_opsi_ukuran, key="silang_ukuran",
                                          index=ts_opsi_ukuran.index(ts_ukuran_awal))
            ts_angka = None
            if ts_ukuran != tabel_silang.BARIS:
                ts_opsi_angka = tabel_silang.kolom_angka(ts_df)
                ts_angka = ts_kanan.selectbox("Kolom angka", ts_opsi_angka, key="silang_angka",
                                              index=ts_opsi_angka.index(ts_angka_awal) if ts_angka_awal in ts_opsi_angka else 0)
            ts_maks = st.radio("Kategori per sumbu", tabel_silang.PILIHAN_MAKS, horizontal=True, key="silang_maks",
                               index=tabel_silang.PILIHAN_MAKS.index(tabel_silang.MAKS_KATEGORI))
            ts_hasil = tabel_silang.hitung(ts_df, ts_baris, ts_kolom, ts_ukuran, ts_angka, ts_maks)
            st.caption(tabel_silang.teks_ringkasan(ts_hasil))
            ts_mode = st.radio("Tampilan", tabel_silang.tampilan_tersedia(ts_hasil), horizontal=True, key="silang_tampilan")
            st.dataframe(tabel_silang.tabel_teks(ts_hasil, ts_mode), hide_index=True, width="stretch")
            if ts_hasil.jumlah_data:
                aksesibel.tampilkan_grafik(st, "silang", tabel_silang.grafik(ts_hasil, template=TEMPLATE),
                                           width="stretch", key="grafik_silang")
            st.download_button("⬇️ Unduh tabel silang (.csv)", tabel_silang.csv_silang(ts_hasil, ts_mode),
                               tabel_silang.nama_berkas_csv(ts_berkas, ts_hasil, ts_mode), "text/csv", key="unduh_silang")
    # APA: saring baris satu berkas data dengan syarat per kolom. MENGAPA: "tunjukkan hanya baris yang ..." adalah langkah
    # pertama sebelum menghitung apa pun, dan hasilnya harus bisa dibawa pulang sebagai CSV, bukan hanya dilihat di layar.
    with st.expander(penyaring.JUDUL):
        st.caption(penyaring.PENGANTAR)
        ps_tabel = muat_tabel_penyaring()
        if not ps_tabel:
            st.info(penyaring.TANPA_DATA)
        else:
            ps_nama = list(ps_tabel)
            ps_berkas = st.selectbox(
                "Berkas data", ps_nama, key="saring_berkas",
                index=ps_nama.index(penyaring.BERKAS_CONTOH) if penyaring.BERKAS_CONTOH in ps_nama else 0,
            )
            ps_df = ps_tabel[ps_berkas]
            ps_jenis = penyaring.jenis_kolom(ps_df)
            ps_kolom = st.multiselect("Kolom yang disaring", list(ps_jenis), key="saring_kolom",
                                      placeholder="pilih satu kolom atau lebih")
            ps_syarat = []
            for ps_k in ps_kolom:
                ps_seri = ps_df[ps_k]
                if ps_jenis[ps_k] == penyaring.ANGKA:
                    ps_bawah, ps_atas = penyaring.rentang(ps_seri)
                    if penyaring.bulat(ps_seri):
                        ps_bawah, ps_atas = int(ps_bawah), int(ps_atas)
                    if ps_bawah == ps_atas:
                        st.caption(f"{ps_k}: semua nilainya {penyaring.format_angka(ps_bawah)}, tidak perlu disaring.")
                        continue
                    ps_pilih = st.slider(f"{ps_k} (angka)", ps_bawah, ps_atas, (ps_bawah, ps_atas),
                                         key=f"saring_nilai_{ps_k}")
                    ps_syarat.append(penyaring.syarat_rentang(ps_k, *ps_pilih))
                elif ps_jenis[ps_k] == penyaring.KATEGORI:
                    ps_pilih = st.multiselect(f"{ps_k} (kategori)", penyaring.pilihan(ps_seri),
                                              key=f"saring_nilai_{ps_k}", placeholder="semua nilai")
                    if ps_pilih:
                        ps_syarat.append(penyaring.syarat_pilihan(ps_k, ps_pilih))
                else:
                    ps_kata = st.text_input(f"{ps_k} (teks)", key=f"saring_nilai_{ps_k}", placeholder="potongan kata")
                    if ps_kata.strip():
                        ps_syarat.append(penyaring.syarat_teks(ps_k, ps_kata))
            ps_hasil = penyaring.terapkan(ps_df, ps_syarat)
            st.caption(penyaring.teks_ringkasan(len(ps_df), len(ps_hasil), ps_syarat))
            if ps_syarat:
                st.dataframe(pd.DataFrame(penyaring.tabel_syarat(ps_syarat)), hide_index=True, width="stretch")
            st.dataframe(penyaring.tabel_tampil(ps_hasil), hide_index=True, width="stretch")
            if len(ps_hasil) > penyaring.MAKS_TAMPIL:
                st.caption(f"Hanya {penyaring.MAKS_TAMPIL} baris pertama yang tampil; berkas unduhannya memuat semua baris.")
            st.download_button("⬇️ Unduh hasil saringan (.csv)", penyaring.csv_hasil(ps_hasil),
                               penyaring.nama_berkas_csv(ps_berkas, ps_syarat), "text/csv", key="unduh_saringan")
    # APA: seberapa terpusat satu ukuran di segelintir kategori. MENGAPA: klasemen menunjukkan siapa yang terbesar, tetapi
    # belum menjawab apakah yang terbesar itu menguasai semuanya; diagram Pareto dan HHI menjawabnya dengan angka.
    with st.expander(konsentrasi.JUDUL):
        st.caption(konsentrasi.PENGANTAR)
        ks_tabel = muat_tabel_klasemen()
        if not ks_tabel:
            st.info(konsentrasi.TANPA_DATA)
        else:
            ks_nama = list(ks_tabel)
            ks_berkas = st.selectbox(
                "Berkas data", ks_nama, key="konsentrasi_berkas",
                index=ks_nama.index(konsentrasi.BERKAS_CONTOH) if konsentrasi.BERKAS_CONTOH in ks_nama else 0,
            )
            ks_df = ks_tabel[ks_berkas]
            ks_kategori_awal, ks_ukuran_awal, ks_angka_awal = konsentrasi.bawaan(ks_df)
            ks_opsi_kategori = klasemen.kolom_kategori(ks_df)
            ks_opsi_ukuran = [u for u in konsentrasi.UKURAN if u in klasemen.ukuran_tersedia(ks_df)]
            ks_kiri, ks_kanan = st.columns(2)
            ks_kategori = ks_kiri.selectbox("Kolom kategori", ks_opsi_kategori, key="konsentrasi_kategori",
                                            index=ks_opsi_kategori.index(ks_kategori_awal))
            ks_ukuran = ks_kanan.selectbox("Ukuran", ks_opsi_ukuran, key="konsentrasi_ukuran",
                                           index=ks_opsi_ukuran.index(ks_ukuran_awal))
            ks_angka = None
            if ks_ukuran == konsentrasi.TOTAL:
                ks_opsi_angka = klasemen.kolom_angka(ks_df)
                ks_angka = st.selectbox("Kolom angka", ks_opsi_angka, key="konsentrasi_angka",
                                        index=ks_opsi_angka.index(ks_angka_awal) if ks_angka_awal in ks_opsi_angka else 0)
            ks_target = st.radio("Target pangsa kumulatif (%)", konsentrasi.PILIHAN_TARGET, horizontal=True,
                                 key="konsentrasi_target", index=konsentrasi.PILIHAN_TARGET.index(konsentrasi.TARGET))
            try:
                ks_hasil = konsentrasi.hitung(ks_df, ks_kategori, ks_ukuran, ks_angka, ks_target)
            except ValueError as e:
                st.info(f"Konsentrasi tidak bisa dihitung: {e}.")
            else:
                st.caption(konsentrasi.teks_ringkasan(ks_hasil))
                aksesibel.tampilkan_grafik(st, "konsentrasi", konsentrasi.grafik(ks_hasil, template=TEMPLATE),
                                           deskripsi=konsentrasi.deskripsi(ks_hasil), width="stretch",
                                           key="grafik_konsentrasi")
                st.dataframe(pd.DataFrame(konsentrasi.tabel_kunci(ks_hasil)), hide_index=True, width="stretch")
                st.download_button("⬇️ Unduh semua kategori (.csv)", konsentrasi.csv_konsentrasi(ks_hasil),
                                   "konsentrasi.csv", "text/csv", key="unduh_konsentrasi")
    # APA: klasemen kategori menurut satu ukuran. MENGAPA: "siapa yang paling besar?" adalah pertanyaan pertama pada
    # tabel apa pun, dan jawabannya tidak boleh bergantung pada pengurutan manual di spreadsheet.
    with st.expander(klasemen.JUDUL):
        st.caption(klasemen.PENGANTAR)
        kl_tabel = muat_tabel_klasemen()
        if not kl_tabel:
            st.info(klasemen.TANPA_DATA)
        else:
            kl_nama = list(kl_tabel)
            kl_berkas = st.selectbox(
                "Berkas data", kl_nama, key="klasemen_berkas",
                index=kl_nama.index(klasemen.BERKAS_CONTOH) if klasemen.BERKAS_CONTOH in kl_nama else 0,
            )
            kl_df = kl_tabel[kl_berkas]
            kl_kategori_awal, kl_ukuran_awal, kl_angka_awal = klasemen.bawaan(kl_df)
            kl_opsi_kategori = klasemen.kolom_kategori(kl_df)
            kl_opsi_ukuran = klasemen.ukuran_tersedia(kl_df)
            kl_kiri, kl_kanan = st.columns(2)
            kl_kategori = kl_kiri.selectbox("Kolom kategori", kl_opsi_kategori, key="klasemen_kategori",
                                            index=kl_opsi_kategori.index(kl_kategori_awal))
            kl_ukuran = kl_kanan.selectbox("Ukuran", kl_opsi_ukuran, key="klasemen_ukuran",
                                           index=kl_opsi_ukuran.index(kl_ukuran_awal))
            kl_angka = None
            if kl_ukuran != klasemen.BARIS:
                kl_opsi_angka = klasemen.kolom_angka(kl_df)
                kl_angka = st.selectbox("Kolom angka", kl_opsi_angka, key="klasemen_angka",
                                        index=kl_opsi_angka.index(kl_angka_awal) if kl_angka_awal in kl_opsi_angka else 0)
            kl_kiri, kl_kanan = st.columns(2)
            kl_n = kl_kiri.radio("Tampilkan", klasemen.PILIHAN_N, horizontal=True, key="klasemen_n",
                                 index=klasemen.PILIHAN_N.index(klasemen.N_BAWAAN))
            kl_arah = kl_kanan.radio("Urutan", klasemen.ARAH, horizontal=True, key="klasemen_arah")
            kl_hasil = klasemen.susun(kl_df, kl_kategori, kl_ukuran, kl_angka, kl_n, kl_arah)
            st.caption(klasemen.teks_ringkasan(kl_hasil))
            if kl_hasil.baris:
                aksesibel.tampilkan_grafik(st, "klasemen", klasemen.grafik(kl_hasil, template=TEMPLATE),
                                           width="stretch", key="grafik_klasemen")
                st.dataframe(pd.DataFrame(klasemen.tabel_klasemen(kl_hasil)), hide_index=True, width="stretch")
                st.download_button("⬇️ Unduh klasemen (.csv)", klasemen.csv_klasemen(kl_hasil),
                                   klasemen.nama_berkas_csv(kl_berkas, kl_hasil), "text/csv", key="unduh_klasemen")
    # APA: naik turunnya satu ukuran dari periode pertama sampai terakhir. MENGAPA: membandingkan dua periode bisa
    # menyesatkan kalau salah satunya kebetulan ekstrem; di sini kelihatan juga jeda data dan periode yang belum penuh.
    with st.expander(tren_periode.JUDUL):
        st.caption(tren_periode.PENGANTAR)
        tp_tabel = muat_tabel_periode()
        if not tp_tabel:
            st.info(tren_periode.TANPA_DATA)
        else:
            tp_nama = list(tp_tabel)
            tp_berkas = st.selectbox(
                "Berkas data", tp_nama, key="tren_berkas",
                index=tp_nama.index(tren_periode.BERKAS_CONTOH) if tren_periode.BERKAS_CONTOH in tp_nama else 0,
            )
            tp_df = tp_tabel[tp_berkas]
            tp_jenis = dua_periode.kolom_waktu(tp_df)
            tp_ukuran_awal, tp_angka_awal = tren_periode.bawaan(tp_df)
            tp_kiri, tp_kanan = st.columns(2)
            tp_waktu = tp_kiri.selectbox("Kolom waktu", list(tp_jenis), key="tren_waktu")
            tp_opsi_ukuran = tren_periode.ukuran_tersedia(tp_df)
            tp_ukuran = tp_kanan.selectbox("Ukuran", tp_opsi_ukuran, key="tren_ukuran",
                                           index=tp_opsi_ukuran.index(tp_ukuran_awal))
            tp_angka = None
            if tp_ukuran != tren_periode.BARIS:
                tp_opsi_angka = dua_periode.kolom_angka(tp_df)
                tp_angka = st.selectbox("Kolom angka", tp_opsi_angka, key="tren_angka",
                                        index=tp_opsi_angka.index(tp_angka_awal) if tp_angka_awal in tp_opsi_angka else 0)
            tp_kelompok, tp_isi = tren_periode.KELOMPOK_BAWAAN.get(tp_berkas, (tren_periode.SEMUA, None))
            tp_opsi_kelompok = [tren_periode.SEMUA, *klasemen.kolom_kategori(tp_df)]
            tp_kiri, tp_kanan = st.columns(2)
            tp_kelompok = tp_kiri.selectbox("Persempit menurut", tp_opsi_kelompok, key="tren_kelompok",
                                            index=tp_opsi_kelompok.index(tp_kelompok))
            if tp_kelompok != tren_periode.SEMUA:
                tp_opsi_isi = tren_periode.nilai_kelompok(tp_df, tp_kelompok)
                tp_isi = tp_kanan.selectbox("Hanya", tp_opsi_isi, key="tren_isi",
                                            index=tp_opsi_isi.index(tp_isi) if tp_isi in tp_opsi_isi else 0)
                tp_df = tren_periode.pilih_kelompok(tp_df, tp_kelompok, tp_isi)
            tp_satuan_awal = dua_periode.satuan_bawaan(dua_periode.ke_waktu(tp_df[tp_waktu], tp_jenis[tp_waktu]),
                                                       tp_jenis[tp_waktu])
            tp_opsi_satuan = tren_periode.satuan_tersedia(tp_jenis[tp_waktu])
            tp_kiri, tp_kanan = st.columns(2)
            tp_satuan = tp_kiri.radio("Satuan periode", tp_opsi_satuan, horizontal=True, key="tren_satuan",
                                      index=tp_opsi_satuan.index(tp_satuan_awal))
            tp_jendela = tp_kanan.radio("Rata-rata bergerak (periode)", tren_periode.PILIHAN_JENDELA, horizontal=True,
                                        key="tren_jendela", index=tren_periode.PILIHAN_JENDELA.index(tren_periode.JENDELA),
                                        help="1 berarti tanpa rata-rata bergerak")
            try:
                tp_hasil = tren_periode.susun(tp_df, tp_waktu, tp_satuan, tp_ukuran, tp_angka, tp_jendela)
            except ValueError as e:
                st.info(f"Tren tidak bisa dihitung: {e}.")
            else:
                st.caption(tren_periode.teks_ringkasan(tp_hasil))
                aksesibel.tampilkan_grafik(st, "tren_periode", tren_periode.grafik(tp_hasil, template=TEMPLATE),
                                           deskripsi=tren_periode.deskripsi(tp_hasil), width="stretch",
                                           key="grafik_tren_periode")
                st.dataframe(pd.DataFrame(tren_periode.tabel_tren(tp_hasil)), hide_index=True, width="stretch")
                st.download_button("⬇️ Unduh semua periode (.csv)", tren_periode.csv_tren(tp_hasil),
                                   "tren_per_periode.csv", "text/csv", key="unduh_tren")
    # APA: dua periode dari satu berkas data berdampingan. MENGAPA: pertanyaan "dibanding periode sebelumnya naik
    # atau turun?" bisa dijawab langsung dari data yang ada, tanpa mengunduh dan mengolahnya di spreadsheet.
    with st.expander(dua_periode.JUDUL):
        st.caption(dua_periode.PENGANTAR)
        bp_tabel = muat_tabel_periode()
        if not bp_tabel:
            st.info(dua_periode.TANPA_DATA)
        else:
            bp_nama = list(bp_tabel)
            bp_berkas = st.selectbox(
                "Berkas data", bp_nama, key="periode_berkas",
                index=bp_nama.index(dua_periode.BERKAS_CONTOH) if dua_periode.BERKAS_CONTOH in bp_nama else 0,
            )
            bp_df = bp_tabel[bp_berkas]
            bp_jenis = dua_periode.kolom_waktu(bp_df)
            bp_kolom = st.selectbox("Kolom waktu", list(bp_jenis), key="periode_kolom")
            bp_waktu = dua_periode.ke_waktu(bp_df[bp_kolom], bp_jenis[bp_kolom])
            bp_satuan = st.radio(
                "Satuan periode", dua_periode.SATUAN, horizontal=True, key="periode_satuan",
                index=dua_periode.SATUAN.index(dua_periode.satuan_bawaan(bp_waktu, bp_jenis[bp_kolom])),
            )
            bp_daftar = dua_periode.daftar_periode(bp_waktu, bp_satuan)
            bp_bawaan = dua_periode.periode_bawaan(bp_daftar)
            if bp_bawaan is None:
                st.info(dua_periode.TANPA_DATA)
            else:
                bp_label = [p.label for p in bp_daftar]
                bp_kiri, bp_kanan = st.columns(2)
                bp_a = dua_periode.cari_periode(bp_daftar, bp_kiri.selectbox(
                    "Periode A", bp_label, index=bp_label.index(bp_bawaan[0].label), key="periode_a"))
                bp_b = dua_periode.cari_periode(bp_daftar, bp_kanan.selectbox(
                    "Periode B", bp_label, index=bp_label.index(bp_bawaan[1].label), key="periode_b"))
                bp_baris = dua_periode.bandingkan(bp_df, bp_kolom, bp_a, bp_b)
                st.caption(dua_periode.teks_ringkasan(bp_baris, bp_a.label, bp_b.label))
                st.dataframe(pd.DataFrame(dua_periode.tabel_banding(bp_baris, bp_a.label, bp_b.label)),
                             hide_index=True, width="stretch")
                st.download_button(
                    "⬇️ Unduh perbandingan (.csv)", dua_periode.csv_banding(bp_baris, bp_a.label, bp_b.label),
                    dua_periode.nama_berkas_csv(bp_berkas, bp_a, bp_b), "text/csv", key="unduh_periode",
                )
    # APA: satu kotak pencarian untuk semua berkas data. MENGAPA: pertanyaan "kata ini ada di berkas mana?" tidak perlu
    # membuka berkas satu per satu.
    with st.expander(pencarian.JUDUL):
        st.caption(pencarian.PENGANTAR)
        kata_cari = st.text_input("Kata kunci", placeholder=f"contoh: {pencarian.CONTOH}", key="cari_data")
        if kata_cari.strip():
            tabel_cari = muat_tabel_pencarian()
            hasil_cari = pencarian.cari(tabel_cari, kata_cari)
            (st.success if hasil_cari else st.info)(pencarian.teks_ringkasan(hasil_cari, kata_cari, len(tabel_cari)))
            if hasil_cari:
                st.dataframe(pd.DataFrame(pencarian.tabel_hasil(hasil_cari)), hide_index=True, width="stretch")
                for cocokan in hasil_cari:
                    st.markdown(pencarian.contoh_markdown(cocokan, kata_cari))
                st.download_button("⬇️ Unduh hasil pencarian (.csv)", pencarian.hasil_csv(hasil_cari),
                                   pencarian.nama_berkas_hasil(kata_cari), "text/csv", key="unduh_hasil_cari")
    with st.expander(cuplikan.JUDUL):
        st.caption(cuplikan.PENGANTAR)
        cuplikan_lama = cuplikan.muat_cuplikan()
        if cuplikan_lama is None:
            st.info(cuplikan.TANPA_CUPLIKAN)
        else:
            daftar_perubahan = cuplikan.bandingkan(cuplikan_lama, cuplikan.buat_cuplikan())
            pesan = st.warning if cuplikan.ada_perubahan(daftar_perubahan) else st.success
            pesan(cuplikan.teks_ringkasan(daftar_perubahan, cuplikan_lama.get("dibuat")))
            st.dataframe(pd.DataFrame(cuplikan.tabel_perubahan(daftar_perubahan)), hide_index=True, width="stretch")
            st.download_button("⬇️ Unduh laporan perubahan (.md)",
                               cuplikan.laporan_markdown(daftar_perubahan, cuplikan_lama.get("dibuat"), sitasi.PROYEK.judul),
                               cuplikan.nama_berkas_laporan(), "text/markdown", key="unduh_perubahan")

    # APA: kolom dari satu berkas data ditambahkan ke berkas lain lewat kode yang sama. MENGAPA: datanya terpecah ke
    # beberapa berkas, dan menggabungkannya di spreadsheet mudah menghilangkan atau melipatgandakan baris diam-diam.
    with st.expander(gabung_berkas.JUDUL):
        st.caption(gabung_berkas.PENGANTAR)
        gb_nama = list(muat_tabel_cetak(paket_data.tanda_isi()))
        if len(gb_nama) < 2:
            st.info(gabung_berkas.TANPA_DATA)
        else:
            gb_atas_kiri, gb_atas_kanan = st.columns(2)
            gb_utama = gb_atas_kiri.selectbox("Berkas utama", gb_nama, key="gabung_utama",
                                              index=gb_nama.index(gabung_berkas.BERKAS_KIRI))
            gb_opsi = [n for n in gb_nama if n != gb_utama]
            gb_pelengkap = gb_atas_kanan.selectbox(
                "Berkas pelengkap", gb_opsi, key="gabung_pelengkap",
                index=gb_opsi.index(gabung_berkas.BERKAS_KANAN) if gabung_berkas.BERKAS_KANAN in gb_opsi else 0,
            )
            gb_saran = {k.label: k for k in saran_kunci_gabung(paket_data.tanda_isi(), gb_utama, gb_pelengkap)}
            if not gb_saran:
                st.info(gabung_berkas.TANPA_KUNCI)
            else:
                gb_kunci = gb_saran[st.selectbox("Kolom yang dicocokkan (utama = pelengkap)", list(gb_saran),
                                                 key="gabung_kunci")]
                gb_cara = st.radio("Baris yang disimpan", gabung_berkas.CARA, horizontal=True, key="gabung_cara")
                try:
                    gb_hasil, gb_csv = susun_gabungan(paket_data.tanda_isi(), gb_utama, gb_pelengkap, gb_kunci.kiri,
                                                      gb_kunci.kanan, gb_cara)
                except ValueError as e:
                    st.info(f"Kedua berkas tidak bisa digabung: {e}.")
                else:
                    st.caption(gabung_berkas.teks_ringkasan(gb_hasil))
                    st.dataframe(gb_hasil.tabel.head(gabung_berkas.MAKS_TAMPIL), hide_index=True, width="stretch")
                    st.download_button("⬇️ Unduh hasil gabungan (.csv)", gb_csv,
                                       gabung_berkas.nama_berkas_csv(gb_utama, gb_pelengkap), "text/csv",
                                       key="unduh_gabungan")

    # APA: satu berkas data sebagai halaman HTML A4 yang siap dicetak. MENGAPA: mencetak aplikasinya langsung ikut
    # membawa menu dan tombol, dan tabelnya terpotong di tepi layar.
    with st.expander(halaman_cetak.JUDUL):
        st.caption(halaman_cetak.PENGANTAR)
        tabel_cetak = muat_tabel_cetak(paket_data.tanda_isi())
        if not tabel_cetak:
            st.info(halaman_cetak.TANPA_DATA)
        else:
            hc_nama = list(tabel_cetak)
            hc_berkas = st.selectbox(
                "Berkas data", hc_nama, key="cetak_berkas",
                index=hc_nama.index(halaman_cetak.BERKAS_CONTOH) if halaman_cetak.BERKAS_CONTOH in hc_nama else 0,
            )
            hc_df = tabel_cetak[hc_berkas]
            hc_kolom = st.multiselect("Kolom yang dicetak", list(hc_df.columns), halaman_cetak.kolom_bawaan(hc_df),
                                      key="cetak_kolom")
            hc_baris = st.radio("Baris pertama yang dicetak", halaman_cetak.PILIHAN_BARIS, horizontal=True,
                                index=halaman_cetak.PILIHAN_BARIS.index(halaman_cetak.BARIS_BAWAAN), key="cetak_baris")
            try:
                hc_cetak = halaman_cetak.siapkan(hc_df, hc_kolom, hc_baris)
            except ValueError as e:
                st.info(f"Halaman belum bisa dibuat: {e}.")
            else:
                st.caption(halaman_cetak.teks_ringkasan(hc_df, hc_cetak))
                st.download_button("⬇️ Unduh halaman cetak (.html)",
                                   susun_halaman_cetak(paket_data.tanda_isi(), hc_berkas, tuple(hc_kolom), hc_baris,
                                                       sitasi.hari_ini()),
                                   halaman_cetak.nama_berkas_html(hc_berkas), "text/html", key="unduh_cetak")

    # APA: semua berkas tabel di data/ dalam satu buku kerja Excel, satu lembar per berkas plus lembar Daftar isi.
    # MENGAPA: banyak orang lebih nyaman mengolah angka di spreadsheet daripada membuka belasan CSV satu per satu.
    with st.expander(ekspor_excel.JUDUL):
        st.caption(ekspor_excel.PENGANTAR)
        daftar_excel, buku_excel = muat_ekspor_excel(paket_data.tanda_isi())
        st.caption(ekspor_excel.teks_ringkasan(daftar_excel))
        if daftar_excel:
            st.dataframe(ekspor_excel.tabel_daftar(daftar_excel), hide_index=True, width="stretch")
            st.download_button("⬇️ Unduh semua tabel (.xlsx)", buku_excel, ekspor_excel.nama_berkas_excel(),
                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="unduh_excel")

    # APA: semua berkas data plus kamus, sumber, sitasi, dan lisensi dalam satu ZIP. MENGAPA: orang yang ingin
    # mengolah ulang angkanya cukup mengunduh sekali, lalu bisa mengecek keasliannya lewat MANIFEST.csv.
    with st.expander(paket_data.JUDUL):
        st.caption(paket_data.PENGANTAR)
        isi_paket, zip_paket = muat_paket_data(paket_data.tanda_isi())
        st.caption(paket_data.teks_ringkasan(isi_paket))
        st.dataframe(pd.DataFrame(paket_data.tabel_isi(isi_paket)), hide_index=True, width="stretch")
        if isi_paket:
            st.download_button("⬇️ Unduh paket data (.zip)", zip_paket, paket_data.nama_berkas_zip(), "application/zip",
                               key="unduh_paket_data")

    # APA: glosarium yang bisa dicari. MENGAPA: banyak singkatan teknis; pembaca baru bisa langsung mencari artinya.
    with st.expander(sitasi.JUDUL):
        st.markdown(sitasi.PENGANTAR)
        gaya_sitasi = st.radio("Gaya kutipan", sitasi.GAYA, horizontal=True, key="gaya_sitasi")
        tanggal_akses = sitasi.hari_ini()
        st.code(sitasi.sitasi_proyek(gaya_sitasi, tanggal_akses), language=sitasi.bahasa_kode(gaya_sitasi),
                wrap_lines=True)
        st.markdown("**Sumber data asli**")
        st.dataframe(pd.DataFrame(sitasi.tabel_sumber()), hide_index=True, width="stretch",
                     column_config={"Tautan": st.column_config.LinkColumn("Tautan")})
        st.code(sitasi.sitasi_sumber(gaya_sitasi, tanggal_akses), language=sitasi.bahasa_kode(gaya_sitasi),
                wrap_lines=True)
        st.download_button("⬇️ Unduh semua kutipan (.bib)", sitasi.berkas_bib(tanggal_akses),
                           sitasi.nama_berkas_bib(), "application/x-bibtex", key="unduh_bib")
    with st.expander("💡 Semua tips"):
        st.caption("Tips yang sama tampil bergiliran di atas setiap tab, satu per hari.")
        st.markdown(panduan.tips_markdown(HALAMAN))
    with st.expander("📖 Glosarium istilah"):
        kueri_istilah = st.text_input("Cari istilah", placeholder="contoh: MMSI", key="cari_istilah")
        hasil_istilah = glosarium.cari_istilah(kueri_istilah)
        if not hasil_istilah:
            st.caption("Istilah tidak ditemukan. Coba kata lain.")
        for istilah, arti in hasil_istilah:
            st.markdown(f"**{istilah}**: {arti}")
        st.download_button("⬇️ Unduh glosarium (.md)", glosarium.glosarium_markdown(), "glosarium.md", "text/markdown",
                           key="unduh_glosarium")

    st.subheader("Data flow")
    st.graphviz_chart(
        """
        digraph G {
          rankdir=LR; bgcolor="transparent"; node [shape=box, style="rounded,filled", fillcolor="#0f1c2e",
          fontcolor="#e8ecf4", color="#2ec4b6", fontname="Helvetica"]; edge [color="#9aa5b1"];
          A [label="Kapal memancarkan AIS\\n(VHF, tiap 2-10 detik)"];
          B [label="Penerima sukarelawan\\nOpen Waters AIS"];
          C [label="Browser meminta satu kotak\\nsrc/ais_browser.py"];
          D [label="Posisi terakhir per MMSI\\n+ data statis\\nsrc/ais.py"];
          E [label="perkaya()\\nbendera · tipe · fase · pelabuhan terdekat\\nsrc/analisis.py"];
          F [label="Peta Folium\\nsrc/peta.py"];
          G [label="Grafik Plotly\\napp.py"];
          S [label="Sampel offline\\ndata/sample/posisi.csv", fillcolor="#2a2f3a"];
          A -> B -> C -> D -> E; S -> D; E -> F; E -> G;
        }
        """
    )
    st.markdown(
        """
        | Langkah | File | Inti |
        |---|---|---|
        | Ambil | `src/ais_browser.py` | Browser pengunjung meminta semua kapal di kotak selat (GeoJSON) dan mengirimnya ke Python |
        | Rapikan | `src/ais.py` | Buang nilai "tidak tersedia" AIS (SOG 102,3; COG 360; heading 511), bersihkan nama dari karakter `@`, satu baris per kapal |
        | Perkaya | `src/analisis.py` | Bendera dari MID, kategori dari kode tipe, fase dari SOG dan status navigasi, pelabuhan terdekat (haversine) |
        | Peta | `src/peta.py` | DivIcon SVG berputar sesuai COG/heading; HeatMap dari seluruh jejak; lapisan per kategori |
        | Hitung | `src/analisis.py` | Kapal unik per bendera/jenis, grid kepadatan, kapal dalam radius titik kunci dan pangkalan |
        | Rekam sampel | `scripts/rekam_sampel.py` | Mengambil snapshot tiap 60 detik selama N menit, simpan ke CSV |

        **Dari siaran menjadi snapshot.** AIS adalah siaran: kapal yang bergerak melapor tiap beberapa detik, yang
        berlabuh tiap 3 menit. Open Waters menyimpan laporan terakhir setiap kapal, sehingga satu permintaan HTTP
        sudah cukup untuk mendapat semua kapal yang belakangan ini terdengar. Kolom `waktu_pesan` menunjukkan kapan
        posisi itu dilaporkan.

        **Batas Open Waters AIS.** Tanpa kunci, satu kotak maksimal 100 derajat persegi dan satu alamat maksimal 20
        permintaan per menit, untuk penggunaan non-komersial. Karena browser yang meminta, tiap pengunjung memakai
        jatahnya sendiri, dan hasilnya disimpan di sesi sehingga mengganti filter tidak memicu permintaan baru.
        """
    )
    if mode_belajar:
        with st.expander("🎓 Membaca MMSI: 9 digit yang menyimpan negara"):
            st.markdown(
                """
                MMSI (Maritime Mobile Service Identity) adalah nomor 9 digit yang dipakai radio kapal. Tiga digit
                pertama, **MID**, dialokasikan ITU per negara: `525` Indonesia, `533` Malaysia, `563`–`566` Singapura,
                `412`–`414` Tiongkok, `351`–`357` dan `370`–`374` Panama. Awalan khusus menandai bukan-kapal:
                `00` stasiun pantai, `99` pelampung navigasi (AtoN), `970` pemancar darurat AIS-SART.

                ```python
                def negara_bendera(mmsi):
                    s = str(mmsi)
                    if len(s) != 9 or jenis_mmsi(s) != "Kapal":
                        return "Tidak diketahui"
                    return MID_NEGARA.get(int(s[:3]), "Tidak diketahui")
                ```
                Karena ini standar terbuka, tabelnya bisa diperluas sendiri; lihat `docs/LATIHAN.md`.
                """
            )
