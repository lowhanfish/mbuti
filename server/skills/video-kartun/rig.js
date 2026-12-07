// Perpustakaan tokoh kartun bersendi untuk video-html. Fungsi murni dari waktu: tokoh.pose(t, o)
// hanya bergantung pada t, jadi cocok dengan window.seek(t). Tanpa pustaka luar.
//
//   <script src="../skill/video-kartun/rig.js"></script>
//   const rani = Rig.buat(document.getElementById('panggung1'), {baju:'#4a90d9', rambut:'#3a2a24'});
//   rani.el.style.cssText = 'position:absolute;left:300px;top:900px';   // tempatkan dengan CSS
//   // di dalam seek(t):
//   rani.pose(t, {jalan:0.8, bicara:1});
//
// Opsi pose(t, o):  jalan 0..1 (kecepatan), tunjuk 0..1 (lengan kanan menunjuk), lambai 0..1,
//   bicara 0..1 (mulut bergerak), ekspresi 'senang'|'cemas'|'kaget', lompat {u:0..1, tinggi:px},
//   hadap 1 atau -1 (cermin), x,y (geser tambahan px).
// Sumber hukum gerak: diadaptasi dari bang-motion (MIT) oleh Bang Tutorial.
const Rig = (() => {
  const PI2 = Math.PI * 2;
  const lerp = (a, b, k) => a + (b - a) * k;
  const NS = 'http://www.w3.org/2000/svg';
  const el = (tag, attrs, parent) => {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  };
  // Sendi: atribut transform ditulis sendiri (sumbu putar = titik asal lokal), tidak lewat CSS
  const sendi = (parent, tx, ty) => {
    const g = el('g', {}, parent);
    const j = { g, tx, ty, r: 0, x: 0, y: 0, sx: 1, sy: 1,
      pasang() { g.setAttribute('transform', `translate(${j.tx + j.x},${j.ty + j.y}) rotate(${j.r}) scale(${j.sx},${j.sy})`); } };
    j.pasang();
    return j;
  };

  function buat(induk, opsi = {}) {
    const c = Object.assign({ kulit: '#ffd8b0', rambut: '#3a2a24', baju: '#ffb84d', celana: '#3b4a7a',
      sepatu: '#d6504a', pipi: '#ff9a8a', kacamata: false, topi: null, skala: 0.6, seed: 0 }, opsi);
    const svg = el('svg', { viewBox: '-170 -580 340 620', width: 340 * c.skala, height: 620 * c.skala }, induk);
    svg.style.overflow = 'visible';
    svg.style.filter = 'drop-shadow(0 8px 0 rgba(0,0,0,.16))';
    const bayang = el('ellipse', { cx: 0, cy: 6, rx: 78, ry: 16, fill: '#000', opacity: .13 }, svg);
    const akar = sendi(svg, 0, 0);
    const kakiK = sendi(akar.g, 26, -214), kakiKi = sendi(akar.g, -26, -214);
    for (const [paha, warna] of [[kakiKi, c.celana], [kakiK, c.celana]]) {
      el('rect', { x: -18, y: 0, width: 36, height: 118, rx: 18, fill: warna }, paha.g);
      paha.betis = sendi(paha.g, 0, 102);
      el('rect', { x: -15, y: 0, width: 30, height: 108, rx: 15, fill: warna }, paha.betis.g);
      el('ellipse', { cx: 8, cy: 100, rx: 32, ry: 15, fill: c.sepatu }, paha.betis.g);
    }
    const badan = sendi(akar.g, 0, -214);
    const lenganKi = sendi(badan.g, -50, -126);                       // digambar sebelum badan
    const lenganK = sendi(badan.g, 50, -126);
    for (const l of [lenganKi, lenganK]) {
      el('rect', { x: -16, y: -8, width: 32, height: 98, rx: 16, fill: c.baju }, l.g);
      l.siku = sendi(l.g, 0, 78);
      el('rect', { x: -14, y: -6, width: 28, height: 90, rx: 14, fill: c.baju }, l.siku.g);
      el('circle', { cx: 0, cy: 80, r: 18, fill: c.kulit }, l.siku.g);
    }
    el('rect', { x: -56, y: -150, width: 112, height: 162, rx: 46, fill: c.baju }, badan.g);
    el('path', { d: 'M-56 -110 Q0 -150 56 -110 L52 -150 Q0 -190 -52 -150Z', fill: '#000', opacity: .06 }, badan.g);
    el('rect', { x: -16, y: -176, width: 32, height: 34, rx: 12, fill: c.kulit }, badan.g);
    const kepala = sendi(badan.g, 0, -160);                           // dagu di sendi leher
    el('circle', { cx: 0, cy: -80, r: 82, fill: c.kulit }, kepala.g);
    el('path', { d: 'M-84 -86 Q-80 -176 0 -170 Q84 -176 84 -84 Q50 -128 0 -124 Q-50 -128 -84 -86Z', fill: c.rambut }, kepala.g);
    if (c.topi) el('path', { d: 'M-90 -118 Q0 -210 90 -118 L96 -100 L-96 -100Z', fill: c.topi }, kepala.g);
    el('ellipse', { cx: -52, cy: -52, rx: 20, ry: 12, fill: c.pipi, opacity: .8 }, kepala.g);
    el('ellipse', { cx: 52, cy: -52, rx: 20, ry: 12, fill: c.pipi, opacity: .8 }, kepala.g);
    const mataKi = el('ellipse', { cx: -28, cy: -84, rx: 9, ry: 11, fill: '#2b2338' }, kepala.g);
    const mataK = el('ellipse', { cx: 28, cy: -84, rx: 9, ry: 11, fill: '#2b2338' }, kepala.g);
    if (c.kacamata) for (const x of [-28, 28]) el('circle', { cx: x, cy: -84, r: 24, fill: 'none', stroke: '#2b2338', 'stroke-width': 5 }, kepala.g);
    const alis = el('path', { d: '', stroke: '#2b2338', 'stroke-width': 5, fill: 'none', 'stroke-linecap': 'round' }, kepala.g);
    const mulut = el('path', { d: '', stroke: '#2b2338', 'stroke-width': 7, fill: 'none', 'stroke-linecap': 'round' }, kepala.g);
    const dalam = el('ellipse', { cx: 0, cy: -40, rx: 14, ry: 0, fill: '#7a2f3a' }, kepala.g);

    function pose(t, o = {}) {
      const jalan = o.jalan || 0, tunjuk = o.tunjuk || 0, lambai = o.lambai || 0, bicara = o.bicara || 0;
      const ekspresi = o.ekspresi || 'senang';
      const hadap = o.hadap || 1;
      // Napas dan gerak kecil: tokoh yang diam tetap hidup
      const ts = t + c.seed;
      badan.r = Math.sin(ts * PI2 / 1.7) * 1.1;
      kepala.r = Math.sin(ts * PI2 / 2.3) * 1.7;
      let kiR = Math.sin(ts * PI2 / 1.9) * 1.2, kaR = -kiR, kiS = 4, kaS = -4;
      // Jalan
      const step = Math.sin(t * 8), a = Math.abs(step);
      kakiK.r = step * 15 * jalan; kakiKi.r = -step * 15 * jalan;
      kakiK.betis.r = Math.max(0, step) * 18 * jalan; kakiKi.betis.r = Math.max(0, -step) * 18 * jalan;
      akar.y = -a * 3.5 * jalan;
      kiR += step * 12 * jalan; kaR -= step * 12 * jalan;
      // Lompat: satu kurva untuk badan, kaki, dan bayangan
      if (o.lompat) {
        const u = Math.min(1, Math.max(0, o.lompat.u)), h = o.lompat.tinggi || 120;
        const naik = 4 * u * (1 - u);
        akar.y -= naik * h;
        const tekuk = Math.max(0, 1 - naik * 3) * 24;
        kakiK.r = kakiKi.r = naik * -10; kakiK.betis.r = kakiKi.betis.r = tekuk + naik * 20;
        kaR -= naik * 40; kiR += naik * 40;
        bayang.setAttribute('rx', 78 * (1 - naik * .4)); bayang.setAttribute('opacity', .13 * (1 - naik * .5));
      }
      // Lengan: dasar berayun, lalu tunjuk atau lambai menimpa lengan kanan
      lenganKi.r = kiR + kiS; lenganK.r = kaR + kaS; lenganKi.siku.r = 4; lenganK.siku.r = -4;
      if (tunjuk) { lenganK.r = lerp(lenganK.r, -78, tunjuk); lenganK.siku.r = lerp(-4, -8, tunjuk); }
      if (lambai) {
        lenganK.r = lerp(lenganK.r, -150, lambai);
        lenganK.siku.r = lerp(-4, -22 + Math.sin(t * 8) * 22, lambai);
      }
      // Kedip tiap 3,5 detik selama 0,13 detik; seed memisahkan tokoh
      const kedip = ((ts % 3.5) < 0.13) ? 0.1 : 1;
      for (const m of [mataKi, mataK]) m.setAttribute('ry', 11 * kedip);
      // Ekspresi dan bicara
      const buka = bicara ? Math.abs(Math.sin(t * 14)) * 12 * bicara : 0;
      if (ekspresi === 'cemas') {
        mulut.setAttribute('d', 'M-20 -36 Q0 -50 20 -36'); alis.setAttribute('d', 'M-46 -108 L-14 -100 M46 -108 L14 -100');
      } else if (ekspresi === 'kaget') {
        mulut.setAttribute('d', ''); alis.setAttribute('d', 'M-46 -112 L-14 -116 M46 -112 L14 -116');
        dalam.setAttribute('ry', 16);
      } else {
        mulut.setAttribute('d', 'M-26 -48 Q0 -22 26 -48'); alis.setAttribute('d', '');
      }
      if (ekspresi !== 'kaget') dalam.setAttribute('ry', buka);
      for (const j of [akar, kakiK, kakiKi, kakiK.betis, kakiKi.betis, badan, kepala, lenganKi, lenganK, lenganKi.siku, lenganK.siku]) j.pasang();
      svg.style.transform = `translate(${o.x || 0}px,${o.y || 0}px) scaleX(${hadap})`;
    }
    return { el: svg, pose };
  }
  return { buat };
})();
if (typeof window !== 'undefined') window.Rig = Rig;
