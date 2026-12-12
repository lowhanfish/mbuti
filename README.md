# MBUTI

MBUTI (Multi-agent Business & Unified Task Intelligence) adalah platform organisasi virtual berbasis AI. Organisasi menyusun **role AI** yang bekerja berdasarkan SOP, manual book, dan panduan kerja yang diunggah, lalu mengatur hubungan antar-role: siapa menyerahkan ke siapa, siapa memeriksa, dan kapan manusia harus memutuskan.

Status: belum dirilis, hanya versi lokal untuk Diskominfo. Arah dan strategi terbaru ada di bagian 0 [PLANNING.md](PLANNING.md).

Rencana lengkap: [PLANNING.md](PLANNING.md). Kontrak API (disetujui): [admin/API_CONTRACT.md](admin/API_CONTRACT.md).

## Struktur

| Folder                                   | Isi                                                    | Status                                                                                                                                                                                                      |
| ---------------------------------------- | ------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`admin/`](admin/)                       | Frontend Next.js                                       | Tahap A0–A8 selesai: kerangka, login, organisasi, unit, pengguna, role, pengetahuan, peta relasi, tugas, persetujuan, kantor 3D, dashboard, pengaturan model AI dan batas biaya. Tersambung ke backend (B6) |
| [`deploy/`](deploy/)                     | Berkas pemasangan di server                            | `systemd`, Nginx, dan panduan; belum diuji di server                                                                                                                                                        |
| [`whatsapp-gateway/`](whatsapp-gateway/) | Layanan kecil WhatsApp tidak resmi (Baileys)           | Kode ada; belum diuji dengan akun WhatsApp sungguhan (butuh pindai QR)                                                                                                                                      |
| [`eksperimen/`](eksperimen/)             | Eksperimen SPJ sintetis (bahan, kunci, penilai, hasil) | Hasil di PLANNING bagian 0.13                                                                                                                                                                               |
| [`server/`](server/)                     | Backend FastAPI (venv + uvicorn)                       | Tahap B0–B5 selesai: auth, organisasi, role, peta relasi, pengetahuan, pengaturan model dan biaya, uji coba role, tugas lintas role, persetujuan, kantor, dashboard, jejak audit, batas laju, dan cadangan  |

## Menjalankan semuanya sekaligus

Setelah persiapan sekali di bawah selesai (venv dan `.env` backend, database, akun, `npm install` dan `.env.local`
frontend), satu perintah dari folder proyek menyalakan API, tiga worker, penjadwal, dan frontend:

```bash
./jalankan.sh --wa
```

- Redis dinyalakan lewat Homebrew bila belum menyala (`brew services start redis`), dan dibiarkan menyala saat selesai.
- Node mengikuti `.nvmrc` bila nvm terpasang.
- Keluaran tiap layanan ditulis ke `log/<nama>.log` (tidak masuk git) dan ditampilkan bersama di terminal.
- Skrip menunggu http://localhost:8000/api/v1/health sehat, lalu frontend ada di http://localhost:3000.
- **Ctrl+C** mematikan semua layanan.
- `--migrasi` menjalankan `alembic upgrade head` dulu; `--wa` ikut menyalakan `whatsapp-gateway` (rahasia diambil
  dari `WA_GATEWAY_SECRET` di `server/.env`, QR dipindai dari `log/wa.log`).
- Skrip menolak jalan bila port 8000 atau 3000 sudah dipakai.

Bagian di bawah menjelaskan tiap layanan bila ingin dinyalakan satu per satu.

## Menjalankan frontend

Butuh Node.js 24 LTS atau lebih baru (versinya tercatat di `.nvmrc`; dengan nvm cukup `nvm use` di folder proyek).

```bash
cd admin
cp .env.example .env.local
npm install
npm run dev
```

Frontend memakai backend di `NEXT_PUBLIC_API_URL`, jadi nyalakan backend, worker, dan buat akun dulu (lihat di bawah). Buka http://localhost:3000 dan masuk dengan akun itu.

Untuk mencoba tanpa backend, isi `NEXT_PUBLIC_DATA_SOURCE=mock` di `admin/.env.local` lalu masuk dengan tombol **Masuk dengan akun demo**. Semua datanya data contoh di peramban.

## Menjalankan backend

Butuh Python 3.12, PostgreSQL dengan ekstensi pgvector (lokal atau layanan jarak jauh), dan Redis.
LibreOffice diperlukan untuk membuat PDF surat dan laporan serta menghitung rumus spreadsheet; tanpanya hanya DOCX
yang dibuat, dan rumus Excel baru dihitung saat berkas dibuka.

