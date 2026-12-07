// Merender halaman adegan menjadi video. Halaman WAJIB menyediakan:
//   window.TOTAL  = durasi dalam detik
//   window.seek(t) = menata seluruh tampilan pada detik ke-t (tanpa bergantung pada jam nyata)
//
// Pemakaian (dari folder kerja):
//   node skill/video-html/render.js stills video/index.html stills 0 3 6 9
//   node skill/video-html/render.js video  video/index.html hasil/final.mp4 [masukan/suara.mp3]
const path = require('path');
const fs = require('fs');
const http = require('http');
const { spawn } = require('child_process');
const root = path.resolve(__dirname, '..', '..');
const tools = path.join(root, 'tools');
const { chromium } = require(path.join(tools, 'node_modules', 'playwright-core'));

const MIME = { '.html': 'text/html', '.js': 'application/javascript', '.css': 'text/css',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.webp': 'image/webp',
  '.json': 'application/json', '.woff2': 'font/woff2', '.ttf': 'font/ttf' };

function chromePath() {
  // Peramban tanpa jendela (chrome-headless-shell): satu-satunya yang jalan di dalam pembatas
  const walk = d => fs.readdirSync(d, { withFileTypes: true }).flatMap(e => {
    const p = path.join(d, e.name);
    if (e.isDirectory()) return walk(p);
    return e.name === 'chrome-headless-shell' ? [p] : [];
  });
  const hits = walk(path.join(tools, 'browsers'));
  if (!hits.length) throw new Error('Peramban tidak ditemukan; jalankan: bash skill/video-html/setup.sh');
  return hits[0];
}

function ffmpegPath() {
  return process.env.FFMPEG_BIN || require(path.join(tools, 'node_modules', '@ffmpeg-installer', 'ffmpeg')).path;
}

(async () => {
  const [mode, page, out, ...rest] = process.argv.slice(2);
  if (!['stills', 'video', 'segmen', 'gabung'].includes(mode) || !page || !out) {
    console.error('Cara pakai yang benar:\n  node skill/video-html/render.js stills video/index.html stills 1 4 7 10\n' +
      '  node skill/video-html/render.js video video/index.html hasil/final.mp4 [audio]\n' +
      '  node skill/video-html/render.js segmen video/index.html bagian/s1.mp4 0 15\n' +
      '  node skill/video-html/render.js gabung hasil/final.mp4 video/audio-mix.m4a bagian/s1.mp4 bagian/s2.mp4\n' +
      'Argumen pertama hanya boleh "stills", "video", "segmen", atau "gabung".');
    process.exit(2);
  }
  if (mode === 'gabung') {
    const outAbs = path.resolve(root, page);
    const audioArg = out && out !== '-' ? path.resolve(root, out) : null;
    const parts = rest.map(r => path.resolve(root, r));
    if (!parts.length) {
      console.error('Mode gabung butuh minimal 1 berkas potongan MP4.');
      process.exit(2);
    }
    fs.mkdirSync(path.dirname(outAbs), { recursive: true });
    const listFile = path.join(root, '.tmp', 'gabung-list.txt');
    fs.mkdirSync(path.dirname(listFile), { recursive: true });
    fs.writeFileSync(listFile, parts.map(p => `file '${p.replace(/'/g, "'\\''")}'`).join('\n'));
    const args = ['-y', '-f', 'concat', '-safe', '0', '-i', listFile,
      ...(audioArg ? ['-i', audioArg, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest'] : ['-c', 'copy']),
      '-movflags', '+faststart', outAbs];
    const ff = spawn(ffmpegPath(), args, { stdio: ['ignore', 'inherit', 'inherit'] });
    await new Promise((res, rej) => ff.on('close', c => c === 0 ? res() : rej(new Error('ffmpeg gabung keluar dengan kode ' + c))));
    console.log('gabung selesai:', page);
    return;
  }
  const srv = http.createServer((req, res) => {
    const file = path.join(root, decodeURIComponent((req.url || '/').split('?')[0]));
    if (file.startsWith(root) && fs.existsSync(file) && fs.statSync(file).isFile()) {
      res.writeHead(200, { 'Content-Type': MIME[path.extname(file)] || 'application/octet-stream' });
      fs.createReadStream(file).pipe(res);
    } else {
      if (req.url && !req.url.startsWith('/favicon.ico')) console.error('BERKAS TIDAK ADA (404):', req.url);
      res.writeHead(404);
      res.end();
    }
  });
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const browser = await chromium.launch({ executablePath: chromePath(), headless: true,
    args: ['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage'] });
  const p = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  const pageErrors = [];
  p.on('pageerror', e => { pageErrors.push(e.message); console.error('GALAT HALAMAN:', e.message); });
  p.on('console', m => { if (m.type() === 'error') console.error('GALAT KONSOL:', m.text()); });
  await p.goto(`http://127.0.0.1:${srv.address().port}/${page}`, { waitUntil: 'networkidle' });
  try {
    await p.waitForFunction(() => typeof window.seek === 'function' && window.TOTAL > 0, null, { timeout: 6000 });
  } catch (err) {
    const info = await p.evaluate(() => ({ seek: typeof window.seek, total: window.TOTAL }));
    throw new Error(
      `Halaman belum siap (timeout 6 detik): typeof window.seek=${info.seek}, window.TOTAL=${info.total}. ` +
      'Pastikan halaman menetapkan window.TOTAL = <durasi detik> dan window.seek = function(t) {...} tanpa galat skrip.'
    );
  }
  await p.evaluate(() => document.fonts.ready);
  if (mode === 'stills') {
    fs.mkdirSync(out, { recursive: true });
    for (const t of rest) {
      await p.evaluate(v => window.seek(v), +t);
      await p.screenshot({ path: path.join(out, `t${t}.jpg`), type: 'jpeg', quality: 85 });
      console.log('gambar disimpan: t=' + t);
    }
  } else {
    const fps = 30;
    const total = await p.evaluate(() => window.TOTAL);
    const startSec = mode === 'segmen' ? Math.max(0, parseFloat(rest[0] || '0')) : 0;
    const endSec = mode === 'segmen' ? Math.min(total, parseFloat(rest[1] || String(total))) : total;
    const dur = Math.max(0.1, endSec - startSec);
    const n = Math.max(1, Math.round(dur * fps));
    const outAbs = path.resolve(root, out);
    fs.mkdirSync(path.dirname(outAbs), { recursive: true });
    const audio = (mode === 'video' && rest[0]) ? ['-i', path.resolve(root, rest[0])] : [];
    const args = ['-y', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-', ...audio,
      '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'medium', '-crf', '20',
      ...(audio.length ? ['-c:a', 'aac', '-b:a', '192k', '-shortest'] : []),
      '-t', String(dur), '-movflags', '+faststart', outAbs];
    const ff = spawn(ffmpegPath(), args, { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let i = 0; i < n; i++) {
      await p.evaluate(v => window.seek(v), startSec + i / fps);
      if (i === 0 && pageErrors.length) {
        ff.kill('SIGKILL');
        throw new Error('Render dihentikan karena galat halaman pada frame pertama: ' + pageErrors[0]);
      }
      const buf = await p.screenshot({ type: 'jpeg', quality: 92 });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (i % 150 === 0) console.log(`frame ${i}/${n}`);
    }
    ff.stdin.end();
    await new Promise((res, rej) => ff.on('close', c => c === 0 ? res() : rej(new Error('ffmpeg keluar dengan kode ' + c))));
    console.log('video selesai:', out);
  }
  await browser.close();
  srv.close();
})().catch(e => { console.error(e.message); process.exit(1); });
