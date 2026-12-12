#!/usr/bin/env node
/**
 * Perakit video papercut/kartun deterministik dari skrip JSON terstruktur.
 *
 * Pemakaian:
 *   node skill/video-kartun/rakit.js <skrip.json> [video/index.html] [video/audio-cfg.json]
 *
 * Menghasilkan:
 *   1. video/index.html (multi-adegan, 6 layout bergiliran, 8 palet papercut, rig.js hidup,
 *      properti cerita, logo merek, subtitle menyala, bingkai, watermark asli, & penutup)
 *   2. video/audio-cfg.json (konfigurasi backsound + cue SFX presisi untuk audio.py)
 */

'use strict';

const fs = require('fs');
const path = require('path');

const PALET = {
  mint: {
    langit: ['#bfdde3', '#f6efdd'],
    bukit: ['#8dd3c3', '#6cc0ad', '#4ea894'],
    kartu: '#fff6e0',
    teks: '#1b2a4a',
    aksen: '#237c80',
    awan: true,
    matahari: true,
  },
  senja: {
    langit: ['#f3b79c', '#fae0bc'],
    bukit: ['#e29470', '#ce7c58', '#b76745'],
    kartu: '#fff8ec',
    teks: '#2c1810',
    aksen: '#d64527',
    awan: true,
    matahari: false,
  },
  biru: {
    langit: ['#c7e4fb', '#eef7ff'],
    bukit: ['#6ab8ed', '#439be0', '#257fd1'],
    kartu: '#ffffff',
    teks: '#122645',
    aksen: '#1d4ed8',
    awan: true,
    matahari: true,
  },
  krem: {
    langit: ['#fae6b9', '#fff7e0'],
    bukit: ['#ebb966', '#d89b3b', '#ba7c22'],
    kartu: '#fffdf7',
    teks: '#2e1f0e',
    aksen: '#c2410c',
    awan: true,
    matahari: false,
  },
  ungu: {
    langit: ['#ead5fc', '#f7ecff'],
    bukit: ['#b991f2', '#9766e3', '#7743cb'],
    kartu: '#fff8ff',
    teks: '#22143d',
    aksen: '#6d28d9',
    awan: true,
    matahari: false,
  },
  hutan: {
    langit: ['#d5f0dc', '#f1faee'],
    bukit: ['#77c995', '#52ad73', '#368d56'],
    kartu: '#fffdf4',
    teks: '#153224',
    aksen: '#15803d',
    awan: true,
    matahari: true,
  },
  koral: {
    langit: ['#ffd6cf', '#fff0ed'],
    bukit: ['#f48b78', '#de6b58', '#c14d3d'],
    kartu: '#fff9f5',
    teks: '#361414',
    aksen: '#be123c',
    awan: true,
    matahari: false,
  },
  malam: {
    langit: ['#1d2d50', '#324a78'],
    bukit: ['#273c68', '#1b2b4d', '#111d38'],
    kartu: '#fff6e0',
    teks: '#1b2a4a',
    aksen: '#f4bc52',
    awan: false,
    matahari: false,
    partikel: '#ffd27a',
  },
};

const PALET_URUT = Object.keys(PALET);
const LAYOUT_URUT = [
  'hero-kanan',
  'hero-kiri',
  'duo-kantor',
  'sorotan-logo',
  'perbandingan',
  'panggung-tengah',
];
const EFEK_TRANSISI = ['iris', 'sobek', 'lipat', 'sapuan', 'blinds', 'dorong', 'zoom', 'geser'];
const WARNA_BAJU = ['#4a90d9', '#e0714f', '#237c80', '#8b5cf6', '#10b981', '#f59e0b', '#ec4899'];
const WARNA_RAMBUT = ['#3a2a24', '#1f2937', '#5a3a2a', '#2d3748', '#4a2e1f'];

