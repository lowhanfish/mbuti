---
name: video-html
description: Membuat video pendek bergaya potongan kertas (papercut) atau motion graphic dari kode HTML/CSS/SVG, lalu merendernya ke MP4 dengan Chromium dan FFmpeg. Pakai untuk Reels, status WhatsApp, atau video penjelasan; karakter dan efek digambar dengan kode, tanpa model gambar.
---

# Video dari HTML (open source, mirip Remotion)

Satu halaman HTML berisi seluruh video. Halaman itu menyediakan dua hal, dan hanya itu yang dibutuhkan perender:

- `window.TOTAL` = durasi video dalam detik.
- `window.seek(t)` = menata SELURUH tampilan untuk detik ke-`t`. Fungsi ini murni: hasilnya hanya bergantung pada `t`, bukan pada jam nyata, `setTimeout`, atau CSS animation yang berjalan sendiri. Dengan begitu tiap frame bisa dipotret dengan tepat.

## Langkah kerja

Baca berkas skill dengan tindakan `read` (jangan memakai `run python3`).

1. **Pasang alat sekali saja** (hanya bila folder `tools/` belum ada): `bash skill/video-html/setup.sh`. Perintah ini memasang Playwright, Chromium, dan FFmpeg ke folder `tools/` dan butuh beberapa menit.
2. **Mulai dari contoh**: untuk video bertokoh atau kartun (kasus biasa) WAJIB baca `skill/video-kartun/SKILL.md` dan `skill/peralihan-kreatif/SKILL.md`, lalu salin `skill/video-kartun/contoh-panggung.html` ke `video/index.html` dan **langsung ubah isinya** sesuai permintaan tugas sebelum merender (jangan membuang langkah merender contoh mentah). Pertahankan `<script src="../skill/video-kartun/rig.js">`, `<script src="../skill/video-kartun/properti.js">`, `<script src="../skill/peralihan-kreatif/peralihan.js">`, `window.TOTAL`, dan `window.seek`; **JANGAN** mengarang nama skrip (seperti `engine.js`) dan **JANGAN** menggambar tokoh sendiri dari kotak. Untuk 3 adegan atau lebih, WAJIB pakai `Peralihan.rangkai(t, [...])`, dan setiap panggung wajib punya `Properti.latar(...)` serta minimal 1–2 `Properti.buat(...)`. Bila tanpa tokoh, boleh dari `skill/video-html/contoh-adegan.html` (karakter kertas berlapis, latar paralaks, kartu memantul).
3. **Periksa dengan gambar diam dulu** (cepat): `node skill/video-html/render.js stills video/index.html stills 1 4 7 10`. Selalu kerjakan dan render `video/index.html` (jangan merender berkas `index.html` lain di luar `video/`). Lalu lihat tiap gambar `stills/t*.jpg` dengan tindakan `lihat`. Perbaiki sampai karakter, teks, dan tata letaknya benar.
4. **Render video**: `node skill/video-html/render.js video video/index.html hasil/final.mp4` (tambahkan berkas suara di akhir bila ada, mis. `masukan/suara.mp3`). Merender 30 detik memakan beberapa menit.
5. **Periksa hasil akhir (WAJIB sebelum selesai)**: `node skill/video-html/cek.js hasil/final.mp4`.
   Skrip ini mengambil 10 cuplikan tersebar merata dari MP4 dan menandai yang KOSONG (hampir satu
   warna, biasanya lembar peralihan yang tidak bergeser keluar atau adegan yang belum tampil).
   Bila ada yang KOSONG: lihat cuplikannya (`stills/cek-<detik>.jpg`), perbaiki `video/index.html`,
   render ulang, dan periksa lagi sampai LOLOS. Sesudah LOLOS, WAJIB memanggil tindakan `lihat` pada
   3 berkas `stills/cek-*.jpg` dari awal, tengah, DAN akhir video sebelum `done` agar semua adegan
   benar-benar diperiksa (program menolak `done` jika belum ada gambar yang dilihat setelah render
   terakhir). Perbaiki dengan tindakan `ganti` (tambal bagian yang rusak saja), jangan menulis ulang
   seluruh halaman. Jangan menyatakan selesai sebelum `cek.js` LOLOS. Program juga memeriksa hal yang
   sama dan akan menolak video yang kosong. `cek.js` juga memberi LAPORAN GERAK: bagian video yang
   nyaris diam lebih dari 1,5 detik. Ini hanya laporan (tidak menggagalkan); bila diam itu tidak
   disengaja, beri gerak lalu render ulang.

