---
name: video-kartun
description: Video penjelasan kartun datar bergaya kertas dengan tokoh bersendi yang bergerak (berjalan, menunjuk, melambai, bicara, berkedip), satu panggung per adegan, latar hidup, dan peralihan kreatif. Pakai bersama video-html untuk Reels, status WhatsApp, atau video penjelasan yang tokohnya harus hidup, bukan kartu diam.
---

# Video kartun: panggung, tokoh bersendi, dunia yang hidup

Diadaptasi dari skill `bang-motion` oleh Bang Tutorial (https://github.com/bangtutorial/bang-motion,
lisensi MIT), khususnya gaya "kartun panggung", lalu disesuaikan dengan video-html: semua gerak
dihitung dari `seek(t)` dengan fungsi murni, tanpa GSAP.

Pakai **bersama** `video-html` (perender, `cek.js`), `animasi-dasar` (prinsip gerak), dan
`peralihan-kreatif` (peralihan antar panggung). Baca SKILL.md ketiganya bila belum.

## Langkah kerja

### Cara Cepat & Stabil (Disarankan): Rakit dari JSON (`rakit.js`)
Untuk video panjang (>= 4 adegan) agar konsisten, bebas salah ketik API, kaya variasi tata letak, dan otomatis sinkron SFX:

1. Transkrip narasi (bila ada audio):
   `./tools/whisper-venv/bin/python skill/suara-subtitle/transkrip.py masukan/narasi.mp3 video/transkrip.json`
2. Tulis `video/skrip.json` berisi seluruh adegan dari storyboard/shotlist:
   ```json
   {
     "judul": "Judul Video",
     "durasi": 86.99,
     "bingkai": "papercut",
     "watermark": { "src": "masukan/logo-beevoralabs.jpg", "posisi": "kanan-atas", "opasitas": 0.78 },
     "audio": { "narasi": "masukan/narasi.mp3", "backsound": "ceria", "volume_backsound": 0.14 },
     "adegan": [
       {
         "mulai": 0, "sampai": 8, "judul": "Hook Pembuka",
         "palet": "mint", "layout": "hero-kanan",
         "logo": ["facebook"], "aksi": "lambai",
         "properti": [{ "jenis": "aplikasi", "judul": "IKLAN", "tombol": "KLIK" }, { "jenis": "grafik" }]
       }
     ],
     "penutup": { "mulai": 81, "judul": "Ringkas & Cepat", "domain": "beevoralabs.com" }
   }
   ```
   Palet: `mint | senja | biru | krem | ungu | hutan | koral | malam`.
   Layout: `hero-kanan | hero-kiri | duo-kantor | sorotan-logo | perbandingan | panggung-tengah` (otomatis berganti tiap adegan).
   Aksi `rig.js`: `lambai | bicara | tunjuk | jalan | lompat`.
3. Rakit HTML & konfigurasi SFX otomatis:
   `node skill/video-kartun/rakit.js video/skrip.json video/index.html video/audio-cfg.json`
4. Campur audio (narasi + backsound + cue SFX tiap transisi & logo):
   `python3 skill/suara-subtitle/audio.py video/audio-cfg.json`
5. Render video & periksa visual:
   `node skill/video-html/render.js video video/index.html hasil/final.mp4 video/audio-mix.m4a`
   Lalu `node skill/video-html/cek.js hasil/final.mp4`, `node skill/video-html/render.js stills video/index.html stills 2 20 45 70 84`, dan `lihat` beberapa stills!

### Cara Manual (Kustom Penuh)

1. Salin contoh: `cp skill/video-kartun/contoh-panggung.html video/index.html`. Contoh itu sudah
   memuat `rig.js`, `properti.js`, `peralihan.js`, dua panggung berlatar & berproperti, tiga tokoh,
   dan `Peralihan.rangkai`. Langsung ubah isinya sesuai tugas.
2. Rencanakan **5 sampai 8 panggung**. Tiap panggung punya satu tujuan dan satu aksi utama.
3. Periksa gambar diam: `node skill/video-html/render.js stills video/index.html stills 1 4 7 10`,
   lihat tiap gambar, perbaiki, lalu render video dan jalankan `cek.js`.

## Hukum panggung

1. **Satu panggung per adegan.** Tiap adegan adalah satu elemen `.panggung` setinggi layar
   (1080x1920) dengan latar sendiri. Rangkai semua panggung dengan `Peralihan.rangkai(t, [...])`
   (jangan memanggil `Peralihan.pasang` berulang untuk banyak pasangan).