### Persiapan (sekali)

```bash
cd server
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
playwright install --only-shell chromium   # untuk bekerja di aplikasi luar
cp -n .env.example .env    # -n: berkas .env yang sudah ada tidak ditimpa
```

Isi alamat database di `server/.env`, lewat `DATABASE_URL` atau variabel `DB_*`. Lalu buat dua database di server tersebut, lewat `psql` atau editor SQL penyedia:

```sql
CREATE DATABASE mbuti;
CREATE DATABASE mbuti_test;
```

Ekstensi `vector` diaktifkan oleh migrasi. Isi juga `JWT_SECRET_KEY` bila ingin sesi bertahan saat server dimulai ulang tanpa perlu diperpanjang; di produksi wajib. Bila akun database tidak boleh membuat ekstensi, minta administrator menjalankan `CREATE EXTENSION vector;` di kedua database.

### Menjalankan

Nyalakan Redis lebih dulu (di Mac lewat Homebrew; cek dengan `redis-cli ping`, jawabannya `PONG`):

```bash
brew services start redis
```

Semua perintah berikut dijalankan dari `server/` dengan venv aktif.

```bash
alembic upgrade head
```

Buat akun pemilik pertama (sekali; kata sandi diketik tersembunyi):

```bash
python -m scripts.create_account
```

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Dokumen baru diolah, dan tugas baru dikerjakan, bila worker menyala. Pengolahan, pencarian, dan kerja role memakai
kunci `GEMINI_API_KEY`, `GEMINI_API_KEY1`, … di `server/.env` (dipakai bergiliran). Isi dokumen dan tugas dikirim ke
Google; pada tier gratis, gunakan hanya data contoh atau publik. Berkas asli disimpan di `server/uploads/`.

Tiga worker dan penjadwal Celery, masing-masing di terminal sendiri. Worker pertama mengolah dokumen:

```bash
celery -A app.workers.celery_app worker -Q default,ingestion --concurrency=2 -n umum@%h --loglevel=info
```

Worker kedua mengerjakan tugas serta analisis dan tanya jawab pembentukan role, satu pekerjaan pada satu waktu agar
kuota model tidak cepat habis:

```bash
celery -A app.workers.celery_app worker -Q execution --concurrency=1 -n eksekusi@%h --loglevel=info
```

Worker ketiga membuka aplikasi luar dengan Chromium (Kerja di aplikasi), dua putaran sekaligus karena peramban yang menunggu keputusan tetap terbuka (maksimal 30 menit):

```bash
celery -A app.workers.celery_app worker -Q browser --concurrency=2 -n browser@%h --loglevel=info
```

Isi brankas dan kunci authenticator dienkripsi. Di pengembangan kuncinya dibuat otomatis di `server/.vault-key`
(tidak masuk git); jangan dihapus. Untuk mencoba tanpa aplikasi sungguhan, nyalakan aplikasi tiruan lalu simpan
alamatnya di brankas role (akun ujinya ada di `scripts/aplikasi_tiruan.py`):

```bash
python -m scripts.aplikasi_tiruan
```

Penjadwal mengirim ulang tugas yang pesannya hilang (mis. setelah worker atau Redis mati) dan tiap jam membuang
lampiran tugas yang tidak jadi dipakai:

```bash
celery -A app.workers.celery_app beat --loglevel=info
```

- Health check: http://localhost:8000/api/v1/health (200 bila database, pgvector, dan Redis siap; 503 bila tidak).
- Dokumentasi API: http://localhost:8000/docs (hanya saat `APP_DEBUG=true`).
- Redis memakai basis data 1 (`REDIS_URL`) agar tidak bercampur dengan aplikasi lain.

### Pendaftaran dan email

Organisasi bisa mendaftar sendiri di `/daftar` (`REGISTRATION_MODE=approval`, bawaan). Setelah emailnya
diverifikasi, organisasi menunggu persetujuan pengelola:

```bash
python -m scripts.setujui_organisasi --daftar
```

```bash
python -m scripts.setujui_organisasi SLUG-ORGANISASI
```

Tambahkan `--tangguhkan` untuk menangguhkan. Email verifikasi, undangan, dan atur ulang kata sandi dikirim worker
antrean `default`. Dengan `EMAIL_BACKEND=console` (bawaan pengembangan) isinya, termasuk tautannya, hanya ditulis ke
log worker; isi `SMTP_*` dan `EMAIL_BACKEND=smtp` untuk mengirim sungguhan.

