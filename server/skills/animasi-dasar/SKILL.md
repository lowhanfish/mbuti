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

## Hukum gerak tambahan (standar kualitas film promo)

Diadaptasi dari skill `motionmaxxing` oleh Tejashmakwana (https://github.com/Tejashmakwana/motionmaxxing,
lisensi Apache-2.0), disingkat dan disesuaikan untuk video pendek di sini.

**Hukum**
1. **Tiap adegan membeli satu keyakinan.** Tulis di komentar: "Adegan ini membuat penonton
   percaya ___". Bila tidak bisa menulisnya, adegan itu dipotong.
2. **Tunjukkan dulu, baru katakan.** Klaim dalam teks diikuti gambar yang memperagakannya (satu
   kasus nyata), bukan hanya keterangan.
3. **Adegan saling menyerahkan.** Bingkai terakhir adegan N dan bingkai pertama adegan N+1
   berkaitan (benda yang sama, warna yang sama, pose yang sama).
4. **Potong saat bergerak, jangan saat diam.** Adegan baru mulai sambil bergerak. Video berakhir
   dalam gerak atau dalam diam yang disengaja, bukan fade hitam bawaan.
5. **Mendarat melambat, pergi mempercepat.** Masuk: sebagian besar jarak ditempuh di awal lalu
   ekor panjang yang halus. Keluar: ease-in lalu hilang atau mengecil. Gerak rata-rata sekitar
   0,33 detik.
6. **Hampir tidak ada yang sekadar memudar.** Benda datang dengan bergerak, dipotong, atau
   tersingkap. Fade hanya untuk satu benda tunggal atau suasana tenang.
7. **Tiba dari ukuran lebih besar.** Judul atau logo masuk dari skala sekitar 1,3 sampai 3 lalu
   turun ke ukurannya; jangan tumbuh dari nol. Pakai skala besar sekali saja per adegan.
8. **Tidak ada frame mati.** Frame yang ditahan tetap menyimpan satu hal yang hidup (napas,
   geser pelan, kedip). Jeda yang disengaja 0,6 sampai 1,5 detik sebelum inti boleh, dengan
   alasan.
9. **Satu sistem per video.** Satu jenis blur, satu ritme gerak, satu huruf, satu warna aksen
   dengan satu arti.
10. **Satu titik fokus per bingkai** (paling banyak tiga), di dalam dunia yang utuh: latar,
    cahaya, kedalaman. Penekanan dihemat: paling banyak seperempat adegan adalah "intinya".
11. **Kata bergerak dengan ritme ucapan.** Kata utuh tiap 2 sampai 12 bingkai pada 30 fps; jangan
    mengetik huruf demi huruf kecuali pada kolom isian produk.
12. **Akhiri sekali, lebih tenang dari awalnya.** Penutup pendek, tidak lebih dari 1,4 detik.

**Jangan dibuat (hapus elemennya, jangan dibela)**
- **Hiasan halaman:** nama video di sudut, penghitung ("02 / 06"), kode waktu, bilah kemajuan,
  tanda siku, label adegan.
- **Tata letak slide:** blok judul rata kiri yang ditahan, judul kecil di atas judul besar,
  "judul lalu isi", "teks kiri, gambar kanan".
- **Antarmuka web generik:** kartu bulat dengan titik status dan "label . nilai", skeleton, abu-abu
  seng; nama dan angka karangan yang ditampilkan seolah nyata.
- **Asosiasi pertama dari namanya** (bintang untuk nama berbau bintang, roket untuk "peluncuran").
- **Statistik karangan dan dinding angka.** Jangan menampilkan angka yang tidak ada sumbernya.
- **Teks slogan:** tiga kalimat satu kata, "Bukan sekadar X. Ini Y.", "Buka", "Kenalkan".
- **Latar datar polos per adegan tanpa isi**, atau kartu kecil di ruang kosong.
- **Benda yang dipasang tetap** di koordinat sama selama tiga adegan atau lebih.
- **Penutup gaya situs web:** logo + slogan + tombol + alamat yang ditahan lebih dari 1,4 detik.
- **Film yang tidak dilihat.** Jangan menyatakan selesai tanpa melihat gambar dari video akhir
  (render 15 detik layar hitam pernah dinyatakan "bersih").
