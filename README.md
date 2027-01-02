# 🚢 Strait Watch

[![tests](https://github.com/Avalon2222/strait-watch/actions/workflows/tests.yml/badge.svg)](https://github.com/Avalon2222/strait-watch/actions/workflows/tests.yml) [![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/) [![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE) [![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://strait-watch.streamlit.app)

> **Seperempat perdagangan dunia lewat sini.** Peta live kapal di Selat Malaka dan Selat Singapura dari data AIS publik
> (Open Waters AIS), ditambah hitungan transit harian sejak 2019 dari AIS satelit (IMF PortWatch) untuk Selat Malaka,
> Sunda, Lombok, Makassar, dan Ombai: jenis kapal, negara bendera, tren, hari-hari yang tidak biasa, dan siapa yang
> sedang berada di titik tersempit selat atau di depan pangkalan TNI AL. Dibangun dengan Python, pandas, Streamlit,
> Folium, dan Plotly.

## 🇬🇧 In English

**A quarter of world trade sails through here.** A live map of ship traffic in the Strait of Malacca and the Singapore Strait from public AIS data, plus daily satellite-AIS transit counts since 2019 for Malacca and Indonesia's sea lanes (Sunda, Lombok, Makassar, Ombai). Who is passing, what they carry, and who is sitting at the chokepoints right now.

- **Track** live vessels rotated to their heading and colored by type, no API key needed.
- **Compare** daily transits across straits, with Hormuz, Suez, and Taiwan as benchmarks.
- **Count** ships near the narrowest points and in front of Indonesian naval bases.
- **Run anywhere**: an offline sample kicks in when the live source is unreachable.

**Built with:** Python, pandas, Folium, Plotly, Streamlit  
**Data:** Open Waters AIS (live AIS), IMF PortWatch (satellite AIS transits)  
**Engineering:** pytest suite with CI on GitHub Actions and a weekly workflow that refreshes the PortWatch data

*The rest of this README is in Indonesian.*

**🚀 Coba langsung di browser:** [strait-watch.streamlit.app](https://strait-watch.streamlit.app)

![Peta live](docs/screenshots/01_peta.png)

> ℹ️ **Disclaimer.** Seluruh data berasal dari **sumber publik** (Open Waters AIS, standar ITU, Wikipedia) dan bersifat
> edukatif. Ini bukan data operasional pelayaran dan tidak boleh dipakai untuk navigasi, pengawasan, atau keputusan
> keselamatan. Proyek ini merupakan portofolio pribadi, tidak berafiliasi dengan Open Waters, otoritas pelabuhan,
> TNI AL, maupun operator kapal mana pun.

## Latar belakang

Selat Malaka adalah jalur laut tersibuk di dunia: sekitar 90.000 kapal per tahun, seperempat perdagangan global, dan
sebagian besar minyak yang menuju Tiongkok, Jepang, dan Korea. Di bagian tersempitnya, Selat Phillip dekat Singapura,
jalur pelayaran hanya selebar 2,8 km. Selat ini juga perairan yang dijaga tiga negara pantai (Indonesia, Malaysia,
Singapura) dan dilewati kapal perang dari banyak negara lain.

Setiap kapal niaga wajib memancarkan **AIS** (Automatic Identification System): identitas, posisi, kecepatan, haluan,
dan tujuan, lewat radio VHF yang tidak terenkripsi. Jaringan seperti Open Waters mengumpulkan sinyal itu dari penerima
sukarelawan dan membukanya gratis. Proyek ini meminta posisi terakhir semua kapal di selat, lalu bertanya: kapal apa
saja yang sedang berada di selat, bendera mana yang mendominasi, berapa tanker yang lewat, dan siapa yang ada di depan
Belawan, Batam, atau Tanjung Pinang saat ini?

Sekaligus, proyek ini menjadi latihan tiga hal: mengambil data **langsung dari browser** lewat komponen Streamlit, membaca
**standar terbuka** (MMSI, kode tipe kapal, status navigasi) untuk memperkaya data mentah, dan membuat **peta interaktif**
dengan ikon yang berputar mengikuti haluan.

## 🚀 Mulai dari sini

**Kapal siapa yang menguasai lalu lintas Selat Malaka?** Buka aplikasinya, lalu coba tiga langkah ini:

1. **🚢 Live map**: Lihat posisi kapal terkini dari data AIS, lalu tekan 🔄 Refresh di sidebar untuk memperbaruinya.
2. **📈 Strait traffic**: Lihat tren transit harian Selat Malaka dan bandingkan dengan selat lain.
3. **👑 Who rules the strait**: Lihat bendera dan jenis kapal yang paling banyak melintas.

Langkah yang sama juga tampil di aplikasi, di expander **🚀 Mulai dari sini** di atas pilihan halaman.

## Fitur

| Halaman | Isi |
|---|---|
| 🚢 Live map | Satu ikon per kapal, diwarnai per jenis (tanker merah, kargo biru, dan seterusnya), diputar sesuai haluan, garis tepi teal untuk bendera Indonesia. Klik untuk nama, MMSI, tipe, tujuan, kecepatan, status, ukuran, pelabuhan terdekat. Lapisan per jenis kapal, pelabuhan, pangkalan AL, dan titik kunci selat dapat dimatikan |
| 📈 Strait traffic | Transit harian dari IMF PortWatch (AIS satelit) sejak 2019 untuk Selat Malaka, Sunda, Lombok, Makassar, Ombai, serta Hormuz, Suez, dan Taiwan sebagai pembanding: tren dengan rata-rata bergerak, tanker per hari, perbandingan antarselat, komposisi jenis kapal, rata-rata per tahun, dan daftar hari yang tidak biasa (z-score) |
| 🔥 Traffic heatmap | Heatmap dari seluruh posisi yang terekam (sampel offline, atau jejak yang terkumpul selama sesi live); jalur satu arah (traffic separation scheme) muncul dengan sendirinya. Tabel sel terpadat dengan label lokasi dan daftar jejak terpanjang |
| 👑 Who rules the strait | Grafik kapal unik per negara bendera dan per jenis, fase pelayaran, sebaran kecepatan, tujuan yang dilaporkan, dan komposisi kapal berbendera Indonesia |
| ⚓ Chokepoints & bases | Jumlah kapal (dan tanker) dalam radius tertentu dari One Fathom Bank, Selat Phillip, pintu-pintu selat, pelabuhan, dan pangkalan TNI AL; daftar kapal militer/penegak hukum yang memancarkan AIS |
| 📋 Data & sources | Tabel snapshot terkini, download CSV (snapshot atau seluruh jejak), daftar titik acuan, sumber dan keterbatasan |
| 🧭 How it works | Diagram alur data dari kapal sampai peta, tabel per langkah, penjelasan bagaimana siaran AIS menjadi snapshot |
| 🎓 Learning mode | Toggle di sidebar: setiap halaman menampilkan expander berisi konsep (AIS, MMSI, bendera kemudahan, DivIcon berputar, grid kepadatan, haversine) beserta potongan kode |

Sidebar menyediakan pilihan sumber data (**Live** dengan cadangan otomatis ke sampel bila pengambilan gagal, atau
**Offline sample**), tombol Refresh, serta filter jenis kapal, bendera, kapal berlabuh,
dan kecepatan.

Mode live memakai [Open Waters AIS](https://openwaters.io/ais/): gratis untuk penggunaan non-komersial dan tanpa kunci. Browser pengunjung
yang mengambil datanya, jadi batas 20 permintaan per menit dihitung per pengunjung. Catatan jujur: penerimanya di kawasan
ini masih jarang, sehingga peta live terutama menangkap kapal di sekitar Singapura dan Batam. Karena itu halaman
**Strait traffic** memakai AIS satelit dari IMF PortWatch untuk gambaran seluruh selat.

![Transit harian](docs/screenshots/02_transit.png)
![Heatmap lalu lintas](docs/screenshots/03_heatmap.png)
![Siapa yang menguasai selat](docs/screenshots/04_siapa.png)

**💡 Tips per tab.** Setiap tab menampilkan satu tips singkat tentang apa yang bisa dicoba di sana, bergiliran setiap hari (WIB) sehingga pengunjung yang kembali tetap menemukan hal baru. Semua tips terkumpul di expander **💡 Semua tips** di tab **🧭 How it works**, dan tipsnya bisa disembunyikan lewat toggle **💡 Tips per tab** di sidebar. Daftarnya ada di `src/panduan.py` dan diperiksa otomatis oleh tes (setiap tab punya tips, tidak ada yang terlalu panjang atau ganda).

## Cara menjalankan

```bash
git clone https://github.com/Avalon2222/strait-watch.git
cd strait-watch
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Buka `http://localhost:8501`. Jalankan pengujian dengan `python -m pytest tests/ -v` (83 tes; otomatis jalan di
GitHub Actions setiap push dan pull request). Tanpa internet, pilih **Offline sample** di sidebar; peta dasar tetap
memerlukan koneksi untuk mengunduh tile Esri.

Untuk merekam sampel baru (misalnya pada jam sibuk siang hari):

```bash
python scripts/rekam_sampel.py --kontak https://contoh.id/kontak --durasi 600 --interval 60
```

Open Waters mewajibkan program di luar browser menyebut cara menghubungi pembuatnya; isi `--kontak` dengan milik sendiri.

## Cara kerja (ringkas)

```mermaid
flowchart LR
    A[Kapal memancarkan AIS<br/>VHF, tiap 2-10 detik] --> B[Penerima sukarelawan<br/>Open Waters AIS]
    B --> C[src/ais_browser.py<br/>browser meminta satu kotak]
    S[data/sample/posisi.csv<br/>sampel offline] --> D
    C --> D[src/ais.py<br/>posisi terakhir per MMSI + data statis]
    D --> E[src/analisis.py<br/>bendera · tipe · fase · pelabuhan terdekat]
    E --> F[src/peta.py<br/>Folium: ikon berputar, HeatMap]
    E --> G[app.py<br/>KPI, grafik Plotly, tabel]
    F --> G
    P[IMF PortWatch<br/>AIS satelit, transit harian] --> Q[src/portwatch.py<br/>tren · perbandingan · anomali]
    Q --> G
```

| Fungsi | Yang dilakukan |
|---|---|
| `ais_browser.ambil(urls, nomor)` | Meminta browser pengunjung mengambil data; jawabannya tiba pada rerun berikutnya, dan hanya diminta ulang saat `nomor` berubah |
| `ais.urai_fitur(fitur)` | Satu fitur GeoJSON menjadi baris kapal; membuang nilai "tidak tersedia" AIS (SOG 102,3; COG 360; heading 511) dan karakter `@` pada nama |
| `ais.ke_dataframe(fitur)` | Seluruh jawaban menjadi satu baris per kapal, laporan terbaru yang dipakai |
| `mmsi.negara_bendera(mmsi)` | Tiga digit pertama MMSI → negara (ITU-R M.585); stasiun pantai dan pelampung dikenali dari awalan khusus |
| `mmsi.kategori_tipe(kode)` | Kode tipe 0–99 → kargo, tanker, penumpang, nelayan, tunda & servis, militer & penegak hukum, dan lain-lain |
| `analisis.fase_pelayaran(sog, status)` | Berlabuh jangkar / tertambat / diam / lambat / berlayar dari SOG dan status navigasi |
| `analisis.perkaya(df, pelabuhan)` | Menambah bendera, kategori, fase, km/jam, arah ikon (COG saat bergerak, heading saat diam), pelabuhan terdekat (haversine) |
| `analisis.hitung_unik(df, kolom)` | Kapal unik (MMSI) per kategori, agar jejak tidak menggandakan hitungan |
| `analisis.grid_kepadatan(df, ukuran)` | Membagi laut menjadi sel 0,1–0,5° dan menghitung posisi serta kapal unik per sel |
| `analisis.sibuk_per_titik(df, titik, radius)` | Kapal dan tanker dalam radius X km dari setiap titik kunci, pelabuhan, atau pangkalan |
| `portwatch.ambil_harian(portids)` | Mengunduh transit harian per selat dengan paginasi; halaman yang ditolak server dicoba ulang pada putaran berikutnya |
| `portwatch.bandingkan(df)` / `komposisi` / `anomali` | Rata-rata harian dan porsi tanker per selat, komposisi jenis kapal, hari dengan z-score ≥ 2,5 terhadap 28 hari sebelumnya |
| `peta.ikon_kapal(warna, arah)` | DivIcon SVG lambung kapal yang diputar dengan `transform: rotate()`; lingkaran bila arah tidak tersedia |

## Data

| File | Isi |
|---|---|
| `data/sample/posisi.csv` | Rekaman posisi kapal per bucket 60 detik (lihat bagian *Sampel* di bawah) |
| `data/sample/kapal_statis.csv` | Nama, tipe, tujuan, dan dimensi kapal yang sempat mengirim pesan statis selama perekaman |
| `data/portwatch_harian.csv` | Transit harian 8 selat sejak 1 Januari 2019 dari IMF PortWatch, diperbarui otomatis setiap Senin oleh GitHub Actions (`.github/workflows/portwatch.yml`) |
| `data/portwatch_chokepoint.csv` | Ringkasan setahun 28 chokepoint dunia dari basis data PortWatch |
| `data/pelabuhan.csv` | 24 pelabuhan di tiga negara pantai dan 9 pangkalan AL (7 TNI AL, Changi, Lumut) dengan koordinat Wikipedia |
| `data/titik_kunci.csv` | Empat titik acuan selat: pintu utara, One Fathom Bank, Selat Phillip, pintu timur Selat Singapura |
| `src/mmsi.py` | Pemetaan 150-an MID ke negara, kode tipe ke kategori, kode status navigasi ke teks |

Sampel offline direkam dengan `scripts/rekam_sampel.py` pada **3 November 2026 pukul 00.45–01.29 WIB** (45 snapshot per menit,
421 baris, 153 kapal unik, 67 kapal dengan data statis). Data PortWatch mencakup **22.840 baris**, 8 selat, 1 Januari 2019
sampai 25 Oktober 2026.

Catatan keterbatasan lengkap ada di [`data/SUMBER_DATA.md`](data/SUMBER_DATA.md): cakupan penerima tidak merata (pantai
Malaysia dan Singapura jauh lebih rapat daripada pantai Sumatera), hanya kapal ber-AIS yang terlihat, tipe dan tujuan
diisi manual oleh operator, dan bendera bukan kepemilikan.

## Catatan pengamatan (pendapat pribadi)

Dari sampel live dan data transit PortWatch, beberapa hal yang menarik:

1. **Selat Malaka adalah jalur tanker.** Dalam 365 hari terakhir, sekitar 34% transit adalah tanker, rata-rata lebih dari
   70 tanker per hari. Hormuz punya porsi tanker lebih tinggi, tetapi Malaka melewatkan lebih banyak tanker secara jumlah:
   minyak dari Teluk harus melewati keduanya untuk sampai ke Asia Timur.
2. **Sekitar 227 kapal niaga per hari**, lebih dari lima kali Terusan Suez dan setara Selat Taiwan di antara
   selat pembanding. Rekor harian tercatat 298 kapal pada 11 November 2025.
3. **Jalur ALKI jauh lebih sepi, tetapi berbeda karakter.** Selat Makassar dan Lombok (ALKI II) didominasi kapal curah
   kering: batu bara dan bijih dari Kalimantan dan Australia, serta kapal besar yang terlalu dalam untuk Malaka.
   Selat Sunda (ALKI I) lebih campuran.
4. **Bendera Indonesia hampir tidak terlihat di peta live**, tetapi itu cerita tentang penerima, bukan kapal: penerimanya
   terkumpul di Singapura, sehingga yang tertangkap adalah kapal berbendera Singapura dan bendera kemudahan
   (Kepulauan Marshall, Liberia, Panama) yang berlabuh di sana. Kapal domestik Indonesia di pantai Sumatera nyaris
   tidak tertangkap. Peta yang "kosong" ini justru argumen bagus untuk menambah penerima AIS di pantai timur Sumatera.
5. **Data juga bisa menipu.** Angka transit Selat Malaka di PortWatch naik sekitar 30% dalam satu bulan pada November
   2021 sementara selat lain datar. Lompatan setajam itu lebih mungkin perubahan cara penghitungan daripada lalu lintas
   sungguhan, sehingga tren jangka panjang sebaiknya dibaca mulai 2022.

## Struktur repositori

```
strait-watch/
├── app.py                      # tampilan Streamlit (dibaca dari atas ke bawah)
├── src/
│   ├── ais.py                  # alamat permintaan Open Waters AIS + perapi jawaban
│   ├── ais_browser.py          # jembatan ke komponen ambil_ais/ (browser yang mengambil data)
│   ├── mmsi.py                 # MID → negara bendera, kode tipe → kategori, status navigasi
│   ├── analisis.py             # haversine, fase, kapal unik, grid, kapal di sekitar titik
│   ├── portwatch.py            # klien IMF PortWatch + tren, perbandingan, anomali
│   ├── muat_data.py            # pelabuhan, titik kunci, sampel offline, live-dengan-cadangan
│   └── peta.py                 # Folium: ikon berputar, heatmap, lapisan
├── scripts/
│   ├── rekam_sampel.py         # rekam N menit posisi ke CSV
│   └── perbarui_portwatch.py   # unduh ulang transit harian PortWatch
├── data/
│   ├── pelabuhan.csv
│   ├── titik_kunci.csv
│   ├── portwatch_harian.csv, portwatch_chokepoint.csv
│   ├── sample/posisi.csv, kapal_statis.csv
│   └── SUMBER_DATA.md
├── docs/
│   ├── BELAJAR.md              # panduan belajar langkah demi langkah
│   ├── LATIHAN.md              # latihan bertingkat dengan kunci
│   └── screenshots/
├── tests/                      # 83 tes pytest: mmsi, ais, analisis, data, portwatch
└── requirements.txt
```

## Belajar dari proyek ini

- [`docs/BELAJAR.md`](docs/BELAJAR.md): dari apa itu AIS dan MMSI, cara mengambil data langsung dari browser pengunjung,
  menebak bendera dan jenis kapal dari standar ITU, sampai heatmap dan ikon berputar.
- [`docs/LATIHAN.md`](docs/LATIHAN.md): 11 latihan dari menambah pelabuhan di CSV sampai membuat filter koridor,
  deteksi kapal "diam di tengah jalur", dan tes baru, lengkap dengan petunjuk dan kunci.

## 📒 Kamus data

Setiap kolom di berkas CSV dan JSON folder `data/` dirangkum otomatis: jenis (angka bulat, angka desimal, tanggal,
boolean, kategori, atau teks), jumlah baris terisi, nilai unik, nilai terkecil dan terbesar, serta beberapa contoh.
Bagian **📒 Kamus data** di tab penjelasan menampilkannya per berkas dan bisa diunduh sebagai Markdown; salinan
yang sudah dibuat tersimpan di [`docs/KAMUS_DATA.md`](docs/KAMUS_DATA.md). Jenisnya ditebak dari isinya, jadi
kolom berisi `ya/tidak` tercatat sebagai boolean dan kolom tanggal berformat ISO 8601 tercatat sebagai tanggal.

Setelah data berubah, perbarui kamusnya:

```bash
python -m src.kamus_data          # tulis ulang docs/KAMUS_DATA.md
python -m src.kamus_data --cek    # pastikan berkas dan kolomnya masih sama (keluar 1 kalau beda)
```

## 🧮 Tabel silang

Di tab penjelasan ada ekspander **🧮 Tabel silang**. Pilih satu berkas data lalu dua kolom kategori, satu untuk baris
dan satu untuk kolom; tiap sel berisi jumlah baris, total, atau rata-rata satu kolom angka untuk pasangan kategori itu.
Kolom tanggal ikut ditawarkan sebagai sumbu tahun. Paling banyak 6, 12, atau 25 kategori per sumbu yang dipertahankan;
sisanya dilipat menjadi satu baris atau kolom "lainnya" supaya jumlah di tepi tabel tetap utuh. Angkanya bisa dibaca
sebagai persen dari total, per baris, atau per kolom, digambar sebagai peta panas, dan diunduh sebagai CSV.

Dari terminal:

```bash
python -m src.tabel_silang                      # berkas contoh dengan pasangan kolom contoh
python -m src.tabel_silang data/portwatch_harian.csv selat "tanggal (tahun)"  # jumlah baris per pasangan kategori
python -m src.tabel_silang data/portwatch_harian.csv selat "tanggal (tahun)" total n_tanker
python -m src.tabel_silang data/portwatch_harian.csv selat "tanggal (tahun)" --persen baris
```

Semua logikanya murni di `src/tabel_silang.py` dan diuji di `tests/test_tabel_silang.py`. Sumbu kategori memakai
aturan yang sama dengan 🏆 Klasemen, ditambah kolom angka bulat dengan sedikit nilai berbeda (tahun, kuartal). Sumbu
angka diurutkan menaik dan yang dilipat adalah nilai-nilai paling awal; sumbu lain diurutkan dari jumlah terbesar.
Baris yang salah satu kategorinya kosong tidak dihitung, tetapi jumlahnya selalu disebut di ringkasan.

## 🎛️ Saring tabel per kolom

Di tab penjelasan ada ekspander **🎛️ Saring tabel per kolom**. Pilih satu berkas data lalu kolom yang ingin disaring:
kolom angka disaring dengan penggeser rentang, kolom kategori dengan daftar nilai, dan kolom teks dengan potongan kata.
Semua syarat berlaku sekaligus, jumlah baris yang lolos selalu dilaporkan (juga kalau nol), dan hasilnya bisa diunduh
sebagai CSV lengkap walau layar hanya menampilkan 200 baris pertama.

Dari terminal, syarat ditulis sebagai teks pendek: `kolom=a..b` (rentang angka), `kolom=a|b` (salah satu nilai), dan
`kolom~kata` (mengandung potongan teks):

```bash
python -m src.penyaring                            # berkas contoh dengan syarat contoh
python -m src.penyaring data/portwatch_harian.csv  # tanpa syarat: jenis dan isi tiap kolom
python -m src.penyaring data/portwatch_harian.csv "selat=Selat Malaka" "n_total=100..500"
```

Semua logikanya murni di `src/penyaring.py` dan diuji di `tests/test_penyaring.py`. Jenis kolom dikenali dari isinya
(angka kalau 80 % selnya terbaca sebagai angka, kategori kalau nilai berbedanya 30 atau kurang, selebihnya teks), sel
kosong tidak pernah lolos syarat, dan pencocokan teks tidak peka huruf besar maupun aksen, sama seperti pencarian
global.

## ⚖️ Konsentrasi

Di tab penjelasan ada ekspander **⚖️ Konsentrasi**. Klasemen menunjukkan siapa yang terbesar, bagian ini menjawab
seberapa besar kendalinya: berapa kategori yang cukup untuk mencapai 80 % dari total (targetnya bisa diganti 50 atau 90 %),
lengkap dengan diagram Pareto dan unduh CSV. Sebarannya dirangkum dengan indeks Herfindahl-Hirschman (HHI), yaitu jumlah
kuadrat pangsa, dari mendekati 0 (tersebar) sampai 10.000 (semuanya milik satu kategori).

Dari terminal:

```bash
python -m src.konsentrasi                                # berkas dan ukuran bawaan
python -m src.konsentrasi data/portwatch_harian.csv selat n_total   # menurut total kolom n_total
python -m src.konsentrasi data/portwatch_harian.csv --target 50
```

Semua logikanya murni di `src/konsentrasi.py` dan diuji di `tests/test_konsentrasi.py`. Sebutan "tersebar" (di bawah
1.000), "cukup terpusat", dan "terpusat" (1.800 ke atas) mengikuti patokan pedoman merger Amerika Serikat edisi 2023,
jadi untuk data selain pasar anggap sebagai gambaran kasar. Angkanya hanya menggambarkan isi berkas data di repo ini:
kategori yang tidak tercatat tentu tidak ikut terhitung.

## 🏆 Klasemen

Di tab penjelasan ada ekspander **🏆 Klasemen**. Pilih satu berkas data, kolom kategorinya (misalnya negara atau
provinsi), dan ukurannya: total, rata-rata, atau maksimum satu kolom angka, atau sekadar jumlah baris. Kategori lalu
diurutkan dari yang terbesar (atau terkecil) dalam grafik batang dan tabel, lengkap dengan pangsanya terhadap total;
kategori di luar daftar dilipat menjadi satu baris supaya totalnya tetap utuh.
Bawaannya berkas `portwatch_harian.csv` dengan kategori dan ukuran yang paling masuk akal dari isinya, sepuluh teratas.
Tabelnya bisa diunduh sebagai CSV dengan angka mentah (bukan teks berformat).

Dari terminal:

```bash
python -m src.klasemen                       # berkas contoh, kategori dan ukuran bawaan, 10 teratas
python -m src.klasemen data/portwatch_harian.csv selat "jumlah baris" - 5 terbawah
```

Semua logikanya murni di `src/klasemen.py` dan diuji di `tests/test_klasemen.py`. Kolom kategori dikenali dari isinya
(teks dengan 2–500 nilai berbeda; tautan, pengenal, dan keterangan panjang dilewati), peringkat memakai aturan
kompetisi (nilai sama berbagi posisi dan posisi berikutnya dilompati), dan baris tanpa kategori dihitung lalu
dilaporkan, bukan dibuang diam-diam.

## 📈 Tren per periode

Di tab penjelasan ada ekspander **📈 Tren per periode**. Membandingkan dua periode bisa menyesatkan kalau salah satunya
kebetulan ekstrem, jadi bagian ini menampilkan seluruh perjalanannya: total, rata-rata, atau jumlah baris untuk setiap
tahun, bulan, minggu, hari, atau jam, lengkap dengan rata-rata bergerak dan unduh CSV. Datanya bisa dipersempit ke satu
kelompok saja. Bawaannya total `n_tanker` per tahun pada `portwatch_harian.csv`.

Dari terminal:

```bash
python -m src.tren_periode                     # berkas dan ukuran bawaan
python -m src.tren_periode data/portwatch_harian.csv tanggal --ukuran "jumlah baris" --jendela 5
python -m src.tren_periode data/portwatch_harian.csv --hanya "selat=Selat Hormuz"
```

Semua logikanya murni di `src/tren_periode.py` dan diuji di `tests/test_tren_periode.py`. Periode tanpa baris tetap
ditampilkan: nilainya 0 untuk total dan jumlah baris, kosong untuk rata-rata. Kalau data periode terakhir belum sampai
ujung periodenya, periode itu digambar pucat dan tidak ikut dibandingkan, supaya tahun yang baru berjalan tidak terbaca
sebagai penurunan. Untuk kolom yang hanya berisi tahun, penuh tidaknya tahun terakhir tidak bisa diketahui dari datanya.

## 📆 Bandingkan dua periode

Di tab penjelasan ada ekspander **📆 Bandingkan dua periode**. Pilih satu berkas data, kolom waktunya, dan satuan
periode (tahun, bulan, minggu, hari, atau jam), lalu dua periode ditampilkan berdampingan: jumlah baris serta total
dan rata-rata tiap kolom angka, dengan selisih dan persentase perubahannya. Bawaannya dua periode terakhir yang ada
datanya; pada `portwatch_harian.csv` itu dua tahun terbaru. Tabelnya bisa diunduh sebagai CSV dengan angka mentah
(bukan teks berformat) supaya mudah diolah lagi.

Dari terminal:

```bash
python -m src.dua_periode                      # berkas contoh, dua periode terakhir
python -m src.dua_periode data/portwatch_harian.csv tanggal bulan <periode A> <periode B>
```

Semua logikanya murni di `src/dua_periode.py` dan diuji di `tests/test_dua_periode.py`. Kolom waktu dikenali dari
isinya (tanggal ISO, tahun, atau stempel waktu Unix), kolom pengenal seperti id, kode, IMO, dan MMSI serta koordinat
sengaja tidak dijumlahkan, dan periode yang kosong tidak ditawarkan supaya perbandingannya selalu punya isi.

## 🔍 Cari di semua data

Pertanyaan yang paling sering muncul saat membuka folder `data/` adalah "kata ini ada di berkas mana?". Bagian
**🔍 Cari di semua data** di tab penjelasan menjawabnya dengan satu kotak: ketik kata atau angka (minimal 2
karakter), lalu semua berkas CSV dan JSON di `data/` diperiksa sekaligus tanpa peka huruf besar maupun aksen.
Hasilnya berupa tabel berkas yang cocok (jumlah baris cocok, total baris, kolom tempat kata itu muncul) dan
beberapa contoh baris dengan kata kuncinya ditebalkan. Hasil lengkapnya bisa diunduh sebagai CSV.

Logikanya ada di `src/pencarian.py` dan bisa dipakai langsung dari Python:

```python
from src import pencarian

for cocokan in pencarian.cari_di_data("Indonesia"):
    print(cocokan.berkas, cocokan.baris_cocok, cocokan.nama_kolom)
```

## 🔄 Apa yang berubah sejak cuplikan terakhir

Berkas di `data/` bisa berubah tanpa terasa, apalagi yang diperbarui otomatis. `data/cuplikan_data.json`
menyimpan cuplikan setiap berkas data pada satu titik waktu: jumlah baris, daftar kolom, ukuran, dan sidik
SHA-256 isinya. Bagian **🔄 Apa yang berubah sejak cuplikan terakhir** di tab penjelasan membandingkan data
yang sedang dipakai aplikasi dengan cuplikan itu, lalu menandai berkas yang baru, hilang, bertambah atau
berkurang baris, dan kolom yang berubah.

Setelah data baru diperiksa, perbarui cuplikannya:

```bash
python -m src.cuplikan          # tulis cuplikan baru
python -m src.cuplikan --cek    # hanya tampilkan perbedaan (keluar 1 kalau ada yang berubah)
```

## 🧩 Gabung dua berkas

Data di folder `data/` terpecah ke beberapa berkas yang saling merujuk lewat kode. Bagian **🧩 Gabung dua berkas**
menambahkan kolom dari satu berkas ke berkas lain. Contoh bawaannya melengkapi lalu lintas harian setiap selat dengan
koordinat dan ringkasan tahunannya. Pasangan kolom yang cocok dicari dari isinya, dan hasilnya bisa diunduh sebagai
CSV.

Dari terminal:

```bash
python -m src.gabung_berkas data/portwatch_harian.csv data/portwatch_chokepoint.csv
python -m src.gabung_berkas data/portwatch_harian.csv data/portwatch_chokepoint.csv --kunci portid=portid --irisan --keluar gabungan.csv
```

Perintah pertama hanya menampilkan ringkasannya:

```text
portwatch_harian.csv + portwatch_chokepoint.csv lewat portid = portid
23.120 dari 23.120 baris mendapat pasangan (100,0 %).
```

Ringkasannya selalu menyebutkan baris yang tidak mendapat pasangan dan baris yang berlipat karena kuncinya berulang,
dua hal yang mudah terlewat saat menggabungkan di spreadsheet. Kunci kosong tidak pernah dianggap cocok. Logikanya ada
di `src/gabung_berkas.py` dan diuji di `tests/test_gabung_berkas.py`.

## 🖨️ Halaman cetak

Mencetak aplikasinya langsung dari peramban ikut membawa menu dan tombol. Bagian **🖨️ Halaman cetak** menyusun satu
berkas data menjadi halaman A4 yang bersih: ringkasan setiap kolom, tabel dengan judul kolom yang berulang di setiap
lembar, dan sumber datanya. Kolom dan jumlah barisnya bisa dipilih, dan kertasnya otomatis mendatar untuk tabel lebar.
Unduh berkas `.html`-nya, buka di peramban, lalu cetak atau simpan sebagai PDF.

Dari terminal:

```bash
python -m src.halaman_cetak data/portwatch_harian.csv
python -m src.halaman_cetak data/portwatch_harian.csv --kolom "tanggal,selat,n_total" --baris 50 --keluar cetak.html
```

Kalau hanya sebagian baris atau kolom yang dicetak, halamannya menyebutkan berapa dari keseluruhannya. Logikanya ada di
`src/halaman_cetak.py` dan diuji di `tests/test_halaman_cetak.py`.

## 📗 Ekspor ke Excel

Lebih nyaman mengolah angka di spreadsheet? Bagian **📗 Ekspor ke Excel** di aplikasi menyediakan satu buku kerja
`.xlsx` berisi semua berkas tabel di `data/`: lembar **Daftar isi** di depan (nama lembar, berkas asal, jumlah baris
dan kolom, lengkap dengan tautan ke tiap lembar), lalu satu lembar per berkas dengan baris judul yang dibekukan dan
lebar kolom yang disesuaikan. Isi JSON bersarang ditulis sebagai teks, dan tabel yang melebihi batas baris Excel
dipotong dengan catatan di daftar isi. Isi yang sama selalu menghasilkan berkas yang sama persis.

Buku kerja yang sama bisa dibuat dan diperiksa dari terminal:

```bash
python -m src.ekspor_excel                       # tulis strait-watch-semua-tabel.xlsx
python -m src.ekspor_excel --cek strait-watch-semua-tabel.xlsx   # cocokkan isi lembar dengan data/ saat ini
```

## 📦 Paket data lengkap

Ingin mengolah ulang angkanya sendiri? Bagian **📦 Paket data lengkap** di aplikasi menyediakan satu ZIP berisi
semua berkas di `data/`, ditambah `docs/KAMUS_DATA.md`, `data/SUMBER_DATA.md`, `CITATION.cff`, dan `LICENSE`.
Di dalamnya ada `BACA_DULU.txt` dan `MANIFEST.csv` yang mencatat jumlah baris, ukuran, dan sidik SHA-256 setiap
berkas. Isi yang sama selalu menghasilkan ZIP yang sama persis, jadi dua unduhan mudah dibandingkan.

Paket yang sama bisa dibuat dan diperiksa dari terminal:

```bash
python -m src.paket_data                     # tulis strait-watch-paket-data.zip
python -m src.paket_data --cek strait-watch-paket-data.zip   # cocokkan isi ZIP dengan MANIFEST.csv
```

## 📚 Cara mengutip

Kalau angka, grafik, atau kode dari proyek ini kamu pakai di tulisan, presentasi, atau laporan, kutip seperti ini (gaya APA):

> Avalon2222. (2026). Strait Watch [Perangkat lunak]. GitHub. https://github.com/Avalon2222/strait-watch. Aplikasi web: https://strait-watch.streamlit.app.

Versi BibTeX, kutipan untuk setiap sumber data, dan tombol unduh `.bib` ada di aplikasi, bagian **📚 Cara mengutip** (satu tempat dengan glosarium). GitHub juga membaca [`CITATION.cff`](CITATION.cff), jadi tombol **Cite this repository** di sidebar repo langsung memberi format APA dan BibTeX.

Yang paling penting tetap sumber aslinya. Sebutkan juga:

- [Open Waters AIS API](https://openwaters.io/api/ais/), Open Water Software
- [IMF PortWatch: Daily Chokepoints Data](https://portwatch.imf.org/), International Monetary Fund
- [ITU-R M.585: Assignment and use of identities in the maritime mobile service](https://www.itu.int/rec/R-REC-M.585), International Telecommunication Union
- [Wikipedia bahasa Indonesia dan Inggris (koordinat dan daftar lokasi)](https://www.wikipedia.org/), Wikimedia Foundation. Lisensi: CC BY-SA 4.0

## 🔢 Format angka ringkas

Angka besar lebih enak dibaca dalam bentuk ringkas. Modul `src/angka_singkat.py` menyediakan helper kecil
yang bisa dipakai di mana saja:

| Fungsi | Contoh | Hasil |
|---|---|---|
| `singkat(nilai)` | `singkat(2_500_000)` | `2,5 jt` |
| `ribuan(nilai, desimal)` | `ribuan(1234.5, 2)` | `1.234,50` |
| `persen_dari(bagian, total)` | `persen_dari(25, 200)` | `12,5%` |
| `format_tabel(df)` | semua kolom angka | teks siap tampil |

Satuan yang dipakai: `rb` (ribu), `jt` (juta), `M` (miliar), `T` (triliun). Nilai kosong ditampilkan sebagai `–`.
Coba langsung dari terminal:

```bash
python -m src.angka_singkat 1234567
# 1,2 jt	1.234.567
```

## Lisensi

Kode berlisensi MIT. Data posisi kapal dari [Open Waters AIS](https://openwaters.io/ais/) tunduk pada ketentuan layanannya
(penggunaan non-komersial). Data transit dari [IMF PortWatch](https://portwatch.imf.org) (IMF dan University of Oxford),
dikutip sesuai atribusinya. Tabel MID dan kode AIS dari rekomendasi ITU yang bersifat publik. Peta dasar oleh Esri.
