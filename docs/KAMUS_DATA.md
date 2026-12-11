# 📒 Kamus data · Strait Watch

Dibuat otomatis dari isi folder `data/` pada 11 Des 2026 20:07 WIB dengan `python -m src.kamus_data`. 6 berkas data, 54 kolom, 23.693 baris. Jenis kolom: 22 angka bulat, 11 angka desimal, 3 tanggal, 6 kategori, 12 teks.

| Berkas | Baris | Kolom | Jenis kolom |
|---|---:|---:|---|
| `pelabuhan.csv` | 33 | 7 | 2 angka desimal, 2 kategori, 3 teks |
| `portwatch_chokepoint.csv` | 28 | 11 | 6 angka bulat, 2 angka desimal, 1 kategori, 2 teks |
| `portwatch_harian.csv` | 23.120 | 11 | 8 angka bulat, 1 tanggal, 2 kategori |
| `sample/kapal_statis.csv` | 67 | 9 | 5 angka bulat, 1 angka desimal, 3 teks |
| `sample/posisi.csv` | 441 | 11 | 3 angka bulat, 4 angka desimal, 2 tanggal, 1 kategori, 1 teks |
| `titik_kunci.csv` | 4 | 5 | 2 angka desimal, 3 teks |

## `pelabuhan.csv`

33 baris · 7 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `kode` | teks | 33 | 33 |  |  | IDBLW · IDKTJ · IDDUM |
| `nama` | teks | 33 | 33 |  |  | Pelabuhan Belawan · Pelabuhan Kuala Tanjung · Pelabuhan Dumai |
| `kota` | teks | 33 | 23 |  |  | Medan · Batu Bara · Dumai |
| `negara` | kategori | 33 | 4 |  |  | Indonesia · Malaysia · Singapura |
| `jenis` | kategori | 33 | 2 |  |  | pelabuhan · pangkalan_al |
| `lat` | angka desimal | 33 | 33 | 0.92 | 6.62 | 3.78 · 3.37 · 1.68 |
| `lon` | angka desimal | 33 | 31 | 95.32 | 104.47 | 98.68 · 99.45 · 101.45 |

## `portwatch_chokepoint.csv`

28 baris · 11 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `portid` | teks | 28 | 28 |  |  | chokepoint1 · chokepoint2 · chokepoint3 |
| `portname` | teks | 28 | 28 |  |  | Suez Canal · Panama Canal · Bosporus Strait |
| `lat` | angka desimal | 28 | 28 | -52.64 | 65.97 | 30.59 · 9.12 · 41.17 |
| `lon` | angka desimal | 28 | 28 | -165.55 | 142.25 | 32.44 · -79.77 · 29.09 |
| `vessel_count_total` | angka bulat | 28 | 28 | 294 | 88436 | 19787 · 11020 · 35125 |
| `vessel_count_tanker` | angka bulat | 28 | 28 | 128 | 27469 | 6418 · 4507 · 8555 |
| `vessel_count_container` | angka bulat | 28 | 28 | 23 | 31190 | 5513 · 2712 · 3015 |
| `vessel_count_dry_bulk` | angka bulat | 28 | 28 | 51 | 34891 | 5222 · 2412 · 8058 |
| `vessel_count_general_cargo` | angka bulat | 28 | 28 | 89 | 20256 | 1868 · 619 · 15233 |
| `vessel_count_RoRo` | angka bulat | 28 | 28 | 3 | 4118 | 766 · 770 · 264 |
| `industry_top1` | kategori | 24 (85.7%) | 1 |  |  | Mineral Products |

## `portwatch_harian.csv`

23.120 baris · 11 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `tanggal` | tanggal | 23.120 | 2.890 | 2019-01-01 | 2026-11-29 | 2019-01-01 · 2019-01-02 · 2019-01-03 |
| `portid` | kategori | 23.120 | 8 |  |  | chokepoint1 · chokepoint11 · chokepoint15 |
| `selat` | kategori | 23.120 | 8 |  |  | Selat Hormuz · Selat Lombok · Selat Makassar |
| `n_tanker` | angka bulat | 23.120 | 112 | 0 | 128 | 18 · 72 · 5 |
| `n_container` | angka bulat | 23.120 | 140 | 0 | 172 | 15 · 90 · 1 |
| `n_dry_bulk` | angka bulat | 23.120 | 123 | 0 | 148 | 15 · 59 · 17 |
| `n_general_cargo` | angka bulat | 23.120 | 60 | 0 | 66 | 9 · 21 · 1 |
| `n_roro` | angka bulat | 23.120 | 20 | 0 | 22 | 4 · 10 · 0 |
| `n_total` | angka bulat | 23.120 | 357 | 0 | 472 | 61 · 252 · 24 |
| `capacity` | angka bulat | 23.120 | 23.045 | 0 | 16320126 | 3051458 · 5071527 · 1171971 |
| `capacity_tanker` | angka bulat | 23.120 | 21.480 | 0 | 6596353 | 1279775 · 1099978 · 45849 |

