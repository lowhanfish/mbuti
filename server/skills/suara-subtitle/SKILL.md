---
name: suara-subtitle
description: Memecah suara narasi menjadi stempel waktu per kata (Whisper), menampilkan subtitle kata menyala, dan mencampur backsound ceria serta efek suara (SFX) dengan FFmpeg. Lintas gaya: pakai bersama video-html untuk video bernarasi.
---

# Suara, Subtitle Kata Menyala, Backsound & SFX

Skill ini lintas gaya: bisa dipakai bersama gaya papercut (`video-kartun`), retro, 3D, maupun motion graphic.

## Langkah kerja saat ada suara narasi (`masukan/*.mp3` atau `.wav`)

1. **Pasang Whisper sekali saja** (bila `tools/whisper-venv` belum ada):
   ```bash
   bash skill/suara-subtitle/setup.sh
   ```
2. **Transkrip & ukur waktu per kata**:
   ```bash
   tools/whisper-venv/bin/python skill/suara-subtitle/transkrip.py masukan/narasi.mp3 video/transkrip.json
   ```
   Perintah ini menghasilkan `video/transkrip.json` dan `video/transkrip.js` (`window.TRANSKRIP`), lalu mencetak durasi tepat, jadwal kalimat `[mulai-selesai] teks`, serta **Saran pembagian panggung**. Gunakan keluaran itu langsung untuk menentukan `window.TOTAL = window.TRANSKRIP.durasi`, jumlah panggung, batas waktu `Peralihan.rangkai`, dan detik kemunculan logo/item. **JANGAN** memanggil `read video/transkrip.json` (berkas terlalu panjang; cukup muat `transkrip.js` lewat `<script>`).
3. **Pasang subtitle kata menyala di `video/index.html`**:
   ```html
   <script src="transkrip.js"></script>
   <script src="../skill/suara-subtitle/subtitle.js"></script>
   ```
   ```js
   const sub = Subtitle.buat($('kamera'), (window.TRANSKRIP || {}).kata || [], { y: 1520, maksKata: 5 });
   // di dalam seek(t):
   sub.tampil(t);
   ```
   Pastikan elemen adegan/tokoh tidak menutupi area `y: 1480..1760` agar subtitle terbaca jelas.
4. **Campur backsound + SFX dengan narasi** (`audio.py`):
   Pilihan `backsound`: `'ceria'`, `'santai'`, `'retro'`, `'korporat'`, `'tidak'`.
   Pilihan `sfx` `jenis`: `'whoosh'`, `'swoosh'`, `'pop'`, `'ding'`, `'klik'`, `'boing'`, `'kilat'`, `'kertas'`.
   Cara paling ringkas (SFX otomatis mengikuti jeda kalimat di `transkrip.json`):
   ```bash
   python3 skill/suara-subtitle/audio.py --narasi masukan/narasi.mp3 --output video/audio-mix.m4a --transkrip video/transkrip.json --backsound ceria
   ```
   Atau tulis `video/audio.json` dengan daftar `sfx` khusus lalu jalankan `python3 skill/suara-subtitle/audio.py video/audio.json`:
   ```json
   {
     "narasi": "masukan/narasi.mp3",
     "transkrip": "video/transkrip.json",
     "backsound": "ceria",
     "volume_backsound": 0.14,
     "sfx": [
       {"t": 5.8, "jenis": "whoosh", "volume": 0.45},
       {"t": 12.4, "jenis": "pop", "volume": 0.5}
     ],
     "keluaran": "video/audio-mix.m4a"
   }
   ```
5. **Render video dengan audio campuran**:
   - Video singkat: `node skill/video-html/render.js video video/index.html hasil/final.mp4 video/audio-mix.m4a`
   - Video panjang (> 45 detik): render per segmen lalu gabung bersama `video/audio-mix.m4a` (lihat `skill/video-html/SKILL.md`).
