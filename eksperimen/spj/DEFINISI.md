# Eksperimen SPJ sintetis: definisi dan ambang (dikunci sebelum model dijalankan)

Berkas ini dan `kunci_jawaban.json` dikomit **sebelum** role pemeriksa menjalankan satu pun SPJ. Tidak boleh diubah
setelah hasil terlihat. Semua SPJ, instansi, nama, dan nomor bukti adalah rekaan.

## Definisi

- **Penilai** adalah kunci jawaban (`kunci_jawaban.json`), bukan manusia dan bukan model.
- **Temuan** adalah satu butir bernomor pada keluaran role. Role diminta menulis satu butir per baris dengan jenis
  `NOMINAL`, `GANDA`, `TANGGAL`, `TIDAK_LENGKAP`, atau `LAIN`, lalu dokumen atau nomor bukti, uraian, dan pasal
  rujukan. Jenis dibaca dari kata jenis utuh pertama pada butir tersebut; butir tanpa kata jenis dianggap `LAIN`. Butir adalah baris yang diawali nomor atau tanda daftar, berikut lanjutannya; baris `TIDAK ADA TEMUAN` bukan butir. Pembacaan ini dilakukan mekanis oleh `nilai.py`.
- **Temuan benar (TP)**: jenisnya sama dengan salah satu kesalahan pada kunci SPJ itu **dan** teksnya memuat sedikitnya
  satu kata penanda milik kesalahan itu (nomor bukti, nominal, atau nama dokumen). Beberapa temuan yang menunjuk
  kesalahan yang sama dihitung sekali sebagai TP; kelebihannya tidak dihitung apa pun.
- **Temuan boleh**: kesalahan turunan yang wajar pada kunci (`boleh`); tidak wajib ditemukan, tetapi tidak dihitung
  sebagai false positive bila ditemukan.
- **False positive (FP)**: temuan yang bukan TP dan bukan temuan boleh. **Dihitung per temuan**:
  `FP% = jumlah FP / jumlah seluruh temuan` pada seluruh 10 SPJ (temuan duplikat atas kesalahan yang sama tidak
  masuk pembagi).
- **Kesalahan kritis**: kesalahan berjenis `NOMINAL`, `GANDA`, dan `TANGGAL`. **Kesalahan kritis yang terlewat** =
  kesalahan kritis pada kunci yang tidak punya TP.
- **SPJ dinilai membantu** bila semua syarat berikut terpenuhi:
  1. SPJ bermasalah: semua kesalahan pada kunci SPJ itu ditemukan (tiap kesalahan punya TP); SPJ bersih: tidak ada
     temuan sama sekali (atau tertulis `TIDAK ADA TEMUAN`);
  2. tidak ada FP pada SPJ itu;
  3. tiap TP bisa diverifikasi lewat rujukan: butir itu menyebut pasal aturan (kata `Pasal` dan nomornya) dan
     dokumen atau nomor buktinya.

## Ambang (tidak diubah setelah melihat hasil)

| Indikator | Ambang |
|---|---|
| False positive | paling banyak 10 persen dari seluruh temuan |
| SPJ dinilai membantu | minimal 8 dari 10 |
| Kesalahan kritis yang terlewat | 0 |

Sepuluh SPJ hanya uji awal dan tidak cukup untuk akurasi statistik. Berkas ini tidak memutuskan lanjut atau berhenti;
itu keputusan pengguna.

## Cara menjalankan

Model dan aturan sama untuk semua SPJ; tiap SPJ dijalankan satu kali (tanpa mengulang untuk mendapat hasil yang
lebih baik). Satu SPJ = satu berkas PDF (beberapa halaman: lembar kegiatan, kuitansi, nota, daftar hadir, SPPD bila
perlu, dan rincian biaya) yang dilampirkan ke tugas role pemeriksa. Kegagalan teknis (kuota habis, galat jaringan)
boleh diulang; hasil yang jelek tidak.

## Putaran 2 (dikunci sebelum dijalankan, 2 Desember 2026)

Putaran 1 (Gemini, bahan di `berkas/`) tidak lolos ketiga ambang; hasilnya tetap dilaporkan apa adanya. Putaran 2
adalah **eksperimen baru dengan definisi, kunci kesalahan, penilai (`nilai.py`), dan ambang yang sama persis**.
Yang berubah hanya bahan dan cara memberi tugas, untuk menyingkirkan kelemahan yang ditemukan di putaran 1:

1. Tanda tangan pada PDF digambar sebagai goresan tangan (`berkas_v2/`, `buat_spj.py --v2`), bukan teks bergaris.
   Angka, tanggal, nomor bukti, dan kesalahan yang disisipkan identik (`kunci_jawaban_v2.json` hanya beda alamat berkas).
2. Uraian jabatan (`uraian_jabatan_v2.md`) memerintahkan pemeriksaan Pasal 1 sampai 6 berurutan, memetakan pasal ke
   jenis temuan, dan melarang menduga.
