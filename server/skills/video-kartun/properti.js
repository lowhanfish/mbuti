// Perpustakaan latar papercut dan properti animatif siap pakai untuk video-kartun.
// Fungsi murni dari waktu t, cocok dengan window.seek(t). Tanpa pustaka luar.
//
//   <script src="../skill/video-kartun/properti.js"></script>
//   const latar1 = Properti.latar($('p1'), { langit: ['#bfdde3', '#f6efdd'], bukit: ['#8dd3c3', '#6cc0ad', '#4ea894'], awan: true, matahari: true });
//   const meja1 = Properti.buat('meja', $('p1'), { skala: 1 });
//   meja1.el.style.cssText += ';position:absolute;left:330px;top:1140px';
//   // di dalam seek(t):
//   latar1.gerak(t);
//   meja1.gerak(t);
const Properti = (() => {
  const NS = 'http://www.w3.org/2000/svg';
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const back = x => { x = clamp(x); const c = 1.8; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
  let uid = 0;

  const el = (tag, attrs, parent) => {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  };

  function latar(induk, opsi = {}) {
    const c = Object.assign({
      langit: ['#bfdde3', '#f6efdd'],
      bukit: ['#7fd0bf', '#5db5a4', '#3f9686'],
      partikel: '#ffffff',
      awan: true,
      matahari: false,
      kecepatan: 1,
    }, opsi);
    const gid = `lg_${++uid}`;
    const svg = el('svg', { viewBox: '0 0 1080 1920', width: 1080, height: 1920 }, induk);
    svg.style.cssText = 'position:absolute;left:0;top:0;pointer-events:none';
    const defs = el('defs', {}, svg);
    const grad = el('linearGradient', { id: gid, x1: '0', y1: '0', x2: '0', y2: '1' }, defs);
    el('stop', { offset: '0%', 'stop-color': c.langit[0] }, grad);
    el('stop', { offset: '78%', 'stop-color': c.langit[1] || c.langit[0] }, grad);
    el('rect', { width: 1080, height: 1920, fill: `url(#${gid})` }, svg);

    const b1 = el('g', {}, svg);
    b1.style.filter = 'drop-shadow(0 -6px 0 rgba(0,0,0,.07))';
    el('path', { d: 'M-300 1390 Q80 1240 420 1360 T1120 1320 T1680 1380 V1920 H-300Z', fill: c.bukit[0] }, b1);
    const b2 = el('g', {}, svg);
    b2.style.filter = 'drop-shadow(0 -6px 0 rgba(0,0,0,.08))';
    el('path', { d: 'M-300 1500 Q160 1370 500 1490 T1160 1440 T1720 1500 V1920 H-300Z', fill: c.bukit[1] || c.bukit[0] }, b2);
    const b3 = el('g', {}, svg);
    b3.style.filter = 'drop-shadow(0 -6px 0 rgba(0,0,0,.09))';
    el('path', { d: 'M-300 1620 Q220 1520 560 1610 T1200 1580 T1760 1630 V1920 H-300Z', fill: c.bukit[2] || c.bukit[1] || c.bukit[0] }, b3);

    const pts = [];
    for (let i = 0; i < 8; i++) {
      const x0 = 90 + ((i * 137) % 920);
      const y0 = 360 + ((i * 193) % 900);
      const r = 12 + (i % 4) * 7;
      const g = el('circle', { cx: x0, cy: y0, r, fill: c.partikel, opacity: (0.16 + (i % 3) * 0.05).toFixed(2) }, svg);
      pts.push({ g, i });
    }

    let sinar = null;
    if (c.matahari) {
      const m = el('g', { transform: 'translate(910,165)' }, svg);
      el('circle', { cx: 0, cy: 0, r: 64, fill: '#f4bc52' }, m);
      sinar = el('g', {}, m);
      for (let a = 0; a < 360; a += 45) {
        el('rect', { x: -6, y: -108, width: 12, height: 30, rx: 6, fill: '#f4bc52', transform: `rotate(${a})` }, sinar);
      }
    }

    let awan1 = null, awan2 = null;
    if (c.awan) {
      const buatAwan = () => {
        const g = el('g', {}, svg);
        g.style.filter = 'drop-shadow(0 8px 0 rgba(0,0,0,.08))';
        el('path', { d: 'M0 0q40-70 110-40q50-60 120-10q80-10 70 50q-10 40-60 40h-190q-60 0-50-40z', fill: '#fff6e0' }, g);
        return g;
      };
      awan1 = buatAwan();
      awan2 = buatAwan();
    }

    function gerak(t) {
      const k = c.kecepatan;
      b1.setAttribute('transform', `translate(${-((t * 14 * k) % 240)},0)`);
      b2.setAttribute('transform', `translate(${-((t * 26 * k) % 240)},0)`);
      b3.setAttribute('transform', `translate(${-((t * 40 * k) % 240)},0)`);
      for (const p of pts) {
        const dx = Math.sin(t * 0.9 + p.i) * 18;
        const dy = Math.cos(t * 1.1 + p.i * 1.4) * 24;
        p.g.setAttribute('transform', `translate(${dx},${dy})`);
      }
      if (sinar) sinar.setAttribute('transform', `rotate(${t * 28 * k})`);
      if (awan1) awan1.setAttribute('transform', `translate(${((t * 36 * k + 120) % 1460) - 300},155)`);
      if (awan2) awan2.setAttribute('transform', `translate(${((t * 22 * k + 720) % 1460) - 300},320) scale(0.82)`);
    }
    gerak(0);
    return { el: svg, gerak };
  }

  function buat(jenis, induk, opsi = {}) {
    const skala = opsi.skala || 1;
    const shadow = 'drop-shadow(0 10px 0 rgba(0,0,0,.16))';
    const wrap = (w, h) => {
      const svg = el('svg', { viewBox: `0 0 ${w} ${h}`, width: w * skala, height: h * skala }, induk);
      svg.style.overflow = 'visible';
      svg.style.filter = shadow;
      return svg;
    };

    if (jenis === 'meja') {
      const svg = wrap(420, 260);
      el('ellipse', { cx: 210, cy: 244, rx: 190, ry: 14, fill: '#000', opacity: .14 }, svg);
      el('rect', { x: 46, y: 128, width: 328, height: 112, rx: 14, fill: '#b87643' }, svg);
      el('rect', { x: 24, y: 108, width: 372, height: 34, rx: 12, fill: '#d69258' }, svg);
      el('rect', { x: 116, y: 20, width: 188, height: 92, rx: 14, fill: '#dce4ef' }, svg);
      const layar = el('rect', { x: 128, y: 30, width: 164, height: 70, rx: 8, fill: '#59b0e8' }, svg);
      const titik = el('circle', { cx: 210, cy: 65, r: 12, fill: '#fff6e0' }, svg);
      el('rect', { x: 98, y: 104, width: 224, height: 12, rx: 6, fill: '#b8c4d4' }, svg);
      return {
        el: svg,
        gerak(t) {
          layar.setAttribute('opacity', (0.85 + 0.15 * Math.sin(t * 4)).toFixed(2));
          titik.setAttribute('r', (11 + Math.sin(t * 5) * 2.5).toFixed(1));
        },
      };
    }

    if (jenis === 'dokumen') {
      const svg = wrap(320, 380);
      const g = el('g', {}, svg);
      el('rect', { x: 48, y: 26, width: 236, height: 318, rx: 22, fill: '#ebe1c8', transform: 'rotate(4 166 185)' }, g);
      el('rect', { x: 34, y: 22, width: 236, height: 318, rx: 22, fill: '#fff6e0' }, g);
      el('rect', { x: 64, y: 56, width: 150, height: 22, rx: 11, fill: opsi.warna || '#237c80' }, g);
      const garis = [0, 1, 2, 3].map(i => el('rect', { x: 64, y: 108 + i * 32, width: i === 3 ? 110 : 172, height: 14, rx: 7, fill: '#b7c4cf' }, g));
      const cap = el('g', { transform: 'translate(184,264)' }, g);
      el('circle', { cx: 0, cy: 0, r: 40, fill: '#4fb984' }, cap);
      el('path', { d: 'M-16 2 L-4 14 L18 -12', stroke: '#fff', 'stroke-width': 9, fill: 'none', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, cap);
      return {
        el: svg,
        gerak(t, o = {}) {
          const p = o.progress !== undefined ? clamp(o.progress) : 1;
          const s = back(p);
          cap.setAttribute('transform', `translate(184,264) scale(${s.toFixed(3)})`);
          garis.forEach((gr, i) => gr.setAttribute('opacity', p > i * 0.2 ? 1 : 0.35));
          g.setAttribute('transform', `translate(0,${(Math.sin(t * 2.4) * 5).toFixed(1)}) rotate(${(Math.sin(t * 1.5) * 1.2).toFixed(2)} 160 190)`);
        },
      };
    }

    if (jenis === 'aplikasi') {
      const svg = wrap(520, 340);
      const mode = opsi.mode || 'ok';
      const warna = opsi.warna || (mode === 'error' ? '#e0584f' : '#4a90d9');
      const g = el('g', {}, svg);
      el('rect', { x: 18, y: 18, width: 484, height: 304, rx: 24, fill: '#ffffff' }, g);
      el('path', { d: 'M18 42 Q18 18 42 18 H478 Q502 18 502 42 V72 H18Z', fill: warna }, g);
      for (const [i, col] of [['#ff7a59', 0], ['#ffd27a', 1], ['#8dd3c3', 2]]) {
        el('circle', { cx: 48 + col * 24, cy: 45, r: 8, fill: i }, g);
      }
      const judul = el('text', { x: 270, y: 52, 'text-anchor': 'middle', fill: '#fff', 'font-size': 22, 'font-weight': 700, 'font-family': 'Fredoka, sans-serif' }, g);
      judul.textContent = opsi.judul || (mode === 'error' ? 'PERINGATAN!' : 'APLIKASI JADI');
      let pulsa;
      if (mode === 'error') {
        pulsa = el('g', { transform: 'translate(260,162)' }, g);
        el('circle', { cx: 0, cy: 0, r: 52, fill: '#e0584f' }, pulsa);
        el('rect', { x: -7, y: -28, width: 14, height: 34, rx: 7, fill: '#fff' }, pulsa);
        el('circle', { cx: 0, cy: 20, r: 8, fill: '#fff' }, pulsa);
        const btn = el('g', { transform: 'translate(178,242)' }, g);
        el('rect', { width: 164, height: 48, rx: 24, fill: '#4fb984' }, btn);
        const txt = el('text', { x: 82, y: 32, 'text-anchor': 'middle', fill: '#fff', 'font-size': 22, 'font-weight': 700, 'font-family': 'Fredoka, sans-serif' }, btn);
        txt.textContent = opsi.tombol || 'LAPOR';
      } else {
        const labelTombol = opsi.tombol || 'KLIK';
        const wBtn = Math.min(168, Math.max(128, labelTombol.length * 16 + 34));
        const fsBtn = labelTombol.length > 7 ? 19 : 25;
        pulsa = el('g', { transform: 'translate(120,190)' }, g);
        el('rect', { x: -wBtn / 2, y: -32, width: wBtn, height: 64, rx: 32, fill: '#4fb984' }, pulsa);
        const txt = el('text', { x: 0, y: 8, 'text-anchor': 'middle', fill: '#fff', 'font-size': fsBtn, 'font-weight': 700, 'font-family': 'Fredoka, sans-serif' }, pulsa);
        txt.textContent = labelTombol;
        for (let i = 0; i < 3; i++) {
          el('circle', { cx: 230, cy: 132 + i * 56, r: 16, fill: '#4fb984' }, g);
          el('path', { d: `M223 ${132 + i * 56} l5 5 l10 -11`, stroke: '#fff', 'stroke-width': 4, fill: 'none', 'stroke-linecap': 'round' }, g);
          el('rect', { x: 262, y: 122 + i * 56, width: 196 - i * 24, height: 20, rx: 10, fill: '#dce4ef' }, g);
        }
      }
      return {
        el: svg,
        gerak(t) {
          const cx = mode === 'error' ? 260 : 120;
          const cy = mode === 'error' ? 162 : 190;
          const s = 1 + Math.sin(t * 5) * 0.06;
          pulsa.setAttribute('transform', `translate(${cx},${cy}) scale(${s.toFixed(3)})`);
          g.setAttribute('transform', `translate(0,${(Math.sin(t * 2) * 4).toFixed(1)})`);
        },
      };
    }

    if (jenis === 'chat') {
      const svg = wrap(420, 220);
      const kanan = opsi.arah === 'kanan';
      const g = el('g', {}, svg);
      el('rect', { x: 20, y: 18, width: 380, height: 146, rx: 34, fill: opsi.warna || '#fff6e0' }, g);
      const ekor = kanan ? 'M320 158 L352 198 L280 158Z' : 'M100 158 L68 198 L140 158Z';
      el('path', { d: ekor, fill: opsi.warna || '#fff6e0' }, g);
      if (opsi.teks) {
        const txt = el('text', { x: 210, y: 80, 'text-anchor': 'middle', fill: '#1b2a4a', 'font-size': 30, 'font-weight': 700, 'font-family': 'Fredoka, sans-serif' }, g);
        txt.textContent = opsi.teks;
      }
      const yTitik = opsi.teks ? 124 : 90;
      const dots = [0, 1, 2].map(i => el('circle', { cx: 162 + i * 48, cy: yTitik, r: 13, fill: '#237c80' }, g));
      return {
        el: svg,
        gerak(t) {
          dots.forEach((d, i) => d.setAttribute('cy', (yTitik - Math.abs(Math.sin(t * 4.5 - i * 0.8)) * 12).toFixed(1)));
          g.setAttribute('transform', `translate(0,${(Math.sin(t * 2.2) * 5).toFixed(1)})`);
        },
      };
    }

    if (jenis === 'grafik') {
      const svg = wrap(380, 320);
      const g = el('g', {}, svg);
      el('rect', { x: 20, y: 20, width: 340, height: 280, rx: 28, fill: '#fff6e0' }, g);
      el('line', { x1: 56, y1: 250, x2: 324, y2: 250, stroke: '#1b2a4a', 'stroke-width': 6, 'stroke-linecap': 'round' }, g);
      const tinggi = [85, 130, 110, 175];
      const warna = ['#e0714f', '#f4bc52', '#59b0e8', '#237c80'];
      const bars = tinggi.map((h, i) => ({
        h,
        rect: el('rect', { x: 74 + i * 62, y: 244 - h, width: 42, height: h, rx: 10, fill: warna[i] }, g),
      }));
      const panah = el('path', { d: 'M72 175 L155 125 L220 140 L306 72', stroke: '#1b2a4a', 'stroke-width': 7, fill: 'none', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, g);
      return {
        el: svg,
        gerak(t, o = {}) {
          const p = o.progress !== undefined ? clamp(o.progress) : 1;
          bars.forEach((b, i) => {
            const k = clamp(p * 1.4 - i * 0.12);
            const cur = Math.max(12, b.h * back(k) + Math.sin(t * 3 + i) * 5);
            b.rect.setAttribute('y', (244 - cur).toFixed(1));
            b.rect.setAttribute('height', cur.toFixed(1));
          });
          panah.setAttribute('opacity', p > 0.35 ? 1 : 0.25);
          g.setAttribute('transform', `translate(0,${(Math.sin(t * 2) * 4).toFixed(1)})`);
        },
      };
    }

    if (jenis === 'kalender') {
      const svg = wrap(320, 320);
      const g = el('g', {}, svg);
      el('rect', { x: 28, y: 40, width: 264, height: 252, rx: 28, fill: '#fff6e0' }, g);
      el('path', { d: 'M28 68 Q28 40 56 40 H264 Q292 40 292 68 V116 H28Z', fill: '#e0714f' }, g);
      for (const rx of [96, 206]) el('rect', { x: rx, y: 18, width: 18, height: 42, rx: 9, fill: '#1b2a4a' }, g);
      const kotak = [];
      for (let r = 0; r < 2; r++) {
        for (let col = 0; col < 3; col++) {
          kotak.push(el('rect', { x: 64 + col * 72, y: 146 + r * 62, width: 48, height: 42, rx: 10, fill: '#dce4ef' }, g));
        }
      }
      return {
        el: svg,
        gerak(t) {
          const idx = Math.floor(t * 1.5) % kotak.length;
          kotak.forEach((k, i) => k.setAttribute('fill', i === idx ? '#4fb984' : '#dce4ef'));
          g.setAttribute('transform', `rotate(${(Math.sin(t * 2.2) * 1.6).toFixed(2)} 160 160)`);
        },
      };
    }

    if (jenis === 'kantor') {
      const svg = wrap(460, 360);
      const g = el('g', {}, svg);
      el('rect', { x: 40, y: 312, width: 380, height: 24, rx: 8, fill: '#c8d6df' }, g);
      el('rect', { x: 68, y: 136, width: 324, height: 178, rx: 10, fill: '#fff6e0' }, g);
      el('polygon', { points: '44,142 230,54 416,142', fill: '#e0714f' }, g);
      el('circle', { cx: 230, cy: 104, r: 18, fill: '#f4bc52' }, g);
      for (const px of [90, 152, 286, 348]) el('rect', { x: px, y: 146, width: 22, height: 166, rx: 6, fill: '#e9dcc0' }, g);
      el('rect', { x: 196, y: 224, width: 68, height: 90, rx: 10, fill: '#237c80' }, g);
      const jendela = [118, 308].map(x => el('rect', { x, y: 174, width: 34, height: 40, rx: 6, fill: '#59b0e8' }, g));
      el('rect', { x: 227, y: 12, width: 6, height: 46, rx: 3, fill: '#1b2a4a' }, g);
      const bendera = el('path', { d: 'M233 14 H284 V40 H233Z', fill: '#e0584f' }, g);
      return {
        el: svg,
        gerak(t) {
          const op = (0.75 + 0.25 * Math.sin(t * 3)).toFixed(2);
          jendela.forEach(j => j.setAttribute('opacity', op));
          bendera.setAttribute('transform', `skewY(${(Math.sin(t * 6) * 6).toFixed(1)})`);
        },
      };
    }

    if (jenis === 'watermark') {
      return watermark(induk, opsi.src || opsi.gambar || '', opsi);
    }

    // default: 'lencana'
    const svg = wrap(340, 110);
    const g = el('g', { transform: 'translate(170,55)' }, svg);
    el('rect', { x: -158, y: -44, width: 316, height: 88, rx: 22, fill: opsi.warna || '#e0714f' }, g);
    const txt = el('text', { x: 0, y: 12, 'text-anchor': 'middle', fill: '#ffffff', 'font-size': 36, 'font-weight': 700, 'font-family': 'Fredoka, sans-serif' }, g);
    txt.textContent = opsi.teks || 'OTOMATIS';
    return {
      el: svg,
      gerak(t, o = {}) {
        const m = o.masuk !== undefined ? back(o.masuk) : 1;
        g.setAttribute('transform', `translate(170,55) rotate(${(-3 + Math.sin(t * 2.6) * 2).toFixed(2)}) scale(${m.toFixed(3)})`);
      },
    };
  }

  function logo(nama, induk, opsi = {}) {
    const key = String(nama || '').trim().toLowerCase();
    const skala = opsi.skala || 1;
    const svg = el('svg', { viewBox: '0 0 260 110', width: 260 * skala, height: 110 * skala }, induk);
    svg.style.overflow = 'visible';
    svg.style.filter = 'drop-shadow(0 8px 0 rgba(0,0,0,.16))';
    const g = el('g', { transform: 'translate(130,55)' }, svg);
    const peta = {
      claude: ['#d97757', 'Claude', 'spark'],
      anthropic: ['#191919', 'Anthropic', 'A'],
      opus: ['#b85d3b', 'Claude Opus', 'spark'],
      sonnet: ['#e0714f', 'Claude Sonnet', 'spark'],
      codex: ['#10a37f', 'OpenAI Codex', 'hex'],
      openai: ['#10a37f', 'OpenAI', 'hex'],
      antigravity: ['#4285f4', 'Antigravity', 'orbit'],
      gemini: ['#4285f4', 'Gemini', 'star'],
      whatsapp: ['#25d366', 'WhatsApp', 'wa'],
      facebook: ['#1877f2', 'Facebook', 'f'],
      nintendo: ['#e60012', 'Nintendo', 'pad'],
      hermes: ['#7c3aed', 'Hermes', 'wing'],
      github: ['#24292f', 'GitHub', 'gh'],
    };
    const cocok = Object.keys(peta).find(k => key.includes(k));
    const [warna, label, ikon] = cocok ? peta[cocok] : [opsi.warna || '#237c80', opsi.label || String(nama || 'AI'), 'badge'];

    el('rect', { x: -124, y: -44, width: 248, height: 88, rx: 22, fill: '#fff6e0' }, g);
    el('circle', { cx: -78, cy: 0, r: 28, fill: warna }, g);
    if (ikon === 'spark') {
      el('path', { d: 'M-78 -18 L-73 -5 L-60 0 L-73 5 L-78 18 L-83 5 L-96 0 L-83 -5Z', fill: '#fff' }, g);
    } else if (ikon === 'hex') {
      el('polygon', { points: '-78,-17 -63,-8 -63,9 -78,17 -93,9 -93,-8', fill: 'none', stroke: '#fff', 'stroke-width': 4.5 }, g);
      el('circle', { cx: -78, cy: 0, r: 5, fill: '#fff' }, g);
    } else if (ikon === 'orbit') {
      el('ellipse', { cx: -78, cy: 0, rx: 18, ry: 8, fill: 'none', stroke: '#fff', 'stroke-width': 4, transform: 'rotate(-28 -78 0)' }, g);
      el('circle', { cx: -78, cy: 0, r: 6, fill: '#ffd23f' }, g);
    } else if (ikon === 'wa') {
      el('circle', { cx: -78, cy: -1, r: 15, fill: 'none', stroke: '#fff', 'stroke-width': 4.5 }, g);
      el('path', { d: 'M-91 10 L-94 17 L-85 14', fill: '#fff' }, g);
    } else if (ikon === 'pad') {
      el('rect', { x: -94, y: -10, width: 32, height: 20, rx: 8, fill: '#fff' }, g);
      el('circle', { cx: -86, cy: 0, r: 3, fill: warna }, g);
      el('circle', { cx: -70, cy: 0, r: 3, fill: warna }, g);
    } else if (ikon === 'wing') {
      el('path', { d: 'M-92 6 Q-78 -16 -62 -8 Q-72 6 -86 12Z', fill: '#fff' }, g);
    } else {
      const huruf = el('text', { x: -78, y: 9, 'text-anchor': 'middle', fill: '#fff', 'font-size': 26, 'font-weight': 700, 'font-family': 'Fredoka, sans-serif' }, g);
      huruf.textContent = label.slice(0, 1).toUpperCase();
    }
    const teks = el('text', { x: -40, y: 8, fill: '#1b2a4a', 'font-size': label.length > 10 ? 22 : 26, 'font-weight': 700, 'font-family': 'Fredoka, sans-serif' }, g);
    teks.textContent = opsi.label || label;

    return {
      el: svg,
      gerak(t, o = {}) {
        const m = o.masuk !== undefined ? back(o.masuk) : 1;
        const rot = (o.miring ?? -2) + Math.sin(t * 2.4 + label.length) * 1.6;
        g.setAttribute('transform', `translate(130,55) rotate(${rot.toFixed(2)}) scale(${m.toFixed(3)})`);
      },
    };
  }

  function watermark(induk, src, opsi = {}) {
    const c = Object.assign({ posisi: 'kanan-atas', ukuran: 108, opasitas: 0.65, bulat: true, jarak: 36, zIndex: 95 }, opsi);
    const img = document.createElement('img');
    img.src = src;
    const pos = {
      'kanan-atas': `top:${c.jarak}px;right:${c.jarak}px`,
      'kiri-atas': `top:${c.jarak}px;left:${c.jarak}px`,
      'kanan-bawah': `bottom:${c.jarak}px;right:${c.jarak}px`,
      'kiri-bawah': `bottom:${c.jarak}px;left:${c.jarak}px`,
    }[c.posisi] || `top:${c.jarak}px;right:${c.jarak}px`;
    img.style.cssText =
      `position:absolute;${pos};width:${c.ukuran}px;height:${c.ukuran}px;object-fit:cover;` +
      `opacity:${c.opasitas};pointer-events:none;z-index:${c.zIndex};` +
      (c.bulat ? `border-radius:${c.ukuran / 2}px;border:3px solid rgba(255,255,255,0.6);` : 'border-radius:18px;') +
      'box-shadow:0 8px 18px rgba(0,0,0,0.22)';
    induk.appendChild(img);
    return { el: img, gerak() {} };
  }

  function bingkai(induk, jenis = 'papercut', opsi = {}) {
    const div = document.createElement('div');
    div.style.cssText = `position:absolute;inset:0;pointer-events:none;z-index:${opsi.zIndex || 85};overflow:hidden`;
    if (jenis === 'vignette') {
      div.style.boxShadow = 'inset 0 0 180px rgba(10,18,40,0.45)';
    } else if (jenis === 'retro') {
      div.style.background = 'repeating-linear-gradient(0deg,rgba(0,0,0,0.06) 0 2px,transparent 2px 6px)';
      div.style.boxShadow = 'inset 0 0 140px rgba(0,0,0,0.42)';
    } else if (jenis === 'kilau') {
      div.style.border = '14px solid rgba(255,246,224,0.45)';
      div.style.borderRadius = '40px';
      div.style.margin = '18px';
      div.style.boxShadow = 'inset 0 0 90px rgba(255,210,122,0.25)';
    } else {
      div.style.border = '18px solid rgba(255,246,224,0.85)';
      div.style.borderRadius = '42px';
      div.style.margin = '16px';
      div.style.boxShadow = 'inset 0 0 0 6px rgba(27,42,74,0.08), inset 0 0 120px rgba(0,0,0,0.16)';
    }
    induk.appendChild(div);
    return {
      el: div,
      gerak(t) {
        if (jenis === 'kilau') div.style.opacity = (0.75 + 0.25 * Math.sin(t * 3.5)).toFixed(2);
      },
    };
  }

  return { latar, buat, logo, watermark, bingkai, jenis: ['meja', 'dokumen', 'aplikasi', 'chat', 'grafik', 'kalender', 'kantor', 'lencana'] };
})();
if (typeof window !== 'undefined') window.Properti = Properti;