2. **Setiap panggung WAJIB punya latar hidup DAN properti.** Jangan membuat panggung kosong yang
   hanya berisi lantai polos, kartu judul, dan tokoh berdiri. Panggil `Properti.latar(...)` di
   setiap panggung plus minimal 1 sampai 2 `Properti.buat(...)` yang menjelaskan adegan, lalu
   panggil `.gerak(t)` semuanya di dalam `seek(t)`.
2. **Kontinu di dalam panggung, potong di antaranya.** Berganti kalimat tidak harus berganti
   panggung: bila ruang dan sebab-akibatnya masih sama, tetap di panggung itu dan ubah **aksinya**
   (lampu menyala, jarum naik, tokoh menunjuk benda lain). Pindah panggung hanya saat tempat,
   skala, atau cara menjelaskan berganti. Video 30 detik cukup 4 sampai 6 panggung.
3. **Kamera hanya bergerak di dalam panggung.** Bungkus isi panggung dengan `<div class="dunia">`
   dan beri `transform: scale(1.0 -> 1.25)` perlahan (push-in) atau geser ringan; jangan memberi
   transform pada elemen `.panggung` itu sendiri, karena dipakai oleh peralihan. Pola: tahan
   0,5 detik, satu gerak kamera tiap kalimat, tahan lagi.
4. **Tiap panggung punya minimal 10 benda yang bergerak**, dan tiap benda menjelaskan tempat atau
   kegiatan (bukan hiasan): awan, matahari berputar, burung melintas, lampu berdenyut, jarum meter,
   kipas, bayangan, uap naik, tetes air, daun bergoyang, dan sebagainya. Layar yang diam lebih dari
   1,5 detik terasa kaku.
5. **Tokoh bersendi, bukan gambar utuh.** Pakai `rig.js` (di bawah). Jangan menggambar ulang tokoh
   tiap video.
6. **Palet datar cerah.** Tanpa tekstur, tanpa kontur. Bayangan hanya elips kontak di tanah dan
   `drop-shadow` kertas. Tetapkan 5 sampai 6 warna di awal dan pakai konsisten: contoh
   `#bfdde3 #f6efdd` (langit), `#8dd3c3` (tanah), `#237c80` (teal), `#f4bc52` (emas),
   `#e0714f` (koral), `#fff6e0` (krem kartu). Beri warna latar berbeda tiap panggung agar
   perpindahan terbaca.
7. **Teks seperlunya.** Judul pendek (maksimal 6 kata) dan label diegetik (papan, tombol, kartu
   di dalam dunia). Jangan menyalin seluruh narasi ke layar; kalau penonton harus membaca banyak,
   gambarnya belum menjelaskan.

## Tokoh: `rig.js`

```html
<script src="../skill/video-kartun/rig.js"></script>
```
```js
const rani = Rig.buat($('hostPanggung1'), { baju: '#4a90d9', rambut: '#3a2a24', skala: 1.1, seed: 0 });
rani.el.style.cssText += ';position:absolute;left:260px;top:1010px';   // tempatkan dengan CSS
// di dalam seek(t):
rani.pose(t, { lambai: 1, bicara: 1 });
```
Opsi `Rig.buat`: `kulit, rambut, baju, celana, sepatu, pipi, kacamata (true/false), topi (warna), skala, seed`.
Beri `seed` berbeda tiap tokoh supaya napas dan kedipnya tidak serempak.

Opsi `pose(t, o)` (semuanya opsional, bisa diubah-ubah menurut waktu):

| Opsi | Arti |
|---|---|
| `jalan` 0..1 | kecepatan berjalan (kaki bergantian, badan naik-turun, lengan berayun) |
| `tunjuk` 0..1 | lengan kanan terangkat menunjuk |
| `lambai` 0..1 | lengan kanan melambai |
| `bicara` 0..1 | mulut membuka dan menutup |
| `ekspresi` | `'senang'`, `'cemas'`, `'kaget'` |
| `lompat` | `{u: 0..1, tinggi: px}`: satu kurva untuk badan, kaki, lengan, bayangan |
| `hadap` | `1` atau `-1` (cermin ke kiri) |
| `x`, `y` | geser tambahan dalam piksel (mis. berjalan masuk dari luar layar) |

Tokoh yang diam otomatis **bernapas dan berkedip** (badan dan kepala bergoyang kecil, kedip tiap
3,5 detik). Beri tiap kalimat narasi satu aksi kecil pada tokoh (menunjuk, mengangguk, berjalan)
dengan mengubah opsi menurut waktu, mis. `tunjuk: seg(t, 2.8, 3.2)`.