function escHtml(s) {
  return String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function normPropJenis(raw) {
  const k = String(raw || '').trim().toLowerCase();
  const alias = {
    laptop: 'meja',
    komputer: 'meja',
    gedung: 'kantor',
    bangunan: 'kantor',
    bagan: 'grafik',
    chart: 'grafik',
    statistik: 'grafik',
    pesan: 'chat',
    obrolan: 'chat',
    percakapan: 'chat',
    jadwal: 'kalender',
    kertas: 'dokumen',
    surat: 'dokumen',
    jendela: 'aplikasi',
    web: 'aplikasi',
    sistem: 'aplikasi',
    badge: 'lencana',
    stempel: 'lencana',
  };
  const valid = new Set(['meja', 'dokumen', 'aplikasi', 'chat', 'grafik', 'kalender', 'kantor', 'lencana']);
  if (valid.has(k)) return k;
  if (alias[k]) return alias[k];
  return null;
}

function tebakProperti(adegan, idx) {
  const teks = `${adegan.judul || ''} ${adegan.subjudul || ''} ${adegan.narasi || ''}`.toLowerCase();
  if (/facebook|iklan|jualan|promosi|beranda/.test(teks)) {
    return [
      { jenis: 'aplikasi', judul: 'IKLAN FEED', tombol: 'LIHAT' },
      { jenis: 'grafik' },
    ];
  }
  if (/kantor|nintendo|game|retro|karyawan|meja/.test(teks)) {
    return [
      { jenis: 'kantor' },
      { jenis: 'meja' },
    ];
  }
  if (/whatsapp|pesan|chat|hubungkan|otomasi/.test(teks)) {
    return [
      { jenis: 'chat', teks: 'OTOMATIS!', arah: 'kiri' },
      { jenis: 'aplikasi', judul: 'AUTOMASI', tombol: 'JALAN' },
    ];
  }
  if (/skill|pasang|kode|codex|antigravity|claude|opus|sonnet/.test(teks)) {
    return [
      { jenis: 'aplikasi', judul: 'AI AGENT', tombol: 'AKTIF' },
      { jenis: 'meja' },
    ];
  }
  if (/kalender|jadwal|rutin|harian/.test(teks)) {
    return [
      { jenis: 'kalender' },
      { jenis: 'dokumen' },
    ];
  }
  if (/sistem|ringkas|cepat|praktis|modern/.test(teks)) {
    return [
      { jenis: 'grafik' },
      { jenis: 'dokumen' },
    ];
  }
  const cadangan = [
    [{ jenis: 'grafik' }, { jenis: 'meja' }],
    [{ jenis: 'kantor' }, { jenis: 'dokumen' }],
    [{ jenis: 'aplikasi', judul: 'SISTEM AI', tombol: 'MULAI' }, { jenis: 'chat', teks: 'SIAP!' }],
    [{ jenis: 'kalender' }, { jenis: 'grafik' }],
  ];
  return cadangan[idx % cadangan.length];
}

function normPropertiList(adegan, idx) {
  let list = [];
  if (Array.isArray(adegan.properti)) {
    list = adegan.properti;
  } else if (adegan.properti && typeof adegan.properti === 'object') {
    list = [adegan.properti];
  } else if (typeof adegan.properti === 'string' && adegan.properti.trim()) {
    list = [{ jenis: adegan.properti }];
  }
  const parsed = list
    .map(item => {
      if (typeof item === 'string') {
        const j = normPropJenis(item);
        return j ? { jenis: j } : null;
      }
      if (item && typeof item === 'object') {
        const j = normPropJenis(item.jenis || item.type || item.nama);
        if (!j) return null;
        return { ...item, jenis: j };
      }
      return null;
    })
    .filter(Boolean);
  if (!parsed.length) return tebakProperti(adegan, idx);
  if (parsed.length === 1) {
    const fallbackSecond = tebakProperti(adegan, idx).find(p => p.jenis !== parsed[0].jenis);
    if (fallbackSecond) parsed.push(fallbackSecond);
  }
  return parsed.slice(0, 2);
}

function normLogoList(raw, mulai, sampai) {
  let arr = [];
  if (Array.isArray(raw)) arr = raw;
  else if (typeof raw === 'string' && raw.trim()) arr = [raw];
  else if (raw && typeof raw === 'object' && raw.nama) arr = [raw];

  const dur = Math.max(1.2, sampai - mulai);
  return arr
    .map((item, i) => {
      const nama = typeof item === 'string' ? item : item && (item.nama || item.name);
      if (!nama || !String(nama).trim()) return null;
      const defaultMasuk = Number((mulai + Math.min(dur * 0.45, 0.45 + i * 0.9)).toFixed(2));
      const masuk = typeof item === 'object' && item.masuk !== undefined ? Number(item.masuk) : defaultMasuk;
      const skala = typeof item === 'object' && item.skala ? Number(item.skala) : undefined;
      return { nama: String(nama).trim(), masuk, skala };
    })
    .filter(Boolean);
}

function pilihPalet(raw, prevKey, idx) {
  const k = String(raw || '').trim().toLowerCase();
  if (PALET[k] && k !== prevKey) return k;
  for (let off = 0; off < PALET_URUT.length; off++) {
    const cand = PALET_URUT[(idx + off) % PALET_URUT.length];
    if (cand !== prevKey) return cand;
  }
  return PALET_URUT[idx % PALET_URUT.length];
}

function pilihLayout(raw, prevLayout, idx, hasLogo) {
  const k = String(raw || '').trim().toLowerCase();
  if (LAYOUT_URUT.includes(k) && k !== prevLayout) return k;
  if (hasLogo && prevLayout !== 'sorotan-logo' && idx % 3 === 1) return 'sorotan-logo';
  for (let off = 0; off < LAYOUT_URUT.length; off++) {
    const cand = LAYOUT_URUT[(idx + off) % LAYOUT_URUT.length];
    if (cand !== prevLayout) return cand;
  }
  return LAYOUT_URUT[idx % LAYOUT_URUT.length];
}

function resolveMasukanRel(cwd, outHtmlDirAbs, rawSrc) {
  if (!rawSrc) return null;
  let clean = String(rawSrc).trim();
  if (!clean) return null;
  if (/^https?:\/\//i.test(clean) || clean.startsWith('data:')) return clean;

  // Cek relatif terhadap outHtmlDirAbs dulu, lalu relatif terhadap cwd
  const candHtml = path.resolve(outHtmlDirAbs, clean);
  if (fs.existsSync(candHtml)) {
    return path.relative(outHtmlDirAbs, candHtml).split(path.sep).join('/');
  }
  const stripped = clean.replace(/^\.\.\//, '');
  const candCwd = path.resolve(cwd, stripped);
  if (fs.existsSync(candCwd)) {
    return path.relative(outHtmlDirAbs, candCwd).split(path.sep).join('/');
  }
  return null;
}

function normTokohList(adegan, layout, idx) {
  const raw = Array.isArray(adegan.tokoh)
    ? adegan.tokoh
    : adegan.tokoh && typeof adegan.tokoh === 'object'
      ? [adegan.tokoh]
      : [];
  const needTwo = layout === 'duo-kantor' || raw.length >= 2;
  const count = needTwo ? 2 : 1;
  const out = [];
  for (let i = 0; i < count; i++) {
    const src = raw[i] || {};
    const aksiRaw = String(src.aksi || adegan.aksi || (i === 0 ? 'lambai' : 'tunjuk')).toLowerCase();
    out.push({
      baju: src.baju || WARNA_BAJU[(idx + i * 2) % WARNA_BAJU.length],
      rambut: src.rambut || WARNA_RAMBUT[(idx + i) % WARNA_RAMBUT.length],
      kacamata: src.kacamata !== undefined ? Boolean(src.kacamata) : (idx + i) % 3 === 1,
      aksi: aksiRaw,
      ekspresi: src.ekspresi || adegan.ekspresi || 'senang',
      seed: idx * 3 + i,
      hadap: src.hadap !== undefined ? Number(src.hadap) : (layout === 'duo-kantor' ? (i === 0 ? 1 : -1) : (layout === 'hero-kiri' ? 1 : -1)),
    });
  }
  return out;
}

function tempatkanLogo(slots, logoCount, topBase, xStart = 90) {
  if (logoCount <= 0) return;
  if (logoCount === 1) {
    slots.logos.push({ left: xStart, top: topBase, skala: 1.15 });
    return;
  }
  if (logoCount === 2) {
    slots.logos.push({ left: 95, top: topBase, skala: 1.05 });
    slots.logos.push({ left: 560, top: topBase, skala: 1.05 });
    return;
  }
  // 3+ logo disusun horizontal rapi dalam satu baris agar tidak bertumpuk dengan properti
  for (let i = 0; i < logoCount; i++) {
    const col = i % 3;
    const row = Math.floor(i / 3);
    slots.logos.push({
      left: 55 + col * 330,
      top: topBase - 15 + row * 105,
      skala: 0.88,
    });
  }
}

function slotKoordinat(layout, propCount, logoCount, tokohCount) {
  // Semua elemen berada di area aman: judul y >= 175 (di bawah watermark kanan-atas),
  // elemen utama y <= 1450 (di atas kotak subtitle y=1520).
  const slots = {
    judulTop: 175,
    logos: [],
    props: [],
    tokohs: [],
  };
  const logoH = logoCount >= 3 ? 130 : logoCount > 0 ? 115 : 0;

  if (layout === 'hero-kanan') {
    tempatkanLogo(slots, logoCount, 440, 100);
    slots.props.push({ left: 70, top: 580 + Math.min(80, logoH * 0.6), skala: 1.0 });
    slots.props.push({ left: 85, top: 1030, skala: 0.78 });
    slots.tokohs.push({ left: 600, top: 960, skala: 1.08 });
  } else if (layout === 'hero-kiri') {
    tempatkanLogo(slots, logoCount, 440, 460);
    slots.tokohs.push({ left: 130, top: 960, skala: 1.08 });
    slots.props.push({ left: 485, top: 585 + Math.min(80, logoH * 0.6), skala: 0.98 });
    slots.props.push({ left: 540, top: 1030, skala: 0.76 });
  } else if (layout === 'duo-kantor') {
    slots.judulTop = 175;
    tempatkanLogo(slots, logoCount, 435, 410);
    slots.props.push({ left: 315, top: 585, skala: 0.94 });
    slots.props.push({ left: 375, top: 1045, skala: 0.72 });
    slots.tokohs.push({ left: 95, top: 980, skala: 0.95 });
    slots.tokohs.push({ left: 710, top: 980, skala: 0.95 });
  } else if (layout === 'sorotan-logo') {
    slots.judulTop = 175;
    if (logoCount === 1) {
      slots.logos.push({ left: 355, top: 455, skala: 1.4 });
    } else {
      tempatkanLogo(slots, logoCount, 450, 110);
    }
    slots.props.push({ left: 75, top: 700, skala: 0.95 });
    slots.props.push({ left: 100, top: 1070, skala: 0.74 });
    slots.tokohs.push({ left: 620, top: 960, skala: 1.08 });
  } else if (layout === 'perbandingan') {
    tempatkanLogo(slots, logoCount, 435, 110);
    const propTop = 580 + (logoCount >= 4 ? 95 : 0);
    slots.props.push({ left: 65, top: propTop, skala: 0.86 });
    slots.props.push({ left: 565, top: propTop, skala: 0.86 });
    slots.tokohs.push({ left: tokohCount > 1 ? 150 : 395, top: 990, skala: 1.02 });
    if (tokohCount > 1) slots.tokohs.push({ left: 660, top: 990, skala: 1.02 });
  } else {
    // panggung-tengah: properti bersebelahan rapi di tengah, tidak saling tumpang tindih
    tempatkanLogo(slots, logoCount, 435, 410);
    slots.props.push({ left: 65, top: 585, skala: 0.88 });
    slots.props.push({ left: 590, top: 615, skala: 0.86 });
    slots.tokohs.push({ left: 390, top: 1005, skala: 1.06 });
  }
  return slots;
}

function rakit(skripPath, outHtmlPath, outAudioCfgPath) {
  const cwd = process.cwd();
  const absSkrip = path.resolve(cwd, skripPath);
  if (!fs.existsSync(absSkrip)) {
    throw new Error(`Berkas skrip JSON tidak ditemukan: ${skripPath}`);
  }
  const cfg = JSON.parse(fs.readFileSync(absSkrip, 'utf8'));
  const rawAdegan = Array.isArray(cfg.adegan) ? cfg.adegan : [];
  if (rawAdegan.length < 4) {
    throw new Error(`Minimal harus ada 4 adegan di 'adegan' (sekarang: ${rawAdegan.length}).`);
  }

  const absHtml = path.resolve(cwd, outHtmlPath);
  const absHtmlDir = path.dirname(absHtml);
  const absAudioCfg = path.resolve(cwd, outAudioCfgPath);

  // Cek transkrip.json untuk menyelaraskan durasi total
  const transkripJsonCand = [
    path.join(absHtmlDir, 'transkrip.json'),
    path.resolve(cwd, 'video/transkrip.json'),
  ].find(p => fs.existsSync(p));
  let durasiTranskrip = 0;
  if (transkripJsonCand) {
    try {
      const tj = JSON.parse(fs.readFileSync(transkripJsonCand, 'utf8'));
      if (tj && typeof tj.durasi === 'number') durasiTranskrip = tj.durasi;
    } catch (_) {}
  }

  let totalDur = Number(cfg.durasi || 0);
  const lastRawEnd = Number(rawAdegan[rawAdegan.length - 1].sampai || 0);
  totalDur = Math.max(totalDur, durasiTranskrip, lastRawEnd);
  if (!totalDur || totalDur <= 0) {
    totalDur = rawAdegan.length * 7;
  }

  // Normalkan penutup
  const hasPenutup = Boolean(cfg.penutup && (cfg.penutup.domain || cfg.penutup.judul || cfg.penutup.aktif !== false));
  const penutupCfg = cfg.penutup || {};
  const penutupMulai = hasPenutup
    ? Number(penutupCfg.mulai !== undefined ? penutupCfg.mulai : Math.max(totalDur - 5.5, totalDur * 0.88))
    : totalDur;

  // Susun timeline adegan berurutan yang rapi tanpa celah atau tumpang tindih
  const adeganList = [];
  let prevPalet = '';
  let prevLayout = '';
  let prevEnd = 0;

  for (let i = 0; i < rawAdegan.length; i++) {
    const a = rawAdegan[i] || {};
    const mulai = i === 0 ? Math.max(0, Number(a.mulai ?? 0)) : prevEnd;
    let sampai;
    if (i === rawAdegan.length - 1) {
      sampai = hasPenutup ? Math.max(mulai + 1.5, penutupMulai) : totalDur;
    } else {
      const nextHint = a.sampai !== undefined ? Number(a.sampai) : mulai + (totalDur - mulai) / (rawAdegan.length - i);
      sampai = Math.max(mulai + 1.5, Math.min(hasPenutup ? penutupMulai - 1.5 : totalDur - 1.5, nextHint));
    }
    prevEnd = Number(sampai.toFixed(2));

    const paletKey = pilihPalet(a.palet, prevPalet, i);
    prevPalet = paletKey;

    const logos = normLogoList(a.logo, mulai, sampai);
    const layout = pilihLayout(a.layout, prevLayout, i, logos.length > 0);
    prevLayout = layout;

    const props = normPropertiList(a, i);
    const tokohs = normTokohList(a, layout, i);
    const efek = i === 0 ? 'potong' : (EFEK_TRANSISI.includes(String(a.transisi || '').toLowerCase()) ? String(a.transisi).toLowerCase() : EFEK_TRANSISI[i % EFEK_TRANSISI.length]);

    adeganList.push({
      idx: i,
      id: `p${i + 1}`,
      mulai: Number(mulai.toFixed(2)),
      sampai: Number(sampai.toFixed(2)),
      judul: String(a.judul || `Bagian ${i + 1}`),
      subjudul: a.subjudul ? String(a.subjudul) : '',
      paletKey,
      palet: PALET[paletKey],
      layout,
      efek,
      durasiTransisi: Number(a.durasi_transisi ?? 0.65),
      props,
      logos,
      tokohs,
      slots: slotKoordinat(layout, props.length, logos.length, tokohs.length),
    });
  }

  // Pastikan totalDur mencakup penutup
  totalDur = Number(Math.max(totalDur, hasPenutup ? Math.max(penutupMulai + 2.5, totalDur) : totalDur).toFixed(2));
  if (hasPenutup && adeganList.length) {
    adeganList[adeganList.length - 1].sampai = Number(Math.min(adeganList[adeganList.length - 1].sampai, penutupMulai).toFixed(2));
  }

  // Path skrip pendukung relatif terhadap outHtml
  const skillRootCand = path.resolve(cwd, 'skill');
  const scriptBase = fs.existsSync(skillRootCand)
    ? path.relative(absHtmlDir, skillRootCand).split(path.sep).join('/')
    : '../skill';

  const hasTranskripJs = fs.existsSync(path.join(absHtmlDir, 'transkrip.js'));
  const wmRel = resolveMasukanRel(
    cwd,
    absHtmlDir,
    (cfg.watermark && (cfg.watermark.src || cfg.watermark)) ||
      (fs.existsSync(path.resolve(cwd, 'masukan/logo-beevoralabs.jpg')) ? 'masukan/logo-beevoralabs.jpg' : '')
  );
  const penutupLogoRel = resolveMasukanRel(cwd, absHtmlDir, penutupCfg.logo || '') || wmRel;

  // Bangun HTML setiap panggung
  const stagesHtml = adeganList
    .map(ad => {
      const s = ad.slots;
      const logoDivs = ad.logos
        .map((lg, li) => {
          const sl = s.logos[li] || s.logos[0] || { left: 100, top: 470, skala: 1 };
          return `      <div class="abs" id="${ad.id}_lg${li}" style="left:${sl.left}px;top:${sl.top}px"></div>`;
        })
        .join('\n');
      const propDivs = ad.props
        .map((pr, pi) => {
          const sp = s.props[pi] || s.props[0];
          return `      <div class="abs" id="${ad.id}_pr${pi}" style="left:${sp.left}px;top:${sp.top}px"></div>`;
        })
        .join('\n');
      const tokohDivs = ad.tokohs
        .map((tk, ti) => {
          const st = s.tokohs[ti] || s.tokohs[0];
          return `      <div class="abs" id="${ad.id}_tk${ti}" style="left:${st.left}px;top:${st.top}px"></div>`;
        })
        .join('\n');

      const subHtml = ad.subjudul
        ? `<div class="subjudul" style="color:${ad.palet.aksen}">${escHtml(ad.subjudul)}</div>`
        : '';

      return `  <div class="panggung" id="${ad.id}">
    <div class="dunia" id="${ad.id}_dunia">
      <div class="abs" id="${ad.id}_bg"></div>
      <div class="kartu" id="${ad.id}_judul" style="left:80px;top:${s.judulTop}px;width:920px;padding:34px 40px">
        <div class="judul-teks" style="color:${ad.palet.teks}">${escHtml(ad.judul)}</div>
        ${subHtml}
      </div>
${logoDivs}
${propDivs}
${tokohDivs}
    </div>
  </div>`;
    })
    .join('\n\n');

  const penutupStageHtml = hasPenutup
    ? `\n  <div class="panggung" id="p_penutup">
    <div class="dunia" id="p_penutup_dunia">
      <div class="abs" id="p_penutup_bg"></div>
      <div class="kartu" id="p_penutup_kartu" style="left:90px;top:240px;width:900px;padding:44px;background:#fff6e0">
        <div class="judul-teks" style="color:#1b2a4a">${escHtml(penutupCfg.judul || 'Mulai Lebih Ringkas & Cepat')}</div>
        ${penutupCfg.subjudul ? `<div class="subjudul" style="color:#237c80">${escHtml(penutupCfg.subjudul)}</div>` : ''}
      </div>
      ${penutupLogoRel ? `<img id="p_penutup_logo" src="${escHtml(penutupLogoRel)}" style="position:absolute;left:410px;top:590px;width:260px;height:260px;object-fit:cover;border-radius:130px;border:8px solid #f4bc52;box-shadow:0 16px 36px rgba(0,0,0,0.35)">` : ''}
      <div class="kartu" id="p_penutup_domain" style="left:110px;top:910px;width:860px;padding:34px 40px;background:#f4bc52;color:#1b2a4a;font-size:62px;letter-spacing:0.5px">
        ${escHtml(penutupCfg.domain || 'beevoralabs.com')}
      </div>
      <div class="abs" id="p_penutup_tk" style="left:400px;top:1110px"></div>
    </div>
  </div>`
    : '';

  // Susun kode JS per panggung
  const sceneInitJs = adeganList
    .map(ad => {
      const pal = ad.palet;
      const lines = [
        `const ${ad.id}_bg = Properti.latar($('${ad.id}_bg'), ${JSON.stringify({
          langit: pal.langit,
          bukit: pal.bukit,
          awan: pal.awan,
          matahari: pal.matahari,
          ...(pal.partikel ? { partikel: pal.partikel } : {}),
        })});`,
      ];
      ad.logos.forEach((lg, li) => {
        const sl = ad.slots.logos[li] || ad.slots.logos[0] || { skala: 1 };
        const sk = lg.skala || sl.skala || 1;
        lines.push(`const ${ad.id}_lg${li} = Properti.logo(${JSON.stringify(lg.nama)}, $('${ad.id}_lg${li}'), { skala: ${sk} });`);
      });
      ad.props.forEach((pr, pi) => {
        const sp = ad.slots.props[pi] || ad.slots.props[0];
        const opts = { ...pr, skala: pr.skala || sp.skala || 1 };
        delete opts.jenis;
        lines.push(`const ${ad.id}_pr${pi} = Properti.buat(${JSON.stringify(pr.jenis)}, $('${ad.id}_pr${pi}'), ${JSON.stringify(opts)});`);
      });
      ad.tokohs.forEach((tk, ti) => {
        const st = ad.slots.tokohs[ti] || ad.slots.tokohs[0];
        lines.push(`const ${ad.id}_tk${ti} = Rig.buat($('${ad.id}_tk${ti}'), ${JSON.stringify({
          baju: tk.baju,
          rambut: tk.rambut,
          kacamata: tk.kacamata,
          skala: st.skala || 1,
          seed: tk.seed,
        })});`);
      });
      return lines.join('\n');
    })
    .join('\n\n');

  const penutupInitJs = hasPenutup
    ? `\nconst p_penutup_bg = Properti.latar($('p_penutup_bg'), { langit: ['#162447', '#243b6b'], bukit: ['#27496d', '#1f6f78', '#142850'], awan: false, matahari: false, partikel: '#f4bc52' });\nconst p_penutup_tk = Rig.buat($('p_penutup_tk'), { baju: '#f4bc52', rambut: '#1b2a4a', kacamata: true, skala: 0.92, seed: 99 });`
    : '';

  const rangkaiListJs = [
    ...adeganList.map((ad, i) => {
      const obj = { el: `__EL__${ad.id}`, sampai: ad.sampai };
      if (i > 0) {
        obj.efek = ad.efek;
        obj.durasi = ad.durasiTransisi;
        if (ad.efek === 'iris') obj.opsi = { x: 540, y: 840 };
      }
      return obj;
    }),
    ...(hasPenutup
      ? [{ el: '__EL__p_penutup', sampai: totalDur, efek: 'zoom', durasi: 0.7 }]
      : []),
  ];
  const rangkaiSerialized = JSON.stringify(rangkaiListJs, null, 2).replace(
    /"__EL__([a-z0-9_]+)"/gi,
    (_, id) => `$('${id}')`
  );

  const sceneSeekJs = adeganList
    .map(ad => {
      const lines = [];
      lines.push(`  if (t >= ${Math.max(0, ad.mulai - 1).toFixed(2)} && t <= ${(ad.sampai + 1).toFixed(2)}) {`);
      lines.push(`    ${ad.id}_bg.gerak(t);`);
      lines.push(`    const k_${ad.id} = seg(t, ${ad.mulai}, ${(ad.mulai + 0.65).toFixed(2)});`);
      lines.push(`    $('${ad.id}_judul').style.transform = \`translateY(\${((1 - back(k_${ad.id})) * -260).toFixed(1)}px)\`;`);
      lines.push(`    const zoom_${ad.id} = 1 + 0.06 * seg(t, ${ad.mulai}, ${ad.sampai});`);
      lines.push(`    $('${ad.id}_dunia').style.transform = \`scale(\${zoom_${ad.id}.toFixed(4)})\`;`);
      ad.logos.forEach((lg, li) => {
        lines.push(`    ${ad.id}_lg${li}.gerak(t, { masuk: seg(t, ${lg.masuk}, ${(lg.masuk + 0.55).toFixed(2)}) });`);
      });
      ad.props.forEach((_, pi) => {
        lines.push(`    ${ad.id}_pr${pi}.gerak(t, { progress: seg(t, ${ad.mulai}, ${(ad.mulai + 1.8).toFixed(2)}), masuk: k_${ad.id} });`);
      });
      ad.tokohs.forEach((tk, ti) => {
        const dur = Math.max(1.5, ad.sampai - ad.mulai);
        const mid = (ad.mulai + dur * 0.45).toFixed(2);
        const tWalk = (ad.mulai + Math.min(2.2, dur * 0.4)).toFixed(2);
        let poseExpr;
        if (tk.aksi === 'jalan') {
          poseExpr = `{ jalan: 1 - seg(t, ${ad.mulai}, ${tWalk}), x: (1 - ease(seg(t, ${ad.mulai}, ${tWalk}))) * ${ti % 2 === 0 ? -240 : 240}, tunjuk: seg(t, ${tWalk}, ${mid}), bicara: 1, hadap: ${tk.hadap}, ekspresi: ${JSON.stringify(tk.ekspresi)} }`;
        } else if (tk.aksi === 'lompat') {
          poseExpr = `{ lompat: { u: Math.abs(Math.sin((t - ${ad.mulai}) * 3.2)), tinggi: 48 }, lambai: 1, bicara: 1, hadap: ${tk.hadap}, ekspresi: ${JSON.stringify(tk.ekspresi)} }`;
        } else if (tk.aksi === 'tunjuk') {
          poseExpr = `{ tunjuk: seg(t, ${(ad.mulai + 0.4).toFixed(2)}, ${(ad.mulai + 0.9).toFixed(2)}), bicara: 1, hadap: ${tk.hadap}, ekspresi: ${JSON.stringify(tk.ekspresi)} }`;
        } else if (tk.aksi === 'lambai') {
          poseExpr = `{ lambai: 0.9, bicara: 1, hadap: ${tk.hadap}, ekspresi: ${JSON.stringify(tk.ekspresi)} }`;
        } else {
          poseExpr = `{ tunjuk: 0.45 + 0.45 * Math.sin(t * 2.1), lambai: seg(t, ${ad.mulai}, ${mid}) * 0.4, bicara: 1, hadap: ${tk.hadap}, ekspresi: ${JSON.stringify(tk.ekspresi)} }`;
        }
        lines.push(`    ${ad.id}_tk${ti}.pose(t, ${poseExpr});`);
      });
      lines.push('  }');
      return lines.join('\n');
    })
    .join('\n');

  const penutupSeekJs = hasPenutup
    ? `\n  if (t >= ${Math.max(0, penutupMulai - 1).toFixed(2)}) {\n    p_penutup_bg.gerak(t);\n    const kp = back(seg(t, ${penutupMulai.toFixed(2)}, ${(penutupMulai + 0.7).toFixed(2)}));\n    $('p_penutup_kartu').style.transform = \`scale(\${kp.toFixed(3)})\`;\n    $('p_penutup_domain').style.transform = \`scale(\${(kp * (1 + Math.sin(t * 4) * 0.025)).toFixed(3)})\`;\n    if ($('p_penutup_logo')) $('p_penutup_logo').style.transform = \`scale(\${kp.toFixed(3)}) rotate(\${(Math.sin(t * 2) * 3).toFixed(2)}deg)\`;\n    p_penutup_tk.pose(t, { lambai: 1, lompat: { u: Math.abs(Math.sin(t * 2.6)), tinggi: 28 }, bicara: 1, ekspresi: 'senang' });\n  }`
    : '';

  const html = `<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<title>${escHtml(cfg.judul || 'Video Papercut')}</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@500;700&display=swap');
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1920px;overflow:hidden;background:#1b2a4a}
#kamera{position:absolute;inset:0;overflow:hidden;font-family:'Fredoka',sans-serif}
.panggung{position:absolute;inset:0;overflow:hidden}
.dunia{position:absolute;inset:0;transform-origin:540px 840px}
.abs{position:absolute}
.kartu{position:absolute;background:#fff6e0;color:#1b2a4a;font-weight:700;border-radius:28px;
  filter:drop-shadow(0 12px 0 rgba(0,0,0,.22));text-align:center}
.judul-teks{font-size:56px;line-height:1.18}
.subjudul{margin-top:10px;font-size:34px;line-height:1.2;font-weight:600}
</style>
</head>
<body>
<div id="kamera">
${stagesHtml}${penutupStageHtml}
</div>
${hasTranskripJs ? '<script src="transkrip.js"></script>\n' : ''}<script src="${scriptBase}/suara-subtitle/subtitle.js"></script>
<script src="${scriptBase}/video-kartun/rig.js"></script>
<script src="${scriptBase}/video-kartun/properti.js"></script>
<script src="${scriptBase}/peralihan-kreatif/peralihan.js"></script>
<script>
window.TOTAL = ${totalDur};
const $ = id => document.getElementById(id);
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ease = x => 1 - Math.pow(1 - clamp(x), 3);
const back = x => { x = clamp(x); const c = 1.9; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
const seg = (t, a, b) => clamp((t - a) / Math.max(0.01, b - a));

${sceneInitJs}${penutupInitJs}

${wmRel ? `const wm = Properti.watermark($('kamera'), ${JSON.stringify(wmRel)}, { posisi: ${(cfg.watermark && cfg.watermark.posisi) ? JSON.stringify(cfg.watermark.posisi) : "'kanan-atas'"}, opasitas: ${(cfg.watermark && cfg.watermark.opasitas) ? Number(cfg.watermark.opasitas) : 0.78}, ukuran: 108, bulat: true });` : 'const wm = null;'}
const bingkai = Properti.bingkai($('kamera'), ${JSON.stringify(cfg.bingkai || 'papercut')});
const sub = window.TRANSKRIP && window.Subtitle ? Subtitle.buat($('kamera'), window.TRANSKRIP.kata, { y: 1520, maksKata: 5 }) : null;

const RANGKAIAN = ${rangkaiSerialized};

function seek(t) {
  Peralihan.rangkai(t, RANGKAIAN);
${sceneSeekJs}${penutupSeekJs}
  if (wm && wm.gerak) wm.gerak(t);
  bingkai.gerak(t);
  if (sub) sub.tampil(t);
}
window.seek = seek;
seek(0);
</script>
</body>
</html>
`;

  fs.mkdirSync(absHtmlDir, { recursive: true });
  fs.writeFileSync(absHtml, html, 'utf8');

  // Susun video/audio-cfg.json lengkap dengan SFX di setiap transisi, logo, dan cue eksplisit
  const sfxRaw = [{ t: 0.15, jenis: 'pop', volume: 0.42 }];
  for (let i = 1; i < adeganList.length; i++) {
    const tTrans = Math.max(0.2, Number((adeganList[i].mulai - 0.35).toFixed(2)));
    const jenisTrans = ['sobek', 'lipat', 'sapuan'].includes(adeganList[i].efek) ? 'kertas' : 'whoosh';
    sfxRaw.push({ t: tTrans, jenis: jenisTrans, volume: 0.45 });
  }
  adeganList.forEach(ad => {
    ad.logos.forEach(lg => {
      sfxRaw.push({ t: Number(lg.masuk.toFixed(2)), jenis: 'pop', volume: 0.42 });
    });
  });
  const sfxTambahan = Array.isArray(cfg.sfx) ? cfg.sfx : (cfg.audio && Array.isArray(cfg.audio.sfx) ? cfg.audio.sfx : []);
  sfxTambahan.forEach(item => {
    if (!item || typeof item !== 'object') return;
    const tCue = Number(item.t !== undefined ? item.t : item.detik);
    if (!Number.isFinite(tCue)) return;
    sfxRaw.push({
      t: Number(Math.max(0.05, tCue).toFixed(2)),
      jenis: String(item.jenis || 'pop').toLowerCase(),
      volume: Number(item.volume || 0.44),
    });
  });
  if (hasPenutup) {
    sfxRaw.push({ t: Number(Math.max(0.5, penutupMulai - 0.1).toFixed(2)), jenis: 'ding', volume: 0.5 });
  }

  sfxRaw.sort((a, b) => a.t - b.t);
  const sfxClean = [];
  for (const cue of sfxRaw) {
    if (!sfxClean.length || cue.t - sfxClean[sfxClean.length - 1].t >= 0.22) {
      sfxClean.push(cue);
    }
  }

  const narasiCand =
    (cfg.audio && cfg.audio.narasi) ||
    cfg.narasi ||
    (fs.existsSync(path.resolve(cwd, 'masukan/narasi.mp3')) ? 'masukan/narasi.mp3' : null);

  const audioCfg = {
    ...(narasiCand ? { narasi: narasiCand } : {}),
    keluaran: (cfg.audio && cfg.audio.keluaran) || 'video/audio-mix.m4a',
    ...(transkripJsonCand ? { transkrip: path.relative(cwd, transkripJsonCand).split(path.sep).join('/') } : {}),
    backsound: (cfg.audio && cfg.audio.backsound) || cfg.backsound || 'ceria',
    volume_backsound: Number((cfg.audio && cfg.audio.volume_backsound) ?? 0.14),
    durasi: totalDur,
    sfx: sfxClean,
  };

  fs.mkdirSync(path.dirname(absAudioCfg), { recursive: true });
  fs.writeFileSync(absAudioCfg, JSON.stringify(audioCfg, null, 2), 'utf8');

  const jumlahLogo = adeganList.reduce((acc, ad) => acc + ad.logos.length, 0);
  const jumlahProp = adeganList.reduce((acc, ad) => acc + ad.props.length, 0);
  console.log(
    `Rakit selesai: ${path.relative(cwd, absHtml)} (${adeganList.length} adegan${hasPenutup ? ' + penutup' : ''}, ` +
    `durasi ${totalDur} detik, ${jumlahLogo} logo, ${jumlahProp} properti, ` +
    `watermark=${wmRel || 'tidak ada'}) & ${path.relative(cwd, absAudioCfg)} (sfx=${sfxClean.length})`
  );
  return { absHtml, absAudioCfg, adeganCount: adeganList.length, sfxCount: sfxClean.length };
}

if (require.main === module) {
  const args = process.argv.slice(2);
  if (!args[0]) {
    console.error('Cara pakai: node skill/video-kartun/rakit.js <skrip.json> [video/index.html] [video/audio-cfg.json]');
    process.exit(1);
  }
  try {
    rakit(args[0], args[1] || 'video/index.html', args[2] || 'video/audio-cfg.json');
  } catch (err) {
    console.error('GAGAL RAKIT:', err && err.message ? err.message : err);
    process.exit(1);
  }
}

module.exports = { rakit };
