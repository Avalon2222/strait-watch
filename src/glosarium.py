"""Glosarium istilah pelayaran dan AIS.

APA: daftar istilah yang sering muncul di aplikasi beserta penjelasan singkatnya, plus pencarian yang
tidak peka huruf besar dan aksen. MENGAPA: banyak singkatan teknis di grafik dan tabel; pembaca baru
bisa langsung mencari artinya tanpa meninggalkan aplikasi.
"""
from __future__ import annotations

import unicodedata
from collections.abc import Mapping

GLOSARIUM: dict[str, str] = {
    'AIS': (
        'Automatic Identification System: kapal memancarkan identitas, posisi, kecepatan, dan haluannya lewat radio VHF.'
    ),
    'MMSI': (
        'Maritime Mobile Service Identity, nomor sembilan digit untuk setiap kapal. Tiga digit pertama (MID) menunjukkan negara bendera.'
    ),
    'MID': (
        'Maritime Identification Digits, tiga digit awal MMSI yang menandai negara bendera.'
    ),
    'SOG': (
        'Speed Over Ground, kecepatan kapal terhadap dasar laut dalam knot.'
    ),
    'COG': (
        'Course Over Ground, arah gerak kapal dalam derajat dari utara.'
    ),
    'Knot': (
        'Satu mil laut per jam, sekitar 1,852 km/jam.'
    ),
    'Mil laut': (
        '1.852 meter; satuan jarak di laut dan udara.'
    ),
    'Negara bendera': (
        'Negara tempat kapal didaftarkan; hukumnya berlaku di atas kapal tersebut.'
    ),
    'Bendera kemudahan': (
        'Pendaftaran kapal di negara dengan aturan longgar dan biaya murah, misalnya Panama atau Liberia.'
    ),
    'Chokepoint': (
        'Jalur laut sempit yang dilewati banyak kapal, seperti Selat Malaka; gangguan di sini terasa global.'
    ),
    'TSS': (
        "Traffic Separation Scheme, 'jalur searah' resmi untuk kapal di selat yang padat."
    ),
    'PortWatch': (
        'Platform IMF dan Universitas Oxford yang memperkirakan lalu lintas kapal harian di pelabuhan dan chokepoint dari data AIS.'
    ),
}


def normalkan(teks: str) -> str:
    """Huruf kecil, tanpa aksen, spasi dirapikan: "  Café " -> "cafe"."""
    teks = unicodedata.normalize("NFKD", str(teks or ""))
    teks = "".join(c for c in teks if not unicodedata.combining(c))
    return " ".join(teks.casefold().split())


def cari_istilah(kueri: str, glosarium: Mapping[str, str] | None = None) -> list[tuple[str, str]]:
    """Istilah yang cocok dengan kueri, sebagai daftar (istilah, penjelasan).

    Cocok di nama istilah didahulukan, lalu cocok di penjelasan; masing-masing urut abjad.
    Kueri kosong mengembalikan seluruh glosarium dalam urutan abjad.
    """
    glosarium = GLOSARIUM if glosarium is None else glosarium
    urut = sorted(glosarium.items(), key=lambda kv: normalkan(kv[0]))
    k = normalkan(kueri)
    if not k:
        return urut
    di_nama = [kv for kv in urut if k in normalkan(kv[0])]
    di_arti = [kv for kv in urut if k not in normalkan(kv[0]) and k in normalkan(kv[1])]
    return di_nama + di_arti


def glosarium_markdown(glosarium: Mapping[str, str] | None = None, judul: str = "Glosarium istilah") -> str:
    """Seluruh glosarium sebagai Markdown (urut abjad), siap diunduh atau ditempel ke catatan."""
    baris = [f"# {judul}", ""]
    for istilah, arti in cari_istilah("", glosarium):
        baris.append(f"- **{istilah}**: {arti}")
    return "\n".join(baris) + "\n"