Email sungguhan dikirim lewat Resend (SMTP) dengan domain beevoralabs.com, yang juga dipakai Toto-L. MBUTI
memakai kunci API sendiri, `mbuti-backend` (hanya izin kirim, dibatasi ke domain itu), jadi kunci Toto-L dan DNS
domain tidak perlu disentuh. Isi di `server/.env`:

```bash
EMAIL_BACKEND=smtp
EMAIL_FROM=MBUTI <mbuti@beevoralabs.com>
SMTP_HOST=smtp.resend.com
SMTP_PORT=587
SMTP_STARTTLS=true
SMTP_USER=resend
SMTP_PASSWORD=re_...   # kunci API mbuti-backend; hanya tampil sekali saat dibuat di resend.com/api-keys
```

Uji kirim langsung, tanpa antrean (dari folder `server`):

```bash
.venv/bin/python -c "from app.services.mailer import Email, deliver; deliver(Email(to='alamat@contoh.id', subject='Uji email MBUTI', text='Uji.')); print('TERKIRIM')"
```

Hasilnya terlihat di resend.com/emails (status Delivered). Setelah mengubah pengaturan email, jalankan ulang worker
agar email aplikasi ikut memakai pengaturan baru. Batas kirim gratis Resend berlaku untuk seluruh akun, termasuk
Toto-L.

### Data contoh

Setelah punya akun pemilik, tambahkan alur contoh **Penyusun Surat → Pemeriksa Surat → Persetujuan Kepala** (dua role, relasinya, dan satu SOP karangan di `server/contoh/`). Worker harus menyala agar SOP-nya diolah.

```bash
python -m scripts.data_contoh --email nama@instansi.go.id
```

Setelah dokumennya siap, buat tugas untuk **Rani**.

### Perawatan

Cadangan seluruh data dan berkas unggahan, serta pemulihannya ke database kosong:

```bash
python -m scripts.cadangan buat --tujuan ~/cadangan-mbuti --simpan 14
```

```bash
python -m scripts.cadangan pulihkan ~/cadangan-mbuti/NAMA-ARSIP.tar.gz
```

Pemeriksaan kesehatan (database, Redis, worker, antrean, tugas macet, disk, umur cadangan); kode keluar 1 bila ada yang gagal:

```bash
python -m scripts.periksa --cadangan ~/cadangan-mbuti
```

Bila `ALERT_EMAILS` diisi, pengelola diberi email saat ada yang gagal, pengingat tiap `ALERT_REMIND_HOURS` jam
(bawaan 6) selama masih gagal, dan email saat pulih. Email ini dikirim langsung, tidak lewat antrean, agar tetap
sampai walau Redis atau worker mati. Tambahkan `--tanpa-email` saat memeriksa dengan tangan.

Jejak tindakan ada di aplikasi: **Pengaturan > Jejak Audit**.

### Menguji

```bash
pytest
```

```bash
ruff check .
```

Bila `server/.env` memakai server jauh (mis. Neon), aplikasi dan tes integrasi butuh koneksi internet. Tiap query menempuh jarak ke server itu, jadi pilih wilayah database yang dekat; dengan database di benua lain, halaman butuh beberapa detik untuk terisi dan seluruh tes butuh lebih dari setengah jam.

`pytest tests/unit` berjalan tanpa database. Tes di `tests/integration` butuh PostgreSQL dan Redis, memakai database `mbuti_test` pada server yang sama, serta memasang dan membatalkan migrasi di sana. Jangan menyimpan data apa pun di database uji.

## WhatsApp: persetujuan oleh pemilik role

Pemilik role menyetujui hasil lewat WhatsApp (kode per pekerjaan dan versi, balasan atau tagar, catatan persetujuan
sendiri). Aturan lengkapnya ada di [kontrak API bagian 23](admin/API_CONTRACT.md). Kanal dipilih dengan
`WA_CHANNEL` di `server/.env` dan bisa diganti tanpa mengubah logika persetujuan.

**1. Kanal tiruan (bawaan, `WA_CHANNEL=mock`)** tidak butuh akun WhatsApp. Pesan keluar hanya tercatat, dan
pesan masuk disimulasikan dari **Pengaturan > WhatsApp > Kotak pesan tiruan** (khusus pemilik dan admin).

1. Buka **Pengaturan > WhatsApp**, tambahkan nomor, lalu masukkan kode verifikasi yang muncul di kotak pesan tiruan.
2. Di halaman yang sama, atur nomor dan "Laporkan dulu ke pemilik" untuk role (nomor harus milik penanggung jawab role).
3. Buat tugas yang hasilnya menunggu persetujuan pemilik; permintaannya (dengan kode `K014`, dst.) muncul di kotak pesan.
4. Balas dari kotak pesan: `#SETUJU-K014`, `#REVISI-K014 catatan`, `#TOLAK-K014 alasan`, atau kalimat ("oke, saya setuju K014").
   Pesan tanpa kode, atau yang tidak jelas, dijawab dengan pertanyaan dan tidak diputuskan.

