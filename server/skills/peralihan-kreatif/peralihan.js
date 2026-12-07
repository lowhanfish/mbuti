// Peralihan antar adegan untuk video-html. Fungsi murni dari q (0..1), cocok dengan window.seek(t).
//
//   <script src="../skill/peralihan-kreatif/peralihan.js"></script>
//   // Di dalam seek(t), cara utama untuk 2 atau lebih panggung (setinggi layar, position:absolute):
//   Peralihan.rangkai(t, [
//     { el: $('p1'), sampai: 6 },
//     { el: $('p2'), sampai: 12, efek: 'iris', durasi: 0.7, opsi: { x: 540, y: 960 } },
//     { el: $('p3'), sampai: 18, efek: 'sobek', durasi: 0.7 },
//   ]);
//
// Untuk satu pasangan saja boleh memakai Peralihan.pasang('iris', $('p1'), $('p2'), seg(t, 4.0, 4.7), { x: 540, y: 960 }).
// Jangan memanggil Peralihan.pasang berulang untuk banyak pasangan dalam satu seek(t) karena saling menimpa.
// Nama: potong, geser, dorong, whip, iris, sobek, blinds, sapuan, lipat, zoom, kilat.
// Ide peralihan naratif dari saas-motion-kit (MIT, tugrawork-creator); resep ditulis ulang.
const Peralihan = (() => {
  const W = 1080, H = 1920;
  const clamp = (x, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, x));
  const keluar = q => q * q;                       // ease-in: mempercepat saat pergi
  const masuk = q => 1 - Math.pow(1 - q, 3);       // ease-out: melambat saat tiba
  const sedang = q => (q < .5 ? 4 * q * q * q : 1 - Math.pow(-2 * q + 2, 3) / 2);
  const bersih = (...els) => els.forEach(e => { e.style.transform = ''; e.style.clipPath = ''; e.style.filter = ''; e.style.opacity = 1; e.style.transformOrigin = ''; });
  const tampak = (a, b, qa, qb) => { a.style.display = qa ? 'block' : 'none'; b.style.display = qb ? 'block' : 'none'; };
  const hamparan = (induk, nama, css) => {
    let e = induk.querySelector(`[data-peralihan="${nama}"]`);
    if (!e) { e = document.createElement('div'); e.dataset.peralihan = nama; e.style.cssText = 'position:absolute;pointer-events:none;' + css; induk.appendChild(e); }
    return e;
  };

  const efek = {
    // Potong langsung di tengah; jujur dan sering paling baik. Pakai di antara adegan yang bersambung
    potong(a, b, q) { tampak(a, b, q < .5, q >= .5); },
    // Geser 96 px dengan blur ringan: keluar cepat, masuk melambat (angka dari bang-motion)
    geser(a, b, q, o) {
      const d = o.jarak || 96, k = o.vertikal ? 'Y' : 'X';
      const qa = clamp(q / .4), qb = clamp((q - .4) / .6);
      tampak(a, b, q < .4, q >= .4);
      a.style.transform = `translate${k}(${-d * keluar(qa)}px)`; a.style.filter = `blur(${qa * 8}px)`;
      b.style.transform = `translate${k}(${d * Math.pow(1 - qb, 3)}px)`; b.style.filter = `blur(${(1 - qb) * 8}px)`;
    },
    // Dorong: adegan lama didorong keluar, baru masuk dari sisi sebaliknya
    dorong(a, b, q, o) {
      const k = sedang(q), dir = o.arah === 'kiri' ? -1 : 1;
      tampak(a, b, true, true);
      a.style.transform = `translateX(${-dir * W * k}px)`; b.style.transform = `translateX(${dir * W * (1 - k)}px)`;
    },
    // Whip pan: dorong sangat cepat dengan blur gerak; untuk dua hal yang terjadi bersamaan
    whip(a, b, q) {
      const k = sedang(q), kuat = Math.sin(q * Math.PI);
      tampak(a, b, true, true);
      a.style.transform = `translateX(${-W * 1.1 * k}px) skewX(${-8 * kuat}deg)`; b.style.transform = `translateX(${W * 1.1 * (1 - k)}px) skewX(${-8 * kuat}deg)`;
      a.style.filter = b.style.filter = `blur(${kuat * 18}px)`;
    },
    // Iris: adegan baru terbuka dari satu titik (x,y); titiknya menjelaskan apa yang menyebabkannya
    iris(a, b, q, o) {
      const r = Math.hypot(W, H) * .9 * sedang(q), x = o.x ?? W / 2, y = o.y ?? H / 2;
      tampak(a, b, true, q > 0);
      b.style.clipPath = `circle(${r}px at ${x}px ${y}px)`;
    },
    // Kertas dirobek: tepi bergerigi menyapu dari atas ke bawah dan membuka adegan baru
    sobek(a, b, q) {
      const y = (H + 160) * sedang(q) - 80, pts = ['0 0', `${W}px 0`];
      for (let i = 12; i >= 0; i--) pts.push(`${(W * i) / 12}px ${y + (i % 2 ? 36 : -36)}px`);
      tampak(a, b, true, q > 0);
      b.style.clipPath = `polygon(${pts.join(',')})`;
    },
    // Blinds: lajur-lajur vertikal membuka adegan baru bergantian (terasa tertata, cocok untuk daftar)
    blinds(a, b, q, o) {
      const n = o.jumlah || 6, w = W / n, k = sedang(q);
      let d = '';
      for (let i = 0; i < n; i++) { const lebar = w * clamp(k * 1.6 - (i / n) * .6); d += `M${i * w} 0h${lebar}v${H}h${-lebar}z `; }
      tampak(a, b, true, q > 0);
      b.style.clipPath = `path('${d}')`;
    },
    // Sapuan lembar kertas berwarna: tiga lembar menutup layar lalu membukanya; adegan ditukar di tengah
    sapuan(a, b, q, o) {
      const warna = o.warna || ['#ff7a59', '#ffd27a', '#59b0e8'], induk = a.parentElement;
      tampak(a, b, q < .5, q >= .5);
      warna.forEach((c, i) => {
        const e = hamparan(induk, 'sapuan' + i, `left:0;width:${W}px;top:${(H / warna.length) * i}px;height:${H / warna.length + 4}px;background:${c};filter:drop-shadow(0 14px 0 rgba(0,0,0,.2));z-index:50`);
        const mulai = i * .06, k = clamp((q - mulai) / (1 - mulai - .12));
        const geser = k <= 0 ? -1 : k < .5 ? -1 + masuk(k / .5) : k < 1 ? 0 + keluar((k - .5) / .5) : 1;
        e.style.transform = `translateX(${(i % 2 ? -1 : 1) * -geser * W * 1.05}px)`;
        e.style.display = 'block';
      });
    },
    // Lipat: adegan lama dilipat ke atas seperti halaman, memperlihatkan yang baru di bawahnya
    lipat(a, b, q) {
      tampak(a, b, q < 1, true);
      a.style.transformOrigin = '50% 0'; a.style.transform = `perspective(2000px) rotateX(${-95 * sedang(q)}deg)`;
      a.style.filter = `brightness(${1 - q * .4})`; a.style.zIndex = 5; b.style.zIndex = 1;
    },
    // Zoom menembus: adegan lama membesar menembus layar, adegan baru mengecil dari besar ke ukuran biasa
    zoom(a, b, q) {
      const qa = clamp(q / .5), qb = clamp((q - .5) / .5);
      tampak(a, b, q < .5, q >= .5);
      a.style.transform = `scale(${1 + 1.4 * keluar(qa)})`; a.style.filter = `blur(${qa * 10}px)`; a.style.opacity = 1 - qa * .6;
      b.style.transform = `scale(${1.5 - .5 * masuk(qb)})`; b.style.filter = `blur(${(1 - qb) * 10}px)`;
    },
    // Kilat: potong dengan kilatan putih singkat dan tahan sepersekian detik; untuk kejutan atau penekanan
    kilat(a, b, q) {
      const induk = a.parentElement, e = hamparan(induk, 'kilat', `inset:0;background:#fff;z-index:60`);
      tampak(a, b, q < .5, q >= .5);
      e.style.display = 'block'; e.style.opacity = Math.max(0, 1 - Math.abs(q - .5) * 4);
    },
  };

  function pasang(nama, a, b, q, o = {}) {
    q = clamp(q);
    bersih(a, b);
    // Murni: lembar bantu efek lain disembunyikan dulu, lalu efek yang berjalan menampilkan miliknya
    a.parentElement.querySelectorAll('[data-peralihan]').forEach(e => { e.style.display = 'none'; });
    a.style.zIndex = ''; b.style.zIndex = '';
    if (q <= 0) return tampak(a, b, true, false);
    if (q >= 1) return tampak(a, b, false, true);
    (efek[nama] || efek.potong)(a, b, q, o);
  }

  function rangkai(t, daftar) {
    const items = (daftar || []).map(d => d && ({
      el: d.el || d.panggung || d.adegan || d.elemen,
      sampai: d.sampai ?? d.selesai ?? d.akhir ?? d.end,
      efek: d.efek,
      durasi: d.durasi,
      opsi: d.opsi,
    })).filter(d => d && d.el && d.sampai !== undefined);
    if (!items.length) {
      if (daftar && daftar.length) console.error('Peralihan.rangkai: elemen panggung tidak ditemukan, pakai { el, sampai, efek }');
      return;
    }
    const induk = items[0].el.parentElement;
    if (induk) induk.querySelectorAll('[data-peralihan]').forEach(e => { e.style.display = 'none'; });
    items.forEach(d => {
      bersih(d.el);
      d.el.style.zIndex = '';
      d.el.style.display = 'none';
    });
    for (let i = 1; i < items.length; i++) {
      const batas = items[i - 1].sampai;
      const dur = items[i].durasi ?? 0.7;
      const mulai = batas - dur;
      if (dur > 0 && t >= mulai && t < batas) {
        const q = clamp((t - mulai) / dur);
        (efek[items[i].efek] || efek.potong)(items[i - 1].el, items[i].el, q, items[i].opsi || {});
        return;
      }
    }
    const aktif = items.find(d => t < d.sampai) || items[items.length - 1];
    aktif.el.style.display = 'block';
    aktif.el.style.opacity = '1';
  }

  return { pasang, rangkai, nama: Object.keys(efek) };
})();
if (typeof window !== 'undefined') window.Peralihan = Peralihan;
