---
name: animasi-dasar
description: 12 prinsip animasi dan panduan durasi serta easing agar gerak terasa hidup. Baca bersama video-html atau skill video lain saat merancang gerak, peralihan, dan penekanan, terutama bila hasilnya terasa kaku.
---

# Prinsip animasi untuk video

Diadaptasi dari skill `animation-basics` milik VideoZero (https://github.com/VideoZero/skills,
lisensi Apache-2.0), disesuaikan dengan cara kerja video HTML di sini: semua gerak dihitung dari
`seek(t)`, bukan CSS animation.

## 12 prinsip, dan cara menerapkannya

1. **Squash and stretch (memipih dan memanjang)**: bagian yang bergerak cepat memanjang, saat
   menumbuk memipih. Jaga luasnya: bila lebar membesar, tinggi mengecil (`scale(1.15, 0.85)`).
2. **Anticipation (aba-aba)**: sebelum melompat, tokoh merunduk dulu sebentar; sebelum kartu
   meluncur, ia mundur sedikit. Gabungkan dengan squash.
3. **Staging (penataan)**: satu aksi utama pada satu waktu. Beri jeda agar penonton sempat
   mencerna. Teks harus tampak cukup lama untuk dibaca (sampai 3 kali waktu membacanya lantang).
4. **Pose to pose**: tentukan pose kunci (awal, akhir, beberapa tahan), lalu biarkan easing
   mengisi di antaranya. Untuk gerak organik (konfeti, debu, air) pakai gerak bebas berbasis
   `Math.sin` atau acak tetap per partikel.
5. **Follow through dan overlap**: badan memimpin, anggota mengikuti dengan tunda. Lengan
   melambai terlambat sedikit dari bahu; antena berayun setelah kepala berhenti. Beri easing
   berbeda untuk yang memimpin dan yang mengikuti.
6. **Slow in, slow out**: gerak mulai dan berhenti dengan lembut (easing). Pengecualian:
   tabrakan, di mana hanya gerak menjauh yang dilembutkan.
7. **Arc (busur)**: pindah tempat lewat lengkung, bukan garis lurus, terutama bila ada gravitasi
   (lompatan: `y = -4h·u·(1-u)`).
8. **Secondary action (aksi pendukung)**: latar berdenyut, bintang berkedip, atau awan bergeser
   sementara tokoh utama beraksi.
9. **Timing**: durasi dan jarak menentukan bobot dan suasana. Benda berat lambat mulai dan
   berhenti; yang ringan cepat. Tahan pose penting cukup lama agar terbaca.
10. **Exaggeration (melebih-lebihkan)**: bukan makin cacat, tetapi makin meyakinkan. Gerak cepat
    perlu dilebihkan agar terlihat sama sekali.
11. **Solid drawing**: hindari garis sejajar yang kaku; miringkan sedikit dan variasikan bentuk.
    Kecuali grafik data.
12. **Appeal (daya tarik)**: sederhana. Jangan terlalu banyak detail; kejelasan mengalahkan
    kerumitan.

## Panduan durasi dan easing

| Peran | Easing | Durasi |
|---|---|---|
| Masuk (elemen muncul) | ease-out (melambat di akhir) | 0,3 sampai 0,5 detik |
| Keluar (elemen pergi) | ease-in (mempercepat) | 0,2 sampai 0,3 detik |
| Berubah di tempat (pindah, ubah ukuran atau warna) | ease-in-out | 0,3 sampai 0,8 detik |
| Penekanan (denyut, muncul memantul) | ease-out dengan overshoot (`back`) | 0,2 sampai 0,3 detik |
| Jeda antar anggota satu kelompok | tunda | 40 sampai 80 ms per kata, 100 sampai 150 ms per elemen |

- Jangan menganimasikan transparansi saja untuk masuk: gabungkan dengan gerak (naik, membesar,
  atau tersingkap oleh topeng). Tidak ada gerak masuk yang lebih lama dari sekitar 0,8 detik.
- Mengganti ikon atau gambar paling halus dilakukan di titik tengah gerak cepat (50 persen
  easing ease-in-out), saat perubahan paling tak terlihat.
- Untuk gerak melengkung, interpolasi sepanjang busur, bukan lurus.

## Daftar periksa sebelum render

- Tiap adegan punya satu fokus gerak, dan ada tahan yang cukup agar teks terbaca.
- Tokoh yang diam tetap "bernapas" (gerak kecil), berkedip, dan anggota badannya tidak bergerak
  serempak.
- Tiap peralihan beraba-aba, bergerak melengkung atau memantul, dan selesai penuh sebelum
  adegan berikutnya mulai.
- Ada aksi pendukung di latar selama aksi utama.