Variasi tokoh lewat warna baju, rambut, kacamata, dan topi; gunakan tokoh yang sama di banyak
panggung agar penonton mengenalinya. Properti (mobil, jendela aplikasi, server, kalender, surat)
digambar dengan SVG sederhana: bentuk dasar, warna datar, `drop-shadow`, dan satu gerak (berputar,
berdenyut, naik-turun) yang menjelaskan fungsinya.

## Latar & Properti: `properti.js`

```html
<script src="../skill/video-kartun/properti.js"></script>
```
```js
const latar2 = Properti.latar($('bg2'), {
  langit: ['#f3b79c', '#fae0bc'], bukit: ['#e29470', '#ce7c58', '#b76745'], awan: true, matahari: false,
});
const dok2 = Properti.buat('dokumen', $('dok2'), { skala: 0.95 });
// di dalam seek(t):
latar2.gerak(t);
dok2.gerak(t, { progress: seg(t, 6.5, 8.0) });
```
Opsi `Properti.latar(induk, o)`: `langit` (`[atas, bawah]`), `bukit` (`[belakang, tengah, depan]`), `partikel` (warna), `awan` (`true/false`), `matahari` (`true/false`), `kecepatan`. Menghasilkan bukit berlapis paralaks, partikel lembut, awan, dan matahari berputar.

Jenis `Properti.buat(jenis, induk, o)` (semuanya punya bayangan papercut dan fungsi `.gerak(t, o)`):

| Jenis | Isi | Opsi khusus / `gerak` |
|---|---|---|
| `'meja'` | Meja kayu + laptop menyala (letakkan di depan tokoh) | `skala` |
| `'dokumen'` | Kertas surat/berkas + centang hijau memantul | `warna`, `gerak(t, { progress: 0..1 })` |
| `'aplikasi'` | Jendela aplikasi + tombol klik / status error | `judul`, `tombol`, `warna`, `mode: 'ok' \| 'error'` |
| `'chat'` | Balon bicara + teks pendek + 3 titik mengetik | `teks`, `arah: 'kiri' \| 'kanan'`, `warna` |
| `'grafik'` | Kartu 4 batang warna + garis tren naik | `gerak(t, { progress: 0..1 })` |
| `'kalender'` | Kalender meja dengan kotak tanggal berganti | `skala` |
| `'kantor'` | Gedung kantor daerah berbendera & jendela berkilau | `skala` |
| `'lencana'` | Pita stempel miring penekanan | `teks`, `warna`, `gerak(t, { masuk: 0..1 })` |

Tambahan merek, watermark, dan bingkai di `properti.js`:
- `Properti.logo('claude', $('prop'), { skala: 1 })` + `.gerak(t, { masuk: seg(t, a, b) })`: kartu logo papercut ramping (`260×110px`) siap pakai (`claude`, `anthropic`, `opus`, `sonnet`, `codex`, `openai`, `antigravity`, `gemini`, `whatsapp`, `facebook`, `nintendo`, `hermes`, `github`, atau nama merek apa pun).
- `Properti.watermark($('kamera'), '../masukan/logo.jpg', { posisi: 'kanan-atas', opasitas: 0.65 })`: menempelkan logo unggahan sebagai watermark transparan di pojok layar.
- `Properti.bingkai($('kamera'), 'papercut')`: bingkai efek layar penuh (`'papercut'`, `'vignette'`, `'retro'`, `'kilau'`).

**Peringatan tata letak:** Lebar properti `'aplikasi'` adalah `520px`, jadi jangan menaruh dua `'aplikasi'` berdampingan di satu layar (akan bertabrakan). Untuk menampilkan beberapa logo merek/item, WAJIB pakai `Properti.logo(...)` (`260×110px`).

## Jebakan yang sering terjadi

- **Tokoh digambar ulang sebagai gambar utuh** sehingga tidak punya sendi dan tidak bisa bergerak:
  pakai `Rig.buat`.
- **Transform CSS pada sendi** (`transform-origin` pada SVG relatif ke kotak pembatasnya dan ikut
  bergeser). `rig.js` menulis transform sendiri; jangan menimpanya dengan CSS `transform` pada
  bagian tubuh tokoh. Menempatkan elemen pembungkusnya dengan `left/top` boleh.
- **Dunia sebagai peta raksasa yang dijelajahi kamera**: separuh layar kosong dan semuanya
  tampak kecil. Pecah menjadi panggung seukuran layar.
- **Animasi opacity tak berujung dua kali pada elemen yang sama** saling menimpa. Hitung dari `t`.
- **Panggung statis**: bila `cek.js` melaporkan bagian kosong atau Anda melihat gambar diam yang
  sama di beberapa detik berurutan, tambahkan aksi (awan, lampu, tokoh bergerak) di panggung itu.
