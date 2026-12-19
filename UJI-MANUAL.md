# Daftar uji manual

Disusun 13 Desember 2026, untuk dikerjakan sekaligus. Tandai `[x]` bila sesuai harapan; bila tidak, tulis di bawah
butirnya apa yang terjadi. Rincian rancangan ada di `PLANNING.md` (bagian 0.23l dan 0.24).

## Persiapan

- [ ] Nyalakan ulang semuanya dengan kode terbaru: matikan proses lama, lalu `./jalankan.sh --wa` (API, tiga worker,
      penjadwal, frontend, dan gateway WhatsApp).
- [ ] Masuk sebagai `lowhanfish`. Akun `kikensbatara` tidak dipakai.
- [ ] Akun itu masih berisi role Evin, Guniatin, dan alur "Surat Undangan Rapat Dinas" dari uji sebelumnya. A1
      memakai alur itu; untuk menguji usul role baru, minta pekerjaan jenis lain (mis. caption kegiatan).

## Daftar uji yang perlu Anda kerjakan (19 Desember)

**Hasil uji otomatis 19 Desember (nomor 1 dan 2 tidak perlu Anda ulangi):** B6: putaran kedua langsung berjalan tanpa
meminta izin, lalu saya batalkan sebelum menyimpan, jadi isian putaran kedua sampai selesai tidak diuji. B7: arahan
diubah, izin diminta lagi. Tidak ada kiriman baru ke e-Kinerja hari itu. Tugas rutinnya dijeda, dengan arahan jam
08.00 sampai 09.30. Putaran pertama berhenti bertanya tautan bukti dukung dan tidak mengarang.

Urut dari yang paling penting. Centang di bagian asalnya sesudah selesai.

1. **B6, izin sekali.** Tugas rutin "Isian kegiatan e-Kinerja (UJI COBA)" sudah dibuat (dijeda). Nyalakan
   `./jalankan.sh --wa`, buka Tugas → Tugas rutin, tekan *Jalankan sekarang*. Balas `ya` saat diminta izin. Tunggu
   selesai, lalu tekan *Jalankan sekarang* sekali lagi. **Lulus** bila putaran kedua tidak meminta izin masuk lagi.
   (Sudah ada satu putaran dari uji otomatis yang menunggu izin; boleh dijawab `ya` sebagai putaran pertama.)
2. **B7, isi pekerjaan diubah.** Ubah arahan tugas rutin itu (mis. jamnya), *Jalankan sekarang*. **Lulus** bila izin
   diminta lagi. Sesudahnya jeda atau hapus tugas rutinnya.
3. **Balasan bebas WhatsApp** (kalau muncul pertanyaan pilihan): balas dengan kalimat, bukan angka. **Lulus** bila
   dipahami.
4. **D2.** Periksa e-Kinerja: isian (UJI COBA) ganda atau keliru (termasuk tautan bukti dari kegiatan lain, 15
   Desember), lalu rapikan.
5. **Skill unggahan:** Role → pilih role → tab *Skill* → unggah berkas `.md` berisi cara kerja singkat, baca, lalu
   *Setujui*. Beri role tugas yang sesuai. **Lulus** bila hasilnya mengikuti isi skill. Coba juga berkas berisi
   `password: contoh123`; harus ditolak.
6. **Skill organisasi:** menu *Skill* → isi alamat aplikasi (sama dengan di Brankas) → unggah `.md` → *Setujui*. Beri
   tugas aplikasi pada role yang punya akun itu. **Lulus** bila caranya diikuti, tanpa mengunggah ke role.
7. **Skill lewat manajer dan WhatsApp:** di halaman Manajer tekan *Skill .md*; lalu kirim berkas `.md` lain ke nomor
   WhatsApp MBUTI (`./jalankan.sh --wa`). **Lulus** bila role yang diusulkan masuk akal dan *ya* memasangnya.
8. **D4 dan D5** (boleh menyusul): surat atau spreadsheet dari berkas asli; pencarian internet.
9. **Gabung role:** buat dua role percobaan, lalu di Manajer tulis "gabungkan <yang dilebur> ke <penerima>". Baca daftar
   yang akan pindah, *Setujui*. **Lulus** bila satu role hilang dan cara kerjanya ada pada penerima. Jangan memakai
   role yang masih dibutuhkan: penggabungan tidak bisa dibatalkan.
10. **Role bebas:** halaman role → tab *Instruksi* → *Persetujuan* → *Bebas*, simpan. Beri tugas yang biasanya meminta
    "Boleh lanjut ke ...?". **Lulus** bila langsung diteruskan tanpa bertanya. Kembalikan ke *Sesuai aturan* sesudahnya.

## A. Manajer di halaman web (belum pernah dicoba dengan backend dan model sungguhan)

- [x] A1. Minta pekerjaan yang belum ada rolenya, mis. "buatkan surat undangan rapat, periksa dulu sebelum jadi".
      Harapan: usul role dan alur (pembuat bukan pemeriksa), sekali setujui, lalu dikerjakan.
      Hasil 14 Desember: berhasil dengan alur surat tersimpan sesudah perbaikan (ef86760); usul role **baru** berhasil diuji lewat WhatsApp (role Dina).
