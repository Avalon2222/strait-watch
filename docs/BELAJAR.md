# 📚 Belajar dari Strait Watch

Panduan ini membaca proyek dari bawah ke atas: dari sinyal radio di kapal, permintaan dari browser, standar yang membuat angka
mentah bermakna, sampai peta dan grafik. Setiap bagian menunjuk file dan fungsi yang bisa langsung dibuka.
Tidak perlu latar belakang pelayaran; yang diperlukan hanya Python dasar dan pandas.

## 1. Apa itu AIS, dan mengapa siapa saja bisa melihatnya

**AIS** (Automatic Identification System) adalah pemancar radio VHF di kapal. Konvensi SOLAS mewajibkannya pada kapal
niaga di atas 300 GT dan semua kapal penumpang; kapal kecil memakai **AIS kelas B** yang lebih sederhana. Setiap kapal
menyiarkan dua jenis pesan:

| Jenis | Isi | Seberapa sering |
|---|---|---|
| Laporan posisi (pesan 1/2/3 kelas A, pesan 18 kelas B) | posisi GPS, SOG (speed over ground), COG (course over ground), heading, status navigasi | tiap 2–10 detik saat bergerak, tiap 3 menit saat berlabuh |
| Data statis (pesan 5) | nama, callsign, nomor IMO, tipe kapal, tujuan, dimensi, sarat | tiap 6 menit |

Tujuannya keselamatan: kapal lain dan otoritas pantai tahu siapa yang ada di sekitar. Karena sinyalnya tidak terenkripsi,
penerima murah di pantai bisa menangkapnya, dan jaringan seperti **Open Waters AIS** mengumpulkan sinyal dari
penerima sukarelawan lalu membuka posisi terakhirnya lewat internet.

Dua konsekuensi yang menentukan bentuk aplikasi ini:

1. **AIS adalah siaran, bukan basis data.** Kapal yang bergerak melapor tiap beberapa detik, yang berlabuh tiap 3 menit.
   "Semua kapal sekarang" sebenarnya berarti "laporan terakhir setiap kapal", dan umurnya berbeda-beda. Karena itu kolom
   `waktu_pesan` disimpan terpisah dari `waktu_snapshot`.
2. **Dua jenis pesan datang terpisah**: posisi sering, data statis (nama, tipe, tujuan) hanya tiap 6 menit. Open Waters
   sudah menggabungkannya, tetapi kapal yang baru terdengar tetap bisa belum punya tipe.

## 2. Mengambil data dari browser pengunjung (`src/ais_browser.py`)

Cara paling biasa adalah `requests.get(url)` di server. Masalahnya, Open Waters membatasi 20 permintaan per menit **per
alamat**, dan di Streamlit Cloud semua pengunjung memakai alamat server yang sama. Jadi yang mengambil data adalah
browser masing-masing, lewat komponen Streamlit kecil tanpa tampilan (`src/ambil_ais/index.html`):

```python
_komponen = components.declare_component("ambil_ais", path=...)
jawaban = _komponen(urls=[ais.url_area()], nomor=nomor, default=None)
```

```js
const res = await fetch(url, { signal: AbortSignal.timeout(20000) });
kirim("streamlit:setComponentValue", { dataType: "json", value: { nomor, fitur, galat } });
```

Hal yang perlu dicermati:

- **Jawabannya tiba belakangan.** Pada eksekusi pertama komponen mengembalikan `None`, jadi aplikasi menampilkan sampel
  offline dulu. Begitu browser mengirim hasilnya, Streamlit menjalankan ulang `app.py` dan peta live muncul.
- **`nomor` mencegah permintaan berulang.** Streamlit merender ulang komponen setiap filter berubah. Browser hanya
  mengambil data kalau `nomor` berubah, dan itu hanya terjadi saat tombol Refresh ditekan.
- **Urutan kotak**: lintang dulu (selatan, barat, utara, timur). Tertukar dengan bujur, API menolaknya.
- **`max_age=3h`**: tanpa batas ini, kapal yang diam ikut dikirim walau terakhir terdengar seminggu lalu.
- **Kesalahan dibungkus** menjadi `AisError` agar `app.py` cukup menangkap satu jenis kesalahan dan jatuh ke sampel.

Perapi `urai_fitur` diuji dengan fitur buatan yang meniru jawaban API (`tests/test_ais.py`), sehingga tes tidak
memerlukan internet.

## 3. Membaca pesan AIS: nilai "tidak tersedia" bukan nol (`ais.urai_fitur`)

