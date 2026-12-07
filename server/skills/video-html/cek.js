// Memeriksa video akhir: tidak boleh ada layar kosong. Mengambil 10 cuplikan tersebar merata dari
// MP4, mengukur variasi kecerahan tiap cuplikan, dan menyimpan cuplikannya agar bisa dilihat.
//
// Pemakaian (dari folder kerja):
//   node skill/video-html/cek.js hasil/final.mp4
// Keluaran: tiap detik cuplikan, nilai variasinya, dan tanda KOSONG bila hampir satu warna.
// Cuplikan disimpan di stills/cek-<detik>.jpg; LIHAT yang bertanda KOSONG lalu perbaiki.
const path = require('path');
const fs = require('fs');
const { spawnSync } = require('child_process');
const root = path.resolve(__dirname, '..', '..');
const ffmpeg = process.env.FFMPEG_BIN ||
  require(path.join(root, 'tools', 'node_modules', '@ffmpeg-installer', 'ffmpeg')).path;
const video = process.argv[2];
if (!video) { console.error('Pemakaian: node skill/video-html/cek.js hasil/final.mp4'); process.exit(2); }

const info = spawnSync(ffmpeg, ['-i', video], { encoding: 'utf8' }).stderr;
const m = /Duration: (\d+):(\d+):([\d.]+)/.exec(info);
if (!m) { console.error('Durasi video tidak terbaca'); process.exit(2); }
const total = (+m[1]) * 3600 + (+m[2]) * 60 + parseFloat(m[3]);
fs.mkdirSync('stills', { recursive: true });

let empty = 0;
for (let i = 0; i < 10; i++) {
  const t = +(total * (i + 0.5) / 10).toFixed(1);
  const raw = spawnSync(ffmpeg, ['-v', 'error', '-ss', String(t), '-i', video, '-frames:v', '1',
    '-vf', 'scale=96:-1,format=gray', '-f', 'rawvideo', '-'], { maxBuffer: 1 << 24 }).stdout;
  spawnSync(ffmpeg, ['-v', 'error', '-y', '-ss', String(t), '-i', video, '-frames:v', '1',
    '-vf', 'scale=360:-1', `stills/cek-${t}.jpg`]);
  if (!raw || !raw.length) continue;
  const px = Array.from(raw);
  const mean = px.reduce((a, b) => a + b, 0) / px.length;
  const dev = Math.sqrt(px.reduce((a, b) => a + (b - mean) ** 2, 0) / px.length);
  const flat = dev < 8;
  if (flat) empty++;
  console.log(`detik ${t}: variasi ${dev.toFixed(1)}${flat ? '  <-- KOSONG' : ''}  (stills/cek-${t}.jpg)`);
}
console.log(empty ? `\nGAGAL: ${empty} dari 10 cuplikan kosong. Perbaiki adegan di detik itu lalu render ulang.`
  : '\nLOLOS: tidak ada layar kosong. Tetap lihat beberapa cuplikan sebelum menyatakan selesai.');
process.exit(empty ? 1 : 0);
