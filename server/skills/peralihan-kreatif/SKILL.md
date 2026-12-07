---
name: peralihan-kreatif
description: Pustaka peralihan antar adegan (iris, sobek, lipat, sapuan kertas, whip, zoom, blinds, kilat, dan lainnya) beserta aturan memilihnya agar tiap peralihan berbeda dan bermakna. Baca dan pakai bersama video-html saat video punya lebih dari dua adegan.
---

# Peralihan kreatif

Peralihan yang baik menjawab "kenapa yang ini, di sini?". Skill ini memberi **efek siap pakai**
(`peralihan.js`, fungsi murni dari waktu, cocok dengan `seek(t)`) dan **aturan memilih**.

Ide peralihan naratif diadaptasi dari saas-motion-kit oleh tugrawork-creator (lisensi MIT); resep
kodenya ditulis ulang untuk video-html.

## Cara pakai

```html
<script src="../skill/peralihan-kreatif/peralihan.js"></script>
```
Tiap adegan adalah satu elemen setinggi layar (`position:absolute; inset:0`). Di dalam `seek(t)`,
pakai **`Peralihan.rangkai(t, daftar)`** sebagai cara utama (contoh 5 panggung untuk 30 detik):

```js
Peralihan.rangkai(t, [
  { el: $('p1'), sampai: 6 },
  { el: $('p2'), sampai: 12, efek: 'iris', durasi: 0.7, opsi: { x: 540, y: 960 } },
  { el: $('p3'), sampai: 18, efek: 'sobek', durasi: 0.7 },
  { el: $('p4'), sampai: 24, efek: 'lipat', durasi: 0.7 },
  { el: $('p5'), sampai: 30, efek: 'sapuan', durasi: 0.8 },
]);
```
Setiap objek punya `el` (elemen panggung), `sampai` (detik berakhirnya panggung itu), serta untuk
panggung ke-2 dan seterusnya: `efek`, `durasi` (bawaan `0.7` detik), dan `opsi` opsional.
**Jangan** mengatur `display` adegan di tempat lain, dan **JANGAN** memanggil `Peralihan.pasang(...)`
berkali-kali untuk banyak pasangan adegan di dalam `seek(t)` karena panggilan berikutnya akan
menimpa tampilan panggung sebelumnya (untuk 3 adegan atau lebih, WAJIB pakai `Peralihan.rangkai`).
`Peralihan.pasang` hanya untuk satu pasangan adegan tunggal. Daftar nama: `Peralihan.nama`.

| Nama | Kesan | Opsi | Dipakai untuk |
|---|---|---|---|
| `potong` | tegas, tenang | | adegan yang bersambung; peralihan paling jujur |
| `geser` | rapi, ringan | `jarak`, `vertikal` | pindah tempat dalam dunia yang sama (96 px, keluar 0,28 dtk, masuk 0,42 dtk) |
| `dorong` | berurutan | `arah:'kiri'` | langkah demi langkah (rencana, bangun, rilis) |
| `whip` | cepat, energik | | dua hal bersamaan, "sementara itu" |
| `iris` | fokus | `x`, `y` | menyelami satu detail; titiknya = penyebab adegan berikutnya |
| `sobek` | kertas, hangat | | menutup satu bab, membuka bab baru |
| `blinds` | tertata | `jumlah` | daftar, topik berganti, montase fitur |
| `sapuan` | ramai, ceria | `warna` | judul besar, awal atau akhir bab, gaya papercut |
| `lipat` | seperti halaman | | menutup draf, membuka hasil; ramah dan analog |
| `zoom` | masuk lebih dalam | | dari gambaran umum ke inti produk |
| `kilat` | kejutan | | penekanan, "tunggu... ini dia" |

## Aturan memilih (wajib)

1. **Tidak ada peralihan yang sama dua kali berturut-turut**, dan pakai minimal tiga jenis berbeda
   dalam satu video. Sisanya `potong`: peralihan ramai di setiap adegan melelahkan.
2. **Tiap peralihan harus punya alasan.** Tulis satu baris alasannya di komentar kode
   ("iris dari tombol karena tombol itu yang diklik"). Bila tidak ada alasan, pakai `potong`.
3. **Satu kejutan tiap sekitar 15 detik** (`kilat`, `whip`, atau `sapuan`), bukan di setiap adegan.
4. **Potong saat bergerak, jangan saat diam.** Adegan baru sebaiknya sudah bergerak ketika tiba
   (tokoh berjalan, awan bergeser), dan adegan lama masih bergerak ketika pergi.
5. **Durasi:** 0,5 sampai 0,9 detik untuk efek besar (`iris`, `sobek`, `sapuan`, `lipat`), 0,3
   sampai 0,5 detik untuk `geser` dan `whip`. Jangan lebih dari 1 detik.
6. **Selesaikan penuh.** Pada `q = 1` adegan baru harus tampak utuh; lembar peralihan tidak boleh
   tertinggal menutup layar. Periksa dengan `node skill/video-html/cek.js hasil/final.mp4`.

## Ide peralihan naratif (menyambung makna, bukan hanya gerak)

Gunakan bersama efek di atas bila adegan mendukungnya:

- **Cocokkan bentuk:** titik peringatan merah di adegan A menjadi cincin status hijau di adegan B
  (masalah menjadi jawaban). Letakkan elemen yang sama di posisi sama di kedua adegan.
- **Bawa benda:** satu benda (surat, kartu, berkas) berjalan dari adegan A dan menjadi bagian dari
  adegan B; penonton mengikuti bendanya sehingga pergantian terasa wajar.
- **Bawa kata:** satu kata di judul A menjadi judul panel di adegan B.
- **Cocokkan warna:** warna elemen di A menjadi warna latar B.
- **Tahan sebentar sebelum kejutan:** bekukan satu frame 0,3 sampai 0,5 detik, lalu `kilat` ke
  jawaban.
- **Garis ke cakrawala:** garis grafik di A menjadi garis cakrawala pemandangan tenang di B
  (dari angka ke makna).
- **Percepat lalu lambatkan:** lintasi waktu cepat ("dari rencana sampai rilis"), lalu melambat
  tepat di hasilnya.