Standar AIS memakai angka khusus untuk "tidak tersedia", dan angka itu terlihat seperti data sungguhan:

| Kolom | Nilai "tidak tersedia" | Jika tidak dibuang |
|---|---|---|
| SOG | 102,3 knot | kapal berlabuh terlihat seperti kapal tercepat di selat |
| COG | 360° | ikon menghadap utara padahal tidak diketahui |
| Heading | 511 | rotasi SVG 511° = 151° yang menyesatkan |
| Lintang / bujur | 91 / 181 | titik di luar peta |

`urai_fitur` mengubah semuanya menjadi `None`, sehingga pandas menyimpannya sebagai `NaN` dan fungsi berikutnya cukup
memeriksa `pd.isna`. Nama kapal dan tujuan di AIS diisi dengan karakter `@` sampai 20 karakter (`"MAERSK@@@@@@"`), jadi
dibersihkan dengan `.replace("@", "").strip()`.

## 4. MMSI: 9 digit yang menyimpan negara (`src/mmsi.py`)

Setiap radio kapal memiliki **MMSI** 9 digit. Tiga digit pertama, **MID** (Maritime Identification Digits),
dialokasikan ITU per negara: `525` Indonesia, `533` Malaysia, `563`–`566` Singapura, `412`–`414` Tiongkok,
`351`–`357` dan `370`–`374` Panama. Awalan khusus menandai bukan-kapal: `00` stasiun pantai, `99` pelampung navigasi
(AtoN), `970` pemancar darurat AIS-SART.

```python
def negara_bendera(mmsi):
    s = str(mmsi)
    if len(s) != 9 or jenis_mmsi(s) != "Kapal":
        return "Tidak diketahui"
    return MID_NEGARA.get(int(s[:3]), "Tidak diketahui")
```

Dua hal yang sering disalahpahami:

- **Bendera bukan kepemilikan.** Panama, Liberia, dan Kepulauan Marshall adalah *bendera kemudahan*: pemilik kapal
  mendaftar di sana karena pajak dan aturan yang longgar. Itulah sebabnya tiga negara kecil ini hampir selalu memuncaki
  grafik "Who rules the strait". Data pemilik sebenarnya tidak ada di AIS.
- **Stasiun pantai dan pelampung ikut masuk aliran** karena mereka juga memancarkan AIS. `analisis.hanya_kapal`
  membuangnya agar KPI "kapal terdeteksi" benar-benar kapal.

## 5. Kode tipe kapal dan status navigasi (`mmsi.kategori_tipe`, `mmsi.status_navigasi`)

Pesan statis membawa **kode tipe 0–99** (ITU-R M.1371). Puluhan menunjukkan kelompok, satuan menunjukkan muatan
berbahaya: `70` kargo, `71` kargo dengan muatan berbahaya kategori A, `80`–`89` tanker, `60`–`69` penumpang, `30`
kapal ikan, `35` operasi militer, `55` penegak hukum, `52` kapal tunda. `kategori_tipe` memetakan rentang ke delapan
kategori yang cukup pendek untuk legenda, dan `nama_tipe` memberi nama rinci untuk popup.

**Status navigasi** (0–15) dilaporkan sendiri oleh awak kapal: `0` berlayar dengan mesin, `1` berlabuh jangkar, `5`
tertambat, `7` menangkap ikan. Karena ini diisi manual, kapal yang sudah berlabuh sering masih berstatus "berlayar".
Karena itu `analisis.fase_pelayaran` menggabungkan status dengan **SOG**: status 1/5/7 dipercaya, selebihnya ditentukan
dari kecepatan (< 0,5 knot diam, < 5 knot lambat, sisanya berlayar).

## 6. Memperkaya tabel (`analisis.perkaya`)

Setelah posisi dan data statis digabung menjadi satu baris per kapal (`ais.ke_dataframe`), `perkaya` menambah kolom
turunan. Pola yang dipakai sama untuk semua kolom: satu fungsi murni per baris, lalu `Series.map` atau list
comprehension.

Kolom `arah` (untuk rotasi ikon) memilih antara dua sumber:

```python
bergerak = sog >= 0.5
d["arah"] = np.where(bergerak & cog.notna(), cog, hdg.where(hdg.notna(), cog))
```

COG (arah gerak) akurat saat kapal bergerak, tetapi kapal yang berlabuh "bergerak" ke segala arah mengikuti arus,
sehingga COG-nya acak; untuk kapal diam, heading (arah haluan) lebih masuk akal. Kapal tanpa keduanya digambar sebagai
lingkaran.

