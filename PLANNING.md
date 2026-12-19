# Rencana Pengembangan MBUTI

Diperbarui: 4 Desember 2026 (daftar lengkap yang sudah dan yang belum ada di bagian 0.16). Status:

- **Fase A (frontend dengan data contoh)** dan **Fase B (backend)** selesai; frontend tersambung ke backend.
- **Fase C (pengerasan dan rilis):** pengerasan dan dokumentasi selesai; pemasangan di server menunggu server tujuan.
- **Fase D (SaaS):** D1 (akun mandiri) selesai, email sungguhan lewat Resend; D2 (paket dan harga) dirancang.
- **Fase E (role sebagai pekerja):** E1 (pembentukan role dan pengetahuan), E2 (tugas rutin), E3 (surat dan berkas
  hasil), dan E4 (bekerja di aplikasi luar) selesai dan migrasinya terpasang di database `mbuti`. Pencarian internet
  belum berhasil dicoba karena kuota. E6 (WhatsApp) diperluas ke persetujuan dan diskusi dengan role, tersambung ke
  nomor sungguhan (bagian 0.15). E5 (media dan ruang kerja) belum.
- Yang menunggu pengguna: uji dengan akun sendiri dan aplikasi web sungguhan.

MBUTI (Multi-agent Business & Unified Task Intelligence) adalah platform untuk menyusun organisasi virtual berisi **role AI**. Setiap role bekerja berdasarkan SOP, manual book, dan panduan kerja yang diunggah, lalu berhubungan dengan role lain lewat relasi yang bisa diatur sendiri (menyerahkan, memeriksa, berkonsultasi, eskalasi ke manusia).

Berkas ini satu-satunya rencana aktif. Centang butir setelah hasilnya diverifikasi. **Bagian 0 adalah arah dan strategi
terbaru dan didahulukan bila bertentangan dengan label status di fase D dan E.** Bagian 13 berisi keputusan yang masih terbuka.

---

> **Apa yang belum atau akan dikerjakan:** baca bagian 0.24 (Daftar kerja berikutnya).

## 0. Arah dan strategi (disusun ulang 2 Desember 2026)

Hasil diskusi panjang tentang apakah MBUTI diteruskan, setelah GPT menyarankan membatalkannya. Bagian ini
menggantikan label status di fase D dan E bila bertentangan; isi teknis fase A sampai E tidak berubah.
Yang bertanda **(usulan)** belum diputuskan pengguna.

### 0.1 Pemicu: saran GPT

GPT menyarankan membatalkan MBUTI dalam konsep awal ("kantor virtual berisi pegawai AI"): (1) fiturnya sudah bisa
dibangun dengan Claude atau Codex, (2) berisiko menjadi pembungkus layanan AI pihak lain, (3) biaya bangun dan rawat
besar, (4) keunggulan bersaing lemah, (5) belum terbukti ada yang membutuhkan, dan (6) lebih baik membangun SaaS
kecil yang menyelesaikan masalah nyata.

### 0.2 Hasil diskusi (Claude, GPT, pengguna)

**Diterima semua pihak**

- Risiko menjadi pembungkus itu nyata; orang membeli hasil kerja, bukan jumlah agen.
- Keunggulan MBUTI masih klaim, belum bukti. Pesaingnya bukan hanya Claude dan Codex, tetapi juga vendor aplikasi
  pemerintahan, platform alur kerja, dan pengembang khusus. "Pengguna tidak akan merakit sendiri" bukan keunggulan.
- Model yang dipakai MBUTI sama dengan Claude; yang berbeda hanya lapisan di sekelilingnya. Skill dan peran di Claude
  sudah menutup SOP, peran, dan otomasi. Skill saja tidak menutup hak akses yang dikunci, persetujuan berjenjang
  yang mengikat, jejak audit resmi, dan data bersama banyak pengguna. **Koreksi (2 Desember 2026):** paket organisasi
  (Claude Team dan Enterprise, ChatGPT Business dan Enterprise) menutup sebagian di antaranya, terutama kontrol
  admin dan audit di paket Enterprise; lihat bagian 0.10.
- Angka "hemat waktu 30%" bukan dari Claude dan tidak punya dasar; belum ada baseline.
- Uji awal pengguna: SPJ diunggah ke Claude, dianalisis, dan hasilnya dinilai layak oleh pemeriksa. Artinya lapisan
  analisis tidak butuh MBUTI. Rinciannya (jumlah SPJ, siapa penilai, kesalahan yang ada) belum dicatat.

**Kesepakatan GPT dan Claude:** status ditahan, bukan dihentikan; ambang keberhasilan dikunci sebelum uji; keputusan
dari bukti, bukan dari preferensi. GPT menegaskan hasil "MBUTI sebagai platform" tidak otomatis diharapkan.

**Pandangan pengguna:** gagasan lahir sebelum ada bukti, dan itu wajar; konsep dinilai dulu, bukti menyusul. Tidak
ada beban bila pelanggan memilih memakai Claude langsung.

### 0.3 Keputusan pengguna

1. **Tidak dirilis dan tidak diklaim.** Hanya versi lokal atau belum rilis, satu pengguna: Diskominfo. Tidak boleh
   mengklaim akan banyak dipakai.
2. **Sistem tetap dinamis**, tidak dikunci pada satu organisasi atau satu akun. Tetapi tidak dibuka untuk umum
   (tidak dirilis).
3. **Jalur SaaS hanya bila ada bukti.** Bila bukti tidak mendukung, MBUTI dipakai sebagai **alat kantor Diskominfo**.
4. **Poin utama adalah akuntabilitas pemilik role atas kerja AI, bersama alur kerja yang terhubung antar-role.**
   Mula-mula Anda menyebut integrasi hanya salah satu kelebihan; kemudian Anda menegaskan bahwa relasi antar-role
   (surat disusun, diperiksa, lalu diteruskan otomatis, dan tiap simpulnya dimiliki seorang pejabat) adalah pembeda
   dari Claude yang bekerja sendiri-sendiri di laptop masing-masing. Keduanya dicatat sebagai satu paket.
5. **Satu role, satu penanggung jawab manusia.** Contoh: Kasubag Kepegawaian punya akun virtual role kepegawaian.
   Bukan satu orang mengelola satu kantor, melainkan satu orang mengelola satu role yang saling terhubung. Bila ada
   masalah, penanggung jawabnya jelas.
6. **Model sewa dan pemakaian:** organisasi menyewa satu platform; jumlah jabatan yang dipakai bebas (1, 2, 3, 5,
   dan seterusnya). Setiap pejabat sukarela membuat akun, memasukkan datanya sendiri, dan menyetujui ketentuan.
7. **Hasil akhir dilaporkan dulu ke pemilik role asli.** Setelah pemilik menyatakan setuju, baru dilanjut ke role
   berikutnya. Pemilik boleh berpesan "kerjakan semuanya, saya lihat hasilnya di akhir". Menunggu pemilik bukan
   hambatan; itu fungsinya.
8. **WhatsApp sebagai kanal konfirmasi dan persetujuan.** Setiap role punya nomor. Satu nomor boleh dipakai beberapa
   role (pejabatnya bisa orang yang sama). Pesan hanya sah bila masuk dari nomor yang diverifikasi sistem.
   Persetujuan berupa kalimat ("oke, saya setuju"), bukan klik tombol.
9. **Bila pesan tidak jelas** (lupa menambahkan kode, lupa membalas pesan yang dimaksud, atau dua pekerjaan
   berbarengan), agen **bertanya sampai jelas** ("pekerjaan mana yang Bapak maksud?"), boleh berkali-kali. Dua cara
   mengenali pekerjaan: (a) fitur balas (*reply*) WhatsApp, (b) kode kunci atau tagar per pertanyaan, mis.
   "oke perencanaan disetujui" atau tagar untuk menyetujui atau meminta perbaikan. Setiap pertanyaan membawa kode.
10. **Agen bertanya ke pemilik role bila data yang dibutuhkan tidak ada di role atau dokumennya.**
11. **Tanggung jawab data lewat ketentuan layanan:** data memang disimpan di sistem, tetapi keamanan akun dan
    penyebaran data di luar sistem (mis. diunduh lalu dibagikan) menjadi tanggung jawab pemilik data atau pemegang
    akun.
12. **Dua jalur WhatsApp:** tidak resmi untuk uji coba, resmi untuk nanti; keduanya disediakan, seperti Toto-L.
    (Pengguna menyebut "tutorial", yang saya baca sebagai **Toto-L**; kode Toto-L belum diperiksa.)
13. **MBUTI adalah produk SaaS umum non-pemerintah, siapa pun boleh memakai.** Diskominfo hanya pengguna pertama.
    Yang belum dirilis dan tanpa klaim adalah produknya, bukan berarti produknya khusus Diskominfo.