## `sample/kapal_statis.csv`

67 baris · 9 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `mmsi` | angka bulat | 67 | 67 | 5631101 | 668116289 | 563239800 · 503193220 · 440265000 |
| `nama_statis` | teks | 67 | 67 |  |  | VARANYA BHUM · MATILDA 1 · UNIVERSAL CREATOR |
| `callsign` | teks | 64 (95.5%) | 64 |  |  | 9V7281 · VKAX · D7HM |
| `imo` | angka bulat | 57 (85.1%) | 57 | 1019797 | 105116100 | 9969613 · 9553701 · 9837626 |
| `tipe_kode` | angka bulat | 67 | 16 | 0 | 99 | 74 · 70 · 80 |
| `tujuan` | teks | 56 (83.6%) | 42 |  |  | SGSIN EBGA · SING ANCHORAGE · SGSIN |
| `panjang_m` | angka bulat | 66 (98.5%) | 48 | 14 | 365 | 333 · 79 · 336 |
| `lebar_m` | angka bulat | 66 (98.5%) | 30 | 4 | 60 | 48 · 18 · 60 |
| `sarat_m` | angka desimal | 65 (97%) | 44 | 1 | 15 | 14.6 · 2.5 · 11 |

## `sample/posisi.csv`

441 baris · 11 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `mmsi` | angka bulat | 441 | 161 | 5330505 | 995337008 | 538008333 · 563069100 · 563078430 |
| `nama` | teks | 431 (97.7%) | 153 |  |  | KAPSALI · SALAMAH · BOONTEK |
| `lat` | angka desimal | 441 | 409 | -1.36 | 6.37 | 1.24 · 1.29 · 1.27 |
| `lon` | angka desimal | 441 | 394 | 99.77 | 105.13 | 103.74 · 103.93 · 103.89 |
| `sog_knot` | angka desimal | 437 (99.1%) | 95 | 0 | 17.3 | 1 · 0.1 · 0 |
| `cog` | angka desimal | 418 (94.8%) | 312 | 0 | 358.9 | 122.3 · 183.3 · 170.7 |
| `heading` | angka bulat | 362 (82.1%) | 190 | 0 | 359 | 98 · 262 · 57 |
| `status_nav_kode` | angka bulat | 441 | 5 | 0 | 15 | 0 · 1 · 15 |
| `kelas` | kategori | 441 | 1 |  |  | A |
| `waktu_pesan` | tanggal | 441 | 401 | 2026-11-02 17:45:23+00:00 | 2026-11-02 18:30:08+00:00 | 2026-11-02 17:45:36+00:00 · 2026-11-02 17:45:23+00:00 · 2026-11-02 17:45:26+00:00 |
| `waktu_snapshot` | tanggal | 441 | 45 | 2026-11-02 17:45:20+00:00 | 2026-11-02 18:29:20+00:00 | 2026-11-02 17:45:20+00:00 · 2026-11-02 17:46:20+00:00 · 2026-11-02 17:47:20+00:00 |

## `titik_kunci.csv`

4 baris · 5 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `kode` | teks | 4 | 4 |  |  | UTARA · OFB · SEMPIT |
| `nama` | teks | 4 | 4 |  |  | Pintu utara Selat Malaka · One Fathom Bank · Bagian tersempit (Selat Phillip) |
| `lat` | angka desimal | 4 | 4 | 1.08 | 6 | 6 · 2.88 · 1.08 |
| `lon` | angka desimal | 4 | 4 | 97.5 | 104.4 | 97.5 · 100.98 · 103.7 |
| `keterangan` | teks | 4 | 4 |  |  | Batas utara kotak pantau; kapal dari Sa… · Perairan dangkal di tengah selat; awal… · Lebar jalur hanya sekitar 2.8 km; salah… |
