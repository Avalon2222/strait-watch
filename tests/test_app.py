"""Smoke test aplikasi: setiap halaman berjalan tanpa error dan setiap grafik punya ringkasan teks."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def label_opsi(kontrol) -> list[str]:
    """Label lengkap opsi navigasi.

    Streamlit 1.66 memisahkan emoji di depan label menjadi ikon tersendiri, jadi ``options`` hanya berisi
    teksnya ("Strait traffic") sementara ``set_value`` butuh label aslinya ("📈 Strait traffic").
    """
    return [f"{o.content_icon} {o.content}" if o.content_icon else o.content for o in kontrol.proto.options]


def cari_data(at):
    """Isi kotak 🔍 Cari di semua data (kalau ada di halaman ini) dengan kata contoh, lalu baca hasilnya."""
    from src import pencarian
    if not [w for w in at.text_input if w.key == "cari_data"]:
        return None
    at.text_input(key="cari_data").set_value(pencarian.CONTOH).run()
    blok = next(e for e in at.expander if e.label == pencarian.JUDUL)
    return {"caption": [c.value for c in blok.caption], "pesan": [m.value for m in blok.success],
            "berkas": [list(d.value["Berkas"]) for d in blok.dataframe], "contoh": len(blok.markdown),
            "unduh": [b.label for b in blok.download_button]}

def periode_halaman(at):
    """Baca isi 📆 Bandingkan dua periode (kalau ada di halaman ini): pilihan bawaan, ringkasan, tabel, dan tombol unduh."""
    from src import dua_periode
    blok = [e for e in at.expander if e.label == dua_periode.JUDUL]
    if not blok:
        return None
    blok = blok[0]
    return {"caption": [c.value for c in blok.caption], "berkas": at.selectbox(key="periode_berkas").value,
            "opsi": list(at.selectbox(key="periode_berkas").options), "kolom": at.selectbox(key="periode_kolom").value,
            "satuan": at.radio(key="periode_satuan").value,
            "periode": (at.selectbox(key="periode_a").value, at.selectbox(key="periode_b").value),
            "metrik": list(blok.dataframe[0].value["Metrik"]), "unduh": [b.label for b in blok.download_button]}


def kamus_data_halaman(at):
    """Baca isi 📒 Kamus data (kalau ada di halaman ini): caption, daftar berkas, pilihan, kolom, dan tombol unduh."""
    from src import kamus_data
    blok = [e for e in at.expander if e.label == kamus_data.JUDUL]
    if not blok:
        return None
    blok = blok[0]
    return {"caption": [c.value for c in blok.caption], "berkas": list(blok.dataframe[0].value["Berkas"]),
            "opsi": list(blok.selectbox[0].options), "kolom": list(blok.dataframe[1].value["Kolom"]),
            "unduh": [b.label for b in blok.download_button]}


def klasemen_halaman(at):
    """Baca isi 🏆 Klasemen (kalau ada di halaman ini): caption, pilihan bawaan, kolom tabel, dan tombol unduh."""
    from src import klasemen
    blok = [e for e in at.expander if e.label == klasemen.JUDUL]
    if not blok:
        return None
    blok = blok[0]
    angka = [w for w in at.selectbox if w.key == "klasemen_angka"]
    return {"caption": [c.value for c in blok.caption], "berkas": at.selectbox(key="klasemen_berkas").value,
            "opsi": list(at.selectbox(key="klasemen_berkas").options),
            "pilihan": (at.selectbox(key="klasemen_kategori").value, at.selectbox(key="klasemen_ukuran").value,
                        angka[0].value if angka else None),
            "n": at.radio(key="klasemen_n").value, "arah": at.radio(key="klasemen_arah").value,
            "kolom": [list(d.value.columns) for d in blok.dataframe], "unduh": [b.label for b in blok.download_button]}


def konsentrasi_halaman(at):
    """Baca isi ⚖️ Konsentrasi (kalau ada di halaman ini): keadaan awal, lalu hasil sesudah target diganti ke 50 %."""
    from src import konsentrasi
    blok = [e for e in at.expander if e.label == konsentrasi.JUDUL]
    if not blok:
        return None
    blok = blok[0]
    angka = [w for w in at.selectbox if w.key == "konsentrasi_angka"]
    isi = {"caption": [c.value for c in blok.caption], "berkas": at.selectbox(key="konsentrasi_berkas").value,
           "opsi": list(at.selectbox(key="konsentrasi_berkas").options),
           "pilihan": (at.selectbox(key="konsentrasi_kategori").value, at.selectbox(key="konsentrasi_ukuran").value,
                       angka[0].value if angka else None),
           "target": at.radio(key="konsentrasi_target").value, "baris": [len(d.value) for d in blok.dataframe],
           "unduh": [b.label for b in blok.download_button]}
    at.radio(key="konsentrasi_target").set_value(50).run()
    blok = next(e for e in at.expander if e.label == konsentrasi.JUDUL)
    isi["separuh"] = {"caption": [c.value for c in blok.caption], "baris": [len(d.value) for d in blok.dataframe]}
    return isi


def tren_halaman(at):
    """Baca isi 📈 Tren per periode (kalau ada di halaman ini): keadaan awal, lalu hasil sesudah dipersempit ke satu selat."""
    from src import tren_periode
    blok = [e for e in at.expander if e.label == tren_periode.JUDUL]
    if not blok:
        return None
    blok = blok[0]
    isi = {"caption": [c.value for c in blok.caption], "opsi": list(at.selectbox(key="tren_berkas").options),
           "pilihan": (at.selectbox(key="tren_berkas").value, at.selectbox(key="tren_waktu").value,
                       at.selectbox(key="tren_ukuran").value, at.selectbox(key="tren_angka").value),
           "satuan": at.radio(key="tren_satuan").value, "baris": [len(d.value) for d in blok.dataframe],
           "unduh": [b.label for b in blok.download_button]}
    at.selectbox(key="tren_kelompok").set_value("selat").run()
    at.selectbox(key="tren_isi").set_value("Selat Malaka").run()
    blok = next(e for e in at.expander if e.label == tren_periode.JUDUL)
    isi["malaka"] = {"error": [e.value for e in at.exception], "caption": [c.value for c in blok.caption]}
    return isi


def paket_data_halaman(at):
    """Baca isi 📦 Paket data lengkap (kalau ada di halaman ini): caption, daftar berkas, dan tombol unduh."""
    from src import paket_data
    blok = [e for e in at.expander if e.label == paket_data.JUDUL]
    if not blok:
        return None
    blok = blok[0]
    return {"caption": [c.value for c in blok.caption], "berkas": list(blok.dataframe[0].value["Berkas"]),
            "unduh": [b.label for b in blok.download_button]}


def penyaring_halaman(at):
    """Baca isi 🎛️ Saring tabel per kolom (kalau ada di halaman ini): keadaan awal, lalu hasil satu syarat contoh."""
    from src import penyaring
    blok = [e for e in at.expander if e.label == penyaring.JUDUL]
    if not blok:
        return None
    blok = blok[0]
    isi = {"caption": [c.value for c in blok.caption], "berkas": at.selectbox(key="saring_berkas").value,
           "opsi": list(at.selectbox(key="saring_berkas").options),
           "kolom": list(at.multiselect(key="saring_kolom").options),
           "baris": [len(d.value) for d in blok.dataframe], "unduh": [b.label for b in blok.download_button]}
    df = penyaring.muat_berkas_tabel()[penyaring.BERKAS_CONTOH]
    syarat = penyaring.urai(penyaring.CONTOH[0], df)
    at.multiselect(key="saring_kolom").select(syarat.kolom).run()
    if syarat.jenis == penyaring.KATEGORI:
        for nilai in syarat.nilai:
            at.multiselect(key=f"saring_nilai_{syarat.kolom}").select(nilai).run()
    else:
        at.text_input(key=f"saring_nilai_{syarat.kolom}").set_value(syarat.nilai[0]).run()
    blok = next(e for e in at.expander if e.label == penyaring.JUDUL)
    isi["syarat"] = {"caption": [c.value for c in blok.caption], "syarat": list(blok.dataframe[0].value["Syarat"]),
                     "baris": [len(d.value) for d in blok.dataframe]}
    return isi


def ekspor_excel_halaman(at):
    """Baca isi 📗 Ekspor ke Excel (kalau ada di halaman ini): caption, daftar berkas, dan tombol unduh."""
    from src import ekspor_excel
    blok = [e for e in at.expander if e.label == ekspor_excel.JUDUL]
    if not blok:
        return None
    blok = blok[0]
    return {"caption": [c.value for c in blok.caption], "berkas": list(blok.dataframe[0].value["berkas"]),
            "unduh": [b.label for b in blok.download_button]}


def tabel_silang_halaman(at):
    """Baca isi 🧮 Tabel silang (kalau ada di halaman ini): keadaan awal, lalu hasil pasangan kolom contoh."""
    from src import tabel_silang
    blok = [e for e in at.expander if e.label == tabel_silang.JUDUL]
    if not blok:
        return None
    blok = blok[0]
    angka = [w for w in at.selectbox if w.key == "silang_angka"]
    isi = {"caption": [c.value for c in blok.caption], "berkas": at.selectbox(key="silang_berkas").value,
           "opsi": list(at.selectbox(key="silang_berkas").options),
           "sumbu": list(at.selectbox(key="silang_baris").options),
           "pilihan": (at.selectbox(key="silang_baris").value, at.selectbox(key="silang_kolom").value,
                       at.selectbox(key="silang_ukuran").value, angka[0].value if angka else None),
           "maks": at.radio(key="silang_maks").value, "tampilan": at.radio(key="silang_tampilan").value,
           "kolom": [list(d.value.columns) for d in blok.dataframe],
           "baris": [list(d.value.iloc[:, 0]) for d in blok.dataframe],
           "unduh": [b.label for b in blok.download_button]}
    at.selectbox(key="silang_baris").select(tabel_silang.CONTOH[0]).run()
    at.selectbox(key="silang_kolom").select(tabel_silang.CONTOH[1]).run()
    blok = next(e for e in at.expander if e.label == tabel_silang.JUDUL)
    isi["contoh"] = {"caption": [c.value for c in blok.caption], "kolom": [list(d.value.columns) for d in blok.dataframe]}
    return isi


def gabung_berkas_halaman(at):
    """Baca isi 🧩 Gabung dua berkas (kalau ada di halaman ini): keadaan awal, lalu hanya baris yang cocok."""
    from src import gabung_berkas
    blok = [e for e in at.expander if e.label == gabung_berkas.JUDUL]
    if not blok:
        return None
    isi = {"caption": [c.value for c in blok[0].caption], "opsi": list(at.selectbox(key="gabung_utama").options),
           "pelengkap": at.selectbox(key="gabung_pelengkap").value,
           "kunci": list(at.selectbox(key="gabung_kunci").options), "unduh": [b.label for b in blok[0].download_button]}
    at.radio(key="gabung_cara").set_value(gabung_berkas.IRISAN).run()
    blok = next(e for e in at.expander if e.label == gabung_berkas.JUDUL)
    isi["irisan"] = {"error": [e.value for e in at.exception], "baris": len(blok.dataframe[0].value)}
    at.radio(key="gabung_cara").set_value(gabung_berkas.SEMUA).run()
    return isi


def halaman_cetak_halaman(at):
    """Baca isi 🖨️ Halaman cetak (kalau ada di halaman ini): keadaan awal, lalu saat tidak ada kolom yang dipilih."""
    from src import halaman_cetak
    blok = [e for e in at.expander if e.label == halaman_cetak.JUDUL]
    if not blok:
        return None
    kolom = at.multiselect(key="cetak_kolom").value
    isi = {"caption": [c.value for c in blok[0].caption], "opsi": list(at.selectbox(key="cetak_berkas").options),
           "berkas": at.selectbox(key="cetak_berkas").value, "kolom": kolom,
           "unduh": [b.label for b in blok[0].download_button]}
    at.multiselect(key="cetak_kolom").set_value([]).run()
    blok = next(e for e in at.expander if e.label == halaman_cetak.JUDUL)
    isi["kosong"] = {"error": [e.value for e in at.exception], "info": [i.value for i in blok.info],
                     "unduh": len(blok.download_button)}
    at.multiselect(key="cetak_kolom").set_value(kolom).run()
    return isi


@pytest.fixture(scope="module")
def per_halaman():
    """Jalankan app sekali, lalu buka setiap halaman lewat kontrol navigasi."""
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    hasil = {}
    for halaman in label_opsi(at.get("button_group")[0]):
        at.get("button_group")[0].set_value(halaman).run()
        hasil[halaman] = {
            "error": [e.value for e in at.exception],
            "grafik": len(at.get("plotly_chart")),
            "ringkasan": [c.value for c in at.caption if c.value.startswith("♿")],
            "lencana": [c.value for c in at.sidebar.caption if c.value.startswith("🕒")],
            "tips": [c.value for c in at.caption if c.value.startswith("💡")],
            "semua_tips": [e.markdown[0].value for e in at.expander if e.label == "💡 Semua tips"],
            "mulai": [e.markdown[0].value for e in at.expander if e.label == "🚀 Mulai dari sini"],
            "sitasi": [[c.value for c in e.code] for e in at.expander if e.label == "📚 Cara mengutip"],
            "unduh_bib": [b.label for e in at.expander if e.label == "📚 Cara mengutip"
                          for b in e.download_button],
            "cuplikan": [{"caption": [c.value for c in e.caption],
                          "pesan": [m.value for m in list(e.success) + list(e.warning)],
                          "berkas": [list(d.value["Berkas"]) for d in e.dataframe],
                          "unduh": [b.label for b in e.download_button]}
                         for e in at.expander if e.label == "🔄 Apa yang berubah sejak cuplikan terakhir"],
            "cari": cari_data(at),
            "kamus": kamus_data_halaman(at),
            "periode": periode_halaman(at),
            "klasemen": klasemen_halaman(at),
            "konsentrasi": konsentrasi_halaman(at),
            "tren": tren_halaman(at),
            "penyaring": penyaring_halaman(at),
            "paket": paket_data_halaman(at),
            "excel": ekspor_excel_halaman(at),
            "cetak": halaman_cetak_halaman(at),
            "silang": tabel_silang_halaman(at),
            "gabung": gabung_berkas_halaman(at),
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


def test_sidebar_tampilkan_kesegaran_data(per_halaman):
    for halaman, isi in per_halaman.items():
        assert len(isi["lencana"]) == 1, halaman
        assert " · " in isi["lencana"][0]


def test_setiap_halaman_punya_tips_hari_ini(per_halaman):
    from src import panduan
    for halaman, isi in per_halaman.items():
        assert isi["tips"] == [panduan.teks_tip(panduan.tip_hari_ini(halaman))], halaman


def test_tips_bisa_dimatikan():
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    next(t for t in at.sidebar.toggle if t.label == "💡 Tips per tab").set_value(False).run()
    assert not at.exception
    assert [c.value for c in at.caption if c.value.startswith("💡")] == []


def test_semua_tips_ada_di_halaman_cara_kerja(per_halaman):
    from src import panduan
    berisi = {h: isi["semua_tips"] for h, isi in per_halaman.items() if isi["semua_tips"]}
    assert len(berisi) == 1
    (halaman, teks), = berisi.items()
    assert "How it works" in halaman
    assert teks == [panduan.tips_markdown(list(per_halaman))]


def test_mulai_dari_sini_tampil_di_setiap_halaman(per_halaman):
    from src import mulai_cepat
    harapan = mulai_cepat.teks_mulai(list(per_halaman))
    assert harapan
    for halaman, isi in per_halaman.items():
        assert isi["mulai"] == [harapan], halaman


def test_cara_mengutip_ada_di_satu_halaman(per_halaman):
    from src import sitasi
    halaman = [isi for isi in per_halaman.values() if isi["sitasi"]]
    assert len(halaman) == 1
    kode = halaman[0]["sitasi"][0]
    assert kode[0] == sitasi.sitasi_proyek("APA", sitasi.hari_ini())
    assert kode[1] == sitasi.sitasi_sumber("APA", sitasi.hari_ini())


def test_kutipan_bisa_diunduh_sebagai_bib(per_halaman):
    tombol = [isi["unduh_bib"] for isi in per_halaman.values() if isi["unduh_bib"]]
    assert tombol == [["⬇️ Unduh semua kutipan (.bib)"]]


def test_apa_yang_berubah_ada_di_satu_halaman(per_halaman):
    from src import cuplikan
    blok = [isi["cuplikan"] for isi in per_halaman.values() if isi["cuplikan"]]
    assert len(blok) == 1 and len(blok[0]) == 1
    (isi,) = blok[0]
    assert isi["caption"][0] == cuplikan.PENGANTAR
    tersimpan = cuplikan.muat_cuplikan()
    hasil = cuplikan.bandingkan(tersimpan, cuplikan.buat_cuplikan())
    assert isi["pesan"] == [cuplikan.teks_ringkasan(hasil, tersimpan["dibuat"])]
    assert isi["berkas"] == [[p.nama for p in hasil]]


def test_laporan_perubahan_bisa_diunduh(per_halaman):
    tombol = [b["unduh"] for isi in per_halaman.values() for b in isi["cuplikan"]]
    assert tombol == [["⬇️ Unduh laporan perubahan (.md)"]]


def test_cari_di_semua_data_menemukan_kata_contoh(per_halaman):
    from src import pencarian
    hasil_halaman = [isi["cari"] for isi in per_halaman.values() if isi["cari"]]
    assert len(hasil_halaman) == 1, "kotak pencarian ada di tepat satu halaman"
    tabel = pencarian.muat_semua()
    hasil = pencarian.cari(tabel, pencarian.CONTOH)
    assert hasil
    assert hasil_halaman[0]["caption"][0] == pencarian.PENGANTAR
    assert hasil_halaman[0]["pesan"] == [pencarian.teks_ringkasan(hasil, pencarian.CONTOH, len(tabel))]
    assert hasil_halaman[0]["berkas"] == [[c.berkas for c in hasil]]
    assert hasil_halaman[0]["contoh"] == len(hasil)


def test_hasil_pencarian_bisa_diunduh(per_halaman):
    from src import pencarian
    hasil_halaman = next(isi["cari"] for isi in per_halaman.values() if isi["cari"])
    assert hasil_halaman["unduh"] == ["⬇️ Unduh hasil pencarian (.csv)"]
    hasil = pencarian.cari_di_data(pencarian.CONTOH)
    assert pencarian.hasil_csv(hasil).splitlines()[0].startswith("berkas,")
    assert pencarian.nama_berkas_hasil(pencarian.CONTOH).startswith("hasil_cari_")


def test_kamus_data_ada_di_satu_halaman(per_halaman):
    from src import kamus_data
    hasil_halaman = [isi["kamus"] for isi in per_halaman.values() if isi["kamus"]]
    assert len(hasil_halaman) == 1, "kamus data ada di tepat satu halaman"
    kamus = kamus_data.buat_kamus()
    assert kamus
    hasil = hasil_halaman[0]
    assert hasil["caption"] == [kamus_data.PENGANTAR, kamus_data.teks_ringkasan(kamus)]
    assert hasil["berkas"] == [b.nama for b in kamus]
    assert hasil["opsi"] == [b.nama for b in kamus]
    assert hasil["kolom"] == [k.nama for k in kamus[0].kolom]
    assert hasil["unduh"] == ["⬇️ Unduh kamus data (.md)"]


def test_bandingkan_dua_periode_terakhir_dari_berkas_contoh(per_halaman):
    from src import dua_periode
    hasil = [isi["periode"] for isi in per_halaman.values() if isi["periode"]]
    assert len(hasil) == 1, "pembanding periode ada di tepat satu halaman"
    hasil = hasil[0]
    tabel = dua_periode.muat_berkas_waktu()
    assert hasil["opsi"] == list(tabel) and hasil["berkas"] == dua_periode.BERKAS_CONTOH
    df = tabel[dua_periode.BERKAS_CONTOH]
    jenis = dua_periode.kolom_waktu(df)
    assert hasil["kolom"] == next(iter(jenis))
    waktu = dua_periode.ke_waktu(df[hasil["kolom"]], jenis[hasil["kolom"]])
    assert hasil["satuan"] == dua_periode.satuan_bawaan(waktu, jenis[hasil["kolom"]])
    a, b = dua_periode.periode_bawaan(dua_periode.daftar_periode(waktu, hasil["satuan"]))
    assert hasil["periode"] == (a.label, b.label)
    baris = dua_periode.bandingkan(df, hasil["kolom"], a, b)
    assert hasil["caption"] == [dua_periode.PENGANTAR, dua_periode.teks_ringkasan(baris, a.label, b.label)]
    assert hasil["metrik"] == [r.metrik for r in baris]
    assert hasil["unduh"] == ["⬇️ Unduh perbandingan (.csv)"]
    assert dua_periode.csv_banding(baris, a.label, b.label).splitlines()[0].startswith("metrik,a_")


def test_klasemen_bawaan_dari_berkas_contoh(per_halaman):
    from src import klasemen
    hasil = [isi["klasemen"] for isi in per_halaman.values() if isi["klasemen"]]
    assert len(hasil) == 1, "klasemen ada di tepat satu halaman"
    hasil = hasil[0]
    tabel = klasemen.muat_berkas_kategori()
    assert hasil["opsi"] == list(tabel) and hasil["berkas"] == klasemen.BERKAS_CONTOH
    df = tabel[klasemen.BERKAS_CONTOH]
    kategori, ukuran, angka = klasemen.bawaan(df)
    assert hasil["pilihan"] == (kategori, ukuran, angka)
    assert (hasil["n"], hasil["arah"]) == (klasemen.N_BAWAAN, klasemen.TERATAS)
    k = klasemen.susun(df, kategori, ukuran, angka)
    assert hasil["caption"][:2] == [klasemen.PENGANTAR, klasemen.teks_ringkasan(k)]
    assert hasil["kolom"] == [list(klasemen.tabel_klasemen(k)[0])]
    assert "⬇️ Unduh klasemen (.csv)" in hasil["unduh"]


def test_paket_data_lengkap_ada_di_satu_halaman(per_halaman):
    from src import paket_data
    hasil = [isi["paket"] for isi in per_halaman.values() if isi["paket"]]
    assert len(hasil) == 1, "paket data ada di tepat satu halaman"
    isi = paket_data.daftar_isi()
    assert hasil[0]["caption"] == [paket_data.PENGANTAR, paket_data.teks_ringkasan(isi)]
    assert hasil[0]["berkas"] == [i.arsip for i in isi]
    assert hasil[0]["unduh"] == ["⬇️ Unduh paket data (.zip)"]


def test_saring_tabel_ada_di_satu_halaman(per_halaman):
    from src import penyaring
    berisi = {h: isi["penyaring"] for h, isi in per_halaman.items() if isi["penyaring"]}
    assert len(berisi) == 1
    isi = next(iter(berisi.values()))
    tabel = penyaring.muat_berkas_tabel()
    df = tabel[penyaring.BERKAS_CONTOH]
    assert isi["opsi"] == list(tabel) and isi["berkas"] == penyaring.BERKAS_CONTOH
    assert isi["kolom"] == list(penyaring.jenis_kolom(df))
    assert isi["caption"][:2] == [penyaring.PENGANTAR, penyaring.teks_ringkasan(len(df), len(df), [])]
    assert isi["baris"] == [min(len(df), penyaring.MAKS_TAMPIL)]
    assert isi["unduh"] == ["⬇️ Unduh hasil saringan (.csv)"]
    syarat = penyaring.urai(penyaring.CONTOH[0], df)
    assert syarat.jenis == penyaring.jenis_kolom(df)[syarat.kolom]
    hasil = penyaring.terapkan(df, [syarat])
    assert 0 < len(hasil) < len(df)
    assert isi["syarat"]["caption"][1] == penyaring.teks_ringkasan(len(df), len(hasil), [syarat])
    assert isi["syarat"]["syarat"] == [penyaring.keterangan(syarat)]
    assert isi["syarat"]["baris"] == [1, min(len(hasil), penyaring.MAKS_TAMPIL)]


def test_ekspor_excel_ada_di_satu_halaman(per_halaman):
    from src import ekspor_excel
    ada = [isi["excel"] for isi in per_halaman.values() if isi["excel"]]
    assert len(ada) == 1
    daftar = ekspor_excel.daftar_isi(ekspor_excel.muat_tabel_semua())
    assert ada[0]["caption"] == [ekspor_excel.PENGANTAR, ekspor_excel.teks_ringkasan(daftar)]
    assert ada[0]["berkas"] == [d["berkas"] for d in daftar]
    assert ada[0]["unduh"] == ["⬇️ Unduh semua tabel (.xlsx)"]


def test_tabel_silang_ada_di_satu_halaman(per_halaman):
    from src import tabel_silang
    berisi = {h: isi["silang"] for h, isi in per_halaman.items() if isi["silang"]}
    assert len(berisi) == 1
    isi = next(iter(berisi.values()))
    tabel = tabel_silang.muat_berkas_silang()
    df = tabel[tabel_silang.BERKAS_CONTOH]
    assert isi["opsi"] == list(tabel) and isi["berkas"] == tabel_silang.BERKAS_CONTOH
    assert isi["sumbu"] == tabel_silang.kolom_silang(df)
    baris, kolom, ukuran, angka = tabel_silang.bawaan(df)
    assert isi["pilihan"] == (baris, kolom, ukuran, angka)
    assert isi["maks"] == tabel_silang.MAKS_KATEGORI and isi["tampilan"] == tabel_silang.ANGKA
    hasil = tabel_silang.hitung(df, baris, kolom, ukuran, angka)
    teks = tabel_silang.tabel_teks(hasil)
    assert isi["caption"][:2] == [tabel_silang.PENGANTAR, tabel_silang.teks_ringkasan(hasil)]
    assert isi["kolom"] == [list(teks.columns)] and isi["baris"] == [list(teks[baris])]
    assert isi["unduh"][-1] == "⬇️ Unduh tabel silang (.csv)"
    contoh = tabel_silang.hitung(df, *tabel_silang.CONTOH, ukuran, angka)
    assert isi["contoh"]["caption"][1] == tabel_silang.teks_ringkasan(contoh)
    assert isi["contoh"]["kolom"] == [list(tabel_silang.tabel_teks(contoh).columns)]


def test_konsentrasi_bawaan_lalu_ganti_target(per_halaman):
    from src import konsentrasi
    berisi = [isi["konsentrasi"] for isi in per_halaman.values() if isi["konsentrasi"]]
    assert len(berisi) == 1, "konsentrasi ada di tepat satu halaman"
    isi = berisi[0]
    tabel = konsentrasi.muat_berkas_konsentrasi()
    assert isi["opsi"] == list(tabel) and isi["berkas"] == konsentrasi.BERKAS_CONTOH
    df = tabel[konsentrasi.BERKAS_CONTOH]
    pilihan = konsentrasi.bawaan(df)
    assert isi["pilihan"] == pilihan and isi["target"] == konsentrasi.TARGET
    hasil = konsentrasi.hitung(df, *pilihan)
    assert isi["caption"][:2] == [konsentrasi.PENGANTAR, konsentrasi.teks_ringkasan(hasil)]
    assert isi["baris"] == [hasil.kunci] and isi["unduh"][-1] == "⬇️ Unduh semua kategori (.csv)"
    separuh = konsentrasi.hitung(df, *pilihan, target=50)
    assert isi["separuh"]["caption"][1] == konsentrasi.teks_ringkasan(separuh), "ringkasan mengikuti target terpilih"
    assert isi["separuh"]["baris"] == [separuh.kunci]


def test_tren_per_periode_bawaan_lalu_satu_selat(per_halaman):
    from src import dua_periode, tren_periode
    berisi = [isi["tren"] for isi in per_halaman.values() if isi["tren"]]
    assert len(berisi) == 1, "tren per periode ada di tepat satu halaman"
    isi = berisi[0]
    tabel = dua_periode.muat_berkas_waktu()
    df = tabel[tren_periode.BERKAS_CONTOH]
    waktu = next(iter(dua_periode.kolom_waktu(df)))
    ukuran, angka = tren_periode.bawaan(df)
    assert isi["opsi"] == list(tabel) and isi["pilihan"] == (tren_periode.BERKAS_CONTOH, waktu, ukuran, angka)
    hasil = tren_periode.susun(df, waktu, ukuran=ukuran, angka=angka)
    assert isi["satuan"] == hasil.satuan and isi["baris"] == [len(hasil.tabel)]
    assert isi["caption"][:2] == [tren_periode.PENGANTAR, tren_periode.teks_ringkasan(hasil)]
    assert isi["unduh"][-1] == "⬇️ Unduh semua periode (.csv)"
    malaka = tren_periode.susun(tren_periode.pilih_kelompok(df, "selat", "Selat Malaka"), waktu, None, ukuran, angka)
    assert not isi["malaka"]["error"]
    assert isi["malaka"]["caption"][1] == tren_periode.teks_ringkasan(malaka), "ringkasan mengikuti selat terpilih"


def test_halaman_cetak_bawaan_lalu_tanpa_kolom(per_halaman):
    from src import ekspor_excel, halaman_cetak
    berisi = [isi["cetak"] for isi in per_halaman.values() if isi["cetak"]]
    assert len(berisi) == 1, "halaman cetak ada di tepat satu halaman"
    isi = berisi[0]
    tabel = ekspor_excel.muat_tabel_semua()
    assert isi["opsi"] == list(tabel) and isi["berkas"] == halaman_cetak.BERKAS_CONTOH
    df = tabel[isi["berkas"]]
    assert isi["kolom"] == halaman_cetak.kolom_bawaan(df)
    cetak = halaman_cetak.siapkan(df, isi["kolom"])
    assert isi["caption"] == [halaman_cetak.PENGANTAR, halaman_cetak.teks_ringkasan(df, cetak)]
    assert isi["unduh"] == ["⬇️ Unduh halaman cetak (.html)"]
    assert not isi["kosong"]["error"] and isi["kosong"]["unduh"] == 0
    assert "minimal satu kolom" in isi["kosong"]["info"][0]


def test_gabung_dua_berkas_bawaan_lalu_irisan(per_halaman):
    from src import ekspor_excel, gabung_berkas
    berisi = [isi["gabung"] for isi in per_halaman.values() if isi["gabung"]]
    assert len(berisi) == 1, "gabung dua berkas ada di tepat satu halaman"
    isi = berisi[0]
    tabel = ekspor_excel.muat_tabel_semua()
    assert isi["opsi"] == list(tabel) and isi["pelengkap"] == gabung_berkas.BERKAS_KANAN
    kiri, kanan = tabel[gabung_berkas.BERKAS_KIRI], tabel[gabung_berkas.BERKAS_KANAN]
    saran = gabung_berkas.saran_kunci(kiri, kanan)
    assert isi["kunci"] == [k.label for k in saran]
    hasil = gabung_berkas.gabung(kiri, kanan, saran[0].kiri, saran[0].kanan)
    assert isi["caption"] == [gabung_berkas.PENGANTAR, gabung_berkas.teks_ringkasan(hasil)]
    assert isi["unduh"] == ["⬇️ Unduh hasil gabungan (.csv)"]
    assert not isi["irisan"]["error"]
    assert isi["irisan"]["baris"] == min(hasil.berpasangan + hasil.baris_tambahan, gabung_berkas.MAKS_TAMPIL)