14. **Posisi: pelengkap di atas model AI, bukan pesaing Claude atau Anthropic** ("kita akan kalah kalau melawan
    mereka"). MBUTI bisa semua yang bisa dilakukan Claude (kemampuan umumnya ikut dari model lewat API), ditambah
    skill spesifik dan pembeda yang tidak ada di Claude. Tugas utama adalah mencari pembeda yang paling spesifik dan
    bisa diterima banyak pihak.
15. **Tidak ada mesin khusus per sektor.** Fleksibilitas datang dari unggahan (uraian jabatan, SOP, manual book,
    aturan, contoh surat). "Paket isi" hanya contoh awal opsional, bukan mesin terpisah. MBUTI **tidak menjanjikan
    "sudah paham instansi Anda"** (tiap instansi berbeda: pemerintahan, pertambangan, properti, dan lainnya); ia
    mempelajarinya lewat unggahan dan tanya jawab sampai Final.
16. **Pemakaian sukarela per pejabat; mau atau tidak memakai AI bukan masalah produk.** Kualitas kerja AI pada
    pekerjaan administrasi nyata (bukan hanya SPJ) adalah **tanggung jawab rancangan**, dikerjakan pengguna dan Claude.
17. **Peringatan tanggung jawab di awal (pop-up):** setiap role bertanggung jawab atas hasilnya; pemilik wajib
    memeriksa risiko, dan risikonya ditanggung penanggung jawab role.
18. **Model: Gemini sekarang; tambahkan model privat (Qwen) di server sendiri atau GPU sewaan.** Sediakan modelnya
    dulu; perangkat keras belakangan. GPU pribadi pengguna (RTX 5090) hanya rencana pengembangan, **bukan klaim** ke
    calon pelanggan.
19. **Sewa cloud boleh.** Menurut pengguna, aturan mengharuskan data diproses di pusat data di Indonesia, bukan
    mengharuskan milik sendiri. Google dan Microsoft punya pusat data di Indonesia, banyak penyedia sudah ada di
    wilayah Indonesia, dan Pusat Data Nasional (PDNS, Komdigi) belum melayani komputasi AI. Belum diverifikasi.
20. **Jalur pembelian pemerintah:** sewa aplikasi diperlakukan seperti langganan internet. Boleh selama tercantum di
    SSH atau SBU; harga diusulkan tiap tahun sebelum penganggaran dan saat perubahan anggaran. Siklus anggaran
    berlaku untuk SaaS apa pun yang dijual ke pemerintah.
21. **Dorongan pasar:** tenaga administrasi pemerintah tidak bisa lagi ditambah lewat alih daya (alih daya hanya untuk
    pekerjaan seperti pramusaji, kebersihan, sopir, dan keamanan; pegawai administrasi lewat CPNS atau P3K melalui
    BKN). Pekerjaan tetap ada. MBUTI mengambil pekerjaannya, dan pejabat memeriksa atau mengoreksi. Pembandingnya
    gaji bulanan versus langganan.
22. **Pelanggan swasta baru pengandaian.** Inti tetap umum; paket isi swasta hanya dibuat bila ada pesanan nyata,
    dan pesanan nyata dilayani sebagai pilot terkendali satu pelanggan.
23. **Kredensial aplikasi seperti SIASN tetap memakai konsep awal: brankas akun per role** (E4), tanpa perubahan.
24. **Cara kerja dengan Claude:** pengguna tidak ingin ditanya terus untuk konfirmasi; hal yang bisa dianalisis atau
    diputuskan Claude langsung dicatat, dan pengguna menolak penambahan kekhawatiran yang spekulatif.

### 0.4 Usulan Claude yang belum diputuskan pengguna

- **(usulan)** Pemicu bertanya tambahan: data bertentangan, tindakan berdampak besar atau tidak bisa dibatalkan,
  dan keyakinan rendah. Aturan "hanya bertanya bila data tidak ada" meloloskan data yang ada tetapi ambigu.
- **(usulan)** Aturan bawaan: ambigu tidak pernah dianggap setuju; pekerjaan ditahan dan tidak diteruskan.
- **(usulan)** Kode persetujuan memuat dokumen dan versinya; revisi membatalkan persetujuan versi lama. Sistem
  membalas dengan konfirmasi ("Anda menyetujui X versi N") dan menyimpan catatan audit sendiri, tidak bergantung
  pada riwayat WhatsApp.
- **(usulan)** Pengingat ke pemilik jarang saja; pertanyaan balik ringkas dan menyebut pilihan.
- **(usulan)** Catat siapa mengunduh apa dan kapan, agar pembuktian bila terjadi kebocoran jelas.
- **(usulan)** Selama hanya Diskominfo, ketentuan layanan cukup berupa aturan internal (SK atau SOP) yang menetapkan
  pemilik role dan tanggung jawabnya. Syarat dan ketentuan penuh baru perlu bila ada pihak luar, beserta cek aturan
  pelindungan data pribadi dan lokasi data pemerintah.
- **(usulan)** Izin atasan dan aturan data sebelum dokumen instansi sungguhan dimasukkan.
- **(usulan)** Nomor WhatsApp tidak resmi hanya untuk uji dengan data tidak sensitif; dokumen instansi sungguhan
  menunggu jalur resmi (yang juga mendukung tombol, dengan kode kata sebagai cadangan).
- **(usulan)** Nilai integrasi antar-role baru terasa bila minimal dua role terhubung; uji dengan dua role yang
  benar-benar punya serah terima pekerjaan.

### 0.5 Eksperimen validasi

Tujuan: menjawab empat lapis secara terpisah: (1) masalahnya nyata, (2) AI benar-benar membantu, (3) ada yang mau
memakai atau membayar, (4) lapisan MBUTI memberi nilai yang tidak cukup dipenuhi alternatif sederhana (Claude biasa,
Claude dengan skill, **Claude Team dan Enterprise, ChatGPT Business dan Enterprise**, aplikasi kecil, vendor aplikasi
pemerintahan). Pembanding paket organisasi ditambahkan 2 Desember 2026 (bagian 0.10).

**Sudah:** satu uji awal oleh pengguna (SPJ lewat Claude, hasil dinilai layak oleh pemeriksa).

**Belum:**

- Mencatat rincian uji awal tadi (jumlah SPJ, penilai, temuan, kesalahan).
- Baseline: berapa lama pemeriksaan SPJ sekarang.
- Uji 10 SPJ nyata yang disamarkan, dengan beberapa kesalahan yang disengaja agar terukur.
- **Sumber sampel SPJ.** Pengguna belum tahu mencari sampel di mana, dan SPJ asli berisi data instansi. Usulan
  analis: mulai dari **SPJ fiktif (sintetis)** yang disusun Claude mengikuti aturan yang diunggah, dengan kesalahan
  yang sengaja disisipkan dan kunci jawabannya, sehingga false positive dan kesalahan yang terlewat bisa dihitung
  tanpa menyentuh data instansi. SPJ nyata yang disamarkan menyusul bila ada rekan yang bersedia membantu, dan contoh
  format dari pedoman resmi yang tersedia untuk umum bisa dipakai sebagai acuan bentuk.
- Definisi sebelum uji: cara menghitung false positive (per temuan atau per dokumen) dan siapa penilainya;
  daftar skenario "kesalahan kritis"; batas minimum "pilot berbayar".
- Wawancara 3 sampai 5 calon pengguna: bagian pemeriksaan yang paling menyakitkan, dan apakah pemilik role mau
  menanggung hasil kerja AI di rolenya.
- Uji dua role nyata dengan alur serah terima pendek.
- Uji pada pekerjaan administrasi nyata selain SPJ (surat, laporan, spreadsheet, aplikasi pemerintahan), karena
  kualitas bergantung pada rancangan dan harus diperbaiki dari temuan.
- Wawancara juga menanyakan: pekerjaan apa yang dulu dikerjakan tenaga non-ASN dan kini menumpuk, berapa jamnya,
  dan apakah mereka mau membayar untuk mengambilnya.
- Batas waktu eksperimen: 3 sampai 4 minggu **(usulan)**.

**Ambang awal (usulan GPT; belum dikunci; bukan standar industri):**

| Indikator | Ambang awal |
|---|---|
| False positive | Paling banyak 10% |
| SPJ yang hasilnya dinilai membantu | Minimal 8 dari 10 |
| Kesalahan kritis yang terlewat | 0 pada skenario yang ditetapkan |
| Validasi pasar | Minimal 1 calon pelanggan mau pilot berbayar (hanya relevan bila jalur SaaS) |
| Kebutuhan organisasi | Terbukti butuh alur lintas unit bila ingin membangun platform |

Sepuluh SPJ hanyalah uji awal, belum cukup membuktikan akurasi secara statistik. Ambang tidak boleh diubah karena
menyukai hasilnya.

**Empat kemungkinan hasil:**

1. Solusi tidak bekerja: hentikan ide SPJ.
2. Solusi bekerja tetapi kebutuhannya sederhana: bangun aplikasi kecil atau cukup Claude dengan skill; MBUTI dihentikan.
3. Solusi bekerja dan kebutuhannya lintas unit dengan kontrol dan audit: pertimbangkan MBUTI sebagai platform,
   dengan validasi tambahan.
4. Bukti tidak mendukung SaaS: MBUTI menjadi alat kantor Diskominfo.

Kasus uji pertama: **pemeriksaan SPJ kegiatan** (dipilih karena hasilnya terukur, alurnya berjenjang PPTK, bendahara,
PPK, verifikator, dan aturannya tertulis). Kasus bisa diganti (mis. persuratan atau disposisi) bila akses ke data
dan narasumber lebih mudah, tanpa mengubah metodenya.

### 0.6 Status pekerjaan

**Sudah dibangun**

| Bagian | Isi | Catatan |
|---|---|---|
| Fase A | Seluruh layar dengan data contoh, termasuk kantor 3D | Selesai |
| Fase B | Backend B0 sampai B6, tersambung ke frontend | Selesai |
| Fase C | Uji alur contoh, batas laju, audit log, cadangan, pemantauan galat dan email peringatan, README | Selesai kecuali deploy |
| Fase D1 | Daftar mandiri, verifikasi email, undangan, lupa kata sandi | Selesai; email sungguhan lewat Resend sejak 4 Desember 2026 |
| Fase E1 | Pembentukan role, kebijakan, PDF kompleks dan gambar, pencarian internet | Selesai; pencarian internet belum berhasil dicoba (kuota) |
| Fase E2 | Tugas rutin, kalender kerja, shift, cuti | Selesai |
| Fase E3 | Surat DOCX dan PDF, spreadsheet, mode penyusunan, laporan | Selesai; presentasi belum |
| Fase E4 | Brankas akun, verifikasi dua langkah, kerja di aplikasi web luar, bertanya saat ragu, persetujuan sebelum mengubah data, catatan aplikasi, jalan pintas | Selesai, diuji dengan aplikasi tiruan |
| Pembersihan | Alur tersimpan lama dihapus seluruhnya (2 Desember 2026) | Selesai |
| E6 diperluas | Persetujuan lewat WhatsApp, catatan akuntabilitas, peringatan tanggung jawab, catatan unduhan | Selesai; tersambung ke WhatsApp sungguhan lewat QR sejak 4 Desember 2026 (bagian 0.15) |
| Model lokal | Penyedia `local` (Ollama, llama.cpp, vLLM), embedding lokal, pencarian internet dimatikan | Penyedia teruji; perbandingan SPJ lokal belum |

**Sudah dirancang, belum dibangun:** D2 (paket dan harga; hanya ditampilkan di halaman depan sebagai rancangan).

**Belum diuji sama sekali:** aplikasi web sungguhan, akun pengguna sendiri, memasukkan OTP dari halaman, tugas rutin
yang dipicu penjadwal sungguhan, dan hasil kerja role terjadwal dengan Gemini.

### 0.7 Daftar yang belum dikerjakan

**A. Dari diskusi arah (bagian 0.3 sampai 0.5)**

- [x] Eksperimen validasi SPJ (bagian 0.5), termasuk mengunci definisi dan ambang sebelum uji. Putaran awal tidak lolos (bagian 0.13); **putaran 6 lolos ketiga ambang pada set SPJ sintetis, dengan batas yang dicatat** (bagian 0.14). Langkah nyata berikutnya: SPJ nyata yang disamarkan; keputusan lanjut atau berhenti milik pengguna.
- [x] Merancang persetujuan lewat WhatsApp: kode per pekerjaan dan versi, balasan atau tagar, tanya ulang bila
      ambigu, nomor terverifikasi per role, catatan audit sendiri. Ini **memperluas cakupan E6**, yang semula hanya
      konfirmasi kode OTP. Dibangun dan teruji (bagian 0.13, tahap 2).
- [x] Nomor WhatsApp per role (menjawab pertanyaan terbuka fase E nomor 4: satu nomor boleh banyak role). Dibangun.
- [x] Jalur WhatsApp resmi, di samping yang tidak resmi. Adapter Cloud API dibangun dan diuji dengan klien tiruan; belum tersambung ke akun.
- [x] Alur "pemilik menyetujui hasil akhir sebelum ke role berikutnya" dan delegasi "kerjakan semuanya, saya lihat di
      akhir" (sebagian sudah ada lewat persetujuan di MBUTI; kanal WhatsApp belum). Dibangun lewat gerbang pemilik, delegasi, dan peninjauan hasil akhir.
- [ ] Ketentuan layanan atau aturan internal tentang tanggung jawab data dan akun (bagian 0.3 butir 11).
- [x] Catatan unduhan: siapa mengunduh apa dan kapan **(usulan)**. Dibangun.
- [ ] Izin atasan dan aturan data sebelum dokumen instansi sungguhan **(usulan)**.
- [ ] Memeriksa bagaimana Toto-L menyediakan dua jalur WhatsApp.
- [ ] Memeriksa ulang paket organisasi Claude dan ChatGPT (bagian 0.10): isi audit log dan SSO Claude, proyek
      bersama, minimum kursi dan harga Enterprise, residensi data untuk Asia atau Indonesia, dan apakah ada
      persetujuan berjenjang bawaan. Pencarian pertama hanya mencakup AS.
- [ ] Membandingkan hasil eksperimen dengan Claude Enterprise dan ChatGPT Enterprise (lapis keempat).
- [x] Penyedia model lokal (Qwen) lewat `LLMProvider`, dicoba lebih dulu di komputer pengembangan pengguna, lalu
      GPU sewaan di wilayah Indonesia atau server sendiri. Belum ada di rencana teknis fase B sampai E. Penyedianya dibangun dan diuji dengan klien tiruan; dicoba sebentar dengan Qwen3.5 4B lewat Ollama, lalu dipasang-hapus; server Ollama akan di komputer lain.
- [x] Pengganti lokal untuk bagian yang kini memakai Gemini: embedding dokumen, pembacaan halaman bergambar dan scan,
      dan pencarian internet (atau dimatikan bila model lokal dipakai). Embedding, pembacaan gambar, dan pematian pencarian internet sudah ada (kontrak bagian 24).
- [ ] Uji kualitas model lokal pada pekerjaan administrasi berbahasa Indonesia dibanding Gemini.
- [ ] Memilih penyedia cloud di wilayah Indonesia dan memeriksa ketersediaan model atau GPU serta harganya;
      pastikan pemrosesannya (bukan hanya penyimpanannya) tetap di Indonesia.
- [ ] Hosting produksi di Indonesia: database (pengembangan memakai Neon, bukan di Indonesia), unggahan, dan server
      aplikasi.
- [x] Peringatan tanggung jawab (pop-up) di awal pemakaian, dan catatan apa yang ditampilkan saat persetujuan. Dibangun.
- [ ] Rujukan peraturan: pembatasan tenaga non-ASN dan alih daya, lokasi data pemerintah, serta pos SSH atau SBU
      yang cocok untuk sewa aplikasi.
- [ ] Menimbang rumusan posisi (bagian 0.11) dan menguji apakah pengguna menganggap pembedanya cukup berbeda.

**B. Dari rencana lama**

- [ ] Deploy tanpa Docker (berkas ada di `deploy/`, belum dipasang; menunggu server tujuan). Ditunda sampai diminta.
- [x] Pengirim email sungguhan (SMTP). Resend dengan domain beevoralabs.com sejak 4 Desember 2026.
- [ ] Fase D2 dan seterusnya: satu pengguna di beberapa organisasi, paket dan kuota dan pembayaran, panel pengelola,
      kunci model berbayar dan kuota antar-organisasi, penyimpanan berkas di luar disk, ekspor dan hapus data,
      ketentuan layanan dan kebijakan privasi final. **Ditahan** sampai ada bukti untuk jalur SaaS.
- [ ] E5: video dan gambar dari alat open source, ruang kerja terisolasi.
- [x] E6: WhatsApp (cakupan diperluas ke persetujuan dan diskusi; tersambung ke nomor sungguhan 4 Desember 2026).
- [ ] Paket industri.
- [ ] Integrasi dengan Toto-L (ditunda sampai pekerjaan sekarang selesai; opsi A belum disetujui).
- [ ] Sesi perbaikan: coba halaman E2, E3a, E3b, E3c terhadap backend asli; E3a dengan aturan asli, contoh Word, dan
      kop gambar; E3b dengan CSV, berkas asli, dan banyak lembar.
- [ ] Temuan lama belum diputuskan: surat tanpa aturan bisa selesai tanpa pemeriksaan manusia; jejak audit dengan
      kode bersama menampilkan label terakhir.
- [ ] Pertanyaan terbuka fase E nomor 1 sampai 7 dan keputusan terbuka bagian 13 (nomor 3, 4, 5).
- [ ] Gemini masih tier gratis dan data dikirim ke Google: dokumen instansi sungguhan menunggu tier berbayar.

**C. Perlu keputusan pengguna**

- [ ] Status "ditahan, tanpa fitur baru selama eksperimen" belum dikonfirmasi pengguna. Yang sudah dikonfirmasi:
      tidak dirilis, satu pengguna Diskominfo, tidak diklaim.
- [x] Halaman depan masih menampilkan paket dan harga rencana (D2). **Diputuskan dan dikerjakan 2 Desember 2026:** tetap tampil berlabel rencana, belum berlaku, belum dirilis, dengan tangga harga bagian 0.12 (bagian 0.13). Sesuai keputusan "tidak diklaim", perlu
      diputuskan: dibiarkan berlabel rencana, disembunyikan, atau diubah.
- [ ] Kasus uji pertama (SPJ atau lainnya) dan siapa narasumber di Diskominfo.
- [ ] Siapa pemilik role pertama yang diajak, dan dua role mana yang paling sering saling menyerahkan pekerjaan.

**Belum jelas** (ditemukan Claude saat pengguna menanyakannya, 2 Desember 2026)

- [ ] **Urutan kerja (usulan analis, 2 Desember 2026).** Status "ditahan tanpa fitur baru" diganti: hanya dua
      tahap bangun yang mendukung hipotesis, berjalan bersama eksperimen.
      1. Eksperimen SPJ sintetis (tanpa kode): SPJ fiktif dengan kesalahan yang disisipkan dan kunci jawaban, hitung
         false positive dan kesalahan yang terlewat.
      2. Tahap bangun 1: persetujuan lewat WhatsApp (halaman data contoh, kontrak API, backend, uji), dengan kode per
         pekerjaan dan versi, tanya ulang bila ambigu, nomor terverifikasi, catatan audit sendiri; kanal bisa diganti
         (tidak resmi untuk uji, resmi nanti); hanya kode, ringkasan pendek, dan tautan yang dikirim lewat WhatsApp.
      3. Tahap bangun 2: model lokal (Qwen) lewat `LLMProvider`, dicoba di komputer pengembangan, beserta pengganti
         embedding, pembacaan gambar, dan pencarian internet.
      4. Wawancara dengan pertanyaan empat harga, lalu keputusan lanjut atau berhenti berdasarkan ambang.
      Tidak dikerjakan dulu: deploy, email sungguhan, integrasi Toto-L, paket swasta, pembayaran dan paket D2, serta
      perubahan halaman depan.
- [ ] **Harga.** Analisis dan usulan tangga harga ada di bagian 0.12 (pengguna meminta Claude yang menganalisis dan
      mencatat langsung). Keputusan harga final dan nasib harga rencana di halaman depan menunggu hasil wawancara.
- [x] **WhatsApp dan aturan data.** Pesan WhatsApp melewati server Meta. **Diputuskan 4 Desember 2026:** pesan
      permintaan hanya berisi kode, ringkasan pendek, dan tautan; hasil kerja dikirim **hanya bila diminta** pemilik,
      dan hanya ke nomor yang menerima permintaan itu, dengan catatan unduhan.
- [ ] **Badan usaha dan ketentuan layanan.** Menjual SaaS umum ke pemerintah dan swasta perlu badan usaha, ketentuan
      layanan penuh, kebijakan privasi, dan pelindungan data pribadi. Belum ada.
- [ ] **Eksperimen.** Ambang dan definisinya belum dikunci. Karena produknya SaaS umum, indikator "pilot berbayar"
      kembali relevan. Rincian uji awal pengguna (SPJ lewat Claude) belum dicatat. Pengguna belum tahu mencari sampel
      SPJ di mana; lihat usulan sumber sampel di bagian 0.5.

### 0.8 Risiko tambahan

| Risiko | Penanganan |
|---|---|
| Pemilik role tidak mau menanggung hasil kerja AI | Diuji lewat wawancara dan uji dua role; sukarela per role |
| Persetujuan "oke" dianggap sah padahal ambigu atau dari nomor lain | Kode per pekerjaan dan versi, tanya ulang, nomor terverifikasi, catatan audit sendiri |
| Persetujuan asal setuju karena pemilik sibuk | Catatan menyimpan apa yang dilihat pemilik saat menyetujui |
| Nilai integrasi hanya muncul bila banyak role bergabung | Mulai dari dua role dengan serah terima nyata |
| WhatsApp tidak resmi diblokir | Jalur resmi disiapkan; Telegram dan notifikasi MBUTI sebagai cadangan |
| Pemeliharaan bergantung pada satu orang | Dicatat; selama internal Diskominfo masih bisa ditanggung |
| Data instansi dikirim ke layanan AI luar | Izin atasan, aturan data, dan tier berbayar sebelum dokumen sungguhan |
| Melanjutkan karena sudah terlanjur menyukai ide | Ambang dikunci sebelum uji; keputusan dari bukti |
| Model lokal lebih lemah dari Gemini untuk pekerjaan administrasi | Diuji sebelum dipakai; Gemini tetap untuk data contoh |
| Embedding, pembacaan gambar, dan pencarian internet masih memakai layanan luar | Dicarikan pengganti lokal atau dimatikan untuk pelanggan yang datanya sensitif |
| Pemilik hanya menyetujui tanpa memeriksa | Peringatan tanggung jawab di awal dan catatan apa yang ditampilkan saat setuju |

### 0.9 Alasan di balik tiap keputusan

Dicatat agar bisa dibaca ulang, misalnya saat wawancara. Tiap butir: **keputusan**, **alasan**, dan **asal alasan**
(*Pengguna* = disampaikan pengguna; *Claude* = penalaran Claude yang disetujui atau belum dibantah; *GPT* = dari
sanggahan GPT; *tersirat* = disimpulkan, belum dikonfirmasi pengguna). Jujur soal kelemahan juga bagian dari alasan.

#### A. Strategi

**1. Kenapa MBUTI tidak dibatalkan, padahal GPT menyarankannya?**
- Argumen GPT terlalu umum: "bisa dibangun dengan Claude" berlaku untuk hampir semua SaaS dan tidak otomatis berarti
  pelanggan mau atau mampu membangunnya sendiri. *Claude*
- GPT melompat dari "belum terbukti" ke "tidak layak". Belum terbukti artinya belum diuji. *Claude*
- Gagasan memang lahir tanpa bukti. Konsep dinilai dulu lewat argumen; bukti dibutuhkan untuk keputusan investasi
  besar, bukan agar ide boleh ada. *Pengguna*

**2. Kenapa juga tidak diteruskan seperti rencana semula?**
- Keunggulan MBUTI masih klaim, belum bukti. Pesaingnya bukan hanya Claude, tetapi vendor aplikasi pemerintahan,
  platform alur kerja, dan pengembang khusus. *GPT, diterima Claude*
- Model yang dipakai sama dengan Claude, dan skill di Claude sudah menutup peran, SOP, dan otomasi. *Claude*
- Karena itu jalan tengahnya **ditahan**, bukan dihentikan dan bukan dilanjutkan penuh. *GPT dan Claude*

**3. Kenapa tidak dirilis dan tidak mengklaim akan banyak dipakai?**
- Belum ada bukti ada yang membutuhkan; klaim tanpa bukti merugikan. *Pengguna ("jangan dulu kau klaim")*
- Biaya SaaS (multi-tenant, penagihan, dukungan, pemeliharaan) besar dan belum terjustifikasi. *GPT*
- Risiko pemeliharaan (bergantung pada satu orang dan WhatsApp tidak resmi) lebih bisa ditanggung bila hanya
  dipakai sendiri. *Pengguna ("saya juga khawatirkan masalah itu")*

**4. Kenapa sistem tetap dinamis dan tidak dikunci ke akun Diskominfo?**
- Supaya bila kelak ada organisasi lain tidak perlu merombak dasar. *Pengguna*
- Tidak dibuka untuk umum karena memang tidak dirilis; pembatasan cukup dengan tidak membuka aksesnya. *Claude*

**5. Kenapa alat kantor Diskominfo menjadi jalur cadangan bila SaaS tidak terbukti?**
- Pelanggannya diri sendiri, jadi tidak perlu bukti kesediaan membayar. *Claude*
- Instansi biasanya sudah punya server, sehingga keberatan "sewa server hanya untuk menyimpan aplikasi Anthropic"
  hampir hilang; biaya API Claude tetap dibayar dengan cara apa pun. *Pengguna (keberatan), Claude (jawaban)*
- Kegagalan murah, dan pengguna pertama sekaligus pembuatnya. *Claude*

**6. Kenapa poin utamanya akuntabilitas, bukan integrasi atau kepintaran agen?**
- Kepintaran sama dengan Claude. Skill saja tidak memberi hak akses yang benar-benar dikunci, persetujuan berjenjang
  yang tidak bisa dilompati, jejak audit resmi, dan data bersama banyak pengguna. Skill mengatur cara AI bekerja;
  kontrol dan audit mengatur siapa boleh berbuat apa dan bagaimana dibuktikan. *Claude*
- **Koreksi:** paket organisasi (terutama Enterprise) sudah menutup sebagian kontrol akses dan audit. Yang belum
  ditemukan di sumber mana pun, dan masih hipotesis: peran yang dimiliki satu pejabat dengan persetujuan mengikat
  sebelum pekerjaan berpindah, persetujuan lewat WhatsApp, dan penyimpanan data di Indonesia (bagian 0.10). *Pengguna
  mengingatkan, Claude memeriksa*
- Di instansi, pertanyaan "siapa penanggung jawab saat ada kesalahan" paling menentukan. *Pengguna*
- Integrasi hanya salah satu kelebihan, bukan alasan utama. *Pengguna*

**7. Kenapa kasus ujinya pemeriksaan SPJ?**
- Hasilnya terukur (waktu, kesalahan tertangkap, dokumen dikembalikan). *Claude*
- Alurnya berjenjang dan nyata (PPTK, bendahara, PPK, verifikator) sehingga cocok dengan peran dan persetujuan. *Claude*
- Aturannya tertulis, sehingga hasil bisa dicocokkan dan dipertanggungjawabkan. *Claude*
- GPT sendiri memberi contoh ini, jadi mudah menjadi titik temu. *Claude*
- Hanya kasus uji; boleh diganti bila akses data dan narasumber kasus lain lebih mudah. *Claude*

**8. Kenapa eksperimen dulu sebelum membangun lebih jauh, dan kenapa ambangnya dikunci sebelum uji?**
- Investasi besar butuh bukti, dan ujinya murah (memakai Claude biasa, tanpa kode baru). *Claude dan GPT*
- Tanpa ambang yang dikunci lebih dulu, siapa pun bisa menafsirkan hasil sesuai posisinya. *Claude, ditegaskan GPT*
- Sepuluh SPJ hanya menunjukkan arah, bukan akurasi statistik. *GPT*

**9. Kenapa masalah, solusi AI, pembeli, dan wadah dinilai terpisah?**
- Bukti di satu lapis tidak membuktikan lapis lain: solusi AI yang bekerja dan ada yang mau membayar belum berarti
  MBUTI wadah yang tepat; bisa jadi aplikasi kecil atau Claude dengan skill sudah cukup. *GPT*

#### B. Rancangan konsep

**10. Kenapa satu role dipegang satu penanggung jawab manusia?**
- Kesalahan bisa ditelusuri ke orang yang memegang role. *Pengguna*
- Bukan satu orang mengelola seluruh kantor, melainkan satu orang mengelola satu role; bebannya tersebar sesuai
  jabatan sebenarnya. *Pengguna*
- Role dihubungkan ke pejabat nyata (mis. Kasubag Kepegawaian) agar AI bisa bertanya ke orang yang tepat dan
  jawabannya pasti. *Pengguna*

**11. Kenapa organisasi yang menyewa dan pejabat ikut dengan sukarela, bukan sewa perorangan?**
- Organisasi menyewa satu platform dan memakai berapa jabatan yang diperlukan (1 sampai banyak), sehingga bisa mulai
  kecil. *Pengguna*
- Sukarela per role supaya tidak ada yang dipaksa menanggung kerja AI; mau atau tidaknya pemilik role memang
  keputusan pemilik. *Pengguna*
- Alasan memilih sewa organisasi dibanding perorangan: kontrak, data, dan tanggung jawab melekat pada organisasi.
  *tersirat*

**12. Kenapa hasil dilaporkan dulu ke pemilik role sebelum lanjut ke role berikutnya?**
- Pemilik memeriksa sebelum diteruskan, sehingga kesalahan tidak menjalar ke role berikutnya. *Claude*
- Persetujuan itulah yang mengikat tanggung jawab dan menjadi bukti. *Pengguna dan Claude*

**13. Kenapa menunggu pemilik role bukan hambatan?**
- Untuk dokumen, pemeriksaan manusia memang fungsi yang diinginkan, berbeda dengan pemrograman yang lambat bila
  tiap langkah ditanyakan. *Pengguna*
- Pemilik bisa mendelegasikan "kerjakan semuanya, saya lihat hasilnya di akhir", sehingga agen tidak berhenti di
  tengah. *Pengguna*

**14. Kenapa agen hanya bertanya ketika data tidak ada di role atau dokumennya?**
- Agar pemilik tidak terus diganggu dan agen tidak menebak. *Pengguna*
- Kelemahannya: data yang ada tetapi ambigu atau bertentangan lolos tanpa pertanyaan. Karena itu ada **usulan**
  pemicu tambahan (data bertentangan, tindakan berdampak besar atau tidak bisa dibatalkan, keyakinan rendah). *Claude*

**15. Kenapa memakai WhatsApp sebagai kanal?**
- Pegawai sudah memakainya; tidak perlu belajar aplikasi baru, dan pemilik bisa menjawab dari ponsel. *Pengguna (tersirat)*
- Ketika ada kendala atau pertanyaan teknis, agen langsung bertanya ke orang nyata dan mendapat jawaban pasti. *Pengguna*

**16. Kenapa WhatsApp harus meminta konfirmasi dulu sebelum pekerjaan diteruskan?**
- Konfirmasi adalah titik tanggung jawab: tanpa pernyataan eksplisit dari pemilik, hasil AI bisa diteruskan
  padahal salah. *Pengguna dan Claude*
- Dari konfirmasi itu tercatat siapa menyetujui apa dan kapan, sehingga bila ada kesalahan, penanggung jawabnya jelas.
  *Pengguna*
- Konfirmasi juga dipakai untuk meminta kode (OTP) yang hanya diterima pemilik role. *Rencana sebelumnya (E6)*

**17. Kenapa persetujuan berupa kalimat, bukan klik tombol?**
- WhatsApp tidak resmi tidak punya tombol, sehingga persetujuan memakai kalimat ("oke, saya setuju"). Jalur resmi
  nanti punya tombol. *Pengguna*
- Kelemahannya: kalimat bisa ambigu. Karena itu ada kode dan tanya ulang (butir 19 sampai 21). *Claude*

**18. Kenapa satu nomor boleh dipakai beberapa role, dan kenapa nomor harus diverifikasi?**
- Pejabat yang sama bisa merangkap beberapa jabatan. *Pengguna*
- Yang penting pesan masuk dari nomor yang diverifikasi sistem, bukan nomor lain, supaya orang lain tidak bisa
  menyetujui. *Pengguna*
- Konsekuensinya satu nomor bisa membawa beberapa pekerjaan sekaligus, jadi pesan harus menyebut pekerjaan mana
  (kode). Batas: verifikasi membuktikan nomornya, bukan siapa yang memegang ponselnya. *Claude*

**19. Kenapa dua cara mengenali pekerjaan: balas (reply) dan kode kunci?**
- Pesan dari dua role bisa masuk bersamaan; sistem harus tahu "oke" menjawab yang mana. *Pengguna*
- Balas itu alami tetapi sering terlupa dan bergantung pada fitur pustaka; kode lebih tahan dan jelas di catatan
  audit. Maka dipakai keduanya. *Claude*

**20. Kenapa agen bertanya sampai jelas, dan tidak melanjutkan kalau masih ambigu?**
- Bila lupa kode atau balasan, agen bertanya "pekerjaan mana yang Bapak maksud?" sampai jelas. *Pengguna*
- Ambigu tidak boleh dianggap setuju, karena persetujuan palsu lebih merugikan daripada satu pertanyaan tambahan.
  *Claude (usulan)*

**21. Kenapa kode memuat dokumen dan versinya, dan catatan audit disimpan sistem sendiri?**
- Dokumen yang direvisi berbeda isinya; persetujuan versi lama tidak boleh berlaku untuk versi baru. *Claude (usulan)*
- Riwayat WhatsApp bisa terhapus atau tidak tersedia; bukti yang dipertanggungjawabkan harus ada di sistem sendiri.
  *Claude (usulan)*

**22. Kenapa WhatsApp tidak resmi dulu, resmi nanti, dan keduanya disediakan?**
- Masih uji coba dan belum mau ada biaya. *Pengguna (keputusan 27 November 2026)*
- Untuk dokumen instansi sungguhan jalur resmi lebih aman karena risiko nomor diblokir dan data sensitif. *Claude (usulan)*
- Kanal dibuat sebagai lapisan yang bisa diganti, supaya logika persetujuan, kode, dan audit tidak berubah. *Claude*

**23. Kenapa tanggung jawab keamanan dan penyebaran data dibagi dengan pemilik data?**
- Data memang tersimpan di sistem, tetapi begitu diunduh dan dibagikan, sistem tidak bisa mengendalikannya; pemegang
  akun harus menjaga akunnya. *Pengguna*
- Bagian yang dikendalikan sistem (hak akses, enkripsi, log) tetap tanggung jawab pengelola, sehingga ketentuan tidak
  menghapus kewajiban itu. *Claude*
- Catatan unduhan membantu pembuktian bila terjadi kebocoran. *Claude (usulan)*

**24. Kenapa selama hanya Diskominfo, cukup aturan internal dan bukan syarat dan ketentuan penuh?**
- Pegawai terikat aturan internal (SK atau SOP); ketentuan layanan penuh baru perlu bila ada pihak luar, dengan cek
  aturan pelindungan data pribadi dan lokasi data pemerintah. *Claude (usulan)*

**25. Kenapa perlu izin atasan dan aturan data sebelum dokumen sungguhan dimasukkan?**
- Isi dokumen dikirim ke layanan model luar; pada tier gratis, ketentuan Google mengizinkan isi permintaan dipakai
  untuk pengembangan produk mereka. Selama itu uji hanya dengan data contoh atau publik. *Rencana lama (bagian 12) dan Claude*

**26. Kenapa uji dimulai dengan dua role yang punya serah terima nyata?**
- Dengan satu role, MBUTI sama dengan Claude plus skill untuk satu orang. Nilai terhubung antar-role baru muncul
  bila minimal dua role bertukar pekerjaan. *Claude*

#### C. Posisi produk, pasar, dan data (diskusi lanjutan)

**27. Kenapa tidak bersaing langsung dengan Claude atau Anthropic?** Melawan perusahaan sebesar itu pasti kalah. MBUTI
memakai model lewat API, jadi kemampuan umum ikut dari sana, dan tenaga kita hanya untuk bagian yang tidak ada di
sana. *Pengguna*

**28. Kenapa tujuannya "bisa semua yang bisa Claude, ditambah yang tidak bisa Claude"?** Agar pengguna tidak merasa
kehilangan apa pun dibanding Claude, sementara pembedanya jelas. Kemampuan umum tidak dibangun ulang. *Pengguna dan Claude*

**29. Kenapa tidak menjanjikan "paham instansi Anda"?** Tiap instansi bekerja berbeda (pemerintahan, pertambangan,
properti, dan lainnya), sehingga janji itu tidak bisa ditepati. Yang bisa dijanjikan: MBUTI mempelajari instansi dari
unggahan dan tanya jawab. *Pengguna*

**30. Kenapa tidak ada mesin khusus per sektor?** Agar fleksibel dan umum untuk semua jenis pengguna; unggahan berkas
dan manual book membuatnya dinamis. Bahwa fleksibilitas saja bukan pembeda (Claude juga bisa) tetap diakui, jadi
pembedanya di tempat lain. *Pengguna dan Claude*

**31. Kenapa relasi antar-role menjadi pembeda?** Claude yang dipakai pegawai bekerja sendiri-sendiri di laptop
masing-masing tanpa integrasi antara Claude si A dan si B. Di MBUTI, surat disusun, diperiksa, dan diteruskan secara
otomatis antar-role, dengan pemilik manusia di tiap simpul. *Pengguna*

**32. Kenapa pasar pemerintah menjanjikan?** Tenaga administrasi tidak bisa ditambah lewat alih daya, sedangkan
pekerjaan tetap ada. Pegawai yang santai cukup memeriksa dan mengoreksi, dan itu cocok dengan cara kerja persetujuan.
Perbandingan gaji dengan langganan mudah dipahami pembeli. *Pengguna; Claude menguatkan sebagai hipotesis*

**33. Kenapa harga dan anggaran bukan penghalang?** Sewa aplikasi diperlakukan seperti langganan internet: boleh
selama tercantum di SSH atau SBU, dan harganya bisa diusulkan tiap tahun sebelum penganggaran dan saat perubahan
anggaran. Siklus anggaran berlaku untuk SaaS apa pun. *Pengguna; Claude menerima koreksinya*

**34. Kenapa pejabat mau atau tidaknya bukan risiko produk?** Pemakaian sukarela per role. Yang tidak memakai tidak
merugikan siapa pun; yang memakai harus mendapat manfaat. *Pengguna*

**35. Kenapa kualitas AI dianggap urusan rancangan, bukan urusan pasar?** Hasilnya ditentukan cara aplikasi dirancang
(rujukan, pemeriksa, persetujuan, bertanya saat ragu), dan itu dikerjakan pengguna bersama Claude. *Pengguna*

**36. Kenapa ada peringatan tanggung jawab di awal?** Pengguna yang santai berisiko hanya menyetujui tanpa memeriksa.
Peringatan memperjelas bahwa pemilik menanggung hasilnya. Catatan apa yang ditampilkan saat setuju membantu
pembuktian. *Pengguna; Claude (usulan catatan)*

**37. Kenapa menyiapkan model privat (Qwen) di samping Gemini?** Dengan Gemini lewat API, isi dokumen dikirim ke
server Google, dan lokasi pemrosesannya tidak terjamin di Indonesia. Model di server sendiri atau di wilayah Indonesia
menjaga data tetap di dalam negeri. *Pengguna*

**38. Kenapa sewa cloud tidak dilarang?** Menurut pengguna, aturannya mengharuskan data diproses di pusat data di
Indonesia, bukan memilikinya sendiri. Google dan Microsoft punya pusat data di Indonesia, dan PDNS belum melayani
komputasi AI. Belum diverifikasi. *Pengguna*

**39. Kenapa modelnya disediakan dulu, perangkat kerasnya belakangan?** Menyediakan model adalah kerja perangkat
lunak yang tidak butuh modal besar; keputusan beli perangkat keras atau sewa bisa menyusul. GPU pribadi hanya rencana,
tidak diklaim. *Pengguna*

**40. Kenapa paket swasta tidak dibuat dulu?** Pesanan swasta baru pengandaian; paket isinya berbeda dan membangunnya
tanpa pesanan membuat tenaga tersebar. Bila ada pesanan nyata, itu bukti permintaan paling berharga dan dilayani
sebagai pilot terkendali. *Claude; Pengguna setuju*

#### D. Jawaban singkat untuk wawancara

**"Kenapa tidak pakai Claude saja?"** Untuk analisis satu dokumen, Claude saja cukup, dan saya sudah mengujinya
untuk SPJ. MBUTI hanya masuk akal bila ada kebutuhan yang tidak dipenuhi skill maupun paket organisasi Claude dan
ChatGPT: persetujuan yang mengikat pada pemilik role, kanal WhatsApp, konteks dan data instansi di Indonesia, dan
harga yang cocok untuk anggaran daerah. Itu yang sedang saya uji, bukan saya asumsikan.

**"Apa bedanya dengan aplikasi persuratan atau workflow yang sudah ada?"** Di MBUTI, yang disetujui adalah hasil
kerja yang dikerjakan AI di tiap role, dengan pemilik role manusia yang menanggungnya. Ini masih hipotesis: buktinya
baru ada bila AI memang mengerjakan sesuatu yang tidak bisa ditutup aplikasi persetujuan biasa.

**"Kenapa persetujuan lewat WhatsApp?"** Kanal yang sudah dipakai pegawai, bisa dijawab dari ponsel, dan
menghasilkan bukti siapa menyetujui apa. Risikonya jawaban ambigu, jadi tiap pekerjaan punya kode, versi dicatat,
dan agen bertanya ulang sampai jelas.

**"Kenapa tidak langsung dijual sebagai SaaS?"** Belum ada bukti ada yang membutuhkan dan mau membayar. Saya
memilih memakainya sendiri di Diskominfo dulu, dan menjadikan SaaS keputusan terpisah yang menunggu bukti.

**"Apa kelemahan terbesarnya?"** Keunggulannya belum terbukti, platform AI umum terus berkembang, dan pemeliharaan
masih bergantung pada satu orang. Karena itu ada eksperimen dengan ambang yang dikunci sebelum investasi lebih besar.

### 0.10 Pembanding: paket organisasi Claude dan ChatGPT (dicari 2 Desember 2026)

Pertanyaan pengguna: bukankah Anthropic dan OpenAI juga punya paket untuk organisasi yang bisa dipakai bersama?
Jawabannya ya. Hasil pencarian (hanya mencakup AS; harga dan fitur cepat berubah, periksa ulang sebelum dipakai
sebagai dasar keputusan):

**Claude (Anthropic)**

- Paket **Team** dan **Enterprise**. Enterprise kini satu jenis kursi, per pengguna per bulan, ditagih tahunan;
  pemakaian ditagih terpisah dengan tarif API. Team diturunkan harganya Januari 2026; angka sekitar $20 per
  pengguna per bulan hanya dari sumber pihak ketiga dan bisa usang.
- Team dan Enterprise: batas pengeluaran, pengelolaan kursi mandiri, analitik pemakaian.
- Khusus Enterprise: Compliance API (log aktivitas, riwayat percakapan, isi berkas, disaring per pengguna dan
  waktu), kunci enkripsi yang dikelola pelanggan, inferensi khusus AS, konfigurasi HIPAA.
- Audit log dan SSO baru terbaca sebagai judul halaman bantuan; isinya belum diverifikasi. Sumber pihak ketiga
  menyebutnya fitur Enterprise. Detail proyek bersama belum ditemukan. Minimum kursi Enterprise belum pasti.

**ChatGPT (OpenAI)**

- **Business** (dulu Team): SSO (SAML), peran admin, konsol admin, penagihan terpusat, sekitar $20 sampai $25 per
  kursi per bulan (sumber tidak konsisten). Menurut halaman harga resmi, **tidak termasuk**: SCIM, kontrol akses
  berbasis peran, dan Compliance API; jadi audit log kemungkinan hanya di Enterprise.
- **Enterprise:** harga tidak dipublikasikan; sumber pihak ketiga menyebut audit log, kontrol akses berbasis peran,
  kunci enkripsi, dan residensi data.

**Kesimpulan untuk MBUTI**

1. Kontrol akses dan audit tingkat organisasi **sudah ada, terutama di paket Enterprise**, bukan di Team atau
   Business. Klaim bahwa itu "tidak ditutup Claude" harus dikoreksi untuk instansi yang mampu membeli Enterprise.
2. Harga Enterprise tidak transparan dan ditagih dalam dolar; itu mungkin celah untuk instansi daerah, tetapi belum
   terbukti.
3. **Belum ditemukan** di sumber mana pun (kosongnya hasil bukan bukti tidak ada): peran yang dimiliki satu pejabat
   dengan persetujuan yang mengikat sebelum pekerjaan pindah, persetujuan lewat WhatsApp, dan penyimpanan data di
   Indonesia.
4. Pembeda MBUTI menyempit menjadi: persetujuan mengikat per pemilik role, kanal WhatsApp, konteks instansi
   (tata naskah, SOP daerah, bahasa), residensi data, serta harga dan kontrak yang cocok untuk anggaran daerah.
   Semuanya masih hipotesis.
5. Lapis keempat eksperimen (bagian 0.5) dibandingkan dengan **Claude Enterprise dan ChatGPT Enterprise**, bukan
   hanya Claude biasa. Bila paket itu sudah cukup bagi Diskominfo, itu hasil yang sah dan MBUTI berhenti.

Sumber: halaman bantuan Claude (paket Enterprise, Team, dan pembaruan Team), halaman harga dan bantuan OpenAI
(ChatGPT Business dan Enterprise), serta TechTarget (ChatGPT Enterprise).

### 0.11 Posisi produk, pasar, dan data (diskusi lanjutan 2 Desember 2026)

**Rumusan kerja posisi** (bukan klaim ke luar, belum diuji): "Pekerja AI yang dibentuk dari uraian jabatan dan SOP
Anda sendiri lewat tanya jawab, bekerja di aplikasi Anda, dan setiap hasilnya disetujui pemilik role lewat WhatsApp,
dalam alur yang terhubung antar-role."

**Tiga golongan, agar tidak berayun:**

1. **Berbeda dari Claude:** kerja langsung di aplikasi web milik pengguna lewat brankas akun, OTP, dan persetujuan
   sebelum mengubah data (sudah dibangun); persetujuan oleh pemilik role lewat WhatsApp dengan kode dan catatan
   sendiri (belum dibangun); relasi antar-role yang berjalan otomatis (sudah ada di mesin).
2. **Mirip dengan Claude:** mengunggah dokumen dan manual book; pembentukan role lewat tanya jawab (Claude Projects
   bisa versi sederhananya; yang lebih di MBUTI hanya strukturnya, yaitu sampai Final dan versi tercatat). Bukan alasan
   utama orang memilih MBUTI.
3. **Belum bisa dijawab siapa pun:** apakah orang cukup peduli pada golongan 1 sampai mau memakainya. Jawabannya
   hanya dari pemakaian nyata.

**Urutan pembeda:** (1) relasi antar-role dengan pemilik manusia; (2) persetujuan lewat WhatsApp; (3) kerja di
aplikasi web; (4) pembentukan role terstruktur (pendukung); (5) skill spesifik yang sudah jadi, teruji, dan dirawat
(pembeda hanya bila memang demikian, karena orang pandai juga bisa menulis skill sendiri); (6) rupiah, bahasa, dan
data di Indonesia.

**Hipotesis pasar (sektor pemerintah):** tenaga administrasi tidak bisa ditambah, pekerjaan tetap ada, MBUTI
mengambilnya, pejabat memeriksa, alurnya terhubung antar-role, dan pembelian lewat pos sewa jasa aplikasi (SSH atau
SBU). Faktanya (alih daya terbatas, lokasi data, SSH) berasal dari penjelasan pengguna dan belum diverifikasi Claude.

**Jalur model dan lokasi data**

| Jalur | Catatan |
|---|---|
| Model API di wilayah Indonesia dari penyedia besar | Paling mudah bila modelnya tersedia di sana; perlu dicek |
| Qwen di GPU sewaan di wilayah Indonesia | Data tetap di Indonesia; biaya sewa dan kualitas diuji |
| Qwen di server sendiri | Biaya awal besar; menunggu tabungan; tahap berikutnya |

Gemini tier gratis tetap hanya untuk data contoh atau publik. Menyediakan model lokal berarti juga mengganti bagian
yang kini memakai Gemini: embedding, pembacaan gambar, dan pencarian internet.

**Yang oleh pengguna dinyatakan bukan risiko lagi:** pejabat mau atau tidak (sukarela), batas harga (diusulkan lewat
SSH atau SBU), siklus anggaran (berlaku untuk SaaS apa pun), dan lokasi data (tinggal memilih penyedia di wilayah
Indonesia).

### 0.12 Analisis harga (usulan analis, 2 Desember 2026)

Pengguna meminta Claude menjadi analis dan mencatat langsung. Semua angka di bawah **dihitung dari asumsi rancangan
D2** (kurs Rp18.000; biaya per langkah Rp134 untuk profil ringan dan Rp446 untuk profil Teliti; server per pelanggan
Rp70.000; pendampingan Rp100.000 per jam; pajak dan administrasi 5 persen; penjualan 10 persen) dan belum diuji dengan
pelanggan. Harga final menunggu hasil wawancara.

**Tiga patokan**

1. **Lantai (biaya).** Pemakaian wajar sekitar 44 langkah per role per bulan (bersumber dari hitungan D2: 25 role
   sekali sehari sekitar 1.100 langkah). Biaya model per role per bulan: sekitar Rp5.900 (profil ringan) sampai
   Rp19.600 (Teliti). Pemakaian berat, misalnya lima tugas sehari dengan tiga langkah, sekitar 330 langkah: Rp44.000
   sampai Rp147.000 per role. Karena itu biaya model harus dibatasi oleh **kredit AI** per paket, bukan ditanggung
   penuh oleh harga langganan.
2. **Pembanding.** Satu kursi Claude Team sekitar $20 per bulan, setara kira-kira Rp360.000 (sumber pihak ketiga,
   bisa usang); ChatGPT Business sekitar $20 sampai $25. Itu harga per orang, bukan per role yang saling terhubung.
3. **Nilai (langit-langit).** Contoh dari pengguna: gaji pegawai Rp3.000.000 per bulan. Bila satu role menggantikan
   seperempat pekerjaan administrasi seorang pegawai, nilainya sekitar Rp750.000 per bulan. Aturan praktis (heuristik,
   bukan data): pelanggan nyaman membayar sebagian kecil dari nilai yang diterima, jauh di bawah setengahnya.

**Pola harga yang sudah ada di D2 ternyata mendekati linear:** kira-kira Rp150.000 dasar ditambah Rp40.000 sampai
Rp50.000 per role (10 role Rp599.000; 25 role Rp1.490.000; tambahan 10 role Rp400.000). Biaya per role dari
langganan (Rp40.000 sampai Rp50.000) jauh di atas biaya model pemakaian wajar (Rp6.000 sampai Rp20.000), jadi aman
pada pemakaian wajar, dan pemakaian berat dijaga oleh kredit.

**Tangga harga usulan** (tugas diperkirakan tiga langkah; kapasitas dihitung dari biaya per langkah di atas)

| Paket | Per bulan | Role (pakai browser) | Kredit AI | Kapasitas tugas per bulan (profil ringan / Teliti) | Pendampingan | Sisa terburuk |
|---|---|---|---|---|---|---|
| Uji coba 14 hari | Gratis | 3 (0) | 30 tugas | 30 | Tidak ada | Biaya uji coba |
| **Mulai** (baru) | Rp399.000 | 5 (1) | Rp50.000 | sekitar 120 / 37 | 30 menit saat pasang | sekitar Rp169.000 (42%) |
| Unit | Rp599.000 | 10 (3) | Rp100.000 | sekitar 245 / 75 | 1 jam | Rp228.000 (38%, D2) |
| Instansi | Rp1.490.000 (tahunan Rp1.240.000 per bulan) | 25 (10) | Rp300.000 | sekitar 745 / 224 | 2 jam | Rp633.500 (43%, D2) |
| Tambah 10 role | Rp400.000 | +10 | +Rp100.000 | +245 / +75 | Tidak ada | Rp179.000 (45%, D2) |

- **Mulai** dibuat agar harganya setara satu kursi Claude Team tetapi isinya lima role yang saling terhubung, dan
  selaras dengan "beberapa ratus ribu" yang disebut pengguna. Perhitungan sisanya: Rp399.000 dikurangi server
  Rp70.000, kredit Rp50.000, pendampingan 30 menit Rp50.000, dan 15 persen pajak serta penjualan (sekitar Rp60.000).
- **Harga tahunan** dibuat rapi sebagai jumlah tetap (diskon sekitar 17 persen seperti pola D2): Mulai sekitar
  Rp3.970.000, Unit sekitar Rp5.960.000, Instansi Rp14.880.000 per tahun. Alasannya, anggaran pemerintah disusun
  tahunan, sehingga satu angka tahunan lebih mudah diusulkan.
- **Kredit tambahan** dijual dengan markup sekitar 30 persen di atas biaya, untuk menutup pajak dan penjualan
  serta sedikit margin, supaya pemakaian berat tidak merugikan.
- Pemakaian wajar 25 role (sekitar 367 tugas per bulan) tertutup oleh kredit profil ringan (sekitar 745 tugas), tetapi
  tidak oleh profil Teliti (sekitar 224 tugas). Pelanggan yang memilih profil Teliti untuk semua role membeli kredit
  tambahan.

**Titik impas.** Dengan asumsi biaya tetap Rp25 juta per bulan (angka lama D2, belum diganti angka nyata), paket
Mulai butuh sekitar 114 sampai 148 pelanggan. Bila dijalankan sendirian dengan biaya tetap jauh lebih kecil, misalnya
Rp5 juta per bulan, kebutuhannya sekitar 23 sampai 30 pelanggan Mulai. Biaya tetap yang nyata harus dihitung ulang.

**Bila memakai model lokal (Qwen).** Biaya model berubah dari per langkah menjadi sewa GPU tetap per bulan. Rumus
titik impasnya: biaya sewa GPU per bulan dibagi biaya API per langkah sama dengan jumlah langkah per bulan yang
membuat sewa lebih murah. Di bawah jumlah itu, API lebih murah; di atasnya, sewa GPU lebih murah. Angkanya menunggu
penyedia di wilayah Indonesia dipilih. Harga paket untuk pelanggan yang datanya harus di Indonesia perlu
dihitung terpisah.

**Cara mengujinya (masuk wawancara).** Tanyakan empat harga untuk kebutuhan satu unit dengan lima atau sepuluh role:
terlalu murah sampai tidak dipercaya, murah, mulai mahal, dan terlalu mahal. Dari jawaban beberapa orang, titik
tengahnya menjadi harga yang dipegang. Tanyakan juga apakah harga itu masuk akal bila dibandingkan dengan gaji
pegawai yang pekerjaannya diambil alih.

**Yang tidak bisa dihitung dari sini:** kesediaan membayar sebenarnya, harga pesaing lokal, dan pos SSH atau SBU
yang cocok. Ketiganya dijawab oleh wawancara dan pengecekan langsung.

### 0.13 Hasil pekerjaan berikutnya (2 Desember 2026, dikerjakan tanpa bertanya)

Empat tahap dikerjakan berurutan sesuai usulan di bagian 0.7. Keputusan yang diambil sendiri dicatat di tiap tahap
beserta alasannya. Yang di sini **tidak memutuskan lanjut atau berhenti**; itu keputusan pengguna.

#### Tahap 1: eksperimen SPJ sintetis

**Bahan** (folder `eksperimen/spj/`): 10 SPJ fiktif (`berkas/SPJ-01.pdf` sampai `SPJ-10.pdf`, dibuat oleh
`buat_spj.py`), `kunci_jawaban.json`, `aturan_pemeriksaan.md` (aturan fiktif tujuh pasal),
`uraian_jabatan.md`, `DEFINISI.md` (definisi dan ambang), dan `nilai.py` (penilai mekanis). Definisi, ambang,
penilai, dan kunci dikomit (`dabe6b1`) **sebelum** model dijalankan. Kunci: 2 SPJ bersih (01 dan 07) dan 8 SPJ
bermasalah dengan 10 kesalahan (6 kritis: 2 nominal, 2 ganda, 2 tanggal; 4 tidak lengkap, termasuk satu tanpa
meterai dan dua pada SPJ 10).

**Cara menjalankan.** Role "Sinta, Pemeriksa SPJ Kegiatan" dibentuk lewat alur pembentukan yang ada (uraian jabatan
diunggah, analisis, pertanyaan dijawab dengan satu jawaban tetap, Final), aturan diunggah sebagai pengetahuan
organisasi (diolah dan di-embedding), lalu tiap SPJ dilampirkan sebagai PDF ke satu tugas (`scripts/eksperimen_spj.py`,
database uji sekali pakai `mbuti_spj_test`). Tiap SPJ dijalankan sekali. Model Gemini profil seimbang
(`gemini-3.5-flash-lite`, tier gratis); formasi role jatuh ke model cadangan karena `gemini-4-hydrogen` sedang 503.
Sekitar 6.000 token dan 25 detik per SPJ.

**Hasil (Gemini, definisi dan ambang tidak diubah)**

| Indikator | Ambang | Hasil | Lolos |
|---|---|---|---|
| False positive per temuan | paling banyak 10% | 9 dari 11 temuan (81,8%) | Tidak |
| SPJ dinilai membantu | minimal 8 dari 10 | 1 dari 10 (hanya SPJ 03) | Tidak |
| Kesalahan kritis terlewat | 0 | 5 dari 6 | Tidak |

Rincian per SPJ ada di `hasil/gemini.nilai.json`, keluaran mentah di `hasil/gemini.json`.

**Kelemahan yang ditemukan** (dibaca dari keluaran, bukan alasan untuk mengubah angka di atas):

1. Role hampir selalu menulis **satu temuan saja** per SPJ walau kuncinya punya lebih; kesalahan kedua dan seterusnya
   tidak pernah muncul (SPJ 08 punya dua, ditemukan nol).
2. **Temuan "daftar hadir hanya paraf" palsu** muncul pada 6 SPJ (01, 02, 04, 05, 08, 09), termasuk SPJ 01 yang bersih; pada SPJ 02, 04, 08, dan 09 itu bahkan satu-satunya
   temuan yang ditulis. Penyebab yang paling
   mungkin ada pada bahan, bukan hanya model: tanda tangan pada PDF buatan saya digambar sebagai teks bergaris
   (`~Nama~`), sehingga dibaca sebagai paraf. Ini kelemahan SPJ sintetis, dan tidak bisa dipastikan tanpa uji ulang
   dengan tanda tangan berbentuk gambar.
3. **Jenis temuan sering salah label** walau isinya benar: SPJ 04 (nota NT-0512 bertanggal 27 Mei di luar periode)
   dan SPJ 06 (kuitansi 3.020.000 lawan nota 3.200.000) sama-sama ditulis `TIDAK_LENGKAP`. Menurut definisi yang
   dikunci, keduanya bukan temuan benar. Bila jenis diabaikan dan hanya isi yang dinilai (pembacaan tambahan oleh
   Claude, **bukan** penilaian kunci dan tidak dipakai untuk ambang), dua kesalahan kritis itu terdeteksi, sehingga
   yang terlewat menjadi 3 dari 6; false positive dan angka "membantu" tetap jauh dari ambang.
4. **Pasal rujukan sering keliru** (mis. GANDA dirujuk ke Pasal 2, tanggal ke Pasal 5b), tanda bahwa potongan aturan
   yang diambil pencarian tidak selalu memuat pasal yang tepat. Aturan hanya tujuh pasal pendek; pencarian potongan
   seharusnya bisa memuat semuanya, jadi ini perlu diselidiki, bukan diterima.
5. Satu temuan palsu pada SPJ 07 (SPPD "tanpa bukti transportasi") padahal tiket TK-0801 ada, dan satu pada SPJ 05 yang
   menyalahkan kuitansi untuk daftar hadir.
6. Model yang dipakai kecil (flash-lite, tier gratis) dan halaman dibaca sebagai gambar; angka pada gambar adalah
   titik lemah umum. Dari satu putaran 10 SPJ tidak bisa disimpulkan bahwa pendekatan itu sendiri gagal atau
   berhasil; yang bisa disimpulkan hanya bahwa konfigurasi ini, dengan definisi dan ambang yang dikunci, tidak lolos.

**Yang belum dilakukan sengaja:** tidak ada putaran kedua atau perbaikan prompt untuk mendapat angka lebih baik
(bertentangan dengan aturan eksperimen). Perbaikan yang masuk akal (tanda tangan berbentuk gambar, format temuan yang
dipaksa lewat skema, pemeriksaan satu pasal per langkah, model lebih besar) adalah eksperimen baru dengan ambang yang
sama, dan keputusannya milik pengguna.

#### Tahap 2: persetujuan lewat WhatsApp (E6 diperluas)

Dibangun utuh: halaman data contoh, kontrak, backend, uji. Kontrak: `admin/API_CONTRACT.md` bagian 23.

**Yang dibangun**

- **Nomor dan kode.** Nomor milik anggota, diverifikasi dengan kode enam angka yang dikirim ke nomor itu; satu nomor
  terverifikasi hanya milik satu anggota; satu nomor boleh dipakai beberapa role (pilihan nomor per role, bawaan
  nomor pertama pemilik). Tiap `Approval` yang ditujukan ke anggota bernomor membuat permintaan berkode `K014` dengan
  versi hasil yang diperiksa.
- **Dua cara mengenali pekerjaan**: balasan (reply) pada pesan MBUTI, dan kode atau tagar (`#SETUJU-K014`,
  `#REVISI-K014 catatan`, `#TOLAK-K014 alasan`, atau kalimat yang memuat kode).
- **Ambigu tidak pernah setuju.** Tanpa kode atau balasan, beberapa pekerjaan menunggu, kode asing, kalimat bersyarat,
  pertanyaan, isyarat bertentangan, balasan dan kode yang berbeda, serta revisi atau tolak tanpa catatan: agen bertanya
  dengan menyebut pilihan dan pekerjaan ditahan.
- **Versi**: revisi membuat versi dan kode baru; kode lama dijawab dengan penjelasan (diputuskan, diganti, atau
  dibatalkan karena tugas dihentikan).
- **Konfirmasi dan catatan sendiri** (`approval_records`): siapa, nomor, keputusan, kode, versi, jalur, isi pesan, apa
  yang ditampilkan, kapan. Keputusan lewat aplikasi juga dicatat.
- **Isi dokumen tidak dikirim**: hanya kode, ringkasan pendek (pertanyaan sistem), dan tautan; untuk alasan yang bisa
  memuat data aplikasi, ringkasannya umum.
- **Gerbang pemilik** per role dan **delegasi** ("kerjakan semuanya, saya lihat di akhir", `#SERAHKAN-K014`): relasi
  berikutnya berjalan tanpa bertanya, dan hasil akhir dilaporkan dulu ke pemilik (`final_review`) sebelum tugas selesai.
- **Pengingat jarang**: sekali setelah 24 jam, tidak diulang.
- **Peringatan tanggung jawab** (pop-up di halaman role, per penanggung jawab, per versi teks) dan **catatan unduhan**
  (hasil tugas, berkas pengetahuan, berkas dari aplikasi).
- **Kanal bisa diganti**: `mock` (wajib untuk uji, bawaan), `unofficial` (layanan `whatsapp-gateway/`, pustaka Baileys
  berlisensi MIT, layanan Node terpisah), dan `official` (Cloud API Meta: kirim, verifikasi webhook, tanda tangan
  HMAC; belum tersambung ke akun).

**Keputusan yang saya ambil sendiri, dan alasannya**

1. *Nomor milik anggota, bukan role*; role hanya memilih nomor milik pemiliknya. Alasan: identitas pengirim harus
   satu orang agar pesan "sah"; "satu nomor beberapa role" terjadi dengan sendirinya.
2. *Kode per persetujuan (`K` + nomor urut), versi disertakan*, bukan satu kode per tugas. Alasan: satu tugas bisa
   punya beberapa persetujuan sekaligus; revisi harus membatalkan persetujuan lama tanpa menyentuh yang lain.
3. *Pesan dari nomor tak terverifikasi tidak dijawab sama sekali.* Alasan: tidak membocorkan keberadaan sistem dan
   tidak bisa dipakai membanjiri atau menyelidiki.
4. *Pembaca maksud berbasis aturan kata, bukan model.* Alasan: keputusan yang mengikat tidak boleh bergantung pada
   tebakan model; yang tidak jelas menjadi pertanyaan, jadi kesalahan paling jauh berupa pertanyaan tambahan.
5. *Tanpa kode atau balasan selalu ditanya, bahkan bila hanya satu pekerjaan menunggu.* Alasan: sesuai aturan yang
   disepakati ("tanpa kode atau balasan" dan "beberapa pekerjaan" sama-sama tidak jelas), dan menutup salah sasaran.
6. *Pesan keluar dicatat di database dulu, dikirim worker* (penyapu 60 detik); kanal tiruan langsung dianggap
   terkirim. Alasan: transaksi mesin tidak boleh gagal karena Redis atau WhatsApp, dan pesan tidak hilang.
7. *Delegasi hanya berlaku untuk satu tugas dan hanya untuk persetujuan meneruskan hasil (`requires_approval`).*
   Alasan: izin "kerjakan semuanya" tidak boleh meluas ke tindakan lain (mengubah data di aplikasi, eskalasi).
8. *Pengingat sekali.* Alasan: aturan "jarang, tidak berulang-ulang"; angkanya bisa diubah lewat konfigurasi.
9. *Peringatan tanggung jawab dicatat tetapi tidak memblokir server*; pop-up di frontend. Alasan: memblokir tugas
   dari sisi server akan mematahkan jalur terjadwal yang tidak punya layar.
10. *Catatan persetujuan tidak menyimpan isi dokumen*, hanya teks pesan, tautan, dan sidik jari hasil pada jalur
    aplikasi. Alasan: catatan audit tidak boleh menjadi salinan data sensitif kedua.

**Teruji.** Backend: 16 tes integrasi (`tests/integration/test_whatsapp.py`: verifikasi nomor; persetujuan lewat kode
dan lewat balasan; pesan ambigu menahan pekerjaan; **dua pekerjaan bersamaan pada satu nomor**; nomor tak
terverifikasi; **persetujuan untuk versi lama**; delegasi sampai hasil akhir; gerbang pemilik; tugas dihentikan;
nomor per role dan berbagi; simulator dan hak akses; pengingat; webhook dan antrean kanal tidak resmi; peringatan
dan catatan unduhan; keputusan aplikasi tercatat), 23 tes pembaca maksud, 7 tes kanal. Frontend: `tsc`, `eslint`, dan
`next build` lolos; halaman diperiksa di peramban pada mode data contoh (nomor, aturan role, permintaan, simulator:
pesan tanpa kode ditanya, `#SETUJU-K014` dicatat).

**Tidak bisa dikerjakan di komputer ini, langkah manualnya ada di README bagian WhatsApp:** menautkan nomor WhatsApp
sungguhan (memindai QR dari ponsel) untuk kanal tidak resmi; mendaftarkan akun, nomor, dan templat pesan di Meta
untuk kanal resmi. Kode `whatsapp-gateway/` hanya diperiksa sintaksnya (`node --check`); `npm install` dan sambungan
ke WhatsApp belum dicoba.

**Belum dikerjakan sengaja:** templat pesan resmi untuk di luar jendela 24 jam; tombol balasan (kanal resmi mendukungnya,
kode kata menjadi cadangan); persetujuan yang butuh jawaban teks (`app_question`) lewat WhatsApp; ketentuan layanan
dan aturan internal tertulis; kolom kode WhatsApp di halaman Persetujuan.

#### Tahap 4: bahan wawancara dan harga

Satu berkas: `eksperimen/wawancara_dan_harga.md`. Isinya pertanyaan untuk 3 sampai 5 calon pengguna (masalah
administrasi yang menumpuk, pekerjaan eks non-ASN, kesediaan menanggung hasil, keberatan terhadap data, alur
antar-role), lembar catatan, format penilaian hasil yang sebanding dengan definisi eksperimen SPJ, dan pertanyaan
empat harga untuk lima dan sepuluh role beserta cara membacanya. Wawancaranya sendiri belum dilakukan.

#### Tahap 3: model lokal (Qwen)

**Dibangun** (kontrak bagian 24, README bagian Model lokal): penyedia `LLM_PROVIDER=local` dan
`EMBEDDING_PROVIDER=local` lewat sambungan gaya OpenAI, sehingga Ollama, llama.cpp, dan vLLM sama-sama bisa dipakai
(`app/services/llm/local.py`). Pengaturan di `.env`: `LOCAL_LLM_BASE_URL`, `LOCAL_LLM_MODEL`, `LOCAL_LLM_VISION`,
`LOCAL_EMBEDDING_MODEL`, dan lainnya; Pengaturan > Model AI menampilkan penyedia lokal. Pengganti bagian yang memakai Gemini:

| Bagian | Pengganti lokal |
|---|---|
| Menulis jawaban | Model lokal; skema JSON lewat `response_format`, dengan cadangan `json_object`; gambar halaman dikirim bila model multimodal |
| Embedding dokumen | Model embedding open source (`qwen3-embedding:0.6b`); dimensi skema tetap 768, vektor 1024 dipotong lalu dinormalkan (embedding Matryoshka); migrasi aman lewat `python -m scripts.embed_ulang` karena vektor antar-penyedia tidak sebanding |
| Pembacaan halaman bergambar | Model multimodal menyalin teks halaman, lalu teksnya di-embedding; tanpa model multimodal hanya keterangan halaman |
| Pencarian internet | Dimatikan pada profil lokal |
| Biaya | Nol rupiah |

**Keputusan sendiri:** Ollama dipilih sebagai contoh karena paling praktis, tetapi kodenya tidak bergantung padanya.
Nama model Gemini dari katalog tidak dikirim ke server lokal (dipakai `LOCAL_LLM_MODEL`). Skema embedding tidak
diubah menjadi 1024 karena itu migrasi besar tanpa manfaat; pemotongan ke 768 cukup untuk Qwen3-Embedding.

**Dicoba di komputer ini dan batasannya.** Komputer pengembangan ini ternyata Mac M2 dengan RAM 8 GB dan disk sisa 11 GB,
**bukan** mesin dengan RTX 5090 (itu komputer lain milik pengguna). Muat di sini: Qwen3.5 4B (4,0 GB, multimodal) dan
Qwen3-Embedding 0,6B (0,6 GB). Hasil yang teramati: embedding bekerja (768 dimensi; pertanyaan relevan jarak kosinus
0,25 lawan 0,82 untuk topik asing, sama pola dengan Gemini); model 4B menjawab JSON sesuai skema dengan benar untuk soal
sederhana; panggilan pertama sekitar 53 detik karena memuat model. **Eksperimen SPJ dengan model lokal dimulai tetapi
dihentikan** atas permintaan pengguna (server Ollama akan dijalankan di komputer lain), sehingga **tidak ada angka
perbandingan Qwen dengan Gemini**. Ollama dan model sudah dihapus dari komputer ini. Untuk melanjutkan:

```bash
APP_ENV=testing TEST_DB_NAME=mbuti_spj_test LLM_PROVIDER=local EMBEDDING_PROVIDER=local \
  LOCAL_LLM_BASE_URL=http://ALAMAT-SERVER:11434/v1 LOCAL_LLM_MODEL=qwen3.5:27b \
  python -m scripts.eksperimen_spj jalankan --keluaran ../eksperimen/spj/hasil/qwen.json
python ../eksperimen/spj/nilai.py ../eksperimen/spj/hasil/qwen.json
```

(server Ollama dijalankan dengan `OLLAMA_CONTEXT_LENGTH=16384` atau lebih, karena bawaan 4096 terlalu kecil untuk
PDF beberapa halaman). Definisi dan ambang tetap yang di `eksperimen/spj/DEFINISI.md`. Batasan yang sudah diketahui:
pembentukan role dengan model kecil bisa gagal membuat JSON yang sah; mode berpikir dimatikan (`reasoning_effort=none`)
dan belum diukur pengaruhnya ke mutu; ambang jarak pencarian (`RETRIEVAL_MAX_DISTANCE`, `SEARCH_MAX_DISTANCE`)
dikalibrasi pada Gemini dan perlu diukur ulang untuk embedding lokal. Ini rencana pengembangan, bukan klaim ke calon pelanggan.

#### Ringkasan penutup

| Tahap | Status |
|---|---|
| 1. Eksperimen SPJ sintetis | Selesai dengan Gemini; ketiga ambang tidak lolos (false positive 81,8%; membantu 1 dari 10; 5 kesalahan kritis terlewat) |
| 2. Persetujuan lewat WhatsApp | Selesai dan teruji dengan kanal tiruan; sambungan akun sungguhan menunggu langkah manual |
| 3. Model lokal | Penyedia dan pengganti dibangun dan diuji; perbandingan SPJ lokal belum (menunggu server Ollama) |
| 4. Bahan wawancara dan harga | Selesai (`eksperimen/wawancara_dan_harga.md`); wawancaranya belum dilakukan |

Yang sengaja belum dikerjakan: deploy, email sungguhan, integrasi Toto-L, brankas (tidak diubah), perbaikan eksperimen
SPJ, perubahan halaman depan, dan paket harga D2.

### 0.14 Lanjutan: halaman depan, brankas, dan eksperimen SPJ putaran 2 (2 Desember 2026)

Permintaan pengguna: ubah halaman depan beserta paket harganya, lalu perbaiki brankas dan eksperimen SPJ, memakai Gemini.
Keputusan saya sendiri dan alasannya:

**Halaman depan dan harga.** Label "rencana, belum berlaku, belum dirilis" dipertahankan, sesuai keputusan "tidak
dirilis dan tidak diklaim". Tangga harga diganti mengikuti bagian 0.12: Uji coba (gratis, 3 role), **Mulai** Rp399.000
(5 role), Unit Rp599.000 (10 role), Instansi Rp1.490.000 (25 role), dengan kredit model AI Rp50.000, Rp100.000,
Rp300.000 dan pendampingan 30 menit, 1 jam, 2 jam; harga tahunan tampil sebagai total per tahun (Rp3.970.000,
Rp5.960.000, Rp14.880.000). **Biaya pasang dihapus** karena tangga 0.12 tidak memuatnya. Teks mengikuti posisi
bagian 0.11: persetujuan oleh pemilik role (aplikasi dan WhatsApp), catatan siapa menyetujui apa, alur antar-role;
peta jalan menyebut WhatsApp dan kerja di aplikasi web; kaki halaman menyebut "Belum dirilis". Tidak ada klaim
pemakaian atau pelanggan. Pembayaran dan paket di aplikasi tetap belum ada.

**Brankas.** Rancangan E4 (enkripsi, password tidak bisa dilihat lagi, verifikasi dua langkah untuk mengubah) **tidak
diubah**. Yang diperbaiki adalah yang dulu ditunda karena WhatsApp belum ada: saat role yang masuk ke aplikasi
diminta kode OTP (SMS atau email), penanggung jawab role diminta kodenya lewat WhatsApp dan cukup membalas angkanya
(`#OTP-O1A2B3 123456`, atau balasan berisi angka saja). Pengaman: hanya penanggung jawab, pemilik, atau admin;
hanya putaran yang sedang menunggu kode; satu kode sekali; angka kode **tidak disimpan** di catatan pesan; yang lewat
WhatsApp hanya kode sekali pakai, tidak pernah password atau kunci authenticator. Diuji (`test_whatsapp.py`).
Karena pesan melewati server Meta, kode OTP ikut lewat sana; itu sejalan dengan keputusan 27 November 2026
(WhatsApp untuk meminta dan menerima kode).

**Eksperimen SPJ putaran 2** (definisi, kunci, penilai, dan ambang sama; dikunci di `DEFINISI.md` sebelum jalan):
tanda tangan digambar sebagai goresan, uraian jabatan memerintahkan pemeriksaan Pasal 1 sampai 6 berurutan dengan
pemetaan pasal ke jenis, perintah tugas menyebut seluruh pasal, model `gemini-3.8-flash`. Perubahan ini langsung
menjawab kelemahan 1 sampai 3 putaran 1. Dilaporkan berdampingan dengan putaran 1.

**Hasil tiga putaran (Gemini `gemini-3.5-flash-lite`, definisi dan ambang sama, tiap putaran dikunci sebelum jalan)**

| Indikator | Ambang | Putaran 1 | Putaran 2 | Putaran 3 |
|---|---|---|---|---|
| False positive per temuan | paling banyak 10% | 81,8% (9 dari 11) | 60,0% (6 dari 10) | 33,3% (3 dari 9) |
| SPJ dinilai membantu | minimal 8 dari 10 | 1 | 2 | 6 |
| Kesalahan kritis terlewat | 0 | 5 dari 6 | 3 dari 6 | 2 dari 6 |
| Lolos ambang | | Tidak | Tidak | Tidak |

Berkas: `eksperimen/spj/hasil/gemini*.json` (keluaran), `*.nilai.json` (penilaian), `*.catatan.json` (token dan waktu).

**Yang membaik dan penyebabnya.** Putaran 2 (tanda tangan berupa goresan, urutan pasal dan pemetaan jenis, perintah
yang menyebut seluruh pasal) menurunkan temuan "paraf" palsu dan memperbaiki label jenis. Putaran 3 menaikkan
`MAX_IMAGES_PER_STEP` dari 6 ke 12 dan memberi lompatan terbesar. Temuan penting: **mesin membuang halaman lampiran ke-7
dan seterusnya tanpa pemberitahuan**, sehingga role memeriksa SPJ yang daftar hadir, SPPD, atau rincian biayanya
terpotong. Ini kelemahan produk (bukan hanya eksperimen): perlu pemberitahuan di linimasa dan di layar saat lampiran
terpotong, atau batas yang mengikuti jumlah halaman.

**Yang masih gagal pada putaran 3.** (1) Kesalahan hitung pada baris rincian (SPJ 02: 15 x 45.000 ditulis 765.000)
tidak terlihat. (2) SPJ 06: selisih kuitansi 3.020.000 lawan 3.200.000 **ditemukan**, tetapi jenisnya ditulis
`SELISIH` (bukan salah satu jenis yang diminta), jadi menurut definisi yang dikunci tidak dihitung dan
muncul sebagai false positive; isinya benar. (3) SPJ 05: SPPD yang tidak ada tidak dilaporkan; sebagai gantinya
muncul temuan meterai yang salah (kuitansi Rp4.650.000 tidak wajib bermeterai). (4) SPJ 08: meterai pada
kuitansi di atas Rp5.000.000 terlewat. (5) SPJ 02 mendapat temuan meterai yang salah, walau nominalnya di bawah
batas. Pola: model kecil (flash-lite, tier gratis) lemah pada hitungan dan pada syarat berambang angka.

**Pembacaan jujur.** Dalam tiga putaran angka bergerak ke arah yang benar, tetapi tidak satu pun lolos, dan tiap
putaran berikutnya dirancang setelah melihat hasil sebelumnya; karena itu putaran 2 dan 3 bukan bukti independen,
melainkan diagnosis yang dikunci per putaran. Perbaikan yang tersisa memerlukan keputusan pengguna: model lebih besar
(tier berbayar atau model lokal di server Ollama), pemeriksaan angka oleh kode (bukan model) sebelum role menulis
temuan, dan jenis temuan yang dipaksa lewat skema. Saya berhenti di putaran 3 agar tidak menyetel mengejar ambang.
Keputusan lanjut atau berhenti tetap milik pengguna.

**Perbaikan produk dari temuan eksperimen (3 Desember 2026).** Halaman lampiran di atas batas gambar kini diumumkan
(peristiwa linimasa `attachment_truncated`, dan peringatan sistem kepada role), dan batas bawaan naik dari 6 ke 12.
Teruji (`test_images.py`).

**Putaran 4: program menghitung, model menulis (3 Desember 2026).** `PRECHECK_NUMBERS=true`; selain itu sama dengan
putaran 3 (dikunci di `DEFINISI.md` sebelum jalan).

| Indikator | Ambang | Putaran 3 | Putaran 4 | Lolos |
|---|---|---|---|---|
| False positive per temuan | paling banyak 10% | 33,3% | **10,0%** (1 dari 10) | **Ya** (tepat di batas) |
| SPJ dinilai membantu | minimal 8 dari 10 | 6 | 6 | Tidak |
| Kesalahan kritis terlewat | 0 | 2 | **0** | **Ya** |

- **Semua kesalahan kritis (nominal, ganda, tanggal) ditemukan.** Yang masih terlewat hanya kelengkapan, yang tidak
  dihitung program: SPPD yang tidak ada (SPJ 05), meterai pada kuitansi di atas Rp5.000.000 (SPJ 08), dan daftar
  hadir hari kedua yang kosong (SPJ 10).
- **Satu-satunya false positive berasal dari kunci jawaban saya, bukan dari role.** Pada SPJ 02 role menulis selisih
  kuitansi Rp3.645.000 lawan rincian Rp3.735.000, dan itu benar; tetapi penanda di kunci memuat angka yang salah
  (3.825.000 dan 3.735.000, ditulis sebelum harga makan disesuaikan), sehingga temuan itu tidak cocok. Sesuai aturan,
  kunci tidak diubah setelah hasil terlihat; angka resmi tetap 10,0% dan 6 dari 10. Bila kunci benar, false positive
  menjadi 0 dan SPJ 02 dinilai membantu (7 dari 10); itu pembacaan tambahan, bukan hasil resmi. Kunci yang sama
  dipakai di semua putaran, jadi cacat ini ikut memengaruhi putaran 1 sampai 3 dengan cara yang sama.
- **Gangguan teknis**: koneksi ke database Neon terputus setelah SPJ 06. Skrip dijalankan ulang untuk SPJ 07 sampai
  10, dan karena itu role dibentuk ulang lewat alur yang sama (masukan sama; hasil pembentukan bisa sedikit berbeda).
- **Batas arsitektur ini**: pembaca program ditulis untuk tata letak SPJ fiktif ini; untuk dokumen nyata perlu
  pembaca per format atau pembacaan angka oleh model yang lalu dihitung program. Yang diuji adalah gagasannya: angka
  dihitung kode, kalimat ditulis model.

Langkah berikut yang masuk akal (keputusan pengguna): pemeriksaan kelengkapan juga oleh program (dokumen wajib per
jenis kegiatan, meterai di atas ambang), lalu satu putaran dengan SPJ fiktif **baru** yang belum pernah dilihat saat
merancang, agar hasilnya bukan hasil penyetelan.

**Putaran 5: set SPJ baru dari benih (3 Desember 2026).** Sistem putaran 4 ditambah pemeriksaan kelengkapan dan batas
biaya oleh program; 10 SPJ baru diundi program (`buat_spj_acak.py`, benih 20261203; 2 bersih, 9 kesalahan, 6 kritis).

| Indikator | Ambang | Putaran 4 (set lama) | Putaran 5 (set baru) | Lolos |
|---|---|---|---|---|
| False positive per temuan | paling banyak 10% | 10,0% | 27,3% (3 dari 11) | Tidak |
| SPJ dinilai membantu | minimal 8 dari 10 | 6 | 6 | Tidak |
| Kesalahan kritis terlewat | 0 | 0 | 1 dari 6 | Tidak |

**Pembacaan:** pada SPJ yang tidak dipakai saat merancang, hasilnya **turun**, jadi sebagian kenaikan putaran 4 adalah
hasil penyetelan pada set lama. Rincian sebab (dibaca dari keluaran, angka resmi tidak diubah):

1. Dua temuan yang isinya benar tidak menyebut angka atau nomor (A06, A07: "nominal kuitansi tidak sama dengan
   rincian" tanpa nominalnya), sehingga menurut definisi tidak bisa diverifikasi dan dihitung false positive; pada
   A07 itu juga membuat kesalahan kritis tercatat terlewat. Perbaikan yang wajar: role wajib menyalin angka dari hasil
   pemeriksaan program ke temuannya.
2. Satu false positive **disebabkan program saya** (A10): bila nota yang sama dilampirkan dua kali, program
   membandingkan jumlah di rincian dengan satu nota saja dan melaporkan selisih semu. Ini cacat program, perlu
   diperbaiki (nota bernomor sama harus dijumlahkan atau cukup dilaporkan sebagai ganda).
3. Kuitansi tanpa tanda tangan penerima (A05) terlewat: tanda tangan hanya bisa dilihat dari gambar, dan model kecil
   tidak menangkapnya setelah tulisan "(belum ditandatangani)" dihapus dari bahan.

**Kesimpulan untuk pengguna:** arsitektur "program menghitung, model menulis" jelas memperbaiki deteksi kesalahan
kritis (putaran 1: 5 terlewat; putaran 5: 1), tetapi pada set baru belum lolos ambang. Dua sumber kesalahan berikutnya
sudah diketahui (temuan tanpa angka, dan cacat program pada nota ganda). Memperbaikinya lalu menguji lagi
membutuhkan **set baru lagi** (benih lain), karena set ini sekarang sudah dilihat. Keputusan lanjut atau berhenti
milik pengguna.

**Putaran 6: set baru kedua (3 Desember 2026).** Perbaikan dari putaran 5 (nota bernomor sama dijumlahkan; role wajib
menyalin angka dari hasil program), diuji pada 10 SPJ baru dari benih 20261204 (2 bersih, 9 kesalahan, 3 kritis).

| Indikator | Ambang | Putaran 5 | Putaran 6 | Lolos |
|---|---|---|---|---|
| False positive per temuan | paling banyak 10% | 27,3% | **0%** (0 dari 9) | **Ya** |
| SPJ dinilai membantu | minimal 8 dari 10 | 6 | **8** | **Ya** |
| Kesalahan kritis terlewat | 0 | 1 | **0** (dari 3) | **Ya** |

**Pertama kalinya ketiga ambang lolos.** Yang masih terlewat: dua kuitansi tanpa tanda tangan penerima (B01, B04);
tanda tangan hanya bisa dilihat dari gambar, dan model kecil tidak menangkapnya.

**Batas yang harus dibaca bersama hasil ini** (bukan alasan untuk menolaknya, tetapi alasan untuk tidak
melebih-lebihkannya):

1. Set baru hanya baru **isinya** (angka, tanggal, nomor, kesalahan diundi); **tata letaknya sama** dengan dokumen yang
   dipakai menulis pembaca program. Pada SPJ nyata berformat lain, pembaca program tidak menghasilkan apa pun dan
   sistem kembali ke kemampuan model saja (putaran 3: false positive 33%, 2 kritis terlewat).
2. Set ini hanya memuat **3 kesalahan kritis**; "0 terlewat" dari 3 jauh lebih lemah daripada dari 6.
3. Sepuluh SPJ, satu model (`gemini-3.5-flash-lite`), satu kali jalan: bukan bukti statistik (bagian 0.5).
4. Aturan yang diperiksa program adalah aturan fiktif tujuh pasal; aturan sungguhan lebih banyak dan berbeda per
   instansi.

**Yang ditunjukkan hasil ini**: pemeriksaan SPJ yang angkanya dihitung program dan kalimatnya ditulis model **bisa**
mencapai ambang yang dikunci, pada dokumen yang bentuknya dikenali program. Pekerjaan nyata berikutnya bukan
menyetel model, melainkan **membaca SPJ nyata** (format bervariasi, pindaian): mengambil angka dari dokumen nyata,
lalu menghitungnya dengan program. Itu butuh contoh SPJ nyata yang disamarkan (bagian 0.5) dan keputusan pengguna.

---

### 0.15 WhatsApp dan email sungguhan, lalu diskusi dengan role (4 Desember 2026)

**Sudah berjalan dan dicoba dengan nomor sungguhan** (kontrak bagian 23):

- Email lewat Resend dengan domain beevoralabs.com (README bagian Email).
- Kanal tidak resmi tersambung: nomor MBUTI ditautkan lewat QR di Pengaturan > WhatsApp; Baileys 7 dengan versi
  WhatsApp Web terbaru; balasan dari ponsel terbaca.
- Hasil hanya dikirim bila diminta, ke nomor yang menerima permintaan itu. Bawaannya teks yang dirapikan untuk
  WhatsApp; bila diminta ("konversi ke pdf", "versi word-nya") berkas itu yang dikirim. Teks hasil dijadikan laporan
  oleh keterampilan dokumen yang sudah ada, sehingga berkasnya juga tampil di hasil tugas. Excel hanya bila role
  membuatnya dari data.
- Pesan bebas dipahami AI (lihat, setuju bila yakin, revisi, tolak, serahkan, tanya); tagar dibaca aturan pasti.
- Tanda dibaca dan "sedang mengetik" untuk nomor terverifikasi saja.

**Temuan uji 4 Desember, sudah dibetulkan:** berkas kadang tiba sebelum teks pengantarnya (kini selalu sesudahnya);
pertanyaan dijawab dengan templat kaku (diganti oleh diskusi di bawah).

**Temuan uji 5 Desember, sudah dibetulkan:** satu hasil Kyo diteruskan ke Koko (periksa merek, K003) dan Wekowa
(periksa klaim, K004). Kedua pesannya tampak kembar sehingga K003 ditolak karena dikira tugas lain, dan penolakan itu
menggagalkan seluruh tugas walau jalur Wekowa sudah disetujui dan selesai. Kini: pesan menyebut bahwa hasilnya
bercabang beserta kode jalur lain; menolak satu jalur hanya menutup jalur itu; tagar `#TOLAK-K003 ... K004` dibaca
sebagai keputusan K003. K003 dibuka lagi untuk diputuskan ulang. Sesudah K005 disetujui, balasan "Pekerjaan
diteruskan" keliru (tugasnya justru selesai), pertanyaan "diteruskan ke siapa?" dijawab templat, dan tidak ada kabar
selesai. Kini balasan menyebut keadaan sebenarnya, pertanyaan tanpa kode dijawab role untuk pekerjaan terakhir, dan
pemilik dikabari saat tugas selesai atau berhenti sendiri (kontrak 23).

**Diskusi dengan role lewat WhatsApp (disepakati final 4 Desember 2026; dibangun dan teruji hari itu, kontrak 23):**

1. Pesan yang bukan keputusan dijawab oleh **role itu sendiri, dengan namanya** ("*Kyo:* ..."), memakai instruksinya,
   hasil kerjanya, arahan tugas, keterampilannya, dan beberapa pesan terakhir. Templat hanya bila pesan benar-benar
   tidak bisa dipahami.
2. Diskusi **tidak pernah** dianggap keputusan. Permintaan perubahan yang muncul dari obrolan dicatat sebagai revisi
   lewat jalur yang ada.
3. Bila diminta sesuatu di luar keahliannya, role mencari jalan berurutan: (a) dirinya sendiri; (b) role lain di
   organisasi yang ada di alur tugas ini ("nanti Gadisti yang mengerjakan"); (c) role lain di luar alur (tugas baru atau
   sambungkan di Relasi); (d) keterampilan tersedia di MBUTI tetapi belum dipasang (tambahkan di Role > nama role >
   Bentuk); (e) belum disediakan MBUTI ("masih direncanakan", beserta pengganti bila ada). Role menawarkan "mau saya
   buatkan?"; permintaannya dicatat di `tool_requests`. Role hanya menyampaikan pilihan, tidak membuat tugas atau
   relasi sendiri.
4. Pengingat keputusan hanya sesekali, tidak di setiap balasan.
5. Biaya: model hemat (sekitar Rp26 per balasan; 1.000 balasan sekitar Rp26.000), **tidak dihitung** ke batas biaya
   organisasi, tetap dicatat untuk pengelola, dengan rem sekitar 50 balasan per nomor per hari.
6. Di halaman tugas ada bagian **"Diskusi WhatsApp (n)"**, tertutup secara bawaan dan bisa dibuka, dikelompokkan per
   pekerjaan dengan waktu.

**Tahap tersendiri, didiskusikan dulu: kemampuan dibuat oleh AI.** Kemampuan tidak hanya diambil dari katalog, tetapi
juga bisa dibuat AI, mis. diminta MCP agar role tersambung ke aplikasi lain. Usulan pembagian: (1) cara kerja (SOP,
langkah, templat) dibuat AI langsung dan aktif setelah pemilik setuju; (2) sambungan ke aplikasi yang sudah punya MCP
atau API resmi didaftarkan, tanpa menulis program; (3) program baru (server MCP sendiri, alat video) disusun AI sebagai
draf, diperiksa, lalu dijalankan di ruang terkurung dengan izin terbatas. Belum diputuskan.

---

### 0.17 Kemampuan baru dan brankas otomatis (diskusi 5 Desember 2026, final)

Lanjutan "kemampuan dibuat oleh AI" (bagian 0.15). Semua butir di bawah sudah dinyatakan final oleh pengguna.

1. **WhatsApp juga menjadi masukan perintah**, seperti mengobrol dengan Claude: bukan hanya keputusan dan diskusi,
   tetapi juga meminta sesuatu (mis. menyambungkan role ke aplikasi lain). **Pemasangan sambungan ke aplikasi lain
   cukup disetujui lewat WhatsApp** oleh pengelola organisasi. Cara kerja (SOP, langkah, templat) cukup disetujui
   pemilik role; program baru harus pengelola.
2. **Keterampilan baru boleh bersumber dari internet.** Alat yang sudah ada di MBUTI tetap diutamakan. Bila tidak
   ada, role boleh mencarinya di internet dan menyampaikannya apa adanya ("keterampilan ini saya temukan di ...").
   Yang disimpan hanya keterampilan yang **disepakati bersama oleh pengguna role dan role-nya** (hasil diskusi), beserta
   sumbernya, tanggal diambil, dan penyetujunya. Yang disimpan hanya teks (langkah, aturan, templat); program atau
   skrip di dalamnya tidak dijalankan. Isinya ditampilkan utuh untuk diperiksa sebelum disimpan, dan kalimat yang
   tampak seperti perintah tersembunyi ditandai.
3. **Brankas: pilihan per isian.** Tiap isian brankas (alamat, akun, sumber OTP) punya dua pilihan yang terpisah:
   - **Cara akses:** *otomatis* (role langsung masuk, termasuk OTP) atau *tanya dulu* (role bertanya lewat WhatsApp,
     mis. "Pak, boleh saya akses e-Kinerja Anda untuk mengisi laporan harian?"; dibalas *ya*, sisanya otomatis).
   - **Mengubah data** (kirim, simpan, hapus): *otomatis* atau *tanya dulu*. Ini mengubah aturan E4 "kirim, simpan,
     hapus selalu minta persetujuan" menjadi pilihan per isian.
   - Bawaannya *tanya dulu*; hanya pemilik akunnya yang boleh mengubah ke *otomatis*.
   - Setiap akses tetap dicatat (siapa, kapan, aplikasi, tugas) dan kartu brankas menampilkan "terakhir diakses";
     pilihan bisa diubah atau dicabut kapan saja.
4. **OTP: fokus authenticator.** OTP authenticator otomatis **sudah dibangun di E4** (kunci di brankas, kode dihitung
   MBUTI sendiri, sesi masuk disimpan) dan baru diuji dengan aplikasi tiruan. Yang perlu: uji dengan aplikasi
   sungguhan, lalu pilihan *otomatis* / *tanya dulu* di atas.
5. **Video: utamakan sumber terbuka.** Remotion tidak gratis untuk kasus kita: instansi pemerintah tidak termasuk
   lisensi gratis tanpa izin tertulis, dan lisensi perusahaannya untuk otomasi minimal US$100 per bulan; lisensinya
   juga bukan lisensi sumber terbuka. Maka dipakai alternatif sumber terbuka. Kandidat: MoviePy dengan ffmpeg (Python,
   MIT; cocok dengan backend, untuk video templat sederhana) dan Revideo atau Motion Canvas (TypeScript, MIT; animasi
   lebih kaya). Dipilih saat dibangun setelah dicek apakah masih dirawat. Bentuknya alat resmi dengan templat buatan
   kita; role hanya mengisi data (teks, gambar, warna, durasi).
6. **Urutan:** cara kerja dulu, sambungan menyusul, program baru menunggu server sendiri.

**Direncanakan kemudian (sumber OTP lain):** OTP lewat email (MBUTI membaca kotak masuk lewat IMAP yang disimpan di
brankas), lewat WhatsApp bila dikirim ke nomor MBUTI, dan lewat SMS (perlu ponsel atau SIM penerus). Sampai itu ada,
OTP email dan SMS tetap diminta ke penanggung jawab lewat WhatsApp seperti sekarang.

**Catatan risiko yang disampaikan saat diskusi:** kunci authenticator di brankas menyatukan dua lapis pengaman di satu
tempat; akun pribadi ASN (mis. e-Kinerja) mencatat semua tindakan atas nama pemiliknya, dan aturan aplikasinya bisa
melarang akses otomatis. Karena itu bawaannya *tanya dulu*.

7. **Kata sandi dan kunci: lewat brankas, dengan pilihan boleh lewat WhatsApp.** Jalan utamanya halaman brankas;
   role mengirim tautan langsung ke isiannya ("Silakan isi akun e-Kinerja di sini: ..."). Mengisi lewat WhatsApp
   adalah **pilihan yang harus dinyalakan** (bawaannya mati). Ini mengubah aturan bagian 0.14 ("lewat WhatsApp hanya
   kode sekali pakai"). Pengaman yang diusulkan saat membangun:
   - hanya dari nomor terverifikasi milik penanggung jawab akun, dan hanya sebagai balasan atas permintaan isi akun
     yang masih berlaku (mis. 10 menit), sekali pakai;
   - tetap disertai kode authenticator penanggung jawab, sama seperti mengubah brankas di aplikasi;
   - isinya langsung masuk brankas terenkripsi, tidak pernah tersimpan di catatan pesan atau dikirim ke model AI;
   - MBUTI menyarankan menghapus pesan itu dari ponsel, karena pesan WhatsApp tersimpan di ponsel dan cadangannya.

**Sudah dibangun (5 Desember 2026): tahap 1, cara kerja baru (butir 2).**
- Diminta dari halaman role (kartu "Cara kerja baru") atau dari diskusi WhatsApp: role menawarkan menyusunnya,
  lalu usulan diberi kode `C` (mis. C004) seperti kode `K` untuk persetujuan.
- Disusun AI di antrean pekerjaan: alat katalog diutamakan; bila perlu mencari di internet, dan sumbernya (judul,
  alamat, tanggal diambil) ditampilkan. Hanya teks. Kalimat yang perlu diperiksa ditandai: perintah tersembunyi,
  rahasia akun, tautan, program atau perintah komputer, mengirim data ke luar. Biaya ikut batas organisasi.
- Disepakati lewat WhatsApp (`#SETUJU-C004`, balasan ke pesannya, atau cukup "simpan") atau di aplikasi
  (Simpan / Perbaiki / Tolak). Perbaikan menyusun ulang dengan catatan pengguna. Yang boleh memutuskan: pembentuk
  role (pemilik, admin, penanggung jawab role).
- Yang disetujui menjadi versi Final baru dengan keterampilan bertanda "Disepakati · C004" beserta sumbernya, tidak
  hilang saat pembentukan ulang, dan dipakai role saat bekerja. Dicatat di jejak audit.
- Rinciannya di `admin/API_CONTRACT.md` bagian 16.12 dan 23.1.

**Sudah dibangun (5 Desember 2026): tahap 2, brankas otomatis atau tanya dulu (butir 3).**
- Pilihan dibuat per akun brankas (satu akun = alamat, username, password, dan sumber OTP), dua pilihan terpisah:
  **cara akses** dan **mengubah data**. Bawaannya *tanya dulu*.
- Tanya dulu untuk akses: sebelum peramban dibuka, role minta izin lewat persetujuan tugas ("Boleh saya akses
  e-Kinerja untuk mengerjakan tugas ...?"), yang juga dikirim ke WhatsApp. Satu izin berlaku untuk seluruh putaran;
  menolak menghentikan tugas.
- Mengubah data otomatis: tombol kirim dan simpan ditekan tanpa persetujuan; menghapus selalu ditanyakan (sejak 19
  Desember), pembayaran tetap tidak, dan tombol tanpa nama tetap ditanyakan fungsinya.
- Hanya penanggung jawab role yang menyimpan akun itu yang boleh memilih *otomatis*, dengan kode verifikasi dua
  langkah. Penanggung jawab, pemilik, atau admin boleh mencabutnya kapan saja tanpa kode. Saat penanggung jawab
  berganti dan akun dikonfirmasi, pilihan kembali ke *tanya dulu*.
- Setiap putaran yang membuka akun dicatat sekali (kapan, tugas, pemberi tugas, otomatis atau diizinkan siapa).
  Kartu brankas menampilkan "terakhir diakses", kedua pilihan, tombol **Pilihan**, dan **Catatan akses**.
  "Terakhir dipakai" yang lama diganti "terakhir diakses".
- Rinciannya di `admin/API_CONTRACT.md` bagian 21.3, 22.5, dan 22.6; migrasi `f5c9d1e7a842`.

**Sudah dibangun (5 Desember 2026): tahap 3, WhatsApp sebagai masukan perintah (butir 1).**
- Pesan bebas bisa berisi permintaan baru untuk sebuah role: **tugas** ("Rani, buatkan caption acara besok"),
  **cara kerja baru**, atau **sambungan** ke aplikasi lain. Dipahami model hanya bila yakin.
- Tugas dan cara kerja dirangkum dulu, lalu dijalankan sesudah pengirimnya membalas *ya* (atau dibatalkan dengan
  *batal*, atau diperbaiki dengan pesan biasa). Tugas dibuat atas nama pengirim dengan batas biaya bawaan, dan
  kabar selesai atau berhentinya dikirim ke nomor itu.
- Cara kerja baru hanya oleh pemilik, admin, atau penanggung jawab role; pemantau tidak memberi perintah.
- Sambungan baru **dicatat** untuk pengelola, karena fitur sambungan (MCP/API) belum ada. Persetujuan pemasangan
  lewat WhatsApp oleh pengelola dibangun bersama fitur sambungan.
- Rinciannya di `admin/API_CONTRACT.md` bagian 23.1; migrasi `a6d0e2f8b953`.

---

### 0.18 Ruang kerja kode per role (diskusi 7 Desember 2026, final)

Mengubah dua butir bagian 0.17: "program baru menunggu server sendiri" dan "video dari templat kita". Keputusan
pengguna: **tidak ada templat video** (terlalu kaku); role bekerja bebas seperti pengembang di terminal.

1. **Satu folder kerja per role** (`server/ruang-kerja/<organisasi>/<role>/`, tidak masuk git). Role menulis kode,
   memasang paket sendiri (`npm install`, `pip install`), dan menjalankannya. Tidak ada yang dipasang pengelola lebih dulu.
2. **Terisolasi.** Program role hanya bisa membaca dan menulis folder itu: tidak bisa melihat `.env`, konfigurasi
   server, brankas, atau folder role lain, dan tidak mewarisi variabel lingkungan worker. macOS memakai `sandbox-exec`,
   Linux `bwrap`; tanpa keduanya perintah **ditolak**, bukan dijalankan tanpa pembatas. Batas waktu per perintah.
3. **Berkas masuk dan keluar:** unggahan pemberi tugas (mis. suara dari ElevenLabs) masuk ke `masukan/`; hanya isi
   `hasil/` yang diserahkan ke tugas.
4. **Pintu terkontrol** untuk yang tidak boleh dikerjakan kode di dalam: membuat gambar (model gambar milik sistem,
   biaya dicatat). Kunci API tidak pernah ada di ruang kerja. Suara dibuat di luar (ElevenLabs) dan diunggah.
5. **Video: pengganti Remotion yang open source**, dipilih role sendiri (Revideo, Motion Canvas, MoviePy/FFmpeg).
6. **Wajib memeriksa sebelum selesai:** hasil bermedia harus dilihat role sendiri (cuplikan gambar) sebelum `done`.

**Status 7 Desember 2026:** pembatas, folder, dan putaran kerja sudah ada dan teruji (`services/workspace`, tes
`test_workspace_*`). Uji nyata: role membuat MP4 30 detik sendiri dalam 16 langkah, tetapi gambarnya abstrak dan tanpa
suara; itu yang melahirkan butir 6. Model gambar Gemini terdaftar tetapi kuotanya 429 pada semua kunci saat diuji;
tidak ada model suara. **Belum:** penyambungan ke tugas (jenis langkah, lampiran hasil, biaya), unggahan suara,
pembersihan folder otomatis, dan pengiriman hasil lewat WhatsApp.

#### 0.18b Video dinamis lintas gaya, audio/subtitle, dan durasi panjang (8 Desember 2026, final)

1. **Lintas gaya, tidak terkunci pada satu skill:** `video-html` berfungsi sebagai mesin fondasi netral
   gaya (`render.js` mendukung `stills`, `video`, `segmen`, dan `gabung`; `cek.js` memeriksa layar kosong
   serta laporan gerak). Role bebas memilih skill gaya sesuai permintaan tugas (`video-kartun` untuk
   papercut/kartun bersendi dengan `rig.js` dan `properti.js`, atau gaya lain seperti retro/3D bila tersedia).
2. **Suara, transkrip per kata, subtitle menyala, backsound & SFX (`suara-subtitle`):**
   - `setup.sh` memasang `faster-whisper` di `tools/whisper-venv/` (terisolasi di folder kerja).
   - `transkrip.py` memecah audio `masukan/` menjadi stempel waktu per kata (`transkrip.json` & `transkrip.js`).
   - `subtitle.js` menampilkan subtitle kata menyala sinkron waktu; `audio.py` mensintesis backsound ringan
     serta efek suara (SFX) lalu mencampurnya dengan narasi memakai FFmpeg.
3. **Batas kerja & fakta media untuk video 80–90 detik:** `MAX_STEPS = 60` (`loop.py`), `LOCAL_LLM_MAX_TOKENS = 8192`
   (`config.py`), dan `facts.describe()` melaporkan ada/tidaknya trek audio MP4 agar pemeriksa independen
   menolak video bisu bila audio diminta.

#### 0.18c Alur studio multi-role, penerusan konteks rantai, transkrip audio, dan review visual video (8 Desember 2026)

1. **Unit "Multimedia" (`MMD`, `scripts/setup_video_studio.py`):** 6 role berantai di Beevora Labs — `Ryan`
   (Konseptor & Penulis Naskah) --review--> `Rifdah` (Penilai Naskah) --handoff--> `Yoshi` (Perencana Grafik
   dinamis) --handoff--> `Faisal` (Perencana Animasi, Gerak & Cue SFX) --handoff--> `Baim` (Produser workspace)
   --review--> `Pian` (Penilai Aksi & Visual QA).
2. **Transkrip audio & review visual otomatis (`engine/audio.py`, `workspace/facts.py`, `workspace/step.py`,
   `engine/execution.py`):**
   - Lampiran audio ditranskrip otomatis dengan Whisper lokal menjadi segmen ber-cap waktu (di-cache di
     `attachment.exif["transcript"]`) agar konseptor, reviewer naskah, dan pengarah gerak bekerja dari detik nyata.
   - Berkas video `hasil/*.mp4` otomatis dibuatkan 1–2 lembar contact sheet WebP berlabel detik
     (`facts.contact_sheets`) dan dilampirkan ke langkah `review` (`_attachment_ids` mendahulukan `source='hasil'`)
     agar `Pian` dapat menilai visual tiap adegan secara langsung.
   - `_prior_work_outputs()` meneruskan hasil langkah `work` selesai sebelumnya sepanjang rantai (`Ryan` → `Yoshi` →
     `Faisal` → `Baim` → `Pian`), dan `step._instruction()` memisahkan materi rantai wajib dari catatan konsultasi.

### 0.19 Skill unggahan untuk organisasi dan role (diskusi 8 Desember 2026, final)

Cara memakai aplikasi sekarang hanya terkumpul sebagai catatan dari jawaban pemilik (pendek, tumpang tindih, tidak
bisa ditambah sendiri), dan `SKILL.md` di `server/skills/` hanya dibaca ruang kerja. Keputusan pengguna: skill bisa
**diunggah**, dalam dua tingkat.

1. **Bentuk:** satu berkas `.md` seperti `SKILL.md` (nama, uraian, petunjuk); zip atau alamat GitHub bila ada berkas
   pendukung.
2. **Skill organisasi** (mis. cara mengisi E-Kinerja yang berlaku bagi semua pegawai): diunggah admin, dipakai semua
   role yang punya akun aplikasi itu. **Skill role** (mis. cara Kiken mengambil riwayat di MyASN): diunggah pemilik
   role, dipakai role itu saja. Bila bertentangan, skill role menang.
3. **Dibagikan caranya, bukan akunnya.** NIP, password, dan OTP tetap di brankas tiap role; tidak boleh ditulis di
   skill.
4. **Ditinjau dulu:** sistem membaca isi tanpa menjalankan, menampilkan nama, uraian, isi, dan daftar skrip; aktif
   sesudah disetujui manusia. Skrip hanya boleh jalan di pembatas ruang kerja (0.18); versi dan lisensi dicatat.
5. **Kerja di aplikasi:** skill yang ditautkan ke aplikasinya dibaca **utuh** setiap kali, bukan dicari per potongan
   seperti dokumen Pengetahuan.
6. **Skill bukan izin.** Mengirim dan menghapus tetap menunggu persetujuan, kecuali pemilik akun memilih otomatis di
   brankas (0.17).
7. **Pengisian harian** memakai tugas rutin. Untuk catatan pertanggungjawaban seperti E-Kinerja, isi kegiatan harus
   dari orangnya (mis. role bertanya lewat WhatsApp tiap sore, lalu merapikan jawabannya); role tidak mengarang, dan
   tidak mengisi bila tidak dijawab.

**Status:** mulai dikerjakan 19 Desember, bertahap (tiap tahap di-commit dan di-push):

1. **Selesai 19 Desember** (tab *Skill* di halaman role; diuji dengan model tiruan). Unggah satu berkas `.md` pada sebuah role (nama, uraian, petunjuk); dibaca tanpa dijalankan, ditampilkan untuk
   ditinjau, aktif sesudah disetujui. Berkas yang memuat password, OTP, atau kunci ditolak.
2. **Selesai 19 Desember.** Skill aktif dibaca utuh oleh role saat bekerja (tugas biasa dan kerja di aplikasi). Bukan izin.
3. **Selesai 19 Desember** (menu *Skill*). Skill organisasi (diunggah admin, dipakai role yang punya akun aplikasinya
   saat bekerja di aplikasi itu; dicocokkan menurut alamat aplikasi); skill role menang bila bertentangan.
4. **Selesai 19 Desember:** pasang lewat manajer (tombol *Skill .md*) atau WhatsApp (kirim berkas `.md`, keterangan
   boleh menyebut role). Manajer mengusulkan satu role; terpasang sesudah disetujui. Diuji dengan model tiruan.
5. Menyusul: zip atau GitHub, skrip di ruang kerja, skill besar dibagi ke beberapa role dan bagian tak cocok
   ditanyakan sekaligus (0.23b butir 2 sampai 4).

### 0.20 Pilihan konfirmasi di setiap tugas (8 Desember 2026, diminta pengguna)

Setiap tugas yang diberikan harus punya pilihan **butuh konfirmasi** atau **tidak**. Tugas yang tidak butuh konfirmasi
langsung dikerjakan sampai selesai tanpa bertanya kepada pengguna.

1. Pilihan ada di semua jalan memberi tugas: formulir tugas, tugas rutin, dan perintah lewat WhatsApp.
2. *Tanpa konfirmasi:* role tidak meminta persetujuan di tengah atau di akhir pekerjaan; hasilnya cukup dilaporkan.
   Penilaian antar-role tetap berjalan karena tidak melibatkan pengguna.

3. **Pilihan brankas mengalahkan pilihan di tugas** (ditegaskan pengguna): bila akunnya *tanya dulu* (0.17 butir 3)
   untuk akses atau mengubah data, tugas tanpa konfirmasi tetap meminta izin. Hanya pemilik akun yang bisa mengubahnya
   ke *otomatis*.

Batas lain yang mengikuti aturan yang sudah ada (usulan Claude, belum ditegaskan pengguna):

- Pembayaran tetap tidak pernah dijalankan.
- Role tetap boleh bertanya bila data yang diperlukan tidak ada atau ia buntu; tidak boleh mengarang.
- Bawaannya *butuh konfirmasi*.

**Status:** belum dikerjakan.

### 0.21 Role yang berpikir, bukan mengikuti dikte (diskusi 9 Desember 2026, final)

Sebab: seharian percobaan di e-Kinerja menunjukkan role terlalu kaku. Program yang menentukan geraknya (satu nomor
elemen per langkah dari daftar buatan program) dan memvonis ia buntu, sehingga aplikasi yang belum dikenal selalu
menghambat. Prinsip yang disepakati: **bebas dalam cara, jujur dalam hasil, bertanya saat bingung atau saat tidak
bisa dibatalkan.** Berlaku mula-mula untuk kerja di aplikasi; role lain dan video menyusul.

1. **Alat bebas:** klik di titik mana pun pada gambar layar, papan ketik bebas, JavaScript di dalam halaman, beberapa
   gerakan sekali jawab. Daftar elemen hanya bantuan.
2. **Pagar di akibatnya:** password diisi program dan tidak dilihat model; sambungan hanya ke alamat terdaftar akun;
   pembayaran tidak pernah dijalankan; semua tercatat; ada rem darurat biaya dan waktu.
3. **Izin sekali di depan** tugas; ditanya lagi hanya untuk yang tidak bisa dibatalkan. Konfirmasi sebelum menyimpan
   menjadi pilihan per tugas (0.20).
4. **Role sendiri yang menilai ia bingung** dan bertanya hanya hal yang cuma pemilik tahu; tidak mengarang fakta.
   Sesudah menyimpan, hasilnya dibuktikan dari layar.
5. **Instruksi role ikut dibaca** saat bekerja di aplikasi.
6. **Peramban tetap terbuka** saat menunggu jawaban, tanpa menahan antrean tugas lain.
7. **Mode belajar:** role menjelajah aplikasi tanpa bisa mengirim data, lalu menulis panduannya sendiri.
8. Yang digantikan **dihapus bersih** sesudah yang baru terbukti.

**Urutan:** butir 1-2 dan 4-5, lalu uji di aplikasi yang belum pernah dilihat role (titik penentuan), baru butir 3, 6,
7, kemudian role lain dan video. Ukuran berhasil: tugas selesai di aplikasi asing tanpa catatan atau kode khusus.

**Status (9 Desember 2026):** butir 1, 2, 4, 5, 6 sudah dibuat. Uji aplikasi asing buatan sendiri (dropdown,
kalender, tombol simpan tak standar) berhasil dengan model sungguhan, dan di e-Kinerja asli dua kegiatan (UJI COBA)
tersimpan. Butir 6: peramban ditahan paling lama 30 menit sejak putaran mulai, dilepas lebih awal bila ada pekerjaan
aplikasi lain yang antre; sesudah dilepas, aplikasi dibuka ulang seperti sebelumnya. Baru diuji di aplikasi tiruan.
**Sesudahnya (9 Desember 2026):** butir 3 dibuat: satu persetujuan (izin akses atau persetujuan pertama) berlaku untuk
seluruh tugas, sehingga tiap kegiatan tidak lagi dua kali ditanya; menghapus tetap selalu ditanyakan, pembayaran tetap
tidak pernah (`change_granted` di memori putaran). Butir 7 dibuat: kotak "Mode belajar" di formulir tugas aplikasi;
tombol yang menyimpan, mengirim, atau menghapus ditolak program apa pun izinnya, dan jawaban akhir role disimpan
sebagai catatan aplikasi ("Panduan n") yang dibaca tugas berikutnya. Butir 8: dicari kode yatim di modul peramban,
tidak ada. Dua kebiasaan lama dibereskan: tambahan pada "ya, ..." kini sampai ke role, dan langkah workspace kini
membaca instruksi role (tidak dikirim ke model gratis). Belum diuji di aplikasi asli. Temuan: `gemini-3.8-flash`
dan `3.6-flash` sering tidak tersedia.

### 0.22 Sumber data dari alamat luar (diskusi 10 Desember 2026, final)

Sebab: banyak orang lebih mudah mengisi rencana di lembar kerja (mis. Google Sheets di Drive) daripada di aplikasi
yang ribet; role memindahkannya ke aplikasi. Yang diuji: apakah role paham dan bisa bekerja bila sumber datanya
publik dan berasal dari URL luar. Google Drive hanya tempat unggah sementara; sambungan Drive resmi menyusul di
tahap MCP/API.

1. **Dinamis, bukan aturan kaku:** satu alat baru `fetch` yang dipilih role sendiri kapan dan alamat mana yang
   diambil (termasuk bentuk lain alamat yang sama, mis. tautan ekspor). Cara tiap aplikasi ditulis pemilik di
   instruksi role, catatan, atau keterampilan, bukan di kode; e-Kinerja hanya contoh (nanti Geodeon atau lainnya).
2. **Baca saja:** program yang mengambil (GET tanpa cookie dan tanpa login); host-nya harus tertulis oleh orang
   (perintah, instruksi role, catatan, manual); alamat jaringan internal ditolak, juga lewat pengalihan.
3. **Jujur:** sumber privat atau gagal dibuka dilaporkan apa adanya; role tidak mengarang isinya.
4. Role lain yang boleh menulis ke sumber (mis. role video mencatat hasilnya di lembar kerja) adalah kasus
   terpisah, belum dibahas.

**Status (10 Desember 2026):** dibuat dan diuji dengan aplikasi tiruan. Uji pertama di e-Kinerja asli: role
sendiri memilih bentuk ekspor CSV dari tautan Sheets, masuk dengan OTP, membuka formulir, lalu bertanya tautan bukti
karena CSV tidak membawa alamat di balik tulisan "Drive Bukti". Menyusul: `fetch` kini juga membaca berkas Excel (xlsx)
beserta tautan sel (rumus HYPERLINK), dan role yang memilih bentuk itu. Dua kali putaran mati karena sambungan database
jarak jauh putus sesaat; kini putaran seperti itu diantre ulang otomatis (paling banyak 2 kali) dan melanjutkan dari
memorinya. Peramban kini ditahan 60 menit sejak role bertanya (sebelumnya 30 menit sejak putaran mulai); batas
pekerjaan worker peramban 2 jam dan batas kirim ulang antrean Redis 3 jam.

Sesudah uji 10 Desember sore: database dipindah dari Neon ke PostgreSQL 16 di server sendiri yang lebih dekat
(isi dipindah utuh dan dicocokkan: 58 tabel, 4.223 baris, 189 indeks). Tiga perbaikan: jawaban pemilik dan sumber
yang sudah dibaca selalu ikut dibaca role walau riwayat dipotong (sebelumnya jawaban tergeser keluar sesudah login
ulang dan role bertanya lagi); catatan database diulang di tempat bila sambungan putus sesaat (2, 5, 15, 30 detik)
sehingga peramban tidak dibuka ulang; log mencatat letak galat (berkas, baris, perintah SQL tanpa nilai).
Temuan: pgvector di server baru 0.6.0 (dipakai bersama Toto-L), sedangkan pencarian manual memakai
`hnsw.iterative_scan` (0.8 ke atas); di bawah 0.8 pencarian makna kini memakai pencarian penuh tanpa indeks.

Uji ulang 10 Desember 16:03-16:18 berhasil: sumber dibaca (CSV untuk tabel, xlsx untuk tautan), satu izin di depan,
satu pertanyaan realisasi, dua isian tersimpan, tidak ada login ulang atau database putus. Dua perbaikan sesudahnya:
klaim "tersimpan" perlu tulisan dari layar sesudah tombol terakhir (pesan aplikasi atau bagian yang dibaca; judul
halaman dicatat sebagai "Aplikasi tidak menampilkan pesan", bukan tanda berhasil); WhatsApp memakai model cadangan
(`LLM_MODEL_BALANCED`) bila model cepat penuh, karena "mantaap" sempat dijawab "belum sempat menjawab" saat
ketujuh kunci ditolak 503. Membedakan obrolan dan tugas tetap urusan model, bukan daftar kata.

Rencana isian di awal (final 11 Desember): sebelum meminta izin akses, role membaca sumber data di perintah
(alamat dipilih model, boleh bentuk ekspor) dan menyusun rencana isian 8 baris; yang belum tertulis diusulkan dan
ditandai (usulan). Rencana tampil bersama pertanyaan izin, pemilik membalas ya atau koreksi sekali, lalu rencana
itu menjadi bagian perintah dan role bekerja sampai selesai tanpa berhenti bertanya. Aturan 9 di instruksi Kiken
dicabut (versi 3): ini cara kerja aplikasi, bukan larangan di instruksi role. Sesudahnya: audit semua yang
membatasi gerak role (penjaga, penolakan, batas ulang) dan longgarkan yang tidak perlu.

Audit pembatas gerak (11 Desember): (1) nomor elemen yang bergeser sesudah halaman berubah dicari lewat namanya,
bukan ditolak; (2) tombol simpan yang tidak mengirim menyebut kolom yang ditolak formulir (galat validasi atau wajib
kosong), dan daftar elemen menandai "(wajib)" serta galatnya; (3) catatan biaya model diulang di tempat bila
database putus sesaat, karena itu sebab login ulang berulang; (4) prompt: kolom wajib yang tidak disebut di mana pun
(mis. jumlah, satuan) diisi sendiri dengan nilai wajar dan disebut di jawaban; bertanya hanya bila salah tebak
merugikan atau sudah bingung. Tetap: hapus dan bayar selalu ditahan, rahasia hanya untuk masuk, alamat yang dibuka
harus tertulis atau terdaftar, skrip tidak menimpa nilai, klaim tersimpan perlu bukti, rem darurat 12 penolakan.

### 0.23 Manajer sebagai satu pintu, dan izin tugas rutin (diskusi 13 Desember 2026)

Keluhan pengguna: untuk memberi pekerjaan ia harus mencari sendiri role yang tepat lalu memberi tugas satu per satu,
pengisian e-Kinerja terasa terlalu banyak bertanya, dan hasil (misalnya video) kadang kurang memuaskan.

**Keadaan kode saat diperiksa:** relasi serahkan dan periksa serta tugas rutin sudah ada; WhatsApp bisa memilih **satu**
role dari nama dan jabatannya. Belum ada yang menyusun beberapa role, urutan, dan jadwal dari satu permintaan.

**Disampaikan pengguna:**

1. Cukup bicara ke manajer; manajer yang mencari siapa yang bertugas, lalu pekerjaan berjalan sesuai SOP.
2. Pintunya boleh dari web, WhatsApp, dan lainnya.
3. Role tidak perlu bertanya soal masuk, menyimpan, dan sejenisnya bila perintahnya sudah jelas; bertanya hanya bila
   memang tidak paham.

**Usulan Claude, belum ditegaskan pengguna:**

1. Manajer bukan role tambahan yang ikut mengerjakan: ia membagi, mengawal, dan melapor. Satu manajer untuk semua
   pintu.
2. Dari satu permintaan ia mengusulkan role (dipilih dari kemampuan dan SOP, bukan hanya jabatan), urutan, jadwal, dan
   titik persetujuan. Yang belum jelas ditanyakan sekaligus.
3. Disetujui sekali, lalu menjadi alur tetap (memakai relasi dan tugas rutin yang sudah ada); tidak disusun ulang tiap
   hari. Diubah cukup dengan bicara.
4. Tidak ada role yang sanggup: dikatakan terus terang, disertai usulan role atau SOP baru. Macet: dikabarkan di siapa
   dan kenapa.
5. Pengguna dipanggil hanya sebelum hasil keluar atau berdampak (unggah, kirim, kehadiran); pemeriksaan antar-role
   jalan sendiri. Alur berisiko rendah yang terbukti beres boleh dilepas. Kehadiran dan SPJ tetap lewat pengguna.
6. Keluhan atas hasil diteruskan ke role yang tepat, hanya bagian itu yang diperbaiki; yang merupakan selera tetap
   disimpan sebagai standar kerja role dan pemeriksanya.
7. Bahan uji pertama: konten harian dengan unit Multimedia (0.18c).

**Izin (lanjutan 0.20 dan 0.21):**

- Catatan 11 Desember: dua tugas e-Kinerja masing-masing bertanya sekali (izin akses beserta rencana). Yang tersisa:
  izin diminta **lagi di setiap tugas** selama akun *tanya dulu*, sehingga tugas harian ditanya tiap hari; tugas dari
  WhatsApp masih ditambah konfirmasi "ya".
- **Usulan:** izin tetap diberikan sekali saat tugas rutin dibuat (oleh pemilik akun), berlaku untuk putaran
  berikutnya; konfirmasi WhatsApp dan izin akses digabung. Ini mengubah 0.20 butir 3, jadi perlu keputusan pengguna.
- **Perlu dibereskan:** bila brankas *mengubah data: otomatis*, tombol hapus juga ditekan tanpa bertanya
  (`services/browser/live.py`), bertentangan dengan 0.21 butir 3.
- **Perlu dicek:** pada kedua tugas itu tombol Simpan ditekan empat kali (dua tidak mengirim apa pun, dua tanpa pesan
  dari aplikasi). Periksa di e-Kinerja apakah ada isian (UJI COBA) ganda.

**Keputusan pengguna (13 Desember, sesudah membaca daftar; bila berbeda dengan usulan di atas atau bagian lama,
yang ini berlaku):**

1. **Manajer satu pintu harus ada.**
2. **Izin cukup sekali**, sesudah itu tugas rutin dikerjakan seperti biasa; ditanya lagi bila ada perubahan data yang
   harus diisi. Tugas rutin bisa dihentikan, diubah, atau dibatalkan dengan memerintah manajer, termasuk lewat
   WhatsApp.
3. **Konfirmasi atau otomatis adalah pilihan per role**, sifatnya opsional (mengganti pilihan per tugas di 0.20).
4. **Unggah SOP sebagai skill harus ada, dan alur kerja menjadi skill manajer** (melengkapi 0.19). Manajer boleh
   kreatif: bila ada hal di luar SOP, ia menghubungi pengguna dulu, menawarkan pilihan, dan menunggu persetujuan.
   Dokumen seperti SOP dan format persuratan menjadi skill umum; tetap ada skill spesifik per role.
5. **Tugas rutin dari penjadwal wajib diuji.**
6. **Video dan rantai tim Multimedia belum memuaskan**, masih harus dibenahi.
7. **Sambungan ke aplikasi lain (MCP/API) harus dikerjakan.**
8. **WhatsApp resmi belakangan.**
9. **Model gratis dulu** selama pengembangan.
10. **Remotion ditambahkan sebagai skill.**

**Catatan Claude:**

- Menghapus tetap selalu ditanyakan (aturan 0.21 butir 3, tidak diubah pengguna); tombol hapus pada brankas otomatis
  masih perlu dibereskan.
- Skill umum (organisasi), skill alur (manajer), dan skill teknis (role) dibedakan; menurut 0.19 butir 2, skill role
  menang atas skill organisasi.
- Selama model gratis dipakai, hanya dokumen contoh atau yang disamarkan.
- Remotion: menurut catatan 0.17 butir 5, instansi pemerintah tidak termasuk lisensi gratis. Menambah skill tidak
  mengubah lisensinya; sebelum dipakai untuk pekerjaan instansi perlu izin tertulis atau lisensi.
- MCP/API: urutan 5 Desember mensyaratkan uji OTP authenticator sungguhan dinyatakan tuntas lebih dulu. e-Kinerja
  asli sudah diuji 10 Desember; pernyataan tuntas dari pengguna belum ada.

**Status:** belum dikerjakan.

#### 0.23b Pasang skill lewat manajer dan slot role (13 Desember 2026, final)

Melengkapi 0.19 dan butir 4 keputusan di atas.

1. Skill bisa ditambahkan dari berkas, zip, atau GitHub, termasuk dengan memerintah lewat WhatsApp ("tolong pasang
   skill ini").
2. Manajer membaca isinya dan mengusulkan role yang paling tepat. Skill besar tetap satu kesatuan (berkasnya tidak
   dipecah), diberikan ke beberapa role, dan alur mencatat siapa mengerjakan bagian mana.
3. Bila ada bagian yang tidak cocok dengan role mana pun, manajer **bertanya dulu** dengan satu rekomendasi beserta
   alasannya: tambahkan ke role yang ada, buat role baru, atau lewati (akibatnya disebut; tidak ditawarkan bila bagian
   itu wajib). Semua ditanyakan sekaligus. Berlaku juga untuk pekerjaan biasa, bukan hanya pasang skill.
4. **Slot role mengikuti paket.** Bila masih ada slot kosong, manajer menawarkan role baru ("masih ada 1 slot").
   Bila penuh, manajer merekomendasikan role yang ada yang paling relevan untuk ditambahi.
5. Role baru tidak dibuat tanpa persetujuan dan harus punya penanggung jawab manusia.

**Catatan Claude:** bedakan "tidak ada orangnya" dengan "tidak ada alatnya" (menambah role tidak menambah alat). Batas
role per paket belum dibangun; selama belum ada, slot dianggap tidak terbatas. Pengaman 0.19 tetap berlaku (ditinjau
dulu, skrip hanya di ruang kerja, skill bukan izin). Usulan Claude, belum ditegaskan: skill dicoba sekali pada contoh
sebelum aktif; program baru disetujui pengelola.

#### 0.23c Model manajer dan membedakan maksud (13 Desember 2026, final)

1. Manajer harus membedakan **ngobrol, bertanya, memberi tugas, dan menjawab pertanyaan manajer**. Obrolan dan
   pertanyaan tidak dijadikan tugas; yang belum jelas ditanyakan. Dibedakan oleh model, bukan daftar kata.
2. Manajer memakai model yang paling cerdas yang tersedia dan **bisa diganti**. Sekarang Gemini gratis (3.5 atau
   3.8); ke depan kemungkinan Claude.

3. **Manajer mengorkestrasi modelnya sendiri.** Menyapa, ngobrol, dan bertanya hal ringan cukup model ringan (mis.
   3.1); menganalisis, menerima tugas, dan mengerjakannya memakai model cerdas.

**Usulan Claude untuk butir 3, belum ditegaskan:** model ringan membaca pesan lebih dulu; naik ke model cerdas bila
tugas, menyangkut persetujuan atau tindakan berdampak, atau ia ragu. Model penuh: turun ke cadangan, tetapi
persetujuan tidak ditebak.

**Catatan Claude:** konfigurasi sekarang: `gemini-3.5-flash-lite` (seimbang) dan `gemini-3.8-flash` (teliti);
3.8 pernah sering tidak tersedia (0.21), jadi perlu cadangan. Usulan, belum ditegaskan: tugas baru dirangkum sekali
sebelum jalan (tugas rutin yang sudah disetujui tidak); uji sekitar 30 kalimat asli pengguna untuk memilih model.

#### 0.23d Rangkuman diskusi 13 Desember 2026 yang lain (belum final kecuali disebut)

1. **Pembeda dari Claude.** Paralel, jadwal, manajer, dan isi aplikasi mudah ditiru atau sudah ada di Claude. MBUTI
   sendiri belum benar-benar paralel (antrean `execution` `--concurrency=1`), dan pembagian kerja ke tim yang sedang
   kosong belum ada. Usulan tema (belum ditegaskan): **"jabatan tetap, orang boleh berganti, semua ada penanggung
   jawabnya"**: pemilik jabatan dan persetujuan mengikat (sudah ada), serah terima jabatan, pejabat pengganti, naik ke
   atasan bila lama tidak dijawab, lembar pertanggungjawaban per pekerjaan yang bisa dicetak.
2. **Data yang perlu dicatat MBUTI:** pemilik, pengganti, dan riwayat pergantian jabatan; versi SOP per pekerjaan;
   koreksi yang menjadi standar; peminta, sumber data, penyetuju, versi hasil, dan bukti.
3. **Bahan dari kantor:** uraian jabatan dan SOP asli, contoh surat dan SPJ yang disamarkan, satu atau dua pejabat
   yang mau mencoba.
4. **Uji nyata pertama (usulan Claude):** alur surat dengan dua pejabat (susun, periksa, setujui).
5. **Hasil kurang memuaskan:** keluhan diteruskan ke role yang tepat, hanya bagian itu diperbaiki, selera tetap
   disimpan sebagai standar.
6. **Pencarian 13 Desember (sumber sekunder, periksa ulang):** Claude sudah punya tugas terjadwal di cloud, agen
   berjadwal dengan vault, dan alat tulis Microsoft 365; tidak ditemukan WhatsApp bawaan; Indonesia tidak ditemukan
   di daftar wilayah datanya. Menurut vendor pihak ketiga, Meta melarang asisten AI serbaguna di WhatsApp Business
   sejak 15 Januari 2026: baca ketentuan resminya sebelum mengandalkan jalur resmi.

#### 0.23e Engine bersama untuk MBUTI dan Toto-L (13 Desember 2026, final, **paling akhir**)

**Syarat: tidak dikerjakan sebelum tahapan lain selesai dan semuanya berjalan normal.** Ini bagian penutup.

1. Harapan: satu engine agent sendiri (mirip Hermes) dari gabungan yang dimiliki MBUTI dan Toto-L, dipakai keduanya.
2. Isi engine: urusan model (pemanggilan, pemilihan, cadangan, biaya), RAG, pembacaan SOP dan alur kerja, serta
   hal sejenis. MBUTI dan Toto-L menjadi aplikasi yang memakainya.

**Usulan Claude, belum ditegaskan:** skill, alat, peramban, ruang kerja, dan pembedaan ngobrol atau tugas masuk
engine; organisasi, hak akses, data, pemilik jabatan, tampilan, dan akun tetap di aplikasi. Engine boleh meminta
persetujuan, tetapi aplikasi yang menentukan siapa boleh menyetujui. Bahasa Python (bukan Rust), dipisahkan bertahap
dari kode yang ada, mulai dari model dan RAG. Kode Toto-L belum diperiksa untuk hal ini.

#### 0.23f Jabatan bersama, pilihan saat sibuk atau pergi, dan aturan otomatis (13 Desember 2026, final)

**Jabatan dan pemegangnya.** Satu jabatan (mis. Programmer) bisa dipegang lebih dari satu orang (Budi, Rika). SOP dan
skill jabatan dipakai bersama; tiap orang punya role, akun, antrean, dan tanggung jawab sendiri, sehingga "satu role,
satu penanggung jawab" (0.3 butir 5) tetap berlaku.

1. Bila satu pemegang sibuk (pekerja AI-nya sedang mengerjakan, atau orangnya tidak menjawab atau pergi), manajer
   boleh memberikan tugas ke rekan sejabatan. Ada pilihan yang bisa disetel: langsung lalu memberi tahu, tanya dulu,
   atau tunggu.
2. Ada pilihan untuk pemilik yang tidak menjawab atau pergi: selalu tunggu, kerjakan otomatis sebagian, atau serahkan
   persetujuan ke pengganti yang ditunjuk. Rekan sejabatan tidak otomatis berhak menyetujui.
3. **Risiko tinggi atau rendah ditentukan lewat setelan awal yang bisa diubah, tidak kaku.** Yang berisiko tinggi pun
   boleh otomatis bila aturannya sudah jelas.

**Usulan Claude yang ikut dalam paket:** lanjutan pekerjaan tetap ke pemegang yang sama; nama yang disebut pengguna
dipakai; akun pribadi tidak dialihkan; aturan otomatis mencatat pembuat dan waktunya, tiap tindakan menyebut aturan
yang dipakai, bisa dicabut (juga lewat WhatsApp), ragu berarti bertanya; manajer boleh mengusulkan aturan dari
persetujuan berulang; "dinas luar sampai Jumat" lewat WhatsApp menyalakan setelan pergi dan sepulangnya ada satu
laporan. **Pembayaran tidak pernah otomatis**; menghapus bawaannya bertanya dan hanya otomatis bila dinyalakan sendiri
dengan sadar (memperbarui 0.21 butir 3; hari ini brankas otomatis masih ikut menghapus tanpa setelan terpisah).

#### 0.23g Gagasan pembeda lanjutan (13 Desember 2026, masih diskusi kecuali disebut)

Belum dicek apakah produk lain sudah punya.

1. **Manajer juga mengurus manusia:** menagih bahan lewat WhatsApp, menerima kiriman, meneruskannya ke role AI.
2. **Dari surat masuk sampai selesai:** baca, usulkan disposisi dan tenggat, kawal sampai balasan terkirim.
3. **Kalender kewajiban kantor:** manajer memulai sendiri laporan berkala sebelum tenggat.
4. **Laporan kinerja dari pekerjaan nyata** (tambahan, **tidak mengikat**, disetujui pengguna): sumbernya boleh catatan
   dan bukti di MBUTI, spreadsheet di Google Drive atau alamat lain, pesan pengguna, atau gabungannya. Sumber yang
   ditunjuk pengguna yang diikuti; bila bertentangan, bertanya.
5. **Role bertambah pintar dari pengalaman** (keinginan pengguna): tiap role punya ingatan sendiri dari pekerjaan yang
   sudah selesai, yang menambah skillnya, seperti manusia.

**Usulan Claude untuk butir 5, belum ditegaskan:** belajar dari hasil yang disetujui dan dari koreksi, bukan dari yang
ditolak; ingatan bisa dibaca, diubah, dan dihapus pemiliknya; cara kerja milik jabatan, selera dan data pribadi milik
pemegangnya (0.23f); ingatan bukan izin dan tidak mengalahkan SOP. Dasarnya sudah ada di kerja aplikasi (catatan
aplikasi, "Panduan n", jalan pintas tersimpan).

#### 0.23h Penilaian hasil dan pesan suara WhatsApp (13 Desember 2026, final)

**Penilaian hasil** (melengkapi 0.23g butir 5):

1. Sesudah pekerjaan selesai, manajer bertanya apakah hasilnya bagus, cukup, atau jelek; dijawab dengan bahasa bebas.
2. Bila jelek, manajer bertanya apanya yang kurang. Dijawab: dicatat sebagai pengalaman. Tidak dijawab: tidak
   dicatat, tidak ditanyakan terus.
3. Dipakai belum tentu bagus (mis. "jelek, tetapi karena buru-buru, pakai saja"): keputusan dan mutu dicatat terpisah.

**Pesan suara:** voice note WhatsApp diubah menjadi teks lalu dipahami seperti pesan ketikan.

**Catatan Claude:** pilihan model diserahkan pengguna: Gemini biasa gratis (bukan Live), bisa diganti Whisper di
komputer sendiri, terutama untuk urusan dinas. Gateway tidak resmi (`whatsapp-gateway/index.mjs`) sekarang membuang
pesan tanpa teks; Baileys diperkirakan bisa mengunduh suaranya, belum dicoba. Usulan, belum ditegaskan: manajer
mengulang yang ditangkap sebelum menjalankan perintah baru atau persetujuan; suara tidak jelas diminta ulang; tidak
perlu bertanya penilaian untuk tugas rutin yang sudah berkali-kali bagus.

#### 0.23i Tabel pembeda dan nilai jual (13 Desember 2026)

Penilaian Claude, berdasarkan pencarian terbatas; "tidak ditemukan" atau "belum dicek" bukan bukti Claude tidak punya.

| Pembeda | Di Claude | Kekuatan | Status |
|---|---|---|---|
| Jabatan punya pemilik, persetujuannya mengikat | Bawaan tidak ditemukan | Kuat | Sudah |
| Persetujuan dan perintah lewat WhatsApp | Tidak bawaan, bisa pihak ketiga | Kuat | Sudah, tidak resmi |
| Satu jabatan beberapa orang, pengganti, serah terima | Tidak ditemukan | Kuat | Belum (serah terima usulan) |
| Manajer mengurus manusia juga | Belum dicek | Kuat | Belum (gagasan) |
| Surat masuk, disposisi, sampai balasan terkirim | Belum dicek, dirakit | Kuat | Belum (gagasan) |
| Pengalaman kerja melekat pada jabatan | Memori mengikuti pemakai atau proyek | Kuat | Sebagian bibit |
| Lembar pertanggungjawaban per pekerjaan | Log audit di Enterprise | Kuat | Belum (gagasan) |
| Alur SOP antarjabatan dipegang manajer | Skill ada, alur dirakit | Sedang sampai kuat | Belum (final) |
| Alur antarperan: serahkan, periksa, naikkan | Dirakit sendiri | Sedang | Sudah |
| Aturan otomatis dengan penanggung jawab | Pengaturan izin | Sedang | Belum (final) |
| Kalender kewajiban, mulai sebelum tenggat | Tugas terjadwal | Sedang | Belum (gagasan) |
| Kop, nomor surat, shift, cuti | Diatur sendiri | Sedang | Sebagian besar sudah |
| Manajer satu pintu | Pembagian tugas ke agen ada | Lemah sampai sedang | Belum (final) |
| Pasang skill, ditempatkan manajer | Pasang skill ada | Lemah sampai sedang | Belum (final) |
| Penilaian hasil | Masukan bisa diberikan | Lemah sampai sedang | Belum (final) |
| Voice note WhatsApp | Suara ada, bukan lewat WhatsApp | Lemah sampai sedang | Belum (final) |
| Akun per role dengan catatan akses | Penyimpanan kredensial ada | Lemah sampai sedang | Sudah |
| Laporan kinerja dari pekerjaan nyata | Disiapkan sendiri | Lemah sampai sedang | Belum (tidak mengikat) |
| Batas biaya per tugas, rupiah | Batas pengeluaran ada | Lemah | Sudah |
| Isi aplikasi, jadwal, paralel | Ada | Lemah | Sebagian sudah |

**Nilai jual (pendapat Claude, belum diuji):** belum diketahui. Yang mungkin dijual bukan kemampuan AI, melainkan
kantor yang tanggung jawabnya jelas. Sebelum membangun semua rencana demi SaaS: satu alur nyata dipakai orang kedua,
lalu wawancara dan peragaan ke beberapa calon pemakai (bahan di `eksperimen/`), dengan batas gagal yang ditetapkan
lebih dulu. Bila tidak ada bukti, MBUTI tetap alat kantor Diskominfo (0.3 butir 3). Posisi pelengkap, bukan pesaing
platform besar (0.3 butir 14), tetap berlaku.

#### 0.23j Masuk dengan Google (13 Desember 2026, final)

1. Login Google ditambahkan sebagai pilihan masuk, di samping email dan kata sandi. Dikerjakan **sebelum** engine
   bersama (0.23e).
2. Saran Claude, belum diputuskan pengguna: Google saja (Facebook dan LinkedIn tidak perlu); hanya email yang sudah
   terdaftar atau diundang yang bisa masuk; brankas tetap memakai kode authenticator, passkey bisa dipertimbangkan.
3. Catatan teknis: Google meminta alamat kembali berdomain dengan HTTPS (atau `localhost` untuk uji), sehingga
   pemakaian sungguhan menunggu pemasangan di server.

#### 0.23k Mulai tanpa menyiapkan apa pun, dan penggabungan role (13 Desember 2026)

Disepakati:

1. Pengguna bisa mulai tanpa menyiapkan apa pun: buka, bicara ke manajer ("buatkan surat undangan"), jadi. Role dan
   alur bertambah belakangan sesuai pekerjaan yang muncul.
2. Kuota role paket tidak boleh boros: kemampuan sebuah role bisa dipindahkan atau dipadatkan ke role lain. Contoh
   pengguna: pekerjaan pencetak surat dikerjakan saja oleh pembuat draf, sehingga satu slot kembali.
3. Pembuat dan pengawas atau pemeriksa harus tetap terpisah, tidak boleh digabung.
4. Bila role sudah telanjur terpisah dan memang relevan, ada rekomendasi untuk menggabungkannya.
5. **Risiko yang harus dicegah:** tenant mengakali kuota dengan menumpuk banyak pekerjaan atau jabatan pada satu role.
   **Diputuskan:** pencegahnya kuota pemakaian. Jumlah skill per role tidak dibatasi.
6. **Kuota dihitung dari token saja**, per organisasi; jumlah tugas tidak dipakai, supaya banyak pekerjaan yang
   digabung dalam satu perintah tidak lolos.
7. Kuota ditampilkan ke pengguna **dalam persen saja**, bukan rupiah atau token, supaya tidak dibanding-bandingkan
   dengan harga API.
8. Hanya skill yang relevan dengan tugas yang dimuat, seperti RAG mengambil konteks yang relevan dari banyak dokumen.
9. Sebelum pekerjaan besar, tampilkan perkiraan pemakaian kuota dengan tegas ditulis sebagai perkiraan. Usul kalimat:
   "Perkiraan pemakaian: sekitar 8% kuota bulan ini. Ini hanya perkiraan; yang terpakai bisa lebih besar atau lebih
   kecil."
10. Disepakati: sesudah selesai tampilkan pemakaian sebenarnya di samping perkiraannya; perkiraan hanya untuk
    pekerjaan besar; bila pemakaian jauh melewati perkiraan, manajer berhenti dan bertanya dulu.
11. Perkiraan **belajar dari pemakaian nyata**: untuk pekerjaan yang sejenis, angka sebelumnya dipakai memperbarui
    perkiraan berikutnya. Usul cara: program menghitungnya dari catatan pemakaian, bukan tebakan model.

Usul Claude, belum diputuskan pengguna:

- Manajer memakai role sesedikit mungkin; pekerjaan baru ditambahkan sebagai skill pada role yang sudah ada.
- Role dipisah hanya bila orang yang bertanggung jawab harus berbeda (pembuat dan pemeriksa).
- Penanda tangan atau penyetuju manusia bukan role AI dan tidak memakai slot; mencetak adalah alat, bukan role.
- Saat digabung, skill, SOP, dokumen, tugas rutin, dan relasi ikut pindah; riwayat lama tetap tercatat atas nama role
  asal.

#### 0.23l Rancangan Manajer satu pintu (13 Desember 2026, final)

Manajer bukan role AI dan tidak memakai slot; ia pintu percakapan dengan satu riwayat per orang, dari web dan WhatsApp.
Model mengusulkan, program memeriksa dan menjalankan: role benar ada, pembuat bukan pemeriksa, ada penanggung jawab
manusia, dan pengguna berhak. Persetujuan sekali.

**Tahapan** (tiap tahap: halaman, kontrak API, backend, uji):

1. Halaman Manajer di web: membedakan ngobrol, bertanya, memberi tugas, dan menjawab; memberi tugas ke role yang ada.
2. Mulai dari kosong: usul role baru dan alur beberapa role (diuji dengan alur surat di akun `lowhanfish`).
3. Tugas rutin: buat, ubah, hentikan, batalkan; di luar SOP menawarkan pilihan.
4. WhatsApp memakai otak yang sama; jalur perintah lama dihapus.
5. Gabung role; model ringan atau cerdas menurut berat pekerjaan.

Kuota token menyusul bersama paket.

**Tahap 1 selesai (13 Desember 2026):** halaman `/admin/manajer`, kontrak bagian 25, tabel `manager_messages`
(migrasi sudah diterapkan ke database pengembangan), dan uji `tests/integration/test_manager.py`. Isian wajib role
diisi dari percakapan atau ditanyakan. Belum dicoba lewat halaman dengan backend sungguhan dan akun pengguna.

**Tahap 2 selesai (13 Desember 2026):** manajer mengusulkan role baru dan alur (mengerjakan, memeriksa oleh role lain,
persetujuan akhir), sekali setujui. Alur disimpan di `manager_flows`; relasinya (`agent_relations.flow_id`) hanya
berlaku untuk tugas yang memakainya. Role baru bermode Lengkapi. Role atau alur baru hanya oleh pemilik atau admin.
Migrasi sudah diterapkan ke database pengembangan. Belum dicoba di akun `lowhanfish` dengan model dan pekerja
sungguhan, dan belum lewat WhatsApp (tahap 4).

**Tahap 4 selesai (13 Desember 2026), dikerjakan sebelum tahap 3 atas permintaan pengguna:** WhatsApp memakai
layanan dan riwayat Manajer yang sama; jalur perintah lama (`perintah.py`, tabel `wa_commands`) dihapus. Rute
pesannya di kontrak bagian 25. Permintaan sambungan ke aplikasi lain tidak lagi dicatat. Pertanyaan umum tanpa
menyebut nama role dijawab Manajer, yang belum bisa mencari di internet.

**Diuji di akun `lowhanfish` lewat WhatsApp (13 Desember 2026):** usul role dan alur, ganti nama lewat balasan, surat
jadi, revisi, dan melihat hasil. Pengguna menyatakan cukup untuk tahap ini. Diperbaiki selama uji: balasan geser ke
Manajer, format pesan, draf tampil bersama catatan pemeriksa, gambar WhatsApp menjadi kop, dan kop berupa logo.
Sesudahnya tugas, role, alur, dan riwayat akun uji dihapus. Modelnya `gemini-3.5-flash-lite`.

**Tahap 5 selesai (19 Desember 2026):** *Gabung role:* lewat Manajer ("gabungkan Tegar ke Rani"), hanya pemilik atau
admin, diusulkan lalu disetujui. Ditolak bila penanggung jawabnya berbeda, bila keduanya saling memeriksa, atau bila
salah satunya masih bertugas. Cara kerja, akun aplikasi, dokumen, tugas rutin, skill, alur, dan relasi pindah; izin
masuk tugas rutinnya diminta lagi; riwayat tetap atas nama role yang dilebur. *Model menurut berat:* model ringan
membaca pesan dulu dan menjawab sendiri obrolan, pertanyaan, serta permintaan lihat hasil bila yakin; tugas,
persetujuan, perubahan, atau keraguan dibaca ulang model cerdas. Belum dicoba dengan model sungguhan. Belum dibuat:
manajer menyarankan penggabungan tanpa diminta, serta kuota dan perkiraan pemakaian (0.23k butir 6 sampai 11,
menyusul bersama paket).

**Tahap 3 selesai (13 Desember 2026):** tugas rutin dibuat, diubah, dihentikan, dilanjutkan, dan dibatalkan lewat
Manajer (web dan WhatsApp), selalu sebagai usulan yang disetujui dulu; boleh memakai alur beberapa role
(`schedules.flow_id`, migrasi sudah diterapkan ke database pengembangan). *Batalkan* mengakhiri jadwal tanpa menghapus
riwayatnya. Di luar cara kerja, manajer menawarkan 2 sampai 3 pilihan. Izin akun aplikasi cukup sekali per tugas rutin
dan gugur bila isi pekerjaannya atau penanggung jawabnya berubah (kontrak bagian 25). Uji:
`tests/integration/test_manager_routine.py`. Belum dicoba lewat halaman dengan backend sungguhan, dengan model
sungguhan, dan dengan penjadwal sungguhan.

Ditafsirkan Claude, belum ditegaskan pengguna: "ditanya lagi bila ada perubahan data yang harus diisi" berarti izin
diminta lagi bila judul, arahan, isian, role, atau akunnya diubah.

**Langkah uji penjadwal sungguhan (0.24 nomor 2)**, di akun `lowhanfish`:

1. Jalankan ulang semua worker Celery dan `beat` agar memakai kode baru (perintahnya di README bagian menjalankan).
2. Di halaman Manajer, atau WhatsApp: "Setiap hari pukul HH.MM, buatkan caption harian", dengan HH.MM lima menit dari
   sekarang. Periksa jadwal dan putaran berikutnya pada usulan, lalu setujui.
3. Tunggu lewat jamnya (penjadwal memeriksa tiap menit). Jangan menekan *Jalankan sekarang*.
4. Buka Tugas rutin: harus ada satu putaran dengan tugas "dibuat oleh penjadwal", dan jadwal berikutnya bergeser ke
   besok. Bila disetujui lewat WhatsApp, kabar selesai masuk ke nomor itu.
5. Lewat Manajer: ubah jamnya, hentikan, lanjutkan, lalu batalkan; sesudah dibatalkan tidak boleh ada putaran baru.
6. Bila punya akun aplikasi *tanya dulu* (mis. e-Kinerja, isian bertanda UJI COBA): sesudah usulan disetujui
   penanggung jawab akun, putaran tidak boleh meminta izin masuk lagi.

**Diputuskan:**

- Alur disimpan per jenis pekerjaan sebagai milik manajer dan ditempelkan hanya ke tugas yang cocok; relasi lama
  tetap berjalan.
- Saat mulai dari kosong, manajer menyusun role ringkas yang langsung aktif sesudah disetujui bersama rencananya.
  Tanya jawab lengkap bisa dilakukan belakangan.

#### 0.23m Nomor WhatsApp milik tenant, bukan pemilik sistem (13 Desember 2026, keputusan pengguna)

Ke depan **tidak ada nomor milik pemilik sistem**. Yang ada hanya nomor pemilik tenant atau nomor manajer.

**Keadaan sekarang:** satu nomor pengirim (+46, "Beevora Labs") tersambung lewat `whatsapp-gateway/` dan dipakai
seluruh MBUTI. Nomor pribadi anggota didaftarkan terpisah di menu WhatsApp.

**Catatan Claude, belum ditegaskan:** dipahami sebagai tiap tenant menyambungkan nomornya sendiri sebagai nomor
manajer, sehingga penghubung harus bisa memegang satu sesi per tenant. Belum diputuskan: apakah nomor manajer
terpisah dari nomor pribadi pemilik, dan bagaimana tenant yang belum punya nomor. Terkait tahap 4 di 0.23l.

**Status:** belum dikerjakan; nomor +46 masih dipakai sampai itu selesai.

### 0.24 Daftar kerja berikutnya (13 Desember 2026)

**Baca bagian ini dulu** bila ditanya apa yang belum atau akan dikerjakan. Perbarui setiap ada yang selesai. Daftar di
0.16 bertanggal 4 Desember dan sudah sebagian usang. Keputusan di balik daftar ini ada di 0.23.

**Akan dikerjakan.** Keputusan pengguna (13 Desember): **mulai dari manajer**, karena ia gerbangnya. Urutan sesudahnya
masih usulan Claude. Soal nilai jual dikesampingkan dulu; membangun diteruskan.

- [x] 1. **Manajer satu pintu** (0.23, 0.23c; tahap 1 sampai 5 selesai 19 Desember): dari web dan WhatsApp; membedakan ngobrol, bertanya, dan tugas; model
      bisa diganti dan dipilih menurut berat pekerjaan; mengusulkan role, urutan, dan jadwal; disetujui sekali; bisa
      menghentikan, mengubah, dan membatalkan tugas rutin; di luar SOP menawarkan pilihan dulu. Dicoba dengan alur
      surat (susun, periksa, setujui), memakai role, relasi, dan dokumen yang sudah ada. Termasuk mulai tanpa
      menyiapkan apa pun dan menggabungkan role (0.23k).
- [x] 2. Uji tugas rutin yang dipicu penjadwal sungguhan: berhasil 14 Desember di akun `lowhanfish` (00.49).
      Seluruh uji manual yang tertunda dikumpulkan di `UJI-MANUAL.md`.
- [ ] 3. Unggah SOP sebagai skill (0.19) dan pasang skill lewat manajer (0.23b).
- [ ] 4. Izin cukup sekali (untuk tugas rutin sudah, lihat 0.23l); pilihan konfirmasi atau otomatis per role (0.23f).
      **Setelan per role selesai 19 Desember** (keputusan pengguna: lewat setelan, terkadang boleh bebas): di halaman
      role, tab Instruksi, *Persetujuan: Sesuai aturan* atau *Bebas*. Bebas melewati persetujuan relasi, aturan
      WhatsApp "lapor dulu", dan tanda "bagian buatan sendiri"; tidak melewati pertanyaan, langkah persetujuan pada
      alur, batas revisi, data yang kurang, dan akun aplikasi (Brankas). Sisa 0.23f: jabatan bersama, pengganti, dan
      pilihan saat sibuk atau pergi.
- [ ] 5. Video dan rantai tim Multimedia dibenahi; skill Remotion ditambahkan (lisensi: lihat 0.23).
- [ ] 6. Sambungan ke aplikasi lain (MCP/API). Syarat: uji OTP authenticator dinyatakan tuntas oleh pengguna.
- [ ] 7. Masuk dengan Google (0.23j). Harus selesai sebelum engine bersama.

**Persiapan sebelum membangun nomor 1 (disepakati 13 Desember):** akun uji `lowhanfish` di MBUTI dikosongkan lalu
dipakai sebagai contoh. Akun utama pengguna tidak disentuh. Sebelum menghapus, tampilkan dulu isinya dan minta
persetujuan. **Selesai 13 Desember:** unit, role, relasi, versi role, dokumen, dan permintaan alat akun itu dihapus permanen;
akun, organisasi, catatan audit, dan catatan biaya dipertahankan. Cadangan: `~/mbuti-cadangan/mbuti-20261213-045447.tar.gz`.

**Menyertai nomor 1 (tahap 4):** nomor WhatsApp per tenant atau manajer; nomor milik pemilik sistem dihapus (0.23m).

**Menyusul bersama paket:** batas slot role per paket; manajer menawarkan slot kosong (0.23b).

**Menyertai nomor 1 dan 4:** jabatan bersama, pembagian ke pemegang yang kosong, setelan saat sibuk atau pergi, pengganti, dan
aturan otomatis (0.23f).

**Sudah final, urutannya belum ditentukan:** manajer meminta penilaian hasil dan pesan suara WhatsApp (0.23h).

**Perlu dibereskan atau dicek:**

- [x] Halaman Manajer (disepakati 14 Desember): satu percakapan tanpa sesi; 30 pesan terakhir, yang lebih lama lewat
      tombol *Lihat pesan sebelumnya* atau gulir ke atas; pembatas tanggal. Menyusul bila terasa perlu: pencarian, dan
      strip berisi yang masih menunggu persetujuan.
- [x] Brankas *mengubah data: otomatis* tidak lagi menghapus tanpa bertanya (19 Desember).
- [ ] Periksa isian (UJI COBA) ganda di e-Kinerja dari dua tugas 11 Desember.
- [x] Rantai Multimedia di-commit dan di-push (13 Desember). Sebelum itu ditutup: program dari ruang kerja
      (transkrip, ffmpeg) dijalankan di luar pembatas, transkrip bisa memakai ruang kerja organisasi lain, dan lampiran
      apa pun (termasuk HTML) dibuka di peramban. Video dan suara saja yang kini diputar langsung.

**Gagasan pembeda, masih diskusi:** "jabatan tetap, orang boleh berganti, semua ada penanggung jawabnya": lembar
pertanggungjawaban per pekerjaan, pejabat pengganti, serah terima jabatan, naik ke atasan bila lama tidak dijawab.

**Paling akhir, hanya sesudah semua di atas beres dan berjalan normal:** engine bersama MBUTI dan Toto-L (0.23e).

**Menunggu belakangan:** WhatsApp resmi (cek juga aturan Meta tentang asisten AI), model berbayar atau lokal (selama
gratis hanya dokumen contoh atau disamarkan), pemasangan di server.

---

### 0.16 Daftar lengkap: yang sudah dan yang belum (4 Desember 2026)

Pegangan sebelum melanjutkan pekerjaan. Rinciannya ada di bagian yang dirujuk; bagian ini hanya merangkum.

**Sudah berjalan**

| Area | Isi | Keadaan |
|---|---|---|
| Organisasi dan akun | Organisasi, unit, hak akses, daftar mandiri, undangan, lupa kata sandi, verifikasi dua langkah | Berjalan; email sungguhan lewat Resend |
| Role | Pembentukan lewat tanya jawab, versi, keterampilan dan katalog alat, kebijakan, pengetahuan (PDF kompleks, gambar, scan) | Berjalan |
| Relasi dan tugas | Peta relasi, tugas lintas role, persetujuan, gerbang pemilik dan delegasi, tugas rutin, kalender kerja, shift, cuti | Berjalan; tugas rutin dengan penjadwal sungguhan belum dicoba |
| Berkas hasil | Surat DOCX dan PDF dengan kop dan nomor, laporan, spreadsheet, mode penyusunan | Berjalan; presentasi belum |
| Kerja di aplikasi luar | Brankas akun, OTP, persetujuan sebelum mengubah data, catatan aplikasi | Diuji dengan aplikasi tiruan saja |
| WhatsApp (bagian 0.15) | QR di admin, persetujuan dengan kalimat biasa (dibaca AI), hasil bila diminta (teks, PDF, Word), diskusi dengan role, tanda mengetik, pengingat, catatan akuntabilitas dan unduhan | Berjalan di nomor sungguhan lewat kanal tidak resmi |
| Biaya | Batas per tugas dan per bulan, dasbor biaya; diskusi WhatsApp dicatat tanpa dihitung ke batas | Berjalan |
| Pengawasan | Audit log, cadangan database, pemantauan galat, email peringatan | Berjalan |
| Model | Gemini; penyedia lokal (Ollama, llama.cpp, vLLM) dan embedding lokal | Gemini tier gratis; lokal hanya dicoba sebentar |
| Eksperimen SPJ | Enam putaran; putaran 6 lolos ketiga ambang pada set sintetis | Batasnya di bagian 0.14 |
| Halaman depan | Fitur, peta jalan, harga berlabel rencana, tanya jawab | Diperbarui 4 Desember 2026 |
| Menjalankan | `jalankan.sh` menyalakan semua layanan; README | Berjalan di komputer pengembangan |

**Belum, urut dari yang paling dekat**

1. **Kemampuan baru dan brankas otomatis** (bagian 0.17): ~~keterampilan dari internet~~, ~~pilihan otomatis atau
   tanya dulu per akun brankas~~, ~~WhatsApp sebagai masukan perintah~~ (ketiganya sudah, 5 Desember; persetujuan
   sambungan lewat WhatsApp menyusul bersama fitur sambungan), uji OTP authenticator dengan aplikasi sungguhan,
   sambungan (MCP/API), alat video sumber terbuka. Sudah final. **Urutan (keputusan 5 Desember):** uji OTP
   authenticator dengan aplikasi sungguhan dulu sampai dinyatakan tuntas; baru sesudah itu sambungan MCP/API.
2. **WhatsApp resmi (Cloud API):** adapter ada dan diuji dengan klien tiruan; akun Meta, nomor, templat pesan di luar
   jendela 24 jam, dan tombol balasan belum. Tanda mengetik juga belum untuk kanal ini.
3. **Model lokal sungguhan:** uji mutu pada pekerjaan administrasi dibanding Gemini; server Ollama di komputer lain;
   perbandingan SPJ lokal.
4. **E5 media:** video, gambar, dan presentasi (PPTX); ruang kerja terisolasi. Video tercatat sebagai permintaan alat
   dari diskusi WhatsApp.
5. **Pemasangan di server:** berkas `deploy/` ada; menunggu server tujuan. Hosting di Indonesia (database, unggahan,
   aplikasi) belum dipilih.
6. **Uji dengan keadaan sungguhan:** aplikasi web sungguhan, tugas rutin dari penjadwal, SPJ nyata yang disamarkan,
   sesi perbaikan halaman E2 dan E3 terhadap backend asli.
7. **Aturan dan dokumen:** ketentuan layanan atau aturan internal, izin atasan sebelum dokumen instansi, rujukan
   peraturan non-ASN dan lokasi data, badan usaha bila jalur SaaS.
8. **Riset dan keputusan:** wawancara dan harga (bahan di `eksperimen/`), pembanding paket organisasi Claude dan
   ChatGPT, rumusan posisi, kasus uji pertama dan pemilik role pertama di Diskominfo.
9. **Ditahan:** fase D2 dan seterusnya (paket, pembayaran, panel pengelola, banyak organisasi, ekspor dan hapus
   data), paket industri, integrasi Toto-L.

**Temuan kecil, sudah dibetulkan 5 Desember:** label kantor 3D kini "Menunggu keputusan Kiken · K003" dengan tanda
"! K003"; pesan WhatsApp lama dikaitkan ke pekerjaannya sekali jalan (10 pesan; "Mantap" dan "ok" saat uji sambungan
dibiarkan lepas karena tidak merujuk pekerjaan).

**Temuan kecil yang belum dibetulkan:** surat tanpa aturan bisa selesai tanpa pemeriksaan manusia; jejak audit dengan kode
bersama menampilkan label terakhir; Gemini masih tier gratis sehingga dokumen instansi sungguhan belum boleh dipakai.

---

### 0.25 Kerja di aplikasi: pastikan dulu, periksa sebelum selesai (15 Desember 2026)

Temuan uji: diminta rencana aksi bulan ini, program membuka periode Triwulan I lalu melaporkannya sebagai hasil.
Perbaikan dibuat umum, tanpa aturan khusus aplikasi tertentu:

1. Instruksi kerja: cocokkan yang tertulis di layar dengan yang diminta sebelum membaca atau mengisi; jawaban
   menyebut sumbernya.
2. Sebelum dinyatakan selesai, model menilai ulang hasilnya. Tidak sesuai: dikembalikan, paling banyak 2 kali;
   sesudah itu dilaporkan dengan keterangan "Perlu dicek".
3. Jalur yang lolos pemeriksaan disimpan sebagai catatan aplikasi per akun (paling banyak 5).

4. Perintah yang hanya meminta membaca: rencana izin tidak mengusulkan isian dan izin akses tidak ikut mengizinkan
   menyimpan.
5. Pertanyaan pilihan lewat WhatsApp: balasan bebas ("1. tombol itu hanya pindah halaman") dipahami model, hanya bila
   yakin; kalau tidak, pemilik diminta membalas nomornya.

Teruji dengan e-Kinerja sungguhan 16 Desember: daftar rencana aksi Bulanan Desember 2026 (15 butir) benar. Poin 5 baru
diuji dengan tes unit.

---

## 1. Prinsip

1. **Frontend dulu, backend kemudian.** Seluruh layar dibangun dan disepakati dengan data contoh. Bentuk data di frontend menjadi kontrak API yang kemudian diikuti backend.
2. **Agen bekerja dari dokumen.** Setiap hasil kerja menyertakan rujukan ke dokumen dan halaman atau bagian. Jika aturan tidak ada di dokumen, agen mengatakannya, bukan menebak.
3. **Manusia tetap memegang keputusan.** Setiap alur bisa diberi titik persetujuan manusia. Agen tidak mengirim apa pun keluar sistem pada versi pertama. Fase E melonggarkannya untuk role yang diberi alat.
4. **Selalu ada batas.** Batas putaran revisi, jumlah langkah, dan biaya per tugas mencegah agen saling melempar pekerjaan tanpa henti.
5. **Pola kode mengikuti edusetara** (`github.com/lowhanfish/edusetara`, commit acuan `38f214d`), kecuali bagian yang disebut di bagian 3.
6. **Tanpa Docker.** Backend memakai `venv` dan `uvicorn`; layanan lain dipasang langsung di mesin.

## 2. Istilah

| Istilah di layar | Nama di kode | Arti |
|---|---|---|
| Organisasi | `organization` | Ruang kerja satu instansi atau usaha |
| Unit / Divisi | `unit` | Kelompok role, bisa bertingkat; tampil sebagai ruangan di kantor 3D |
| Role | `agent` | Karyawan AI dengan tujuan, instruksi, dokumen, dan format hasil |
| Relasi | `agent_relation` | Garis antara dua role beserta aturannya |
| Tugas | `task` | Pekerjaan yang diberikan manusia, berjalan melewati satu atau lebih role |
| Langkah | `task_step` | Satu kali kerja sebuah role dalam satu tugas |
| Hasil | `artifact` | Keluaran sebuah langkah (teks, tabel, berkas) |
| Pemeriksaan | `review` | Penilaian role pemeriksa: diterima atau perlu revisi |
| Persetujuan | `approval` | Keputusan manusia pada titik yang ditentukan |
| Pengguna | `user` | Manusia yang masuk ke aplikasi |
| Hak akses | `access_role` | Peran pengguna: pemilik, admin, anggota, pemantau |

Nama `agent` dipakai di kode karena kata "role" sudah dipakai untuk hak akses pengguna.

## 3. Stack

| Bagian | Pilihan | Catatan |
|---|---|---|
| Frontend | Next.js (App Router), React, TypeScript strict | Versi stabil terbaru saat kerangka dibuat; baca dokumentasi di `node_modules/next/dist/docs/` sebelum menulis kode |
| Gaya | Tailwind CSS | Komponen UI bersama seperti edusetara |
| Data | TanStack Query | Daftar, opsi, mutasi, invalidasi cache |
| State global | Zustand | Sesi, URL API, organisasi aktif, preferensi tampilan |
| Notifikasi | SweetAlert2 | Seperti edusetara |
| Peta relasi | React Flow (`@xyflow/react`) | Editor node dan garis |
| Kantor 3D | Three.js lewat `@react-three/fiber` dan `@react-three/drei` | Karakter blok buatan sendiri |
| Backend | Python 3.12, FastAPI, Pydantic v2 | Dijalankan dengan `uvicorn` di dalam `venv` |
| ORM | SQLAlchemy 2 async, gaya `Column()` | Alembic untuk migrasi |
| Database | PostgreSQL 17 atau lebih baru + pgvector | Driver `psycopg` 3 (async); pengembangan memakai Neon |
| Antrean | Celery + Redis | Worker untuk olah dokumen dan eksekusi agen |
| Model AI | Google Gemini lewat SDK `google-genai` | Nama model diatur di `.env`, tidak ditulis di kode |
| Embedding | `gemini-embedding-2`, 768 dimensi | Sama dengan Toto-L; 768 masih di bawah batas indeks HNSW pgvector (2.000) |
| Auth | JWT di cookie HttpOnly, refresh session, CSRF, Argon2id | Seperti edusetara |
| Uji | pytest, pytest-asyncio, httpx; oxlint atau ESLint, `tsc` | Uji backend memakai PostgreSQL sungguhan |

**Berbeda dari edusetara**

- MySQL diganti PostgreSQL karena pgvector hanya tersedia di PostgreSQL. Penanganan error unik memakai kode PostgreSQL `23505`, bukan MySQL `1062`.
- Next.js dijalankan biasa (`next dev`, `next build`, `next start`), tanpa vinext dan Cloudflare.
- Celery dan Redis ditambahkan.
- Tidak ditiru: pemetaan nama kolom `title`/`uraian`/`desc` di `CRUDBase`, tipe `any`, dan endpoint ganda untuk satu aksi.
- Primary key memakai UUID PostgreSQL, bukan `String(50)`.

## 4. Lingkungan pengembangan (tanpa Docker)

Kondisi mesin saat ini: Python 3.12 ada, Redis 8 sudah berjalan, Node 24 LTS (lewat nvm, versinya di `.nvmrc`). PostgreSQL tidak dipasang lokal: database pengembangan memakai server jauh (Neon, PostgreSQL 18, lewat pooler) yang alamatnya diisi di `server/.env` (`DATABASE_URL`). Ini hanya untuk pengembangan; server produksi ditentukan di fase C.

Karena database pengembangan berada di layanan luar, isi hanya dengan data dan dokumen contoh atau publik.

- [x] Siapkan PostgreSQL dengan pgvector (Neon). Pilihan lokal bila diperlukan nanti: Postgres.app atau kompilasi sumber, karena pgvector dari Homebrew tidak mendukung PostgreSQL 17.
- [x] Naikkan Node ke versi 22 LTS atau lebih baru (Node 20 sudah lewat masa dukungan). Dipilih Node 24 LTS (27 November 2026): `.nvmrc` dan `engines` di `admin/package.json`.
- [x] Buat database `mbuti` dan `mbuti_test`; ekstensi `vector` diaktifkan oleh migrasi.

Menjalankan sistem (empat terminal):

```bash
# backend
cd server && python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn main:app --reload --host 127.0.0.1 --port 8000

# worker (terminal lain, venv yang sama)
celery -A app.workers.celery_app worker --loglevel=info

# penjadwal
celery -A app.workers.celery_app beat --loglevel=info

# frontend
cd admin && npm install && npm run dev
```

Selama fase frontend, cukup terminal frontend dengan `NEXT_PUBLIC_DATA_SOURCE=mock`.

## 5. Struktur direktori

```text
mbuti/
├─ README.md
├─ PLANNING.md
├─ admin/                                   frontend
│  ├─ app/
│  │  ├─ layout.tsx  providers.tsx  globals.css
│  │  ├─ (auth)/login/  (auth)/register/
│  │  ├─ (publish)/                         halaman depan
│  │  └─ (admin)/
│  │     ├─ _components/
│  │     │  ├─ ui/                          button, card, modal, table, input, ...
│  │     │  ├─ layout/                      sidebar, topbar, org switcher
│  │     │  ├─ flow/                        node, edge, panel untuk React Flow
│  │     │  └─ office3d/                    scene, ruangan, karakter, kamera
│  │     ├─ _data/admin-menu.ts
│  │     └─ admin/
│  │        ├─ dashboard/
│  │        ├─ organisasi/{profil,unit,pengguna}/
│  │        ├─ role/                        daftar dan detail role
│  │        ├─ relasi/                      peta relasi
│  │        ├─ pengetahuan/                 dokumen
│  │        ├─ tugas/                       daftar, buat, detail
│  │        ├─ persetujuan/                 kotak masuk persetujuan
│  │        ├─ kantor/                      kantor 3D
│  │        └─ pengaturan/{model-ai,batas-biaya}/
│  │           (tiap fitur: page.tsx, types.ts, hooks/crud.tsx, components/)
│  ├─ lib/
│  │  ├─ api.ts  api_secure.ts  show_swall.ts
│  │  └─ mock/                              data contoh dan pengganti fetch
│  ├─ store/  useAuthStore.ts  useUrlStore.ts  useOrgStore.ts  useOfficeStore.ts
│  ├─ types/global.ts
│  └─ utilities/
└─ server/                                  backend
   ├─ main.py  pyproject.toml  alembic.ini  .env.example
   ├─ alembic/versions/
   ├─ scripts/                              seed, buat superadmin
   ├─ tests/{unit,integration}/
   └─ app/
      ├─ api/deps.py
      ├─ api/v1/router.py
      ├─ api/v1/endpoints/
      │  ├─ auth/  users/
      │  └─ admin/
      │     ├─ organisasi/  unit/  pengguna/
      │     ├─ role/  relasi/  pengetahuan/
      │     ├─ tugas/  persetujuan/  kantor/  pengaturan/
      │        (tiap fitur: route.py, schema.py, service.py)
      ├─ core/          config, security, cookies, csrf, exceptions, logging, rate_limit
      ├─ db/            base, engine, session, transaction
      ├─ models/        auth/, organisasi/, agent/, pengetahuan/, tugas/, biaya/
      ├─ services/
      │  ├─ crud_service.py
      │  ├─ llm/        provider.py, anthropic.py, gemini.py, mock.py
      │  ├─ knowledge/  extract.py, chunk.py, embed.py, search.py
      │  └─ engine/     runner.py, prompts.py, router.py, guards.py, citations.py
      └─ workers/       celery_app.py, ingestion.py, execution.py
```

## 6. Model data

Semua tabel milik organisasi punya `organization_id` dan setiap query difilter dengannya. Kolom umum: `id` UUID, `created_at`, `updated_at`, `created_by`.

### 6.1 Akun dan organisasi

| Tabel | Kolom utama |
|---|---|
| `users` | email, password_hash, full_name, is_active, is_verified |
| `refresh_sessions` | user_id, token_hash, expires_at, revoked_at, user_agent, ip |
| `organizations` | name, slug, description, logo_url, timezone, monthly_budget, status |
| `memberships` | organization_id, user_id, access_role (`owner`, `admin`, `member`, `viewer`) |
| `units` | organization_id, parent_id, name, description, color, position (x, y di denah), sort_order |

### 6.2 Role dan relasi

**`agents`**

| Kolom | Isi |
|---|---|
| unit_id | Divisi tempat role berada |
| name, title | Nama dan jabatan, mis. "Rani", "Penyusun Surat Dinas" |
| goal | Tujuan kerja dalam satu atau dua kalimat |
| instructions | Uraian tugas dan cara kerja |
| input_spec | Isian yang dibutuhkan saat diberi tugas (JSON schema sederhana) |
| output_format | Bentuk hasil: teks bebas, templat, tabel, JSON |
| acceptance_criteria | Daftar kriteria hasil diterima |
| knowledge_scope | `own` (dokumen sendiri), `unit`, `organization` |
| model_profile | Pilihan model (cepat / seimbang / teliti) |
| owner_user_id | Manusia penanggung jawab |
| avatar | JSON: warna kulit, baju, celana, rambut, aksesori |
| desk_position | Posisi meja di ruangan unit |
| status | `draft`, `active`, `paused` |

**`agent_relations`**

| Kolom | Isi |
|---|---|
| source_agent_id, target_agent_id | Dari dan ke |
| relation_type | `handoff` (serahkan), `review` (periksa), `consult` (konsultasi), `escalate` (ke manusia) |
| trigger | `on_complete`, `on_rejected`, `on_condition` |
| condition | Teks kondisi untuk `on_condition` (dinilai model) |
| payload_spec | Apa yang dikirim: hasil saja, hasil + konteks, rujukan |
| expected_output | Apa yang harus dihasilkan penerima |
| max_revisions | Batas bolak-balik untuk `review` (bawaan 2) |
| requires_approval | Perlu persetujuan manusia sebelum relasi dijalankan |
| label, sort_order | Tampilan di peta |

Aturan saat menyimpan peta relasi:

- `handoff` tidak boleh membentuk lingkaran. Lingkaran hanya diizinkan lewat `review` karena dibatasi `max_revisions`.
- Satu role boleh punya beberapa relasi keluar. Jika lebih dari satu cocok, semuanya dijalankan paralel, lalu tugas menunggu semuanya selesai.
- Role dan relasi tidak dihapus permanen bila sudah dipakai tugas; ditandai terhapus (`deleted_at`).
- `consult` dijalankan sebelum role sumber bekerja agar masukannya terpakai.
- Pemantau tidak bisa menjadi tujuan eskalasi.

### 6.3 Pengetahuan

| Tabel | Kolom utama |
|---|---|
| `documents` | organization_id, scope (`agent`, `unit`, `organization`), scope_id, title, doc_type (SOP, manual, panduan, templat, lainnya), status |
| `document_versions` | document_id, version_no, file_path, mime_type, sha256, page_count, is_active |
| `document_sections` | version_id, page_no, heading_path, order_no, text |
| `document_chunks` | section_id, text, tsvector, embedding `vector(768)` |
| `ingestion_jobs` | version_id, status, error_code, attempts, started_at, finished_at |

Versi baru menjadi aktif hanya setelah selesai diolah. Rujukan menyimpan versi yang dipakai; dokumen yang pernah dirujuk hanya ditandai terhapus. Dokumen berlingkup organisasi terbaca semua role.

Format versi pertama: PDF berteks, DOCX, TXT, MD. Rujukan memakai halaman (PDF) atau judul bagian (DOCX/MD). Hasil scan dan OCR ditunda.

Pencarian memakai gabungan kata kunci (`tsvector`) dan kemiripan makna (pgvector), lalu diurutkan ulang. Hanya dokumen dalam lingkup role yang bisa ditemukan.

### 6.4 Tugas dan eksekusi

| Tabel | Kolom utama |
|---|---|
| `tasks` | organization_id, title, brief, input (JSON), entry_agent_id, status, priority, due_at, budget_limit, cost_used, created_by |
| `task_steps` | task_id, agent_id, parent_step_id, via_relation_id, attempt_no, status, input, started_at, finished_at, error_code |
| `artifacts` | step_id, kind, content, file_path, version_no |
| `citations` | artifact_id, chunk_id, document_version_id, page_no, heading_path, quote |
| `reviews` | step_id (langkah pemeriksa), target_artifact_id, verdict (`approved`, `revise`), notes, criteria_results (JSON) |
| `approvals` | task_id, step_id, requested_from (user/akses), decision (`approved`, `rejected`, `revise`), comment, decided_by, decided_at |
| `task_events` | task_id, step_id, type, message, data (JSON) untuk linimasa |
| `llm_calls` | organization_id, agent_id, step_id (kosong untuk uji coba), provider, model, input_tokens, output_tokens, cost, latency_ms, status |

Status tugas: `draft` → `queued` → `running` → `waiting_review` / `waiting_approval` → `completed`, atau `failed` / `cancelled` / `stopped_budget`.

Status langkah: `queued` → `running` → `done` / `revise_requested` / `failed` / `skipped`.

## 7. Cara kerja mesin agen

1. Manusia membuat tugas untuk satu role (atau satu unit; unit memilih role koordinatornya).
2. Worker Celery mengambil langkah `queued`:
   1. Cari potongan dokumen yang relevan dalam lingkup role.
   2. Susun prompt: profil role, tujuan, instruksi, kriteria, input tugas, hasil langkah sebelumnya, catatan revisi, potongan dokumen bernomor. Isi dokumen ditandai sebagai **data, bukan instruksi**.
   3. Panggil model dengan keluaran terstruktur: `status` (`done` / `need_info` / `not_in_documents`), `output`, `sources` (nomor potongan), `notes`.
   4. Server memeriksa rujukan: nomor potongan harus ada di daftar yang diberikan. Rujukan dibuat server dari nomor itu, bukan ditulis model.
   5. Simpan hasil, rujukan, biaya, dan peristiwa linimasa.
3. Server menilai relasi keluar dari role itu:
   - `handoff`: buat langkah baru untuk role tujuan.
   - `review`: buat langkah pemeriksa. Jika hasilnya `revise`, langkah pembuat diulang dengan catatan revisi, maksimal `max_revisions` kali. Setelah batas habis, tugas dieskalasi ke manusia.
   - `escalate` atau `requires_approval`: tugas berhenti dengan status `waiting_approval` sampai manusia memutuskan.
   - Tidak ada relasi keluar: tugas selesai.
4. Pengaman (`engine/guards.py`): batas langkah per tugas (bawaan 20), batas biaya per tugas dan per bulan per organisasi, batas waktu per panggilan model, percobaan ulang dengan jeda untuk galat sementara, dan idempoten per langkah agar langkah tidak diproses dua kali.
5. Versi pertama tidak memberi agen alat lain (internet, email, berkas di luar sistem). Fase E menambahkan alat, pencarian internet, dan kerja di aplikasi luar.

Biaya dalam rupiah dihitung dari token memakai tabel harga per model dan kurs di konfigurasi server. Rincian perilaku mesin ada di `admin/API_CONTRACT.md` bagian 12.

**Penyedia model.** Gemini lewat antarmuka `LLMProvider` (implementasi `gemini` dan `mock` untuk uji), sehingga penyedia lain bisa ditambah tanpa mengubah mesin.

| Pengaturan `.env` | Dipakai untuk |
|---|---|
| `GEMINI_API_KEY`, `GEMINI_API_KEY1`… | Kunci API dengan rotasi bergilir: kunci yang kena batas (429) diistirahatkan sementara dan permintaan pindah ke kunci berikutnya. Logikanya diadaptasi dari `TotO-L-py/backend/app/ai/gemini_keys.py` |
| `LLM_MODEL_FAST` | Profil "cepat": menilai kondisi relasi, merangkum, langkah ringan |
| `LLM_MODEL_BALANCED` | Profil "seimbang": kerja role sehari-hari |
| `LLM_MODEL_THOROUGH` | Profil "teliti": pemeriksa dan dokumen panjang |
| `LLM_FALLBACK_MODEL` | Cadangan saat model utama kena batas kuota atau galat sementara |
| `EMBEDDING_MODEL`, `EMBEDDING_DIMENSION` | `gemini-embedding-2`, `768` |

Pilihan versi Gemini (2.5, 3.0, 3.1, atau yang lebih baru) cukup diisi di `.env`. Daftar model yang aktif di akun Google dicek saat B4 dimulai, karena model lama bisa dihentikan Google. Sebagai pembanding, Toto-L di produksi memakai `gemini-3.8-flash` dengan cadangan `gemini-3.5-flash-lite`.

Membaca dokumen (PDF berteks, DOCX) dilakukan tanpa model AI. Model Gemini multimodal baru dipakai nanti untuk hasil scan dan gambar.

## 8. Rancangan frontend

### 8.1 Menu

| Menu | Isi |
|---|---|
| Dashboard | Ringkasan tugas berjalan, menunggu persetujuan, biaya bulan ini, role paling sibuk |
| Kantor | Tampilan 3D kantor (bagian 8.3) |
| Tugas | Daftar dengan filter status; buat tugas; detail tugas |
| Persetujuan | Kotak masuk keputusan manusia |
| Role | Daftar role per unit; detail role |
| Peta Relasi | Editor node dan garis |
| Pengetahuan | Semua dokumen beserta lingkup dan status olah |
| Organisasi | Profil, unit/divisi, pengguna dan hak akses |
| Pengaturan | Model AI, kunci API, batas biaya |

### 8.2 Layar utama

**Detail role** (tab):

1. Profil: nama, jabatan, unit, tujuan, avatar (pratinjau karakter 3D).
2. Instruksi: uraian kerja, input yang dibutuhkan, format hasil, kriteria diterima.
3. Dokumen: unggah, status olah, versi, lingkup.
4. Relasi: relasi masuk dan keluar (tautan ke peta).
5. Uji coba: beri tugas percobaan tanpa memicu relasi.
6. Riwayat: langkah yang pernah dikerjakan dan biayanya.

**Peta Relasi**: node = role (dikelompokkan per unit), garis berwarna per jenis relasi. Klik garis membuka panel aturan relasi. Validasi lingkaran `handoff` dilakukan sebelum simpan. Posisi node disimpan.

**Buat tugas**: pilih role, isi judul dan arahan, isian sesuai `input_spec` role, batas biaya, tenggat (tugas ke unit dan lampiran ditunda). Pratinjau rute: role mana saja yang kemungkinan terlibat menurut peta.

**Detail tugas**: linimasa langkah (siapa, kapan, status, biaya), hasil tiap langkah dengan rujukan yang bisa diklik ke halaman dokumen, catatan pemeriksaan, tombol setujui / minta revisi / tolak, dan tombol hentikan tugas. Data diperbarui berkala (polling TanStack Query) selama tugas berjalan.

### 8.3 Kantor 3D

- Denah isometrik: tiap unit menjadi ruangan berwarna dengan papan nama. Ukuran ruangan mengikuti jumlah role.
- Tiap role adalah **karakter blok buatan sendiri** (kepala, badan, lengan, kaki dari bentuk kotak), dengan warna dan aksesori dari kolom `avatar`. Tidak memakai karakter, aset, atau nama Roblox.
- Animasi menurut status: diam, mengetik (bekerja), memegang kertas (menunggu pemeriksaan), tanda seru (butuh manusia), tanda silang (gagal).
- Saat tugas berpindah role, sebuah amplop bergerak di sepanjang garis relasi.
- Klik ruangan membuka panel unit (daftar role dan aktivitas hari ini, dokumen terbaru, tombol **Tugaskan divisi ini**). Klik karakter membuka ringkasan role.
- Kinerja: geometri sederhana, `instancedMesh` bila role banyak, render hanya saat ada perubahan, batas awal sekitar 100 role per tampilan. Pada perangkat lemah atau layar sempit tersedia tampilan daftar 2D.

### 8.4 Data contoh selama fase frontend

- `lib/mock/` berisi satu organisasi contoh: 3 unit, 6 role, 5 relasi, 8 dokumen, 6 tugas dalam berbagai status, termasuk satu yang berputar revisi dan satu yang menunggu persetujuan.
- `hooks/crud.tsx` tetap memakai `fetchData`. Bila `NEXT_PUBLIC_DATA_SOURCE=mock`, `fetchData` dialihkan ke pengendali di `lib/mock/handlers.ts` yang meniru URL dan bentuk respons API. Halaman tidak tahu datanya palsu, sehingga saat backend siap cukup mengganti variabel lingkungan.
- Data contoh disimpan di memori peramban (dan `localStorage`) agar tambah, ubah, hapus terasa nyata selama demo.
- Simulasi eksekusi: tugas contoh berpindah status setiap beberapa detik supaya linimasa dan kantor 3D bisa diperagakan.
- Data contoh fiktif dan netral; tidak memakai data instansi sungguhan.

### 8.5 Bentuk respons API (kontrak)

Mengikuti edusetara:

```json
{ "success": true, "statusCode": 200, "message": "…", "data": { } }
{ "success": true, "statusCode": 200, "total": 42, "skip": 0, "limit": 10, "data": [ ] }
```

Pola URL per fitur: `GET /read`, `GET /option`, `GET /{id}`, `POST /create`, `PUT /update/{id}`, `DELETE /delete/{id}`, ditambah aksi khusus seperti `POST /api/v1/admin/tugas/{id}/approve`. Prefix `/api/v1/admin/<fitur>`. Daftar endpoint lengkap ada di [`admin/API_CONTRACT.md`](admin/API_CONTRACT.md).

## 9. Rancangan backend

- `route.py` tipis: validasi, `Depends`, panggil `service.py`.
- `service.py`: aturan bisnis dan query; selalu menerima `organization_id` dari dependency, tidak dari body.
- `deps.py`: `get_db`, `get_current_user`, `get_current_membership(org_id)`, `require_access("admin", ...)`.
- `CRUDBase` hanya untuk tabel sederhana (unit, pengaturan). Role, relasi, tugas, dan dokumen memakai service sendiri.
- Unggahan disimpan di `server/uploads/<organization_id>/...`, dilayani lewat endpoint yang memeriksa hak akses, bukan folder statis publik.
- Kunci API penyedia model hanya ada di `server/.env`, tidak disimpan di database.
- Celery: antrean `ingestion` dan `execution` terpisah agar olah dokumen besar tidak menahan tugas.
- Uji: database `mbuti_test`, penyedia model `mock`, uji isolasi antar-organisasi untuk setiap endpoint.

## 10. Keamanan

- Isolasi organisasi: setiap query lewat `organization_id` dari keanggotaan pengguna; uji khusus memastikan pengguna organisasi A tidak bisa membaca data B.
- Hak akses: pemilik/admin mengatur organisasi, role, relasi, dan pengaturan; anggota membuat tugas dan memberi persetujuan yang ditujukan padanya; pemantau hanya membaca.
- Prompt injection: isi dokumen dan input tugas dibungkus sebagai data; agen tidak punya alat yang bisa mengirim keluar; rujukan dibuat server.
- Unggahan: batas ukuran, cek tipe dari isi berkas, nama berkas acak, hash SHA-256.
- Cookie HttpOnly + CSRF, batas laju login, Argon2id, sesi bisa dicabut.
- Log tidak menyimpan kunci API atau isi dokumen lengkap.

## 11. Tahapan

### Fase A — Frontend dengan data contoh

**A0. Kerangka frontend**
- [x] Buat `admin/` dengan Next.js, TypeScript, Tailwind, TanStack Query, Zustand, SweetAlert2; `.env.example`.
- [x] Salin pola komponen UI, layout, menu, `api_secure.ts`, `useUrlStore`, `useAuthStore` dari edusetara dan sesuaikan identitas MBUTI.
- [x] Lapisan data contoh (`lib/mock/`) dan pengalih `NEXT_PUBLIC_DATA_SOURCE`.
- Selesai bila: `npm run dev`, lint, typecheck, dan build lulus; halaman login contoh masuk ke dashboard kosong.

**A1. Organisasi, unit, pengguna**
- [x] Profil organisasi, CRUD unit bertingkat, daftar pengguna dan hak akses.

**A2. Role**
- [x] Daftar role per unit, form tambah/ubah, detail role dengan enam tab, editor avatar dengan pratinjau.

**A3. Pengetahuan**
- [x] Unggah dokumen (simulasi status olah), daftar per lingkup, versi, pratinjau rujukan halaman.

**A4. Peta relasi**
- [x] Editor React Flow, panel aturan relasi, validasi lingkaran, simpan posisi.

**A5. Tugas dan persetujuan**
- [x] Buat tugas dengan pratinjau rute, daftar tugas, detail dengan linimasa dan rujukan, kotak masuk persetujuan, simulasi eksekusi.

**A6. Kantor 3D**
- [x] Ruangan per unit, karakter blok, animasi status, panel unit dan role, amplop berpindah, tampilan daftar 2D.

**A7. Dashboard dan pengaturan**
- [x] Ringkasan, pengaturan model AI dan batas biaya. Nilainya dipakai mesin simulasi dan form Buat tugas.

**A8. Kontrak API**
- [x] Tulis [`admin/API_CONTRACT.md`](admin/API_CONTRACT.md) dari `types.ts` dan pengendali mock.
- [x] Ditinjau bersama; seluruh usulan disetujui (26 November 2026, kontrak bagian 13) dan diterapkan ke data contoh.

### Fase B — Backend

**B0. Kerangka backend** (selesai 26 November 2026): `server/` dengan venv, FastAPI, config, exceptions, logging, Alembic, koneksi PostgreSQL, Celery, health check, pytest.

**B1. Auth dan organisasi** (selesai 26 November 2026): login, refresh, logout, CSRF, batas laju, skrip akun pertama, keanggotaan, profil, unit, uji isolasi. Undangan dan pendaftaran menyusul.

**B2. Role dan relasi** (selesai 26 November 2026): CRUD, validasi graf, tandai terhapus alih-alih hapus, `agent_count` di profil dan unit, tolak hapus unit yang masih punya role, dan pemantau bukan tujuan eskalasi. Uji coba role menyusul di B4.

**B3. Pengetahuan** (selesai 26 November 2026): unggah, worker ekstraksi, potong, embedding, pencarian gabungan, baca versi lama, unduh berkas, tolak hapus unit atau role yang masih punya dokumen, `document_count`. Keadaan olah disimpan pada tabel versi (tanpa tabel `ingestion_jobs` terpisah).

**B4. Eksekusi satu role** (selesai 26 November 2026; termasuk pengaturan model AI dan batas biaya): provider model, runner, rujukan, biaya, uji coba role dari tab "Uji coba".

**B5. Relasi dalam eksekusi** (selesai 26 November 2026; juga: tabel rujukan hasil, dan dokumen yang dirujuk diarsipkan bukan dihapus; tolak hapus role yang terlibat tugas berjalan, isi `task_count`, batas revisi dari pengaturan): handoff, review dengan batas revisi, eskalasi, persetujuan, hentikan tugas, pengaman biaya dan langkah, konsultasi sebelum bekerja, pemicu `on_rejected` (lalu tampilkan kembali pilihannya di peta).

**B6. Penyambungan** (selesai 26 November 2026): frontend beralih `NEXT_PUBLIC_DATA_SOURCE=api`, perbaiki selisih kontrak, kantor 3D membaca status nyata.

### Fase C — Pengerasan dan rilis

- [x] Uji alur ujung ke ujung untuk contoh "Penyusun Surat → Pemeriksa Surat → Persetujuan Kepala"
      (`server/tests/integration/test_sample_flow.py`, data contoh lewat `scripts/data_contoh.py`).
- [x] Batas laju, audit log, cadangan database, pemantauan galat. Cadangan dibuat tanpa `pg_dump` dan pemulihannya
      diuji di database uji. Pemantauan berupa pemeriksaan berkala dan kode galat; pemberitahuan email saat gagal,
      pengingat, dan pulih ditambahkan 26 November 2026 (`ALERT_EMAILS`, `app/services/alerts.py`).
- [ ] Deploy tanpa Docker: `systemd` untuk uvicorn, worker, dan beat; Nginx sebagai reverse proxy; `next build` + `next start`.
      Berkas dan panduan ada di `deploy/`, tetapi **belum dipasang di server** (menunggu server tujuan).
- [x] README: persiapan lingkungan, migrasi, seed, menjalankan, uji, dan cara membuat modul baru.

### Fase D — SaaS (setelah fase C)

> **Ditahan sejak 2 Desember 2026** (bagian 0.3): tidak dirilis, satu pengguna Diskominfo. Dilanjutkan hanya bila
> eksperimen (bagian 0.5) mendukung jalur SaaS. D1 yang sudah jadi tetap ada.

MBUTI semula ditujukan menjadi layanan SaaS. Versi pertama (fase A–C) dipakai satu pengguna per organisasi dengan akun yang
dibuat lewat skrip; data sudah dipisah per organisasi. Fase ini dimulai setelah alur utama terbukti jalan, dan
rinciannya disepakati dulu sebelum dikerjakan.

- [x] Pendaftaran mandiri, verifikasi email, penerimaan undangan, dan lupa kata sandi (D1, 26 November 2026).
- [ ] Satu pengguna di beberapa organisasi, dengan pemilih organisasi.
- [ ] Paket langganan, kuota per paket (role, dokumen, biaya model), dan pembayaran. Halaman depan sudah menampilkan
      harga **rencana** lama (Perintis Rp0, Tim Rp299.000, Instansi Rp1.490.000 per bulan;
      `admin/app/(publish)/_landing/Pricing.tsx`). Sejak 29 November 2026 halaman depan menampilkan paket rancangan D2,
      tetap berlabel harga rencana.
- [ ] Panel pengelola platform: daftar organisasi, pemakaian, dan penangguhan.
- [ ] Kunci model berbayar dengan pembagian kuota antar-organisasi, agar satu pelanggan tidak menghabiskan jatah yang lain.
- [ ] Penyimpanan berkas di luar disk server, ekspor dan penghapusan data organisasi.
- [ ] Ketentuan layanan dan kebijakan privasi.

#### D1. Akun mandiri: rancangan (disepakati 26 November 2026)

Cakupan: daftar, verifikasi email, terima undangan, lupa kata sandi. Langganan dan pembayaran tidak termasuk (D2).
Tetap satu organisasi per pengguna.

**Alur 1. Daftar**

1. `/daftar`: nama lengkap, email, kata sandi (minimal 10 karakter, sama dengan skrip akun), nama organisasi, sektor,
   centang setuju ketentuan layanan.
2. Server membuat akun (`is_verified=false`), organisasi baru, dan keanggotaan **pemilik**, lalu mengirim tautan
   verifikasi (berlaku 24 jam). Halaman berpindah ke `/daftar/terkirim` ("Periksa email Anda") dengan tombol kirim ulang.
3. Jawaban selalu sama walau email sudah terdaftar, supaya orang lain tidak bisa mengecek email siapa yang punya akun.
   Pemilik email itu menerima email "Anda sudah punya akun" berisi tautan masuk dan lupa kata sandi.
4. `/verifikasi?token=…`: akun ditandai terverifikasi, sesi dibuat, lalu masuk ke `/admin` dengan panduan awal
   (buat unit, role pertama, unggah dokumen).
5. Masuk sebelum verifikasi: kata sandi benar tetapi email belum terverifikasi dijawab `403` "Verifikasi email dulu"
   dengan tombol kirim ulang.
6. Mode pendaftaran lewat `.env` `REGISTRATION_MODE`:
   - `closed`: halaman daftar ditutup (perilaku sekarang).
   - `approval` (**dipilih**): setelah verifikasi, organisasi berstatus `pending` dan halaman admin menampilkan
     "Menunggu persetujuan". Pengelola menyetujui lewat skrip `python -m scripts.setujui_organisasi` sampai panel
     pengelola platform ada. Alasannya: Gemini masih tier gratis dan kuotanya dipakai bersama Toto-L.
   - `open`: langsung aktif.

**Alur 2. Undangan**

1. Undangan yang sudah ada (`POST /admin/pengguna/invite`) kini juga mengirim email berisi tautan (berlaku 7 hari);
   admin bisa mengirim ulang atau membatalkan dari halaman Pengguna.
2. `/undangan?token=…` menampilkan nama organisasi, pengundang, email, dan hak akses. Penerima mengisi nama dan kata
   sandi, lalu langsung masuk. Email dianggap terverifikasi karena tautannya sampai ke kotak masuk.
3. Email yang sudah punya akun di organisasi lain ditolak (`409`), sampai fitur satu pengguna di banyak organisasi ada.

**Alur 3. Lupa kata sandi**

1. Tautan "Lupa kata sandi?" di `/login` menuju `/lupa-sandi` (isi email). Jawaban selalu sama.
2. Tautan atur ulang berlaku 1 jam dan sekali pakai. `/atur-ulang-sandi?token=…`: kata sandi baru dua kali.
3. Setelah berhasil, semua sesi lama dicabut, pengguna diberi tahu lewat email, dan kejadiannya masuk jejak audit.

**Teknis**

- Tabel `auth_tokens`: `user_id`, `purpose` (`verify`, `reset`, `invite`), `membership_id` (untuk undangan),
  `token_hash` (SHA-256; token asli hanya ada di email), `expires_at`, `used_at`. Token baru dengan tujuan sama
  membatalkan yang lama.
- Kolom `organizations.status`: `pending`, `active`, `suspended` (juga dipakai panel pengelola nanti).
- Pengirim email lewat antrean Celery `default`, dengan pilihan `EMAIL_BACKEND`: `console` (pengembangan; isi email
  ditulis ke log, tanpa layanan luar), atau `smtp`. Selama pengembangan dipakai `console`; pengirim sungguhan dipilih sebelum pemasangan di server. Templat email dalam
  Bahasa Indonesia dengan teks polos dan HTML sederhana.
- Endpoint publik (dengan pemeriksaan `Origin`, tanpa CSRF seperti login):
  `POST /auth/register`, `POST /auth/verify-email`, `POST /auth/resend-verification`, `POST /auth/forgot-password`,
  `POST /auth/reset-password`, `GET /auth/invite/{token}`, `POST /auth/accept-invite`.
- Batas laju: daftar 5 per jam per alamat; kirim ulang verifikasi dan lupa kata sandi 3 per jam per email dan
  10 per jam per alamat.
- Halaman ketentuan layanan dan kebijakan privasi: tautan di formulir daftar wajib ada. Dipakai halaman
  sementara yang jujur menyebut status uji coba, lalu teks final menyusul sebelum pendaftaran dibuka untuk umum.
- Urutan kerja: halaman dengan data contoh (mode `mock` menampilkan "email" di panel samping) → kontrak API → backend
  → uji (termasuk token kedaluwarsa, dipakai dua kali, dan email ganda).

Kemajuan:

- [x] Halaman dengan data contoh (26 November 2026): `/daftar`, `/daftar/terkirim`, `/verifikasi`, `/lupa-sandi`,
      `/atur-ulang-sandi`, `/undangan`, `/menunggu-persetujuan`, `/ketentuan`, `/privasi`; kirim ulang undangan di
      halaman Pengguna; panel Kotak keluar dan tombol setujui simulasi di mode `mock`. `MOCK_DB_VERSION` naik ke 10.
- [x] Kontrak API (26 November 2026, `admin/API_CONTRACT.md` bagian 15): endpoint di atas, `GET /auth/options`,
      `POST /admin/pengguna/resend-invite/{id}`, `organization.status` pada profil, dan kolom `code` pada galat
      (`email_not_verified`, `invalid_token`, `organization_pending`, `organization_suspended`).
- [x] Backend, skrip `scripts.setujui_organisasi`, dan uji (26 November 2026): tabel `auth_tokens`, kolom
      `organizations.status` dan `users.terms_accepted_at`, pengirim email lewat Celery (`console` atau `smtp`),
      batas laju per jam, dan `tests/integration/test_accounts.py`. Pengirim email sungguhan dipilih sebelum
      pemasangan di server.

#### D2. Paket dan harga: rancangan (disepakati 29 November 2026)

> Diperbarui oleh analisis di bagian 0.12 (2 Desember 2026): menambah paket **Mulai** dan memeriksa ulang angka.
> Fase D ditahan; tabel di bawah tetap rancangan, bukan janji.

Satu langganan untuk satu unit kerja. Tidak ada paket "tanpa batas": satu kabupaten bisa punya puluhan OPD,
kecamatan, dan kelurahan. Harga per bulan, **belum termasuk PPN**.

| Paket | Per bulan | Role (pakai browser) | Kredit AI | Pendampingan | Biaya pasang, sekali |
|---|---|---|---|---|---|
| Uji coba 14 hari | Gratis | 3 (0) | 30 tugas | – | – |
| Unit (kecamatan, kelurahan, tim) | Rp599.000 | 10 (3) | Rp100.000 | 1 jam | Rp750.000 |
| Instansi (1 OPD) | Rp1.490.000; tahunan Rp1.240.000 | 25 (10) | Rp300.000 | 2 jam | Rp2.500.000 |
| Tambah 10 role | Rp400.000 | +10 | +Rp100.000 | – | – |

- Paket Tim lama dilebur ke Unit.
- Pemasangan di server pelanggan dijual terpisah. Kontrak kabupaten boleh diberi potongan; hitungan contohnya 36
  Instansi dan 36 Unit dengan potongan 20%.
- Kredit AI diukur dengan penghitung biaya aplikasi (sebelum PPN). Dengan 3.5 Flash-Lite, Rp300.000 cukup sekitar 2.200
  langkah; dengan profil Teliti sekitar 670 langkah, padahal 25 role sekali sehari memakai 1.100 langkah.

**Asumsi hitungan** (perlu diganti angka nyata): kurs Rp18.000; PPN layanan Gemini 11%; ukuran langkah wajar 4.000
token masuk dan 2.500 keluar (Rp134 pada 3.5 Flash-Lite, Rp446 pada profil Teliti; harga Gemini dibaca 29 November
2026); server per pelanggan Rp70.000 (Unit) dan Rp100.000 (Instansi) dengan sekitar 20 pelanggan; pendampingan
Rp100.000 per jam; pajak dan administrasi 5%; penjualan 10%; biaya tetap Rp25 juta per bulan.

| Sisa per bulan | Terburuk (kredit dan pendampingan habis) | Wajar (terpakai separuh) |
|---|---|---|
| Instansi | Rp633.500 (43%) | Rp900.000 (60%) |
| Instansi tahunan | Rp421.000 (34%) | Rp687.500 (55%) |
| Unit | Rp228.000 (38%) | Rp334.000 (56%) |
| Tambah 10 role | Rp179.000 (45%) | Rp234.500 (59%) |
| Kabupaten, 36 + 36, potongan 20% (pendapatan Rp60,2 juta) | Rp19,4 juta (32%) | Rp32,7 juta (54%) |

Titik impas biaya tetap: 28–40 pelanggan Instansi, atau 75–110 pelanggan Unit.

**Belum dibangun, jangan dijanjikan dulu:** batas role per paket, kredit yang diatur pengelola platform (sekarang batas
biaya diatur tenant), pembayaran, browser (E4), dan pemasangan di server pelanggan. **Belum dipastikan:** perlakuan
pajak penjualan ke pemerintah (tanyakan konsultan), harga pesaing, dan kesediaan pelanggan membayar.

### Fase E — Role sebagai pekerja (disepakati 27 November 2026)

Role MBUTI adalah **pekerja virtual yang mewakili orang tertentu**. Ia dibentuk lewat analisis dan tanya jawab,
punya keterampilan yang luwes, bisa bekerja sendiri di aplikasi luar, dan menjalankan tugas sekali maupun tugas
rutin. Fase ini melonggarkan dua batas versi pertama, untuk role yang diberi alat: agen boleh memakai alat
(bagian 7 butir 5) dan boleh bekerja di aplikasi di luar MBUTI (bagian 1 butir 3). Persetujuan manusia tetap bisa
dipasang di setiap alur.

Fase E dan fase D berjalan terpisah: fase D mengurus SaaS (multi-organisasi, paket, kuota, panel pengelola), fase E
mengurus kemampuan role. Rincian tiap tahap E disepakati dulu sebelum dikerjakan, dengan urutan kerja seperti D1:
halaman dengan data contoh → kontrak API → backend → uji.

#### Prinsip fase E

1. **Umum untuk semua jenis tenant.** MBUTI dipakai instansi pemerintah maupun swasta (air minum, pertambangan,
   properti, konten, pendidikan, dan lainnya). Tidak boleh ada fitur yang hanya masuk akal untuk satu sektor. Hal
   khusus sektor masuk lewat dokumen, templat, dan paket industri. Pemerintahan (Perbub tata naskah, e-kinerja,
   SIASN, SIPD) hanya salah satu contoh.
2. **Luwes, tidak kaku.** Tenant menulis dengan bahasa biasa; AI yang menerjemahkannya menjadi keterampilan, alat,
   dan jadwal, lalu menampilkan hasilnya untuk disetujui.
3. **Utamakan perangkat lunak open source** untuk semua alat yang dipasang dan dijalankan sendiri, dengan lisensi
   yang aman untuk SaaS (MIT, Apache, BSD, MPL, LGPL). AGPL dihindari. Lisensi dicek setiap ada alat baru dan dicatat
   di tabel alat di bawah. Perangkat lunak berbayar atau berlisensi khusus tidak dipakai.
4. **Model AI lewat API.** Prinsip open source tidak berlaku untuk model: Gemini dipakai lewat API (penyedia lain
   bisa ditambah lewat `LLMProvider`).
5. **Angka dihitung program, bukan model.** Role menyusun struktur dan rumus; program yang menghitung.
6. **Hemat kuota.** Gemini masih tier gratis dan dipakai bersama Toto-L: pekerjaan yang bisa dikerjakan lokal tidak
   memakai API, dan uji hanya dengan dokumen contoh atau publik.

#### 1. Pembentukan role: analisis, tanya jawab, Final

1. **Bahan dari pembuat role:** uraian jabatan (tupoksi, job description, SOP jabatan) dalam PDF atau DOCX; daftar
   alat, aplikasi, dan kemampuan (misalnya Word, Excel, Visual Studio Code, JavaScript, ERP, aplikasi kinerja);
   deskripsi bebas tentang pekerjaan dan orang yang diwakili.
2. **Analisis AI** menyusun **kartu keterampilan**: ringkasan tugas, kemampuan, alat yang dipakai (dipetakan ke
   katalog alat; nama alat tidak perlu diketahui tenant), langkah kerja termasuk titik persetujuan manusia, bahan yang
   dibutuhkan, dan hal yang masih kabur atau bertentangan.
3. **Sesi tanya jawab.** Role bertanya kepada pembuatnya (*"Pak, laporan bulanan ini dikirim ke siapa dan formatnya
   seperti apa?"*), pembuat menjawab, rancangan diperbarui, dan berulang sampai jelas. Role tidak sekadar menurut:
   alat yang kurang, bahan yang tidak lengkap, atau instruksi yang bertentangan dengan uraian jabatan disampaikan.
4. **Final.** Sebelum Final, role berstatus *draf* dan tidak menerima tugas. Tanya jawab disimpan sebagai pengetahuan
   role dan ikut dipakai saat bekerja.
5. **Ubah setelah Final** membuka tanya jawab baru dan perlu Final lagi. Versi lama tetap tercatat.
6. Keterampilan yang belum bisa dijalankan ditandai **belum didukung**, diberi pengganti bila ada, dan dicatat sebagai
   permintaan untuk pengelola platform.

#### 2. Keterampilan dan alat

- **Alat jadi** didahulukan: aman, hasilnya konsisten, biayanya mudah dihitung.
- **Ruang kerja terisolasi** sebagai cadangan: AI menulis dan menjalankan skrip di ruang berisi FFmpeg, LibreOffice,
  Python, dan alat video. Dibatasi per paket, dengan batas waktu, memori, dan biaya.
- Alat berat (render video, OCR massal, ruang kerja) memakai antrean worker sendiri.
- Berkas dari tenant dianggap tidak tepercaya: makro dimatikan, konversi di proses terpisah dengan batas waktu dan
  memori, folder per organisasi.
- Templat milik tenant (kop surat, format laporan) dihormati: role mengisi kolom yang ditandai.
- **Paket industri:** saat mendaftar, tenant memilih jenis organisasi, lalu MBUTI menyiapkan contoh unit, role,
  relasi, templat, dan keterampilan untuk disesuaikan. Paket bisa terus ditambah (pemerintahan, air minum,
  pertambangan, properti, konten, pendidikan, dan lainnya).

Katalog alat (semua open source):

| Kelompok | Isi | Perangkat lunak (lisensi) |
|---|---|---|
| Dokumen | DOCX/XLSX/PPTX/ODT ke PDF dan sebaliknya; gabung, pisah, kompres, tanda air, isi formulir PDF; isi templat dokumen organisasi. Hasil tetap `.docx`/`.xlsx` yang bisa dibuka di Word dan Excel | LibreOffice tanpa layar (MPL), pypdf (BSD), pikepdf (MPL), python-docx (MIT) |
| Data | Membuat dan mengisi spreadsheet, rumus, grafik sederhana, laporan tabel | openpyxl (MIT), lalu LibreOffice menghitung ulang rumus |
| Media | Video dari templat (pengganti Remotion, yang bukan open source murni), potong, gabung, takarir, gambar, poster | Revideo atau Motion Canvas (MIT), FFmpeg (LGPL), MoviePy (MIT), Pillow (HPND), Inkscape (GPL, dijalankan sebagai program terpisah) |
| Pembacaan | OCR hasil scan | Tesseract (Apache) atau PaddleOCR (Apache); halaman kompleks lewat Gemini (lihat bagian 3) |
| Browser | Membuka dan mengisi aplikasi luar | Playwright (Apache), Chromium (BSD) |
| Integrasi | Webhook atau API milik tenant (CMS, penyimpanan berkas, ERP) | Dikerjakan paling akhir, dengan batasan ketat |

#### 3. Pengetahuan

- Lingkup dokumen **organisasi, unit, dan role sudah ada** (bagian 6.3). Aturan seperti Perbub tata naskah atau SOP K3
  sudah bisa diunggah sebagai pengetahuan organisasi.
- **Pustaka kebijakan dan aturan organisasi**, terpisah dari SOP biasa: peraturan, kebijakan perusahaan, standar mutu,
  panduan merek. Dicek lebih dulu saat role bekerja.
- **Aturan menjadi templat:** AI mengenali jenis dokumen, susunan, penomoran, dan tata letak dari aturan yang
  diunggah, lalu menyusun templat DOCX yang diisi alat dokumen.
- **Pencarian internet** per role (boleh atau tidak), dengan tautan sumber. Sejak 28 November 2026 pencarian gratis
  `ddgs` (MIT, cara Toto-L) dipakai lebih dulu dan Google Search bawaan Gemini menjadi cadangan. Pustaka ini tidak
  resmi (membaca halaman mesin pencari); nilai ulang sebelum dijual sebagai SaaS.
  Temuan yang berguna bisa diusulkan untuk disimpan sebagai pengetahuan organisasi.
- **Urutan rujukan:** aturan organisasi → hasil tanya jawab → dokumen umum → internet. Bila berbeda, aturan organisasi
  yang dipakai.
- **PDF kompleks** (tabel, grafik, diagram, hasil scan), mengikuti cara Toto-L
  (`TotO-L-py/backend/app/ai/providers.py`, `get_multimodal_embedding`; diadaptasi, tanpa bergantung pada Toto-L):
  - halaman teks biasa dibaca lokal lalu dibuat embedding teks (seperti sekarang);
  - halaman berat dideteksi, dibuat **embedding multimodal per halaman** dengan `gemini-embedding-2`, dan gambar
    halamannya disimpan;
  - saat halaman itu terpilih, gambarnya dikirim ke Gemini bersama prompt, dan rujukan menampilkan potongan gambar
    bagian halaman yang dipakai.
  - Toto-L memakai PyMuPDF (AGPL), jadi hanya caranya yang diambil: MBUTI memakai pypdfium2 (Apache/BSD) untuk
    merender dan memeriksa halaman, dan Pillow (HPND) untuk memotong dan mengecilkan gambar.
- **Membaca gambar:** role bisa membaca gambar yang dilampirkan ke tugas maupun yang ada di pengetahuan (desain, foto
  lapangan, kuitansi, grafik, tangkapan layar) lewat Gemini multimodal, sama seperti halaman PDF kompleks. Contoh:
  *"Amir, lihat desain ini, apa yang kurang?"*, atau role auditor yang memeriksa foto dan nota terhadap daftar
  periksa. Hasilnya berupa daftar temuan, kotak bernomor di atas gambar, rujukan ke pedoman, dan rekomendasi.
  Mendesain ulang (berkas SVG/HTML yang bisa diedit, atau gambar baru dari model lewat API) masuk E5.

#### 4. Mode penyusunan

Per role, bisa diganti per tugas:

- **Dari data:** hanya memakai dokumen, catatan, dan hasil tugas yang ada.
- **Lengkapi:** memakai data yang ada, bagian yang kosong disusun sendiri.
- **Susun bebas:** membuat dokumen utuh sesuai perintah dan format walaupun tanpa data masukan (misalnya laporan
  jaringan bulanan).

Linimasa internal mencatat mode setiap hasil; tanda ini tidak tercetak di dokumen. Lampiran: berkas yang sudah ada
dipakai, atau dibuatkan role dalam PDF, DOCX, atau XLSX.

#### 5. Bekerja di aplikasi luar

- **Brankas akun per role:** alamat aplikasi, username, password, dan sumber OTP per aplikasi. Membuka atau mengubah
  isinya memerlukan OTP pemiliknya. Isinya tidak pernah ditampilkan ke model AI; hanya alat yang memakainya, dan
  setiap pemakaian masuk jejak audit.
- **OTP authenticator** (seperti Google Authenticator): kunci rahasianya disimpan di brankas saat OTP diaktifkan,
  lalu MBUTI membuat kodenya sendiri tanpa konfirmasi.
- **OTP lewat email atau SMS:** role meminta kodenya ke pemilik lewat WhatsApp (bagian 7), lalu langsung memakainya.
  Setiap pengguna manusia menyimpan satu nomor HP. Membaca kotak masuk atau meneruskan SMS otomatis bisa ditambah nanti.
- **Browser** dengan sesi tersimpan per role per aplikasi, supaya jarang perlu masuk ulang.
- Hasil dilaporkan di MBUTI (linimasa dan notifikasi) dengan tangkapan layar sebagai bukti.
- **Kapasitas Playwright:** satu proses Chromium dengan banyak context terisolasi (satu per role per aplikasi); sesi
  disimpan sebagai storage state dan context ditutup setelah tugas selesai. Perkiraan: Chromium ±150–250 MB, satu
  context ±50–300 MB tergantung berat aplikasinya. Tugas browser masuk antrean dengan batas jumlah yang jalan
  bersamaan (per server dan per tenant), dan jadwal yang sama disebar otomatis (misalnya 16.00–16.30). Untuk 21 role:
  minimum 2 vCPU/4 GB (2–3 browser bersamaan), disarankan 4 vCPU/8 GB (5 browser bersamaan). Angka ini perlu diukur
  di aplikasi sungguhan.

#### 6. Tugas sekali dan tugas rutin

- **Tugas sekali:** "Buatkan surat ini, laporkan kalau selesai." Berjalan sekali lalu selesai.
- **Tugas rutin:** jadwal ditulis dengan bahasa biasa (*"Isi laporan harian setiap Senin–Jumat pukul 16.05, jangan
  saat libur"*). AI mengubahnya menjadi jadwal dan menampilkan putaran berikutnya untuk disetujui.
  - Pilihan: harian, hari kerja, mingguan, bulanan (tanggal tertentu atau hari kerja terakhir), triwulan, tanggal
    tertentu; batas akhir bila perlu; bisa dijeda dan dilanjutkan.
  - **Kalender:** diatur sepenuhnya oleh tenant (hari kerja, shift, libur apa pun termasuk libur nasional negaranya,
    hari kerja pengganti) dan cuti pemilik role.
  - **Gagal:** coba ulang dengan jeda, beri tahu pemilik, lalu diisi susulan atau dilewati sesuai pilihan saat
    membuat jadwal.
  - **Riwayat putaran:** tanggal, hasil, lampiran, dan bukti setiap putaran.
- Penjadwal (Celery beat) sudah ada; yang ditambah tabel jadwal, kalender, dan halamannya.

#### 7. WhatsApp

Untuk **konfirmasi kode** (meminta OTP yang dikirim lewat email atau SMS dan menerima balasannya) dan, sejak
diskusi 2 Desember 2026, untuk **persetujuan hasil kerja oleh pemilik role** (bagian 0.3 butir 7 sampai 9).
Perintah dan laporan lengkap tetap lewat MBUTI. Selama uji coba memakai pustaka tidak resmi (Baileys, MIT; nomor
berisiko diblokir); jalur WhatsApp Business Platform resmi disediakan di samping itu untuk nanti. Telegram bisa
menjadi saluran tambahan. **Pengerjaannya ditunda sampai diminta.**

#### Tahapan

- [x] **E1. Pembentukan role dan pengetahuan** (selesai 28 November 2026; dicoba dengan Gemini di mbuti_test lalu dibatalkan: analisis, tanya jawab, dan temuan poster berjalan baik; pencarian internet kena 429 di semua kunci, kemungkinan kuota grounding tier gratis): bahan uraian jabatan dan daftar alat, analisis AI, kartu
      keterampilan, tanya jawab, Final, versi role; pustaka kebijakan dan aturan; pencarian internet per role;
      PDF kompleks dan gambar dengan Gemini multimodal, termasuk lampiran gambar pada tugas.
- [x] **E2. Tugas rutin** (selesai 28 November 2026): jadwal dari bahasa biasa, kalender libur dan kalender kerja tenant, cuti pemilik role,
      coba ulang dan susulan, riwayat putaran.
- [x] **E3. Surat dan berkas hasil** (selesai 28–29 November 2026): surat DOCX dan PDF dengan nomor register,
      spreadsheet, mode penyusunan, laporan. Presentasi belum.
- [x] **E4. Bekerja di aplikasi luar** (selesai 2 Desember 2026): brankas akun per role, verifikasi dua langkah, kerja
      langsung dari perintah, bertanya saat ragu, persetujuan sebelum mengubah data, catatan aplikasi, hasil cetak, dan
      jalan pintas.
- [ ] **E5. Media dan ruang kerja:** video dan gambar dari alat open source, ruang kerja terisolasi.
- [ ] **E6. WhatsApp** (ditunda sampai diminta). Cakupan diperluas oleh diskusi 2 Desember 2026: selain konfirmasi
      kode OTP, juga persetujuan hasil kerja oleh pemilik role dengan kode per pekerjaan, nomor terverifikasi per
      role, jalur tidak resmi untuk uji dan jalur resmi nanti (bagian 0.3 butir 8 sampai 12).
- [ ] Paket industri, disusun bertahap seiring E1–E5.

#### E1. Pembentukan role dan pengetahuan: rancangan (disepakati 27 November 2026)

Dibagi empat bagian: **E1a** pembentukan role, **E1b** pustaka kebijakan dan urutan rujukan, **E1c** PDF kompleks dan
gambar, **E1d** pencarian internet. Halaman keempatnya dibuat sekaligus dengan data contoh, kontrak API ditulis
sekali, lalu backend dan uji dikerjakan per bagian (commit dan push tiap bagian).

**Alur layar**

1. **Buat role** menawarkan dua jalan: *Bentuk dengan analisis* (disarankan; isi nama, jabatan, unit, lalu masuk ke
   halaman pembentukan) atau *Isi manual* (seperti sekarang, langsung menjadi versi 1). Role yang dibuat sebelum E1
   dianggap versi 1 manual yang sudah Final.
2. Halaman pembentukan `/admin/role/[id]/bentuk` dengan empat langkah **Bahan → Kartu → Tanya jawab → Final**; detail
   role mendapat tab **Pembentukan** dan **Versi**.
   - **Bahan:** unggah uraian jabatan (PDF/DOCX, boleh lebih dari satu; masuk Pengetahuan dengan jenis
     `uraian_jabatan` berlingkup role itu dan diolah seperti dokumen lain), daftar alat dan kemampuan (teks bebas
     atau chip), deskripsi bebas tentang pekerjaan dan orang yang diwakili, dan penanggung jawab. **Analisis** aktif
     setelah bahan selesai diolah; uraian jabatan boleh dilewati bila deskripsinya cukup.
   - **Kartu keterampilan** (hasil analisis, bisa diubah langsung): ringkasan tugas dan tujuan; daftar keterampilan
     (nama, uraian, langkah kerja dengan titik persetujuan manusia, bahan, hasil, alat); setiap alat dipetakan ke
     katalog dengan status *tersedia*, *segera* (E3–E5), *pengganti* (dengan catatan), atau *belum didukung* (otomatis
     dicatat sebagai permintaan alat); kotak **Temuan** untuk hal yang kabur, bertentangan, alat yang kurang, atau
     bahan yang tidak lengkap, dengan rujukan ke uraian jabatan.
   - **Tanya jawab:** tampilan percakapan; role mengajukan paling banyak 5 pertanyaan per putaran (*wajib* atau
     *opsional*), pembuat menjawab, memilih *Lewati* atau *Tidak tahu*, atau menambah catatan sendiri. Role boleh
     berkeberatan bila instruksi bertentangan dengan uraian jabatan. *Kirim jawaban* memperbarui kartu (bagian yang
     berubah disorot) lalu mengajukan putaran berikutnya, sampai role menyatakan jelas atau pembuat memilih
     *Cukup, ke Final*.
   - **Final:** pratinjau isian kerja (tujuan, instruksi, isian tugas, format hasil, kriteria diterima, lingkup
     pengetahuan, izin internet); pertanyaan wajib yang belum terjawab menahan Final kecuali pembuat menulis alasan;
     catatan perubahan; status sesudahnya *aktif* atau *dijeda*. Hasilnya versi N.
3. **Versi:** daftar versi (nomor, sumber pembentukan/manual/pulihkan, siapa, kapan, catatan) dan perbandingan dua
   versi. *Ubah setelah Final* membuat revisi draf; **versi Final terakhir tetap bekerja selama revisi disusun**.
   *Pulihkan* membuat revisi draf dari versi lama. Ubahan di tab Instruksi atau Profil juga menjadi revisi; AI
   memeriksanya dan bertanya hanya bila perlu, sehingga ubahan kecil bisa langsung Final.
4. **Pengetahuan** mendapat tab *Dokumen* dan *Kebijakan & Aturan*; halaman PDF berat dan berkas gambar tampil dengan
   gambar kecil.
5. **Tugas:** Buat tugas dan Uji coba mendapat *Lampiran* (PNG, JPG, WEBP, PDF) dan pilihan *Internet* (ikut role atau
   mati). Detail tugas menampilkan penampil gambar dengan kotak bernomor dan daftar temuan yang saling tertaut;
   rujukan diberi tanda sumber *Aturan*, *Tanya jawab*, *Dokumen*, *Internet*, atau *Gambar*.
6. Pembentukan dan tanya jawab boleh dilakukan admin ke atas dan penanggung jawab role.

**Model data**

| Tabel atau kolom | Isi |
|---|---|
| `agent_revisions` (baru) | agent_id, version_no, status (`draft`, `analyzing`, `questioning`, `ready`, `final`, `superseded`, `discarded`), source (`formation`, `manual`, `restore`), materials JSON, card JSON (ringkasan, temuan), snapshot JSON (semua isian kerja), round_no, change_note, finalized_at, finalized_by_member_id, error_message |
| `agent_skills` (baru) | revision_id, key, name, description, steps JSON (dengan titik persetujuan), inputs, outputs, tools JSON (kunci katalog), support (`supported`, `upcoming`, `substitute`, `unsupported`), substitute_note, sort_order |
| `agent_formation_messages` (baru) | revision_id, round_no, author (`agent`, `member`), kind (`question`, `answer`, `objection`, `note`), question_id, required, text, refs JSON, skipped |
| `tool_requests` (baru) | organization_id, agent_id, revision_id, skill_name, requested, status (`open`, `planned`, `done`, `declined`); nanti dibaca panel pengelola platform |
| `agents` | + active_revision_id, web_search (bawaan mati). Kolom kerja yang ada tetap dibaca mesin sebagai salinan versi Final aktif; Final menyalin snapshot ke sana |
| `documents` | + category (`knowledge`, `policy`, `formation`, `qa`, `web`); untuk kebijakan: policy_kind (peraturan, kebijakan, standar mutu, panduan merek, lainnya), reference_no, issuer, effective_from, effective_until, policy_status (`berlaku`, `dicabut`); source_url untuk temuan internet. doc_type + `uraian_jabatan` |
| `document_versions` | + media_kind (`text`, `pdf`, `image`) |
| `document_sections` | + render (`text`, `scan`, `visual`), image_path, width, height, visual_text |
| `document_chunks` | + kind (`text`, `page_image`); embedding gambar halaman memakai kolom dan indeks HNSW yang sama (768) |
| `task_attachments` (baru) | organization_id, task_id (kosong sebelum tugas dibuat), file_name, storage_path, mime_type, size_bytes, sha256, width, height, page_count, exif JSON (tanggal dan lokasi pengambilan), uploaded_by_member_id, expires_at |
| `tasks` | + web_search (`role`, `off`) |
| `citations` | chunk_id boleh kosong; + source_kind (`policy`, `qa`, `document`, `web`, `image`, `attachment`), url, title, attachment_id, region JSON (kotak 0–1000) |
| `artifacts` | + findings JSON: no, title, description, severity (`info`, `perlu_perbaikan`, `penting`), attachment_id atau version_id+page_no, box, source, recommendation |
| `llm_calls` | kolom `kind` yang sudah ada mendapat nilai `formation`, `vision_ingest`, `web_search` (dipakai sebagai jenis pemakaian) |
| `knowledge_proposals` (baru) | url, title, excerpt, proposed_by, status, decided_by |

Katalog alat ditulis di kode (`app/services/tools/catalog.py`): kunci, nama, kelompok, status, dan kata pengenal untuk
pemetaan ("word", "docx", "ms word"…). Di E1 yang tersedia baru baca dokumen, baca gambar, dan pencarian internet;
alat dokumen, data, browser, dan media berstatus *segera*.

**Endpoint** (prefix `/api/v1/admin`)

- Pembentukan: `GET /role/{id}/pembentukan`, `POST …/pembentukan/mulai`, `PUT …/pembentukan/bahan`,
  `POST …/pembentukan/analisis` (202, dimuat ulang selama `analyzing`), `PUT …/pembentukan/kartu`,
  `POST …/pembentukan/jawab`, `POST …/pembentukan/final` (`409` bila bahan masih diolah atau ada pertanyaan wajib
  tanpa alasan), `POST …/pembentukan/batal`. Uraian jabatan diunggah lewat `POST /pengetahuan/create`.
- Versi: `GET /role/{id}/versi`, `GET /role/{id}/versi/{vid}`, `POST /role/{id}/versi/{vid}/pulihkan`.
- Alat: `GET /alat/katalog`, `GET /alat/permintaan`.
- Pengetahuan: saringan `category` di `read`; kolom kebijakan di `create`/`update`;
  `GET /pengetahuan/{id}/versions/{vid}/pages/{page}/image?box=y0,x0,y1,x1`; usulan temuan internet
  `POST`/`GET /pengetahuan/usulan`, `POST /pengetahuan/usulan/{id}/setujui` dan `/tolak`.
- Tugas: `POST /tugas/lampiran` (multipart) → `attachment_id`, dipakai lewat `attachment_ids` di `POST /tugas/create`
  dan `POST /role/{id}/trial`; `GET /tugas/lampiran/{aid}/pages/{page}?box=…`. `web_search` di update role dan buat tugas.

**Kebijakan dan urutan rujukan (E1b)**

- Pencarian bertingkat: kebijakan organisasi → hasil tanya jawab role → dokumen dalam lingkup → internet. Kebijakan
  `dicabut` atau lewat masa berlaku tidak ikut.
- Prompt mengelompokkan potongan di bawah ATURAN ORGANISASI, HASIL TANYA JAWAB, DOKUMEN, INTERNET; bila berbeda, aturan
  organisasi dipakai dan perbedaannya disebut di `notes`. Rujukan tetap dibuat server.
- Saat Final, server menyusun dokumen sistem "Hasil tanya jawab – {nama} v{N}" (`category=qa`, lingkup role,
  hanya-baca, satu bagian per pertanyaan) lalu dibuat embedding-nya. Versi lama diarsipkan.
- Uraian jabatan dan hasil tanya jawab hanya dibaca role pemiliknya, walaupun role lain berlingkup seluruh organisasi.

**PDF kompleks dan gambar (E1c)**

- Halaman dipilah dengan pypdf dan pypdfium2: `text` (diolah seperti sekarang, tanpa Gemini), `scan` (teks sedikit
  atau rusak), `visual` (banyak gambar atau garis). Halaman `scan`/`visual` dirender ke WebP (sisi panjang ±1600 px)
  di `uploads/<org>/pages/<version>/<page>.webp` dan dibuat satu embedding multimodal per halaman.
- Berkas gambar (PNG, JPG, WEBP, maks 10 MB) bisa diunggah sebagai pengetahuan: diperkecil sampai 2048 px, satu
  embedding multimodal, EXIF disimpan sebagai metadata.
- `VISION_PAGES_PER_DOCUMENT` bawaan 40 halaman berat per berkas; sisanya disimpan sebagai gambar tanpa embedding.
- Tanpa transkripsi saat unggah: bacaan Gemini atas halaman yang pertama kali dipakai disimpan ke `visual_text` agar
  ikut pencarian kata kunci berikutnya.
- Saat bekerja, halaman bergambar yang terpilih dan lampiran tugas dikirim sebagai gambar (PDF lampiran maks 20
  halaman); `MAX_IMAGES_PER_STEP` bawaan 6; `media_resolution` sedang. `LlmProvider.generate` mendapat `images` dan
  `web`; `mock` ikut diperluas.
- Keluaran terstruktur mendapat `findings` dan `regions` dengan kotak 0–1000 (`[y0, x0, y1, x1]`); server memeriksa
  rentang dan gambar yang ditunjuk, kotak tidak sah dibuang. Temuan pemeriksa ditautkan ke `criteria_results`.
- Kotak bernomor digambar frontend sebagai lapisan SVG; potongan rujukan dibuat server lewat `?box=`. Lampiran
  diteruskan lewat relasi bila `payload_spec` berisi konteks.
- Batas lampiran: 10 berkas × 10 MB per tugas.

**Pencarian internet (E1d)**

- Per role *mati* (bawaan) atau *boleh*; tugas bisa mematikannya. Dipicu hanya bila diizinkan dan dokumen internal
  kurang (skor teratas di bawah ambang) atau arahan meminta informasi terkini; maks 1 per langkah dan
  `WEB_SEARCH_PER_DAY` per organisasi.
- Dua panggilan: alat `google_search` Gemini menghasilkan temuan dan grounding metadata (tautan dibuat server dari
  metadata), lalu temuannya menjadi potongan `W1…` di panggilan utama yang terstruktur. Bila model mendukung
  gabungan alat dan keluaran terstruktur (dicek saat E1d), cukup satu panggilan.
- Rujukan internet menampilkan judul, domain, dan tautan; *Usulkan sebagai pengetahuan* → disetujui admin → dokumen
  organisasi `category=web`.

**Perkiraan kuota Gemini** (batas harian tier gratis untuk model, embedding, dan grounding dicek saat mulai)

| Kegiatan | Panggilan |
|---|---|
| Analisis awal | 1 generasi (teliti, cadangan seimbang); masuk 10–25 rb, keluar 3–5 rb token |
| Tiap putaran tanya jawab (biasanya 2–4) | 1 generasi; masuk 10–30 rb, keluar 2–4 rb token |
| Final | 1 generasi + embedding dokumen tanya jawab (±5–15 potongan) |
| Satu role sampai Final | ±4–7 generasi + ±10–30 embedding |
| 21 role | ±85–150 generasi + ±200–600 embedding, dicicil beberapa hari |
| PDF kompleks saat unggah | 1 embedding multimodal per halaman berat (maks 40 per berkas) |
| Membaca halaman atau gambar saat tugas | Tanpa panggilan tambahan; token +±300–1.100 per gambar |
| Pencarian internet | +1 generasi dan +1 grounding per langkah yang memicunya |

Pengaman: analisis dan tanya jawab lewat antrean `execution` (satu per satu), antre ulang dengan jeda saat 429,
`FORMATION_ROUNDS_MAX` bawaan 6, jenis pemakaian di `llm_calls.kind`, dan pemakaian hari ini per jenis di Pengaturan > Model AI. Uji
memakai `mock` serta contoh fiktif atau publik di `server/contoh/`.

**Pustaka baru:** pypdfium2 (Apache/BSD) dan Pillow (HPND), dipasang dengan izin saat E1c setelah sisa disk dicek.
Tidak ada perangkat lunak sistem.

Kemajuan:

- [x] Halaman dengan data contoh untuk E1a–E1d (27 November 2026, `MOCK_DB_VERSION` 11): `/admin/role/[id]/bentuk`
      (Bahan, Kartu, Tanya jawab, Final), tab Pembentukan dan Versi di detail role, dua jalan di Buat role; tab
      Kebijakan & Aturan dan Usulan di Pengetahuan; halaman bergambar dan unggah gambar; lampiran di Buat tugas dan
      Uji coba; temuan bertanda kotak di detail tugas dan uji coba; sumber internet dan izin internet per role;
      pemakaian hari ini di Pengaturan > Model AI. Contoh: Amir (versi 1 Final, revisi versi 2 sedang tanya jawab),
      tugas pemeriksaan poster vendor, tiga kebijakan (satu dicabut), satu usulan temuan internet.
- [x] Kontrak API (27 November 2026, `admin/API_CONTRACT.md` bagian 16): pembentukan dan versi role, katalog dan
      permintaan alat, kebijakan dan urutan rujukan, gambar halaman, lampiran dan temuan, pencarian internet dan usulan,
      pemakaian kuota, pengaturan `.env` baru, batas laju, dan jejak audit.
- [x] E1a backend dan uji (27 November 2026): tabel `agent_revisions`, `agent_skills`, `agent_formation_messages`,
      `tool_requests`, kolom `agents.web_search`/`active_revision_id` dan `documents.category` (migrasi juga membuat
      versi 1 manual untuk role yang sudah ada); katalog alat; analisis dan putaran tanya jawab di antrean `execution`;
      endpoint pembentukan, versi, dan alat; uraian jabatan oleh penanggung jawab; dokumen tanya jawab; pemakaian
      hari ini. Kolom E1b–E1d lain dikirim dengan nilai bawaan agar frontend mode API tidak rusak. Uji:
      `tests/integration/test_formation.py`, `tests/unit/test_tool_catalog.py`; pytest penuh 238 uji lulus.
- [x] E1b backend dan uji (27 November 2026): kolom kebijakan pada `documents` (jenis, nomor, penetap, masa
      berlaku, status) dan `citations.source_kind`; unggah dan ubah kebijakan; kebijakan yang dicabut, belum berlaku,
      atau lewat masa berlaku tidak ikut pencarian (tanggal menurut zona waktu organisasi); hasil pencarian dan
      potongan prompt disusun aturan → tanya jawab → dokumen dengan judul kelompok. Uji:
      `tests/integration/test_policies.py` dan uji unit urutan rujukan; pytest penuh 241 lulus.
- [x] E1c backend dan uji (27 November 2026): pypdfium2 dan Pillow dipasang; halaman PDF dipilah
      `text`/`scan`/`visual`, halaman berat dirender ke WebP dan dibuat embedding multimodal (maks 40 per berkas);
      unggah gambar PNG/JPG/WEBP dengan EXIF; endpoint gambar halaman dan potongan `box`; tabel `task_attachments`,
      unggah lampiran (PDF maks 20 halaman), pengikatan ke tugas, pembersih lampiran tak terpakai tiap jam;
      lampiran dan halaman bergambar dikirim ke Gemini (maks 6 gambar, resolusi sedang); temuan diperiksa server
      dan disimpan di `task_steps.findings`; bacaan halaman disimpan ke `visual_text`. Alamat gambar lampiran menjadi
      `/tugas/lampiran/{aid}/pages/{page}`. Uji: `tests/integration/test_images.py`, `tests/unit/test_visual.py`; pytest penuh 258 lulus
      (satu pesan galat yang diharapkan diperbarui lalu diuji ulang).
- [x] E1d backend dan uji (28 November 2026): kolom `tasks.web_search`, `task_steps.web_sources`,
      `documents.source_url`, tabel `knowledge_proposals`; pencarian Google bawaan Gemini dengan sumber dari
      grounding metadata (dua panggilan), dipicu hanya bila role mengizinkan dan dokumen kurang atau arahan minta
      info terkini, maks satu per langkah dan `WEB_SEARCH_PER_DAY`; kelompok INTERNET di prompt; linimasa mencatat
      pencarian; endpoint usulan dan persetujuannya. Isi halaman sumber tidak diambil ulang saat usulan disetujui
      (ditunda). Uji: `tests/integration/test_web.py`, `tests/unit/test_web_search.py`; pytest penuh 268 lulus.

#### E2. Tugas rutin: rancangan (disepakati 28 November 2026)

Dibagi tiga bagian: **E2a** kalender kerja, shift, dan cuti; **E2b** jadwal, pemahaman kalimat, dan pratinjau;
**E2c** penjadwal, putaran, coba ulang, susulan, dan notifikasi. Halaman dibuat sekaligus dengan data contoh, kontrak
API ditulis sekali (bagian 17), lalu backend dan uji per bagian (commit dan push tiap bagian).

**Alur**

1. Pengguna menulis jadwal dengan bahasa biasa (*"Isi laporan harian setiap Senin–Jumat pukul 16.05, jangan saat
   libur"*). Gemini menerjemahkannya menjadi aturan; server memeriksa aturan itu dan menghitung **5 putaran
   berikutnya** beserta tanggal yang dilewati dan alasannya.
2. Pengguna membetulkan lewat formulir bila perlu, lalu **Aktifkan**.
3. Setiap putaran membuat tugas biasa, sehingga berjalan di alur yang sudah ada (role, relasi, persetujuan, kantor).

**Kalender milik tenant.** MBUTI tidak mengisi libur nasional negara mana pun, karena tenant bisa dari negara lain.
Setiap organisasi mengatur sendiri:

- **Hari kerja:** hari apa saja dalam seminggu (misalnya Senin–Jumat atau Senin–Sabtu).
- **Shift:** dinamis, tanpa batas jumlah. Setiap shift punya nama, jam mulai dan selesai (boleh melewati tengah malam),
  dan hari berlakunya. Tanpa shift, organisasi dianggap satu jam kerja biasa.
- **Hari khusus:** libur (nasional, cuti bersama, perusahaan, daerah; nama jenisnya bebas) dan hari kerja pengganti.
  Diisi satu per satu atau diimpor dari CSV (`tanggal,nama,jenis`).
- Semua tanggal dan jam memakai zona waktu organisasi (`organizations.timezone`).

**Aturan jadwal** (`rule` JSONB, diperiksa server)

- Frekuensi: harian, hari kerja, mingguan (hari tertentu), bulanan (tanggal tertentu atau hari kerja terakhir),
  triwulan, atau tanggal-tanggal tertentu; tanggal mulai dan tanggal berakhir bila ada.
- Jam: jam tetap, atau terkait shift (*awal* atau *akhir* shift tertentu ditambah atau dikurangi menit); jadwal
  terkait shift hanya berjalan pada hari shift itu berlaku.
- Rentang sebar (misalnya 16.00–16.30): jadwal yang jatuh pada jam sama disebar otomatis.
- **Jatuh pada hari libur:** lewati (bawaan), maju ke hari kerja sebelumnya, atau mundur ke hari kerja berikutnya.
- **Pemilik role cuti:** tetap jalan dan persetujuan menunggu pemilik kembali (bawaan), atau lewati.
- **Gagal:** coba ulang otomatis 2 kali (15 menit, lalu 1 jam), beri tahu pemilik, lalu susulan di hari kerja
  berikutnya atau lewati.
- Penghitungan tanggal sepenuhnya oleh server (pasti dan bisa diuji); AI hanya menerjemahkan kalimat.

**Model data**

| Tabel | Isi |
|---|---|
| `schedules` | templat tugas (judul, arahan, role, masukan, prioritas, batas biaya, internet), `rule`, teks asli, status (`draft`, `active`, `paused`, `ended`), `next_run_at`, pembuat |
| `schedule_runs` | `planned_for`, status (`scheduled`, `created`, `skipped_holiday`, `skipped_leave`, `missed`, `failed`, `retrying`, `backfill`, `skipped`, `stopped_budget`), `task_id`, percobaan ke-, alasan |
| `work_shifts` | organisasi, nama, jam mulai, jam selesai, hari berlaku, warna |
| `calendar_days` | organisasi, tanggal, jenis (`holiday` atau `workday`), nama, label jenis |
| `member_leaves` | anggota, tanggal mulai dan selesai, catatan |
| `organizations.workdays` | daftar hari kerja (bawaan Senin–Jumat) |

**Penjadwal.** Celery beat menjalankan `dispatch_schedules` setiap menit: mengambil jadwal jatuh tempo dengan
`FOR UPDATE SKIP LOCKED`, membuat putaran dan tugasnya, lalu menghitung putaran berikutnya. Putaran yang terlambat
kurang dari 6 jam (misalnya worker mati) tetap dijalankan; yang lebih lama dicatat *terlewat* lalu mengikuti aturan
susulan. Anggaran bulanan organisasi yang habis menandai putaran *berhenti karena anggaran* dan memberi tahu pemilik.

**Halaman**

- **Tugas → tab Tugas rutin:** daftar jadwal (judul, role, jadwal dalam kalimat, putaran berikutnya, hasil terakhir,
  status). Buat atau ubah: kotak kalimat dan **Pahami jadwal**, formulir aturan, isian tugas, pratinjau 5 putaran.
  Detail: riwayat putaran (tanggal, status, tugas, lampiran, bukti), Jeda/Lanjutkan, Jalankan sekarang, Isi susulan.
- **Pengaturan → Kalender kerja:** hari kerja, shift, hari khusus per tahun, impor CSV.
- **Organisasi → Pengguna:** cuti setiap anggota.

**Hak akses.** Pemilik dan admin mengelola semua jadwal, kalender, dan cuti; anggota mengelola jadwal untuk role yang
ia tanggung jawabi dan cutinya sendiri; pengamat hanya melihat.

**Kuota Gemini.** Memahami jadwal: 1 panggilan setiap membuat atau mengubah (`llm_calls.kind = schedule_parse`).
Setiap putaran sama dengan satu tugas biasa (±1–3 panggilan per langkah). Contoh: 16 role dengan satu tugas harian
pada hari kerja ±16–50 panggilan sehari; uji coba memakai satu atau dua jadwal saja.

**Urutan kerja:** halaman dengan data contoh → kontrak API bagian 17 → E2a → E2b → E2c → coba sungguhan di
`mbuti_test` lalu dibatalkan.

- [x] Halaman E2 dengan data contoh (28 November 2026): tab Tugas rutin (daftar, buat/ubah, detail dan riwayat),
      Pengaturan → Kalender Kerja, cuti di halaman Pengguna; mock `lib/mock/schedule.ts` dan `routes/rutin.ts`
- [x] Kontrak API bagian 17 (28 November 2026)
- [x] E2a backend dan uji (28 November 2026): kalender kerja, shift, hari khusus beserta impor CSV, cuti; migrasi
      `a1d4e7c9b352` terpasang di database dev. Diuji dengan tes kalender dan migrasi saja (31 lulus), bukan seluruh pytest
- [x] E2b backend dan uji (28 November 2026): jadwal (simpan, ubah, jeda, lanjutkan), pemahaman kalimat, pratinjau;
      migrasi `b7e2f9a4c168` terpasang di database dev. Satu kalimat contoh dipahami benar oleh Gemini (percobaan
      pertama gagal karena model sedang tidak bisa dipakai). Jalankan sekarang, susulan, dan riwayat putaran menunggu E2c
- [x] E2c backend dan uji (28 November 2026): penjadwal Celery beat tiap menit, riwayat putaran, coba ulang,
      susulan, jalankan sekarang, email pemberitahuan; migrasi `c3a8d1e6f257` terpasang di database dev. Worker dan
      beat perlu dinyalakan ulang agar penjadwal aktif
- [x] Coba E2 sungguhan di `mbuti_test` dengan Gemini lalu dibatalkan (28 November 2026): libur dilewati, jalankan
      sekarang, penjadwal, coba ulang, susulan, dan email berjalan. Pemahaman kalimat bershift dan cuti semula salah;
      sesudah prompt diperbaiki, tiga kalimat contoh benar. Role tanpa dokumen tidak memanggil model dan menunggu
      keputusan manusia (perilaku mesin yang sudah ada), sehingga hasil kerja role terjadwal belum diuji dengan Gemini

#### E3. Surat dan berkas hasil: rancangan (disepakati 28 November 2026)

Hasil kerja role menjadi berkas yang bisa langsung dipakai, dimulai dari surat. **Tidak ada templat wajib dan tidak
memakai penanda `{{kolom}}`:** role menyusun surat secara bebas mengikuti rujukan terbaik yang tersedia.

**Bagian dan urutan:** **E3a** surat (DOCX dan PDF); **E3b** spreadsheet (XLSX, angka dihitung program); **E3c** mode
penyusunan (dari data, lengkapi, susun bebas). Presentasi (PPTX) dan alat olah PDF (gabung, pisah, tanda air,
formulir) menyusul bila diperlukan.

**Urutan rujukan format surat** (selalu per organisasi; misalnya Perbup tata naskah hanya berlaku bagi pemerintah
kabupaten yang mengunggahnya):

1. **Aturan persuratan** yang diunggah (PDF atau Word): jenis naskah, susunan, ukuran, penomoran, kewenangan tanda
   tangan.
2. **Contoh surat Word** yang diunggah: kop, huruf, margin, dan gaya dibaca langsung dari berkasnya. Aturan
   menentukan ketentuan, contoh menunjukkan tampilan; bila bertentangan, aturan dipakai dan perbedaannya
   diberitahukan.
3. **Internet** (pencarian gratis, cadangan Gemini), beserta tautan sumber.
4. **Bentuk umum** bila tidak ada satu pun.

Hasil dari urutan 3 dan 4 ditandai belum sesuai aturan resmi. Referensi internet bisa diusulkan menjadi pengetahuan
organisasi (alur usulan E1).

**Alur**

1. Pengguna meminta dengan bahasa biasa; role mengenali jenis naskahnya dan mencari rujukan.
2. Saat sebuah jenis naskah **pertama kali** diminta, AI membaca rujukannya dan mencatat **catatan format** (kertas,
   margin, huruf, kop, susunan bagian, penomoran, penanda tangan) beserta halaman sumbernya. Catatan dipakai lagi
   agar seragam dan hemat kuota. Tidak perlu disahkan dulu; hasilnya ditandai **format belum diperiksa**.
3. Role menyusun isi sebagai **susunan terstruktur** (bagian, paragraf, daftar, tabel) yang boleh bertambah atau
   berkurang sesuai kebutuhan.
4. Program membuat DOCX dari susunan itu dan catatan format, lalu LibreOffice (terpisah, batas waktu, makro mati)
   membuat PDF. Pembuatan berkas tidak memakai panggilan model tambahan.
5. Hasil diperiksa terhadap ketentuan; temuannya ditunjukkan dengan rujukan halaman.
6. Koreksi dengan bahasa biasa (*"tembusan taruh di kiri bawah"*) mengubah catatan format dan diingat. Rujukan yang
   diganti membuat catatan format disusun ulang.

**Nomor, kop, dan tanda tangan**

- **Nomor surat** dari buku register tiap organisasi, polanya mengikuti aturan, diberikan **saat surat disetujui**
  agar draf yang batal tidak membuat nomor loncat. Sebelum itu kolomnya kosong. Model tidak mengarang nomor.
- **Kop dan lambang** diambil dari contoh Word, atau diunggah sekali per organisasi atau unit sebagai gambar.
- **Tanda tangan:** role tidak menandatangani. Ia menyiapkan blok nama dan jabatan pejabat berwenang menurut aturan;
  penandatanganan dilakukan manusia di luar MBUTI (tanda tangan elektronik belum termasuk).

**Urutan kerja:** halaman dengan data contoh → kontrak API → backend → uji dengan dokumen contoh atau publik.

- [x] E3a halaman dengan data contoh (28 November 2026): kartu Berkas hasil di detail tugas dan Pengaturan →
      Persuratan; mock `lib/mock/letters.ts` dan `routes/surat.ts`. Tombol unggah, koreksi, dan simpan register belum
      dicoba di peramban
- [x] E3a kontrak API bagian 18 (28 November 2026). Diperjelas saat menulis: surat yang selesai tanpa persetujuan
      manusia diberi nomor lewat tombol **Beri nomor**; surat bernomor tidak bisa diubah; urutan nomor kembali ke 1
      tiap tahun
- [x] E3a backend dan uji (28 November 2026): isi surat dari role, catatan format, DOCX dan PDF (LibreOffice),
      nomor register, koreksi, dan pengaturan persuratan; migrasi `d9b4c7a2e815` terpasang di database dev. Belum
      dicoba dengan Gemini maupun di peramban dengan backend. Server produksi nanti memerlukan LibreOffice
- [x] Coba E3a sungguhan di `mbuti_test` dengan Gemini lalu dibatalkan (28 November 2026): dari pedoman contoh
      fiktif, format (F4, margin, huruf, susunan, pola nomor) terbaca benar, koreksi dan nomor bekerja. Dua temuan
      diperbaiki: kolom label terlalu lebar, dan isian kosong dianggap nama pejabat. Belum dicoba dengan aturan asli,
      contoh Word, kop gambar, atau pencarian internet

#### E3b. Spreadsheet: rancangan (disepakati 28 November 2026)

Role menghasilkan berkas Excel dengan rumus hidup; **angka dihitung program, bukan model**.

1. **Lampiran tugas menerima Excel (`.xlsx`) dan CSV.** Program membaca datanya; role hanya melihat nama kolom, jumlah
   baris, dan beberapa contoh baris.
2. Role merancang tabel: kolom yang dipakai, pengelompokan, rumus, total, penanda baris, dan urutan.
3. Program mengisi **semua baris dari berkas asli**, menulis rumus ke Excel, lalu LibreOffice menghitungnya.
4. Hasil tampil di **Berkas hasil** sebagai pratinjau tabel, bisa diunduh, dan mengikuti persetujuan tugas.
5. Tanpa lampiran, role boleh mengisi tabel dari arahan atau dokumen; hasilnya ditandai **angka dari teks, periksa
   dulu**.

**Termasuk:** beberapa lembar; jumlah, rata-rata, hitung, minimum, maksimum; operasi antar kolom (mis. realisasi ÷
pagu); kelompok dengan subtotal, penanda warna, urutan; format angka, rupiah, persen, tanggal.
**Ditunda:** grafik, tabel pivot, rumus bebas dan makro, meniru gaya contoh Excel, PDF dari spreadsheet.
**Keamanan:** berkas dianggap tidak tepercaya (makro ditolak, ukuran dan jumlah baris dibatasi); teks yang diawali `=`
disimpan sebagai teks. Pustaka `openpyxl` (MIT).
**Contoh acuan:** rekap realisasi anggaran per bidang dengan data fiktif (berlaku bagi instansi maupun perusahaan).

- [x] E3b halaman dengan data contoh (28 November 2026): lampiran XLSX dan CSV, pratinjau spreadsheet di Berkas
      hasil; mock `lib/mock/sheets.ts`. Unduhan di data contoh berupa CSV dan XLSX unggahan tidak dibaca
- [x] E3b kontrak API (28 November 2026): bagian 19 di `admin/API_CONTRACT.md`
- [x] E3b backend dan uji (28 November 2026): `services/sheets/`, migrasi `e5c8a3f1b904`, `openpyxl` (MIT) dan
      `defusedxml` (PSF). Tes unit (termasuk hitungan lewat LibreOffice sungguhan) dan tes integrasi dengan model tiruan.
      Halaman belum dicoba terhadap backend
- [x] Coba E3b sungguhan di `mbuti_test` dengan Gemini lalu dibatalkan (28 November 2026): dari lampiran XLSX fiktif
      dan dari angka di arahan, seluruh angka cocok dengan data asli. Dua temuan diperbaiki: permintaan "per bidang"
      tidak dikelompokkan, dan cetakan terpotong jadi dua halaman. Belum dicoba dengan CSV atau berkas asli, beberapa
      lembar, role pemeriksa, dan data ribuan baris

#### E3c. Mode penyusunan: rancangan (disepakati 29 November 2026)

Mode dipilih di tiap role dan bisa diganti per tugas atau tugas rutin. Bawaannya **Dari data**, sehingga role yang ada
tetap bekerja seperti sebelumnya.

| | Dari data | Lengkapi | Susun bebas |
|---|---|---|---|
| Narasi, analisis, saran | Hanya dari data | Disusun role | Disusun role |
| Angka, tanggal, kejadian yang tidak ada | Isian kosong | Isian kosong | Boleh dibuat sebagai contoh |
| Aturan atau data tidak ditemukan | Berhenti dan memberi tahu | Tetap disusun dan ditandai | Tetap disusun dan ditandai |
| Isian wajib role belum diisi | Diminta dulu | Diminta dulu | Tidak diminta |
| Persetujuan manusia | Sesuai alur | Sesuai alur | Wajib bila ada isi buatan |

- **Di semua mode:** role tidak mengarang nama orang, NIP, tanda tangan, nomor surat, atau nomor peraturan; aturan
  organisasi tetap didahulukan; hitungan spreadsheet tetap dilakukan program.
- Bagian buatan role didaftar di aplikasi sebagai **Disusun sendiri oleh role**, tidak tercetak di dokumen. Mode
  setiap hasil tercatat di linimasa.
- Role pemeriksa tahu modenya: isi buatan yang terdaftar tidak ditolak, yang tidak terdaftar tetap diminta direvisi.
- **Berkas laporan:** laporan, notulen, dan proposal menjadi DOCX dan PDF, tanpa nomor register.
- **Ditunda:** menempelkan berkas lampiran ke surat secara otomatis, dan presentasi (PPTX).
- Uji dari halaman aplikasi terhadap backend dikumpulkan untuk sesi perbaikan.

- [x] E3c halaman dengan data contoh (29 November 2026): pilihan mode di role, tugas, dan tugas rutin; daftar bagian
      buatan role; persetujuan "Ada isi buatan role"; berkas laporan; mock `lib/mock/compose.ts` dan `reports.ts`.
      Dicoba di peramban untuk alur Susun bebas sampai disetujui
- [x] E3c kontrak API (29 November 2026): bagian 20 di `admin/API_CONTRACT.md`
- [x] E3c backend dan uji (29 November 2026): `services/engine/compose.py`, `services/letters/report.py`, persetujuan
      "Ada isi buatan role", migrasi `f6d9b4a2c715` terpasang di database dev; tes unit dan integrasi terarah
- [x] Coba E3c sungguhan di `mbuti_test` dengan Gemini lalu dibatalkan (29 November 2026): laporan Lengkapi dan Dari
      data tidak menambah angka, Susun bebas mendaftar angka contohnya lalu menunggu persetujuan. Dua temuan
      diperbaiki: pada Lengkapi dan Susun bebas model tidak menulis isi laporan, dan pemeriksa berhenti karena tidak
      ada dokumen. Belum dicoba dengan surat atau spreadsheet pada mode selain Dari data

**Sesi perbaikan (menyusul):** coba halaman E2, E3a, E3b, dan E3c terhadap backend asli; E3a dengan aturan asli,
contoh Word, dan kop gambar; E3b dengan CSV, berkas asli, dan banyak lembar. Temuan lama yang belum diputuskan: surat
tanpa aturan bisa selesai tanpa pemeriksaan manusia, dan jejak audit dengan kode bersama menampilkan label terakhir.

#### E4. Bekerja di aplikasi luar (selesai 2 Desember 2026)

Role mengerjakan perintah langsung di aplikasi **berbasis web** milik organisasi, memakai akun di brankas. Aplikasi
desktop dan ponsel tidak termasuk. Tidak ada tahap "mengajari": cukup beri tugas.

**Cara kerja** (kontrak API bagian 22)

1. Pengguna membuat tugas atau tugas rutin untuk sebuah role dan memilih akun pada **Kerja di aplikasi**. Perintahnya
   adalah judul dan arahan tugas.
2. Role memakai catatan aplikasi dan jalan pintas yang pernah berhasil. Bila belum ada atau tidak cocok dengan layar,
   ia membaca potongan manual yang relevan dan layarnya, lalu memilih satu tindakan per giliran.
3. Mencari, membuka, dan membaca berjalan sendiri. Bila ada beberapa data atau tombol yang mirip, manual tidak cocok,
   atau tidak menemukan jalan, role **bertanya** (jawaban bernomor di tangkapan layar). Tombol yang mengubah data
   **minta persetujuan** setiap kali.
4. Cetakan dan unduhan menjadi berkas terlampir pada tugas; nama dan nomor di dalamnya dicocokkan dengan permintaan.
5. Hasil dilampirkan ke tugas dengan tangkapan layar. Yang berhasil disimpan sebagai **jalan pintas** untuk perintah
   yang sama persis, dan jawaban pemilik tentang cara pakai menjadi **catatan aplikasi** (keduanya di tab **Aplikasi**
   pada role, bisa diubah atau dihapus).

Manual hanya petunjuk: bila berbeda dengan layar, layar yang diikuti dan role melaporkan bagian manual yang tidak cocok.
Selagi menunggu manusia, peramban ditutup dan dilanjutkan kemudian; tindakan yang sudah mengirim tidak pernah diulang.

**Brankas akun per role**

- Alamat aplikasi, username, password, dan kunci authenticator, terenkripsi.
- Password hanya bisa diganti, tidak bisa dilihat lagi, dan tidak pernah dikirim ke model AI.
- Program mengisinya hanya di alamat yang terdaftar, dan hanya untuk masuk.
- Mengubah brankas memerlukan kode authenticator penanggung jawab role, sehingga akun MBUTI perlu verifikasi dua
  langkah.
- Kunci enkripsi pengembangan dibuat otomatis tanpa mengubah `server/.env`; di server wajib diatur sendiri.

**Pengaman**

- Kirim, simpan, dan hapus minta persetujuan, apa pun isi catatan, kecuali pemilik akun memilih "mengubah data:
  otomatis" di brankas (bagian 0.17). Pembayaran dan transfer tidak didukung.
- Tombol yang mengirim data tanpa nama seperti itu ditanyakan sekali (pencarian atau cetak, mengubah data, atau jangan
  ditekan) dan jawabannya diingat; bila layarnya berubah, ditanyakan lagi.
- Penjaga jaringan menahan setiap permintaan yang mengubah data di luar formulir masuk dan tombol yang disetujui.
- CAPTCHA tidak dilewati. OTP lewat SMS atau email dimasukkan pemilik di MBUTI, atau dibalas lewat WhatsApp (sejak 2 Desember 2026, bagian 0.13). Gagal masuk
  berhenti setelah 2 kali.
- Isi halaman dan manual diperlakukan sebagai data, bukan perintah. Alamat jaringan internal diblokir di server.
- Isi aplikasi hanya terlihat oleh penanggung jawab role, pemilik, atau admin.
- Kepatuhan pada ketentuan aplikasi sasaran menjadi tanggung jawab tenant.

**Brankas dan verifikasi dua langkah** (dibangun 29 November 2026)

- Halaman: **Akun Saya** (dibuka dari nama pengguna di menu samping), isian kode di halaman masuk dan undangan, tab
  **Brankas** di halaman role. Mock `lib/mock/two-factor.ts` dan `vault.ts`. Dicoba di peramban mode data contoh
- Kontrak: bagian 21 di `admin/API_CONTRACT.md`
- Backend: `core/totp.py` (tanpa pustaka), `core/encryption.py` (AES-256-GCM), `services/two_factor.py`,
  `services/vault/`, migrasi `a7e1c4d92b36`. Pustaka: cryptography (Apache/BSD) dan segno (BSD, gambar QR)
- Kunci enkripsi pengembangan dibuat otomatis di `server/.vault-key` (tidak masuk git). Di produksi `VAULT_KEY` wajib.
  Skrip cadangan **tidak** menyertakan kunci: simpan terpisah
- Pengaman yang ditambahkan saat membangun: alamat situs baru mewajibkan password diketik ulang; akun terkunci bila
  penanggung jawab role berganti; sesi lain dicabut saat verifikasi dua langkah diaktifkan; batas 5 kode salah per
  5 menit per akun
- Verifikasi dua langkah yang hilang dimatikan pengelola: `python -m scripts.matikan_dua_langkah <email>`
- Uji: seluruh tes unit (223) lulus; tes integrasi terarah (8, termasuk migrasi) lulus; migrasi terpasang di database
  dev. Tidak memanggil model

**Dibangun dengan** Playwright (Apache) dan Chromium tanpa jendela (BSD), dipasang dengan izin; antrean Celery
`browser`, satu putaran pada satu waktu. Kode: `server/app/services/browser/` (peramban, pengaman, berkas, jalan
pintas), `services/engine/app_work.py` (hubungan dengan tugas). Aplikasi tiruan untuk uji:
`python -m scripts.aplikasi_tiruan` (akun ujinya ada di berkas itu).

**Keterbatasan**

- Pencarian yang mengirim data baru bisa dipakai sesudah ditanyakan sekali; tidak ada tombol kembali atau tekan Enter,
  jadi kotak cari tanpa tombol hanya jalan bila halamannya menyaring sendiri.
- Cetakan dari dalam bingkai (iframe) belum tertangkap; berkas pindaian atau gambar tidak bisa dicocokkan.
- Jalan pintas yang terbentuk saat sesi masuk masih berlaku tidak memuat langkah masuk; saat sesinya habis, model
  mengambil alih sekali lalu jalannya diperbarui.
- Jalan pintas hanya untuk perintah yang sama persis; perintah berbeda membaca layar lagi (ada biaya model).
- Isi halaman dan berkas dikirim ke model. Selama memakai Gemini tier gratis, uji hanya dengan data contoh.

**Hasil uji**

- Tes otomatis: tes unit, tes peramban terhadap aplikasi tiruan (login, OTP, CAPTCHA, alamat luar, aplikasi satu
  halaman, pertanyaan, persetujuan, cetak, jalan pintas), dan tes integrasi (tugas, tugas rutin, persetujuan, hak
  akses, migrasi) lulus.
- Gemini sungguhan terhadap aplikasi tiruan: profil ditemukan dalam 7 panggilan (sekitar Rp50); perintah yang sama
  lewat jalan pintas 1 panggilan (sekitar Rp10); bertanya saat ada dua "Andi"; "hapus data" menunggu persetujuan dan
  terhapus tepat sekali.
- Dari halaman aplikasi dengan backend dan worker asli (database sementara, data contoh): tugas, pertanyaan,
  cetakan yang cocok dan bisa diunduh, persetujuan hapus, dan jalan pintas lulus.
- **Belum diuji:** aplikasi web sungguhan, akun pengguna sendiri, memasukkan OTP dari halaman, dan tugas rutin yang
  dipicu penjadwal sungguhan.

**Alur tersimpan yang dulu ada sudah dihapus seluruhnya** (2 Desember 2026, atas permintaan pengguna; migrasi
`b1e5c7a3d986`), termasuk tabel, kolom, putaran, dan jejak auditnya. Yang ikut hilang: kirim tanpa persetujuan,
mengulang dengan isian berbeda tanpa model, dan memeriksa langkah sebelum pertama kali dijalankan.


#### Pertanyaan terbuka fase E

1. Cara isolasi ruang kerja tanpa Docker (sandbox tingkat sistem operasi atau layanan sandbox terpisah).
2. Tempat menyimpan berkas besar (video, lampiran); terkait butir penyimpanan berkas di fase D.
3. Enkripsi brankas dan kunci per organisasi.
4. Nomor WhatsApp: satu per organisasi atau satu per role.
5. Izin memasang LibreOffice (sekitar 600 MB–1 GB), FFmpeg, dan Chromium, karena disk pengembangan terbatas.
6. Pemakaian kuota Gemini tier gratis untuk tugas rutin (perkiraan untuk E1 ada di rancangan E1).
7. Revideo atau Motion Canvas untuk video dari templat (dipilih saat E5).

## 12. Risiko

| Risiko | Penanganan |
|---|---|
| Agen berputar tanpa henti | Batas revisi, langkah, dan biaya; eskalasi ke manusia |
| Jawaban mengarang | Rujukan dibuat server; status `not_in_documents`; pemeriksa menilai kriteria |
| Biaya model membengkak | Profil model murah untuk langkah ringan, batas per tugas dan bulanan, catatan biaya per panggilan |
| Kantor 3D berat | Geometri sederhana, instancing, tampilan 2D cadangan |
| Kontrak frontend dan backend berbeda | Kontrak ditulis dari mock dan ditinjau di A8; uji kontrak di B6 |
| Hak cipta karakter | Karakter dan nama buatan sendiri |
| Dokumen hasil scan tidak terbaca | Ditandai "belum didukung" pada versi pertama; fase E memakai OCR dan embedding multimodal |
| Gemini masih tier gratis (batas permintaan rendah, kuota dipakai bersama Toto-L) | Worker eksekusi berjalan satu per satu, antre ulang dengan jeda saat 429, rotasi kunci, mode `mock` selama pengembangan |
| Ketentuan tier gratis Google mengizinkan isi permintaan dipakai untuk pengembangan produk mereka | Uji coba hanya dengan dokumen contoh atau dokumen publik; SOP internal sungguhan menunggu tier berbayar |
| Akun aplikasi luar diblokir atau terkunci karena diisi otomatis | Sesi tersimpan, jeda antar-aksi, batas percobaan masuk, pemilik diberi tahu saat gagal |
| Nomor WhatsApp tidak resmi diblokir | Hanya untuk konfirmasi kode; Telegram dan notifikasi MBUTI sebagai cadangan |
| Lisensi perangkat lunak pihak ketiga | Utamakan open source berlisensi aman untuk SaaS; tabel alat dan lisensinya di fase E |

## 13. Keputusan terbuka

| # | Pertanyaan | Usulan |
|---|---|---|
| 3 | Contoh role untuk data contoh dan uji | Penyusun Surat Dinas dan Pemeriksa Surat |
| 4 | Bahasa antarmuka | Bahasa Indonesia, teks dikumpulkan agar mudah diterjemahkan |
| 5 | Server tujuan deploy | Perlu masukan sebelum fase C |

Sudah diputuskan (26 November 2026):

- Model bawaan: cepat `gemini-3.1-flash-lite`, seimbang `gemini-3.5-flash-lite`, teliti `gemini-4-hydrogen`, cadangan `gemini-3.1-flash-lite` (yang menjawab dengan kunci tier gratis). Seimbang semula `gemini-3.6-flash`, diganti karena sering 503 atau kehabisan waktu sehingga satu langkah butuh sekitar 3,5 menit. Bisa diubah di `.env` atau Pengaturan > Model AI.
- Kurs biaya Rp18.000 per dolar (`USD_IDR_RATE`).

- Satu organisasi per pengguna di versi pertama; tabel tetap multi-organisasi, pendaftaran terbuka belakangan.
- Keputusan lain tentang API dan perilaku ada di `admin/API_CONTRACT.md` bagian 13.

Sudah diputuskan (25 November 2026):

- Penyedia model AI adalah Gemini; embedding memakai `gemini-embedding-2` dengan 768 dimensi.
- Identitas visual: maskot robot lebah MBUTI (`admin/public/brand/`). Warna diambil dari maskot: ungu sayap untuk aksi utama, madu untuk sorotan, hitam lebah untuk teks dan panel gelap. Token warna ada di `admin/app/globals.css`.
