() => {
  const LIMIT = 80;
  const clean = (value, max = 120) => (value || "").replace(/\s+/g, " ").trim().slice(0, max);
  const visible = (el) => {
    const style = getComputedStyle(el);
    return el.getClientRects().length > 0 && style.visibility !== "hidden" && style.display !== "none";
  };
  const unique = (selector) => {
    try {
      return document.querySelectorAll(selector).length === 1;
    } catch {
      return false;
    }
  };
  const stableId = (el) => el.id && !/\d{4,}|:|^(react|ember|ng-|mui-|radix)/i.test(el.id) && unique(`#${CSS.escape(el.id)}`);
  const selectorOf = (el) => {
    if (stableId(el)) return `#${CSS.escape(el.id)}`;
    const tag = el.tagName.toLowerCase();
    for (const attr of ["data-testid", "data-test", "name", "aria-label"]) {
      const value = el.getAttribute(attr);
      if (!value) continue;
      const selector = `${tag}[${attr}="${CSS.escape(value)}"]`;
      if (unique(selector)) return selector;
    }
    const parts = [];
    for (let node = el; node && node !== document.body && parts.length < 10; node = node.parentElement) {
      if (stableId(node)) {
        parts.unshift(`#${CSS.escape(node.id)}`);
        return parts.join(" > ");
      }
      let index = 1;
      for (let sib = node.previousElementSibling; sib; sib = sib.previousElementSibling) {
        if (sib.tagName === node.tagName) index += 1;
      }
      parts.unshift(`${node.tagName.toLowerCase()}:nth-of-type(${index})`);
    }
    return ["body", ...parts].join(" > ");
  };
  const textWithoutControls = (node) => {
    const copy = node.cloneNode(true);
    copy.querySelectorAll("input, select, textarea").forEach((child) => child.remove());
    return clean(copy.textContent);
  };
  const roleOf = (el) => {
    const explicit = el.getAttribute("role");
    if (explicit) return explicit;
    const tag = el.tagName.toLowerCase();
    if (tag === "a") return "link";
    if (tag === "button" || tag === "summary") return "button";
    if (tag === "select") return "combobox";
    if (tag === "textarea") return "textbox";
    if (tag === "input") {
      const type = (el.getAttribute("type") || "").toLowerCase();
      if (["button", "submit", "reset", "image"].includes(type)) return "button";
      if (type === "checkbox" || type === "radio") return type;
      return "textbox";
    }
    return tag;
  };
  // Tombol berisi ikon saja: kelas ikon (mis. fa-trash) atau rujukan simbol ikut jadi petunjuk
  const ICON = /trash|delete|remove|bin|edit|pencil|plus|add|eye|view|download|print|search|close|save|check|cancel|refresh|copy|detail|info/i;
  const iconHint = (el) => {
    const found = new Set();
    for (const node of [el, ...el.querySelectorAll("i, svg, span, use")].slice(0, 8)) {
      const cls = typeof node.className === "string" ? node.className : node.className?.baseVal || "";
      for (const token of cls.split(/\s+/)) if (ICON.test(token)) found.add(token);
      const href = node.getAttribute("href") || node.getAttribute("xlink:href") || "";
      if (href.startsWith("#") && ICON.test(href)) found.add(href.slice(1));
    }
    return [...found].slice(0, 3).join(" ");
  };
  const nameOf = (el, role) => {
    const aria = clean(el.getAttribute("aria-label"));
    if (aria) return aria;
    const by = (el.getAttribute("aria-labelledby") || "")
      .split(/\s+/)
      .map((id) => document.getElementById(id)?.textContent || "")
      .join(" ");
    if (clean(by)) return clean(by);
    if (el.labels && el.labels.length && !["button", "link"].includes(role)) {
      const label = textWithoutControls(el.labels[0]);
      if (label) return label;
    }
    if (role === "button" || role === "link" || role === "tab" || role === "menuitem") {
      const text = clean(el.innerText) || clean(el.getAttribute("value")) || clean(el.querySelector("img")?.alt);
      if (text) return text;
    }
    const plain = clean(el.getAttribute("placeholder")) || clean(el.getAttribute("title")) || clean(el.getAttribute("name"));
    if (plain) return plain;
    const icon = ["button", "link", "menuitem"].includes(role) ? iconHint(el) : "";
    return icon ? `ikon ${icon}` : "";
  };
  const formOf = (el) => {
    const form = el.form || el.closest("form");
    if (!form) return null;
    let actionPath = "";
    let actionOrigin = location.origin;
    try {
      const action = new URL(el.getAttribute("formaction") || form.getAttribute("action") || location.href, location.href);
      actionPath = action.pathname;
      actionOrigin = action.origin;
    } catch {
      actionOrigin = "";
    }
    const method = (el.getAttribute("formmethod") || form.getAttribute("method") || "get").toLowerCase();
    // Hanya nama kolom, untuk mengenali formulir yang berubah
    const fields = [...form.querySelectorAll("input:not([type=hidden]), select, textarea")]
      .map((field) => field.getAttribute("name") || field.type)
      .sort()
      .slice(0, 40);
    return { method, action_origin: actionOrigin, action_path: actionPath, fields };
  };

  document.querySelectorAll("[data-mbuti-ref]").forEach((el) => el.removeAttribute("data-mbuti-ref"));
  // Semua tetap di tab yang sama
  document.querySelectorAll("a[target], form[target]").forEach((el) => el.removeAttribute("target"));

  let ref = 0;
  const describe = (el, forced) => {
    ref += 1;
    el.setAttribute("data-mbuti-ref", String(ref));
    const tag = el.tagName.toLowerCase();
    const role = forced || roleOf(el);
    const type = (el.getAttribute("type") || "").toLowerCase();
    const secret = el.getAttribute("data-mbuti-secret") || "";
    const info = { ref, tag, role, type, name: nameOf(el, role), selector: selectorOf(el), secret };
    info.autocomplete = (el.getAttribute("autocomplete") || "").toLowerCase();
    if ((role === "textbox" || role === "combobox") && type !== "password" && !secret) info.value = clean(el.value, 200);
    if (role === "checkbox" || role === "radio") info.checked = Boolean(el.checked);
    if (el.disabled) info.disabled = true;
    if (el.required || el.getAttribute("aria-required") === "true") info.required = true;
    // Galat yang ditandai formulir sendiri (validasi bawaan peramban atau aria-invalid)
    if (el.willValidate && el.validationMessage) info.problem = clean(el.validationMessage, 100);
    else if (el.getAttribute("aria-invalid") === "true") info.problem = "ditandai salah";
    if (tag === "select") info.options = [...el.options].slice(0, 30).map((o) => clean(o.text, 80));
    if (tag === "a") {
      info.href = (el.getAttribute("href") || "").split("?")[0].slice(0, 200);
      try {
        const target = new URL(el.href, location.href);
        if (/^https?:$/.test(target.protocol)) info.href_origin = target.origin;
      } catch {
        // Alamat tautan yang tidak terbaca dibiarkan; penjaga jaringan tetap memeriksa
      }
    }
    info.form = formOf(el);
    return info;
  };

  // Selama jendela dialog terbuka, yang di belakangnya tidak ditawarkan; daftar pilihan yang muncul
  // di atas dialog tetap ikut karena memang bisa ditekan
  const modal = [...document.querySelectorAll("[aria-modal=true], dialog:modal, .modal.show")].filter(visible).pop();
  const reachable = (el) => {
    if (!modal || modal.contains(el)) return true;
    const box = el.getBoundingClientRect();
    const hit = document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2);
    return Boolean(hit) && el.contains(hit);
  };

  const query =
    "a[href], button, input:not([type=hidden]), select, textarea, summary, [role=button], [role=link], [role=checkbox], [role=menuitem], [role=tab], [onclick]";
  const semantic = [...new Set(document.querySelectorAll(query))].filter((el) => visible(el) && reachable(el));
  // Tombol buatan dari div/span (mis. menu yang muncul saat kursor di atasnya): kursornya
  // berbentuk tangan, tulisannya pendek, dan tidak berada di dalam tombol atau tautan lain
  const opaque = (el) => {
    for (let node = el; node && node !== document.body; node = node.parentElement) {
      if (getComputedStyle(node).opacity === "0") return false;
    }
    return true;
  };
  const pointer = [...document.querySelectorAll("div, span, li, img, svg")].filter((el) => {
    if (el.closest(query) || !visible(el) || !reachable(el) || getComputedStyle(el).cursor !== "pointer") return false;
    const text = clean(el.innerText || el.getAttribute("aria-label") || el.getAttribute("alt"), 200);
    // Kotak berisi beberapa baris (mis. satu riwayat) juga bisa ditekan
    if (!text || text.length > 300) return false;
    // Hanya elemen terluar dengan tulisan itu
    const parent = el.parentElement;
    if (parent && clean(parent.innerText, 200) === text && getComputedStyle(parent).cursor === "pointer") return false;
    return opaque(el);
  });
  // Pembungkus beberapa tombol bukan tombol
  const buttons = pointer.filter((el) => !pointer.some((other) => other !== el && el.contains(other)));
  const elements = [...semantic.map((el) => [el]), ...buttons.map((el) => [el, "button"])]
    .slice(0, LIMIT)
    .map(([el, forced]) => describe(el, forced));
  const readables = [...document.querySelectorAll(
    "main, h1, h2, h3, table, dl, output, ul[id], ol[id], [role=main], [role=list], [role=table], [role=grid], [role=tabpanel], [role=status], [role=alert]"
  )]
    .filter((el) => visible(el) && reachable(el) && !el.hasAttribute("data-mbuti-ref"))
    .slice(0, 20)
    .map((el) => {
      ref += 1;
      el.setAttribute("data-mbuti-ref", String(ref));
      const tag = el.tagName.toLowerCase();
      return { ref, tag, role: el.getAttribute("role") || tag, name: clean(el.innerText, 80), selector: selectorOf(el) };
    });

  // reCAPTCHA v3 / tak terlihat hanya menilai di latar; badge-nya bukan teka-teki yang harus
  // dikerjakan. Tantangannya, bila muncul, berupa iframe "bframe" yang tetap terdeteksi.
  const passive = (el) =>
    !!el.closest(".grecaptcha-badge") ||
    el.getAttribute("data-size") === "invisible" ||
    (el.tagName === "IFRAME" && /[?&]size=invisible\b/.test(el.getAttribute("src") || ""));

  const captcha = [
    ...document.querySelectorAll(
      'iframe[src*="recaptcha"], iframe[src*="hcaptcha"], iframe[src*="challenges.cloudflare.com"], .g-recaptcha, .h-captcha, .cf-turnstile, [data-sitekey], input[name*="captcha" i], img[src*="captcha" i], [id*="captcha" i], [class*="captcha" i]'
    ),
  ]
    .filter((el) => !passive(el))
    .some(visible);

  return {
    url: location.origin + location.pathname,
    title: clean(document.title),
    text: (document.body?.innerText || "").replace(/\n{3,}/g, "\n\n").slice(0, 2500),
    elements,
    readables,
    captcha,
    password_visible: [...document.querySelectorAll("input[type=password]")].some(visible),
  };
}
