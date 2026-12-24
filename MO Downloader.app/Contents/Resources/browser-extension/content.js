// MO Downloader — floating "download" button over videos (quality menu) and images (one click) on any page.
(() => {
  if (window.__moDownloader) return;
  window.__moDownloader = true;
  // never on MO Downloader's own page
  if (/^(127\.0\.0\.1|localhost)$/.test(location.hostname) && +location.port >= 8765 && +location.port <= 8774) return;

  const ext = globalThis.browser ?? chrome;
  const MIN_W = 220, MIN_H = 120, IMG_MIN = 180;
  let opt = { videoButton: true, imageButton: true, sniff: true, manualOnly: false };
  try {
    ext.storage.local.get(opt).then((o) => (opt = o));
    ext.storage.onChanged.addListener((ch) => { for (const k in ch) if (k in opt) opt[k] = ch[k].newValue;
      if (ch.sniff || ch.manualOnly) { reported.clear(); scanMedia(); } });
  } catch (e) {}
  const OPTIONS = [
    ["best", "⚡ أفضل جودة"],
    ["1080", "1080p"],
    ["720", "720p"],
    ["audio", "🎵 صوت MP3"],
    ["choose", "اختيار الجودة…"],
  ];

  const host = document.createElement("mo-downloader-ui");
  host.style.cssText = "all:initial;position:fixed;inset:0 auto auto 0;z-index:2147483647;pointer-events:none";
  const root = host.attachShadow({ mode: "closed" });
  // the MO Downloader logo is the download button (no word on it); its name shows on hover
  const LOGO = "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";
  root.innerHTML = `
  <style>
    *{box-sizing:border-box;font-family:"Segoe UI",Tahoma,"Noto Sans Arabic",system-ui,sans-serif}
    .btn{position:fixed;display:none;align-items:center;justify-content:center;pointer-events:auto;cursor:pointer;
      width:40px;height:40px;padding:0;border-radius:11px;background:none;border:2px solid rgba(255,255,255,.85);
      box-shadow:0 4px 14px rgba(0,0,0,.45);transition:transform .12s,box-shadow .12s}
    .btn:hover{transform:scale(1.1);box-shadow:0 6px 18px rgba(0,0,0,.55)}
    .btn img{width:100%;height:100%;border-radius:9px;display:block;pointer-events:none}
    .menu{position:fixed;display:none;pointer-events:auto;direction:rtl;background:#fffdf8;color:#1d1b16;
      border:1px solid #e3ddcf;border-radius:12px;box-shadow:0 10px 30px rgba(0,0,0,.3);padding:6px;min-width:170px}
    .menu button{display:block;width:100%;text-align:right;background:none;border:0;border-radius:8px;
      padding:8px 10px;font-size:14px;color:inherit;cursor:pointer}
    .menu button:hover{background:#dcefe9;color:#0f6b5c}
    .menu .hd{font-size:12px;color:#6b665b;padding:4px 10px 6px;border-bottom:1px solid #e3ddcf;margin-bottom:4px}
    .toast{position:fixed;display:none;pointer-events:auto;direction:rtl;max-width:340px;
      background:#1d1b16;color:#fff;border-radius:12px;padding:10px 14px;font-size:14px;line-height:1.5;
      box-shadow:0 10px 30px rgba(0,0,0,.35)}
    .toast.ok{background:#0f6b5c} .toast.err{background:#9c2a22}
    @media (prefers-color-scheme: dark){
      .menu{background:#1d1b16;color:#ece7dc;border-color:#332f27}
      .menu .hd{color:#a39d8f;border-color:#332f27}
      .menu button:hover{background:#1d332d;color:#3fb59c}
    }
  </style>
  <div class="btn" role="button" aria-label="تنزيل بواسطة MO Downloader" title="تنزيل بواسطة MO Downloader">
    <img alt="MO Downloader">
  </div>
  <div class="menu"><div class="hd">MO Downloader</div></div>
  <div class="toast"></div>`;
  root.querySelector(".btn img").src = "data:image/png;base64," + LOGO;
  const btn = root.querySelector(".btn"), menu = root.querySelector(".menu"), toastEl = root.querySelector(".toast");
  for (const [id, label] of OPTIONS) {
    const b = document.createElement("button");
    b.textContent = label;
    b.addEventListener("click", (e) => { e.stopPropagation(); choose(id); });
    menu.append(b);
  }

  let attached = false;
  function attach() {
    const parent = document.fullscreenElement || document.webkitFullscreenElement || document.documentElement;
    if (host.parentNode !== parent) parent.appendChild(host);
    attached = true;
  }
  document.addEventListener("fullscreenchange", () => attached && attach());
  document.addEventListener("webkitfullscreenchange", () => attached && attach());

  let current = null, currentKind = "video", hideTimer = null, menuOpen = false;

  // Only elements on screen are candidates: an IntersectionObserver keeps that short list up to date, so a mouse
  // move checks a handful of elements instead of measuring every video and image of the page.
  const seen = new Map(); // element -> its latest on-screen rectangle (only while visible)
  const io = new IntersectionObserver((entries) => {
    for (const en of entries) {
      if (en.isIntersecting) seen.set(en.target, en.boundingClientRect);
      else seen.delete(en.target);
    }
  });
  const watched = new WeakSet();
  function watch(root) {
    const list = root.querySelectorAll ? root.querySelectorAll("video, img") : [];
    for (const el of [root, ...list]) {
      if ((el.tagName === "VIDEO" || el.tagName === "IMG") && !watched.has(el)) { watched.add(el); io.observe(el); }
    }
  }
  watch(document);
  let watchTimer = null, pending = [];
  new MutationObserver((muts) => {
    for (const m of muts) for (const n of m.addedNodes) if (n.nodeType === 1) pending.push(n);
    clearTimeout(watchTimer);
    watchTimer = setTimeout(() => { const p = pending; pending = []; p.forEach(watch); }, 300);
  }).observe(document.documentElement, { childList: true, subtree: true });

  function visibleVideos() {
    if (!opt.videoButton) return [];
    return [...seen.keys()].filter((v) => {
      if (v.tagName !== "VIDEO" || !v.isConnected) return false;
      const r = v.getBoundingClientRect();
      return r.width >= MIN_W && r.height >= MIN_H && getComputedStyle(v).visibility !== "hidden";
    });
  }
  function visibleImages() {
    if (!opt.imageButton) return [];
    return [...seen.keys()].filter((im) => {
      if (im.tagName !== "IMG" || !im.isConnected) return false;
      const r = im.getBoundingClientRect();
      return r.width >= IMG_MIN && r.height >= IMG_MIN * 0.7 && /^https?:/.test(im.currentSrc || im.src || "");
    });
  }

  function place() {
    if (!current) return;
    const r = current.getBoundingClientRect();
    const top = Math.max(8, r.top + 12), left = Math.max(8, r.left + 12);
    btn.style.top = top + "px";
    btn.style.left = left + "px";
    if (menuOpen) {
      menu.style.top = top + 46 + "px";
      menu.style.left = left + "px";
    }
  }

  function show(v, kind) {
    clearTimeout(hideTimer);
    if (!attached) attach();
    if (current !== v) { menuOpen = false; menu.style.display = "none"; }
    current = v;
    currentKind = kind;
    btn.title = kind === "image" ? "تنزيل الصورة بواسطة MO Downloader" : "تنزيل بواسطة MO Downloader";
    btn.setAttribute("aria-label", btn.title);
    btn.style.display = "flex";
    place();
  }

  function scheduleHide() {
    clearTimeout(hideTimer);
    hideTimer = setTimeout(() => {
      if (menuOpen) return;
      btn.style.display = "none";
      current = null;
    }, 900);
  }

  let last = 0;
  document.addEventListener("pointermove", (e) => {
    const now = performance.now();
    if (now - last < 120) return;
    last = now;
    const inside = (el) => {
      const r = el.getBoundingClientRect();
      return e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
    };
    const v = visibleVideos().find(inside);
    const im = v ? null : visibleImages().find(inside);
    if (v) show(v, "video");
    else if (im) show(im, "image");
    else if (current && !menuOpen) scheduleHide();
  }, { passive: true, capture: true });
  addEventListener("scroll", place, { passive: true, capture: true });
  addEventListener("resize", place, { passive: true });

  btn.addEventListener("pointerenter", () => clearTimeout(hideTimer));
  btn.addEventListener("click", (e) => {
    e.stopPropagation();
    e.preventDefault();
    if (currentKind === "image") { saveImage(current); return; }
    menuOpen = !menuOpen;
    menu.style.display = menuOpen ? "block" : "none";
    place();
  });
  menu.addEventListener("pointerenter", () => clearTimeout(hideTimer));
  document.addEventListener("pointerdown", (e) => {
    if (menuOpen && !e.composedPath().includes(host)) closeMenu();
  }, true);
  function closeMenu() {
    menuOpen = false;
    menu.style.display = "none";
    scheduleHide();
  }

  let toastTimer = null;
  function toast(text, kind, ms = 3500) {
    if (!attached) attach();
    toastEl.textContent = text;
    toastEl.className = "toast " + (kind || "");
    toastEl.style.display = "block";
    const r = current ? current.getBoundingClientRect() : { top: 16, left: 16 };
    toastEl.style.top = Math.max(8, r.top + 56) + "px";
    toastEl.style.left = Math.max(8, r.left + 12) + "px";
    clearTimeout(toastTimer);
    if (ms) toastTimer = setTimeout(() => (toastEl.style.display = "none"), ms);
  }

  function explain(err) {
    if (err === "NOT_RUNNING")
      return "MO Downloader غير مشغّل. افتحه من أيقونته ثم أعد المحاولة.";
    if (err === "STORE_YT") return "نسخة متجر Chrome لا تنزّل من يوتيوب (شرط المتجر). انسخ الرابط والصقه في برنامج MO Downloader مباشرة.";
    return "تعذّر الإرسال: " + err;
  }

  function send(msg) {
    return new Promise((resolve) => {
      try {
        ext.runtime.sendMessage(msg, (res) => resolve(res || { error: (ext.runtime.lastError || {}).message || "no response" }));
      } catch (e) {
        resolve({ error: "أعد تحميل الصفحة (تم تحديث الإضافة)." });
      }
    });
  }

  async function saveImage(img) {
    const url = img && (img.currentSrc || img.src);
    if (!url) return;
    toast("جارٍ إرسال الصورة إلى MO Downloader…", "", 0);
    const name = decodeURIComponent((url.split(/[?#]/)[0].split("/").pop() || "")).slice(0, 120);
    const res = await send({ type: "downloadFile", url, page: location.href, filename: /\.\w{2,5}$/.test(name) ? name : "" });
    if (res.error) toast(explain(res.error), "err", 6000);
    else toast("✓ أُضيفت الصورة إلى التنزيلات", "ok");
  }

  async function choose(id) {
    closeMenu();
    // Big sites (YouTube…) stream through blob: URLs -> send the page. On simple pages with several
    // videos, send the clicked video's own file so only that one is downloaded.
    const src = current && (current.currentSrc || current.src);
    const several = document.querySelectorAll("video").length > 1;
    const url = several && /^https?:/.test(src || "") ? src : location.href;
    const title = document.title;
    toast("جارٍ الإرسال إلى MO Downloader…", "", 0);
    const res = id === "choose" ? await send({ type: "openUI", url }) : await send({ type: "download", url, title, preset: id });
    if (res.error) toast(explain(res.error), "err", 6000);
    else toast(id === "choose" ? "فُتحت صفحة اختيار الجودة ✓" : "✓ أُضيف إلى قائمة التنزيل في MO Downloader", "ok");
  }

  // ---- report media this page points to: <video>/<source> files, og:video and JSON-LD links, embedded players
  // (iframes) and direct media links. Players that build their stream in code are caught on the network side.
  const reported = new Set();
  const absUrl = (u) => { try { return new URL(u, location.href).href; } catch (e) { return null; } };
  function kindOf(u) {
    const p = String(u).split(/[?#]/)[0].toLowerCase();
    if (/\.m3u8$/.test(p)) return "HLS";
    if (/\.mpd$/.test(p)) return "DASH";
    const m = p.match(/\.(mp4|webm|mkv|mov|m4v|mp3|m4a|ogg|flac|wav)$/);
    return m ? m[1].toUpperCase() : null;
  }
  function scanMedia() {
    if (!opt.sniff || opt.manualOnly) return; // switched off in the extension's settings
    const items = [];
    const add = (u, kind) => {
      u = u && absUrl(u);
      if (!u || !/^https?:/.test(u) || reported.has(u) || u === location.href) return;
      reported.add(u);
      items.push({ url: u, kind });
    };
    for (const m of document.querySelectorAll("video, audio"))
      for (const src of [m.currentSrc, m.src, ...[...m.querySelectorAll("source")].map((x) => x.src)])
        if (src && /^https?:/.test(src)) add(src, kindOf(src) || "VIDEO");
    for (const sel of ['meta[property="og:video"]', 'meta[property="og:video:url"]', 'meta[property="og:video:secure_url"]',
                       'meta[name="twitter:player:stream"]']) {
      const c = document.querySelector(sel);
      if (c && c.content) add(c.content, kindOf(c.content) || "VIDEO");
    }
    const walk = (o, d) => {
      if (!o || d > 6 || typeof o !== "object") return;
      if (Array.isArray(o)) return o.forEach((x) => walk(x, d + 1));
      if (typeof o.contentUrl === "string") add(o.contentUrl, kindOf(o.contentUrl) || "VIDEO");
      if (typeof o.embedUrl === "string") add(o.embedUrl, "EMBED");
      for (const k in o) if (o[k] && typeof o[k] === "object") walk(o[k], d + 1);
    };
    for (const sc of document.querySelectorAll('script[type="application/ld+json"]')) { try { walk(JSON.parse(sc.textContent), 0); } catch (e) {} }
    for (const f of document.querySelectorAll("iframe[src]")) {
      const r = f.getBoundingClientRect();
      if (r.width >= 240 && r.height >= 135) add(f.src, "EMBED");
    }
    for (const a of document.querySelectorAll("a[href]")) { const k = kindOf(a.getAttribute("href") || ""); if (k) add(a.href, k); }
    if (items.length) { try { ext.runtime.sendMessage({ type: "pageMedia", items: items.slice(0, 20), title: document.title }); } catch (e) {} }
  }
  setTimeout(scanMedia, 1500);
  let scanTimer = null;
  try {
    new MutationObserver(() => { clearTimeout(scanTimer); scanTimer = setTimeout(scanMedia, 2000); })
      .observe(document.documentElement, { childList: true, subtree: true });
  } catch (e) {}
  document.addEventListener("play", () => setTimeout(scanMedia, 800), true);

  ext.runtime.onMessage.addListener((msg) => {
    if (msg && msg.type === "toast" && window === window.top) {
      if (msg.error) toast(explain(msg.error), "err", 6000);
      else toast("✓ أُضيف إلى قائمة التنزيل في MO Downloader", "ok");
    }
  });
})();
