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