- [x] A2. Ngobrol biasa dan bertanya (mis. "apa saja role saya?"). Harapan: dijawab, tidak menjadi tugas.
      Hasil 14 Desember: berhasil.
- [x] A3. Minta tugas ke role yang sudah ada. Harapan: role yang dipilih benar, berjalan sesudah disetujui.
      Hasil 14 Desember: berhasil (balasan 33 detik karena model utama gagal lebih dulu).

## B. Tugas rutin (tahap 3)

- [x] B1. **Penjadwal sungguhan (wajib).** "Setiap hari pukul HH.MM, buatkan caption harian", HH.MM lima menit dari
      sekarang. Periksa jadwal pada usulan, setujui, tunggu lewat jamnya tanpa menekan *Jalankan sekarang*. Harapan: di
      Tugas rutin ada satu putaran "dibuat oleh penjadwal", jadwal berikutnya bergeser ke besok.
      Hasil 14 Desember: berhasil. Penjadwal membuat tugasnya pukul 00.49.11 (asal `scheduled`) dan jadwal bergeser.
- [x] B2. Ubah jamnya lewat Manajer. Harapan: usulan perubahan dulu; jadwal berubah sesudah disetujui.
      Hasil 14 Desember: berhasil sesudah perbaikan (4f6eb8b).
- [x] B3. Hentikan, lalu lanjutkan.
      Hasil 14 Desember: berhasil.
- [x] B4. Batalkan. Harapan: tidak ada putaran baru, riwayat putaran lama tetap ada.
      Hasil 14 Desember: berhasil.
- [x] B5. Minta sesuatu di luar cara kerja role (mis. minta kirim sendiri hasilnya). Harapan: 2 sampai 3 pilihan, baru
      dikerjakan sesudah dipilih.
      Hasil 14 Desember: berhasil (dua pilihan ditawarkan; sesudah dipilih baru diusulkan).
- Catatan 15–16 Desember (uji e-Kinerja sungguhan): login dengan kode authenticator berhasil sesudah kunci diganti; isian
      "(UJI COBA)" tersimpan; tugas baca "rencana aksi bulan ini" sempat salah periode (Triwulan I), lalu benar sesudah
      pemeriksaan jawaban (15 butir, Bulanan Desember 2026). Rencana izin untuk perintah baca tidak lagi mengusulkan isian.
      Putaran terputus berkali-kali oleh Mac tidur dan database jauh yang tak terjangkau, bukan oleh kode.
- [x] B6. Izin sekali: tugas rutin memakai akun aplikasi *tanya dulu* (mis. e-Kinerja, isian wajib bertulisan
      **(UJI COBA)**). Harapan: sesudah disetujui penanggung jawab akun, putaran berikutnya tidak meminta izin masuk lagi.
- [x] B7. Ubah isi pekerjaan tugas B6. Harapan: izin diminta lagi. (Tafsiran Claude; pastikan memang ini maksudnya.)

## C. WhatsApp

- [x] C1. Buat tugas rutin lewat WhatsApp dan setujui. Harapan: kabar selesai masuk ke nomor itu sesudah putaran jalan.
      14 Desember: dibuat, dijalankan penjadwal (01.45), permintaan persetujuan masuk. Disetujui lewat WhatsApp (#SETUJU-K097, 06.06), kabar selesai masuk.
- [x] C2. Ubah, hentikan, dan batalkan lewat WhatsApp.
      14 Desember: ubah dan batalkan berhasil; hentikan dan lanjutkan sudah lulus di web (B3), dianggap cukup, tidak diulang lewat WhatsApp.
- [x] C3. Pilihan di luar cara kerja dibalas dengan nomornya.
      14 Desember: berhasil; arahan yang hanya berisi label pilihan sudah diperbaiki.
- [x] C4. Pastikan yang lama masih jalan: pertanyaan biasa, tugas sekali, persetujuan, dan balasan geser.
      14 Desember: berhasil; balasan geser "setuju" pada pesan K096 menyetujui K096.

## D. Sisa lama yang belum dicoba dengan aplikasi atau data asli (boleh menyusul)

- [ ] D1. OTP authenticator dengan aplikasi sungguhan, termasuk memasukkan kuncinya dari halaman. Bila beres, nyatakan
      tuntas; itu syarat sambungan MCP/API.
- [ ] D2. Periksa di e-Kinerja apakah ada isian (UJI COBA) ganda dari dua tugas 11 Desember.
- [ ] D3. Mode belajar pada tugas aplikasi (tidak boleh menyimpan, mengirim, atau menghapus).
- [ ] D4. Surat dan spreadsheet dengan aturan atau berkas asli (mis. CSV), pada mode selain Dari data.
- [ ] D5. Pencarian internet (dulu terhalang kuota).

Brankas *mengubah data: otomatis* sejak 19 Desember tetap bertanya sebelum menghapus (diuji dengan aplikasi tiruan).
