---
name: video-html
description: Mesin dasar video vertikal 9:16 dari kode HTML/CSS/SVG (perender Chromium+FFmpeg, cek layar kosong, render per segmen, dan gabung audio). Lintas gaya: pilih skill gaya yang cocok (misalnya video-kartun untuk papercut/kartun, atau gaya retro/3D sesuai permintaan) dan suara-subtitle bila bernarasi.
---

# Video dari HTML (mesin lintas gaya, mirip Remotion)

Satu halaman HTML berisi seluruh video. Halaman itu menyediakan dua hal, dan hanya itu yang dibutuhkan perender:

- `window.TOTAL` = durasi video dalam detik.
- `window.seek(t)` = menata SELURUH tampilan untuk detik ke-`t`. Fungsi ini murni: hasilnya hanya bergantung pada `t`, bukan pada jam nyata, `setTimeout`, atau CSS animation yang berjalan sendiri. Dengan begitu tiap frame bisa dipotret dengan tepat.

Skill ini **netral terhadap gaya visual**: pilih skill gaya sesuai permintaan tugas (misalnya `skill/video-kartun/SKILL.md` untuk gaya papercut/kartun datar, atau gaya lain bila diminta retro/3D/motion graphic). Jika ada suara narasi atau butuh backsound/SFX/subtitle kata menyala, baca juga `skill/suara-subtitle/SKILL.md`.

## Langkah kerja

Baca berkas skill dengan tindakan `read` (jangan memakai `run python3`).

1. **Pasang alat sekali saja** (hanya bila folder `tools/` belum ada): `bash skill/video-html/setup.sh`. Perintah ini memasang Playwright, Chromium, dan FFmpeg ke folder `tools/` dan butuh beberapa menit.
2. **Bila ada suara atau butuh subtitle/backsound/SFX**: ikuti `skill/suara-subtitle/SKILL.md` dulu untuk mentranskrip stempel waktu per kata (`video/transkrip.js`) dan menyiapkan audio campuran (`video/audio-mix.m4a`).
3. **Pilih gaya & mulai halaman `video/index.html`**:
   - **Gaya papercut / kartun bertokoh**: baca `skill/video-kartun/SKILL.md` dan `skill/peralihan-kreatif/SKILL.md`, lalu salin `skill/video-kartun/contoh-panggung.html` ke `video/index.html` dan **langsung ubah isinya** sesuai tugas (pertahankan `rig.js`, `properti.js`, `peralihan.js`, `window.TOTAL`, dan `window.seek`; untuk ≥3 adegan pakai `Peralihan.rangkai(t, [...])`, dan setiap panggung wajib punya `Properti.latar` serta 1–2 properti/logo).
   - **Gaya lain (retro, 3D, tipografi/motion graphic tanpa tokoh)**: ikuti skill gaya yang tersedia atau mulai dari `skill/video-html/contoh-adegan.html` + `skill/peralihan-kreatif/peralihan.js`, dengan tetap menjaga `window.TOTAL`, `window.seek(t)`, dan ukuran 1080×1920.
   - **JANGAN** mengarang nama berkas skrip yang tidak ada (seperti `engine.js`).

### Daftar Periksa Sebelum Render (`video/index.html`)
1. **Narasi & subtitle:** bila ada narasi, sudah menjalankan `transkrip.py`, mengaktifkan `<script src="transkrip.js">` + `subtitle.js` + `Subtitle.buat(...)`, dan menyinkronkan batas waktu `Peralihan.rangkai` mengikuti **Saran pembagian panggung** dari transkrip (6–8 panggung untuk 80–90 detik).
2. **Logo merek/item:** bila diminta menampilkan logo item yang disebut, pakai `Properti.logo(...)` tepat di panggung saat merek itu disebut (jangan menumpuk dua `'aplikasi'` 520px).
3. **Backsound & SFX:** bila diminta backsound ceria atau efek suara transisi, jalankan `audio.py` dengan `--transkrip video/transkrip.json` (atau daftar `sfx`) lalu pakai `video/audio-mix.m4a`.
4. **Watermark & bingkai:** bila diminta watermark dan frame efek, pakai `Properti.watermark(..., { opasitas: 0.65 })` dan `Properti.bingkai(...)`.
5. **Penutup:** pastikan layar akhir menampilkan teks/URL penutup yang diminta dan tidak bertabrakan dengan subtitle (`y: 1520`).

4. **Periksa dengan gambar diam dulu** (cepat): `node skill/video-html/render.js stills video/index.html stills 1 15 35 60`. Selalu kerjakan dan render `video/index.html` (jangan merender berkas `index.html` lain di luar `video/`). Lalu lihat tiap gambar `stills/t*.jpg` dengan tindakan `lihat`.
5. **Render video**:
   - Video singkat (≤ 45 detik): `node skill/video-html/render.js video video/index.html hasil/final.mp4 [video/audio-mix.m4a]`
   - Video panjang (> 45 detik, mis. 80–90 detik): boleh langsung mode `video`, atau pecah per segmen lalu gabung agar lebih aman dan mudah ditambal per bagian:
     ```bash
     node skill/video-html/render.js segmen video/index.html bagian/s1.mp4 0 30
     node skill/video-html/render.js segmen video/index.html bagian/s2.mp4 30 60
     node skill/video-html/render.js segmen video/index.html bagian/s3.mp4 60 87
     node skill/video-html/render.js gabung hasil/final.mp4 video/audio-mix.m4a bagian/s1.mp4 bagian/s2.mp4 bagian/s3.mp4
     ```
6. **Periksa hasil akhir (WAJIB sebelum selesai)**: `node skill/video-html/cek.js hasil/final.mp4`.
   Skrip ini mengambil 10 cuplikan tersebar merata dari MP4 dan menandai yang KOSONG (hampir satu warna). Bila ada yang KOSONG: lihat cuplikannya (`stills/cek-<detik>.jpg`), perbaiki `video/index.html` dengan `ganti`, render ulang (atau render ulang segmen yang rusak saja lalu `gabung`), dan cek lagi sampai LOLOS. Sesudah LOLOS, WAJIB memanggil tindakan `lihat` pada 3 berkas `stills/cek-*.jpg` dari awal, tengah, DAN akhir video sebelum `done`. Jangan lupa memeriksa bahwa audio campuran benar-benar ada bila video diminta bersuara.

Ukuran halaman tetap 1080x1920 (vertikal).

Baca juga sebelum menata gerak dan peralihan (agar tidak kaku):
- `skill/animasi-dasar/SKILL.md`: 12 prinsip animasi, durasi, easing, hukum gerak, dan daftar larangan.
- `skill/peralihan-kreatif/SKILL.md`: pustaka peralihan antar adegan (`Peralihan.rangkai`) dan aturan memilihnya.
- `skill/suara-subtitle/SKILL.md`: transkrip Whisper per kata, subtitle kata menyala, backsound & SFX.
- `skill/video-kartun/SKILL.md`: khusus gaya papercut / kartun bersendi (`rig.js`, `properti.js`).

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