Ukuran halaman tetap 1080x1920 (vertikal). Durasi 30 detik berarti `TOTAL = 30`.

Baca juga sebelum menata gerak dan peralihan (agar tidak kaku):
- `skill/animasi-dasar/SKILL.md`: 12 prinsip animasi, durasi, easing, hukum gerak, dan daftar larangan.
- `skill/video-kartun/SKILL.md`: tokoh bersendi yang bergerak (`rig.js`), satu panggung per adegan,
  dan latar hidup. Pakai bila videonya bertokoh atau bergaya kartun.
- `skill/peralihan-kreatif/SKILL.md`: pustaka peralihan antar adegan (`peralihan.js`) dan aturan
  memilihnya. Pakai bila ada lebih dari dua adegan.

## Resep gaya papercut

- **Kertas**: bentuk bersudut membulat, warna datar cerah, `filter: drop-shadow(0 10px 0 rgba(0,0,0,.16))` ditambah bayangan lembut. Miringkan sedikit (-4° sampai 4°) agar terkesan ditempel tangan.
- **Karakter**: gambar dengan SVG inline dari bentuk dasar berlapis (kepala lingkaran, badan bentuk lengkung, lengan dan kaki persegi bundar). Beri pipi merah muda, mata besar dengan kilau putih, mulut melengkung. Tiap anggota tubuh dibuat `<g>` atau elemen sendiri dengan `transform-origin` di sendi supaya bisa digerakkan: lambaian, anggukan, kedipan (skala-Y mata), berjalan (ayunan kaki).
- **Latar berlapis**: 3 sampai 4 lapisan bukit atau gedung dengan kecepatan geser berbeda (paralaks), awan yang melintas pelan, titik atau segi enam samar.
- **Gerak**: pakai fungsi easing (`ease`, `back` memantul) pada `seg(t, mulai, selesai)`; jangan gerak linear. Beri napas pada tokoh yang diam (`Math.sin(t*3)*8`).
- **Peralihan kreatif** (ganti tiap adegan, jangan pakai yang sama berturut-turut): sapuan lembar kertas warna-warni, kertas dirobek (clip-path zigzag), kartu menutup seperti halaman buku, lingkaran membesar (clip-path circle), tokoh melompat keluar lalu tokoh baru masuk.
- **Teks**: huruf besar tebal (Fredoka, 60 sampai 90 px), maksimal dua baris per kartu, kontras tinggi. Beri stempel atau tanda seru yang muncul memantul untuk penekanan.
- **Aset gambar** yang diunggah (mis. maskot dalam `masukan/`) boleh dipakai berulang dengan `<img>`. Layani lewat jalur relatif dari folder kerja (mis. `masukan/maskot.png`).

## Penting

- Selalu kerjakan dan render `video/index.html`; jangan merender berkas `index.html` lain di luar folder `video/`.
- Jangan memakai `animation` CSS atau `transition` CSS untuk gerak utama; semuanya harus lewat `seek(t)`.
- Font dari internet boleh (Google Fonts) karena perender menunggu `document.fonts.ready`.
- Bila suara diunggah, atur waktu adegan mengikuti durasi dan jeda suaranya. Tanpa suara, buat video tanpa audio.
- Hapus draf lama dari `hasil/`; sisakan satu berkas akhir `final.mp4`.
- Peralihan harus selesai: lembar yang menyapu masuk HARUS bergeser keluar lagi (atau adegan baru
  tampil di atasnya) sebelum adegan berikutnya mulai. Jangan biarkan lembar peralihan menutup layar.