Catatan persetujuan (siapa, apa, versi, kapan, isi pesan, apa yang ditampilkan) dan catatan unduhan ada di
**Pengaturan > Catatan Akuntabilitas**.

**2. WhatsApp tidak resmi (`WA_CHANNEL=unofficial`)** memakai layanan kecil di [`whatsapp-gateway/`](whatsapp-gateway/)
(pustaka Baileys, MIT). Langkah yang **harus dilakukan manusia** karena butuh ponsel: memindai QR.

```bash
cd whatsapp-gateway
npm install
WA_GATEWAY_SECRET=rahasia-panjang BACKEND_URL=http://127.0.0.1:8000 npm start
```

Pindai QR di terminal lewat WhatsApp > Perangkat tertaut (gunakan nomor khusus uji). Lalu di `server/.env`:
`WA_CHANNEL=unofficial`, `WA_GATEWAY_URL=http://127.0.0.1:8787`, `WA_GATEWAY_SECRET=` (nilai yang sama), dan nyalakan
worker serta penjadwal (pesan keluar dikirim worker antrean `default`). Akun tidak resmi bisa diblokir WhatsApp;
pakai data tidak sensitif.

**3. WhatsApp resmi (`WA_CHANNEL=official`)**, WhatsApp Business Platform (Cloud API Meta), disiapkan lewat
konfigurasi tetapi **belum tersambung ke akun sungguhan**: isi `WA_CLOUD_PHONE_NUMBER_ID`, `WA_CLOUD_TOKEN`,
`WA_CLOUD_APP_SECRET`, `WA_CLOUD_VERIFY_TOKEN`, lalu daftarkan webhook `https://<alamat>/api/v1/whatsapp/webhook/official`
di dasbor Meta. Pesan di luar jendela 24 jam butuh templat yang disetujui Meta (belum dibuat).

Isi dokumen tidak pernah dikirim lewat WhatsApp: hanya kode, ringkasan pendek, dan tautan ke aplikasi.

## Model lokal (rencana pengembangan)

Selain Gemini, MBUTI bisa memakai model di komputer atau server sendiri lewat sambungan gaya OpenAI (Ollama,
llama.cpp, vLLM): `LLM_PROVIDER=local`, `EMBEDDING_PROVIDER=local`. Ini rencana pengembangan, **bukan klaim** ke calon
pelanggan. Contoh dengan Ollama:

```bash
ollama pull qwen3.5:4b
ollama pull qwen3-embedding:0.6b
```

Lalu di `server/.env`: `LLM_PROVIDER=local`, `EMBEDDING_PROVIDER=local`, `LOCAL_LLM_MODEL=qwen3.5:4b`. Pada GPU besar
(mis. RTX 5090, 32 GB) cukup ganti `LOCAL_LLM_MODEL=qwen3.5:27b`. Setelah berganti penyedia embedding, hitung ulang
vektor dokumen (vektor penyedia berbeda tidak sebanding):

```bash
python -m scripts.embed_ulang
```

Pencarian internet dimatikan pada profil lokal. Rincian variabel ada di kontrak API bagian 24.

## Memasang di server

Panduan, layanan `systemd`, dan konfigurasi Nginx ada di [deploy/README.md](deploy/README.md). Berkas itu belum diuji di server sungguhan.

## Membuat modul baru

1. Rancang di frontend dulu dengan data contoh, ikuti [admin/README.md](admin/README.md#menambah-fitur-baru), lalu tulis bentuk datanya di kontrak API.
2. Model di `server/app/models/<domain>/`, daftarkan di `app/models/__init__.py`, lalu buat migrasi (`alembic revision --autogenerate -m "..."`) dan periksa isinya.
3. Endpoint di `server/app/api/v1/endpoints/admin/<fitur>/`: `schema.py` (sama dengan `types.ts`), `service.py` (aturan dan query, selalu disaring `organization_id`), `route.py` (hak akses dan jawaban). Daftarkan di `app/api/v1/router.py`.
4. Rute yang mengubah data wajib didaftarkan di `app/services/audit.py` (tes akan gagal bila terlewat). Beri `limited(...)` bila tindakannya mahal.
5. Tes di `server/tests/`, termasuk bahwa organisasi lain tidak bisa melihat atau mengubah datanya.