**Pelabuhan terdekat** memakai rumus haversine dalam bentuk vektor: untuk setiap pelabuhan, jarak ke semua kapal dihitung
sekaligus dengan numpy, hasilnya ditumpuk menjadi matriks (kapal × pelabuhan), lalu `argmin(axis=1)` memilih pelabuhan
terdekat per kapal. Untuk 2.000 kapal dan 24 pelabuhan hanya 48.000 operasi, selesai dalam milidetik.

## 7. Menghitung kapal unik, bukan baris (`analisis.hitung_unik`)

Dalam rekaman multi-snapshot, satu kapal muncul berkali-kali. Jika yang dihitung baris, kapal yang berlabuh sepanjang
rekaman akan "mengalahkan" kapal yang lewat sekali. Semua grafik memakai `groupby(kolom)["mmsi"].nunique()`.

Hal kecil yang sering lupa: `groupby(..., dropna=False)` agar kapal tanpa tipe tetap dihitung sebagai "Tidak
diketahui", bukan hilang diam-diam. Persentase dihitung terhadap total kapal unik, bukan total baris.

## 8. Grid kepadatan dan heatmap (`analisis.grid_kepadatan`, `peta.peta_heatmap`)

Heatmap Folium (`folium.plugins.HeatMap`) hanya membutuhkan daftar `[lat, lon]`. Yang membuat jalur pelayaran terlihat
adalah **akumulasi**: sampel merekam posisi tiap kapal setiap 60 detik, sehingga kapal 20 knot meninggalkan satu titik
tiap 600 meter. Ratusan kapal menggambar **traffic separation scheme** (jalur ke tenggara di sisi Sumatera, jalur ke
barat laut di sisi Malaysia) dengan sendirinya.

Grid kepadatan bekerja lebih kasar tetapi bisa diurutkan dan diberi label:

```python
g["lat_sel"] = np.floor(g["lat"] / ukuran_deg)
g["lon_sel"] = np.floor(g["lon"] / ukuran_deg)
agg = g.groupby(["lat_sel", "lon_sel"]).agg(titik=("mmsi", "size"), kapal=("mmsi", "nunique"))
```

Perhatikan dua ukuran: `titik` (semua posisi) menyorot area labuh jangkar karena kapal yang diam menumpuk; `kapal`
(unik) menyorot jalur karena banyak kapal berbeda lewat. Di dekat khatulistiwa 0,25° ≈ 28 km.

## 9. Ikon kapal yang berputar (`peta.ikon_kapal`)

Folium tidak punya marker kapal, jadi dibuat **DivIcon**: potongan HTML berisi SVG yang diputar dengan CSS.

```python
svg = (f'<svg width="16" height="16" viewBox="0 0 24 24" style="transform: rotate({arah:.0f}deg)">'
       f'<path d="M12 1.5 L17.5 9 L17.5 20.5 Q12 23 6.5 20.5 L6.5 9 Z" fill="{warna}" stroke="{garis}"/></svg>')
folium.DivIcon(html=svg, icon_size=(16, 16), icon_anchor=(8, 8))
```

`path` menggambar lambung sederhana dengan haluan runcing menghadap ke atas (utara), sehingga nilai COG dalam derajat
searah jarum jam dari utara bisa langsung dipakai tanpa konversi. `icon_anchor` di tengah penting agar ikon berputar
pada porosnya. Garis tepi (`stroke`) dipakai untuk menandai bendera Indonesia tanpa menambah warna baru ke legenda.

Dengan ribuan kapal, setiap marker adalah elemen DOM; peta tetap lancar sampai sekitar 3.000 ikon. Untuk lebih dari itu,
latihan di `docs/LATIHAN.md` menyarankan `FastMarkerCluster` atau memfilter kapal berlabuh.

## 10. Menyusun aplikasi Streamlit (`app.py`)

Streamlit menjalankan ulang seluruh skrip setiap kali ada interaksi. Karena itu data live **tidak diambil ulang saat
filter berubah**: snapshot disimpan di `st.session_state["snapshot_live"]`, dan browser hanya meminta data saat pertama
kali atau saat tombol Refresh ditekan. `st.cache_data` sengaja tidak dipakai di sini karena datanya datang dari browser
tiap pengunjung, bukan dari sebuah fungsi.

Navigasi memakai `st.segmented_control`, bukan `st.tabs`: tab yang tersembunyi berukuran 0 piksel membuat Leaflet
(terutama HeatMap) gagal menggambar peta kedua. Dengan segmented control hanya satu halaman yang dirender.

