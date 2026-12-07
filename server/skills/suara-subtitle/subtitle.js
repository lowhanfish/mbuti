// Subtitle kata menyala berstempel waktu untuk video-html. Fungsi murni dari t.
//
//   <script src="transkrip.js"></script>
//   <script src="../skill/suara-subtitle/subtitle.js"></script>
//   const sub = Subtitle.buat($('kamera'), (window.TRANSKRIP || {}).kata || []);
//   // di dalam seek(t):
//   sub.tampil(t);
const Subtitle = (() => {
  function kelompokkan(daftarKata, maksKata, jedaMax) {
    const baris = [];
    let cur = [];
    for (const item of daftarKata || []) {
      if (!item || !item.kata) continue;
      const prev = cur[cur.length - 1];
      const jeda = prev ? item.mulai - prev.selesai : 0;
      if (cur.length >= maksKata || (prev && jeda > jedaMax)) {
        baris.push(cur);
        cur = [];
      }
      cur.push(item);
    }
    if (cur.length) baris.push(cur);
    return baris.map((grup, idx) => ({
      kata: grup,
      mulai: grup[0].mulai,
      selesai: Math.max(grup[grup.length - 1].selesai, idx + 1 < baris.length ? Math.min(baris[idx + 1][0].mulai, grup[grup.length - 1].selesai + 0.35) : grup[grup.length - 1].selesai + 0.4),
    }));
  }

  function buat(induk, daftarKata, opsi = {}) {
    const c = Object.assign({
      y: 1520,
      maksKata: 5,
      jedaMax: 0.7,
      ukuran: 46,
      warnaTeks: '#ffffff',
      warnaAktif: '#ffd23f',
      warnaLatar: 'rgba(18, 28, 56, 0.90)',
      hurufBesar: true,
      zIndex: 80,
    }, opsi);

    const wrap = document.createElement('div');
    wrap.style.cssText =
      `position:absolute;left:60px;right:60px;top:${c.y}px;display:none;justify-content:center;` +
      `pointer-events:none;z-index:${c.zIndex};text-align:center`;

    const kotak = document.createElement('div');
    kotak.style.cssText =
      `display:inline-flex;flex-wrap:wrap;justify-content:center;gap:8px 14px;` +
      `padding:18px 30px;border-radius:24px;background:${c.warnaLatar};` +
      `box-shadow:0 10px 0 rgba(0,0,0,.22);font-size:${c.ukuran}px;font-weight:700;line-height:1.25`;
    wrap.appendChild(kotak);
    induk.appendChild(wrap);

    const grup = kelompokkan(daftarKata, c.maksKata, c.jedaMax);
    let lastIdx = -2;
    let spans = [];

    function tampil(t) {
      let idx = -1;
      for (let i = 0; i < grup.length; i++) {
        if (t >= grup[i].mulai && t <= grup[i].selesai) {
          idx = i;
          break;
        }
      }
      if (idx < 0) {
        wrap.style.display = 'none';
        lastIdx = -1;
        return;
      }
      wrap.style.display = 'flex';
      if (idx !== lastIdx) {
        lastIdx = idx;
        kotak.innerHTML = '';
        spans = grup[idx].kata.map(w => {
          const sp = document.createElement('span');
          sp.textContent = c.hurufBesar ? w.kata.toUpperCase() : w.kata;
          sp.style.cssText = `display:inline-block;color:${c.warnaTeks};transform-origin:center`;
          kotak.appendChild(sp);
          return { el: sp, w };
        });
      }
      for (const s of spans) {
        const aktif = t >= s.w.mulai && t <= s.w.selesai;
        const lewat = t > s.w.selesai;
        s.el.style.color = aktif ? c.warnaAktif : (lewat ? c.warnaTeks : 'rgba(255,255,255,0.78)');
        s.el.style.transform = aktif ? 'scale(1.08)' : 'scale(1)';
      }
    }

    return { el: wrap, tampil };
  }

  return { buat };
})();
if (typeof window !== 'undefined') window.Subtitle = Subtitle;