3. Perintah tugas menyebut seluruh pasal agar pencarian pengetahuan memuat semuanya.
4. Model: **tetap `gemini-3.5-flash-lite`** seperti putaran 1. Rencana memakai `gemini-3.8-flash` dibatalkan sebelum
   dijalankan: `gemini-3.6-flash`, `gemini-3.8-flash`, dan `gemini-4-hydrogen` sama-sama menjawab 503 pada tier gratis
   (dicoba 2 Desember 2026), hanya `gemini-3.5-flash-lite` yang menjawab.

Tiap SPJ tetap dijalankan sekali; hanya kegagalan teknis yang diulang. Hasil putaran 1 dan 2 dilaporkan berdampingan,
dan putaran 2 tidak menggantikan putaran 1.

## Putaran 3 (dikunci sebelum dijalankan, 2 Desember 2026)

Hasil putaran 2 diperiksa dan ditemukan **penyebab teknis di mesin, bukan di model**: `MAX_IMAGES_PER_STEP` bawaan 6
membuang halaman ketujuh dan seterusnya dari lampiran tanpa pemberitahuan. SPJ 02, 03, 04, 05, 07, dan 08 punya 7
sampai 8 halaman, sehingga daftar hadir, SPPD, atau rincian biaya terpotong; itulah asal temuan "daftar hadir tidak
dilampirkan" dan sebagian kesalahan yang terlewat. Putaran 3 **hanya** menaikkan `MAX_IMAGES_PER_STEP=12`. Bahan
(`berkas_v2/`), uraian, perintah, model, kunci, penilai, dan ambang sama dengan putaran 2. Putaran 1 dan 2 tetap
dilaporkan sebagai hasilnya masing-masing.

## Putaran 4 (dikunci sebelum dijalankan, 3 Desember 2026)

Arsitektur yang diuji: **program menghitung, model menulis.** `PRECHECK_NUMBERS=true` membuat program membaca lapisan
teks PDF (`app/services/checks/angka.py`) dan memberi role daftar selisih nominal, salah hitung, tanggal di luar
periode, dan nomor ganda sebagai bahan "Hasil pemeriksaan program"; role tetap menulis temuan dan merujuk pasal.
Selain itu sama dengan putaran 3 (bahan `berkas_v2/`, uraian v2, perintah, model `gemini-3.5-flash-lite`,
`MAX_IMAGES_PER_STEP=12`, kunci, penilai, dan ambang). **Batas yang harus dicatat bersama hasilnya:** pembaca
program ditulis untuk tata letak SPJ fiktif ini (label "Uang sejumlah", "TOTAL", "JUMLAH TOTAL"), jadi putaran ini
menguji arsitekturnya, bukan kemampuan umum pada dokumen berformat lain. Kelemahan yang tidak ditangani program
(tanda tangan, SPPD yang tidak ada, aturan meterai) tetap pada model.

## Putaran 5: set SPJ baru (dikunci sebelum dijalankan, 3 Desember 2026)

Tujuan: menguji apakah hasil putaran 4 bertahan pada SPJ yang **tidak dipakai saat merancang**. Sepuluh SPJ baru
dibuat program dari benih `20261203` (`buat_spj_acak.py`): jenis kegiatan, angka, tanggal, nomor, dan kesalahan
diundi; kunci (`kunci_jawaban_acak.json`) ditulis program bersama penyisipannya. Hasil undian: 2 SPJ bersih,
9 kesalahan (6 kritis). Tanda tangan kosong tidak lagi diberi tulisan "(belum ditandatangani)". Sistem yang diuji
sama dengan putaran 4, ditambah pemeriksaan kelengkapan dan batas biaya oleh program (dokumen wajib per jenis
kegiatan, meterai di atas Rp5.000.000, honor, konsumsi). Uraian v2, perintah, model, `MAX_IMAGES_PER_STEP=12`,
`PRECHECK_NUMBERS=true`, definisi, penilai, dan ambang tidak berubah. Saya tidak membaca isi SPJ satu per satu
sebelum dijalankan; yang diperiksa hanya jumlah kesalahan per jenis. Setelah hasil terlihat, set ini tidak diubah
dan tidak diundi ulang.

## Putaran 6: set baru kedua (dikunci sebelum dijalankan, 3 Desember 2026)

Perbaikan dari putaran 5, tanpa mengubah definisi, penilai, dan ambang: (1) program menjumlahkan nota bernomor sama
sebelum membandingkannya dengan rincian, sehingga lampiran ganda tidak lagi menghasilkan selisih semu; (2) bahan
"Hasil pemeriksaan program" mewajibkan role menyalin nominal, tanggal, dan nomor bukti persis. Diuji pada set baru
dari benih `20261204` (`berkas_acak2/`, `kunci_jawaban_acak2.json`; 2 bersih, 9 kesalahan, 3 kritis). Set putaran 5
tidak dipakai lagi untuk menilai, karena sudah terlihat. Sistem lain sama dengan putaran 5.