Mode live tidak memerlukan kunci. Kalau pengambilan gagal, aplikasi memakai sampel offline dan menjelaskannya lewat
pesan oranye, bukan error.

## 11. Merekam sampel offline (`scripts/rekam_sampel.py`)

Agar aplikasi bisa dicoba tanpa internet (dan agar heatmap punya jejak), skrip ini mengambil satu snapshot tiap 60 detik
selama N menit dan menyimpannya ke CSV:

```python
for i in range(durasi // interval):
    df = ais.ke_dataframe(ambil(kontak), datetime.now(timezone.utc))
```

Skrip berjalan di luar browser, jadi Open Waters mewajibkan User-Agent yang memuat cara menghubungi pembuatnya; itulah
gunanya `--kontak`. Data statis disimpan terpisah karena berlaku untuk seluruh rekaman, bukan per snapshot.

## 12. Sumber kedua: AIS satelit dari IMF PortWatch (`src/portwatch.py`)

Setelah beberapa kali melihat peta live, terlihat masalahnya: penerima sukarelawan di Selat Malaka sangat sedikit,
sehingga yang tertangkap hanya kapal di sekitar Singapura dan Batam. Ini pelajaran penting dalam proyek data: **periksa
cakupan sumber sebelum menarik kesimpulan**.

Solusinya bukan mengganti sumber, melainkan menambah sumber yang melengkapi. IMF PortWatch menghitung **transit
harian** dari AIS satelit sejak 2019 dan membukanya lewat ArcGIS REST API. Dua hal teknis yang menarik:

- **Paginasi.** Server hanya mengembalikan 1.000 baris per permintaan dan memberi tanda `exceededTransferLimit`
  bila masih ada sisa. `ambil_harian` meminta halaman berikutnya dengan `resultOffset` sampai tanda itu hilang.
- **Server yang rewel.** Sebagian permintaan ditolak secara acak ("Invalid URL"), dan permintaan yang berisi spasi atau
  `orderByFields` lebih sering ditolak. Karena itu klausa `where` ditulis tanpa spasi (`portid='chokepoint5'`),
  pengurutan dilakukan di pandas, dan halaman yang gagal dimasukkan ke antrean putaran berikutnya tanpa mengulang
  halaman yang sudah berhasil.

Data ini disimpan sebagai CSV di repositori dan diperbarui setiap Senin oleh GitHub Actions, sehingga aplikasi tidak
perlu menunggu server PortWatch setiap kali dibuka.

**Hari yang tidak biasa** dicari dengan z-score terhadap 28 hari sebelumnya (`portwatch.anomali`). Perhatikan
`shift(1)`: tanpa itu hari yang diuji ikut membentuk rata-rata pembandingnya sendiri dan lonjakan tampak lebih kecil.
Deret yang benar-benar konstan memiliki simpangan baku nol; z-score-nya menjadi NaN atau tak hingga, dan tes
`test_anomali_menemukan_lonjakan` memastikan kasus ini tidak menghasilkan anomali palsu.

## 13. Membaca hasilnya dengan jujur

Beberapa hal yang perlu diingat saat menafsirkan peta:

- **Yang terlihat adalah yang tertangkap penerima**, bukan seluruh lalu lintas. Pantai Malaysia dan Singapura punya
  penerima rapat; pantai Sumatera jarang. Kekosongan di sisi Indonesia sebagian adalah kekosongan penerima.
- **Kapal perang jarang memancarkan AIS**, dan halaman Chokepoints & bases hanya menunjukkan kapal yang memilih tampil.
  "Tidak terlihat" tidak berarti "tidak ada".
- **Angka berubah dari jam ke jam**: komposisi bendera siang hari berbeda dari malam, dan satu snapshot 20 detik bukan
  statistik lalu lintas tahunan.

## Bacaan lanjutan

- Open Waters AIS, dokumentasi API: https://openwaters.io/api/ais/
- IMF PortWatch, metodologi chokepoint: https://portwatch.imf.org
- ITU-R M.1371 (format pesan AIS) dan ITU-R M.585 (MID): https://www.itu.int/rec/R-REC-M.1371 dan https://www.itu.int/rec/R-REC-M.585
- Komponen Streamlit: https://docs.streamlit.io/develop/concepts/custom-components
- Folium DivIcon dan HeatMap: https://python-visualization.github.io/folium/
- Streamlit session state: https://docs.streamlit.io/develop/concepts/architecture/session-state
