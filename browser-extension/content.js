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
  root.innerHTML = `
  <style>
    *{box-sizing:border-box;font-family:"Segoe UI",Tahoma,"Noto Sans Arabic",system-ui,sans-serif}
    .btn{position:fixed;display:none;align-items:center;justify-content:center;pointer-events:auto;cursor:pointer;
      width:40px;height:40px;padding:0;border-radius:11px;background:none;border:2px solid rgba(255,255,255,.85);
      box-shadow:0 4px 14px rgba(0,0,0,.45);transition:transform .12s,box-shadow .12s}
    /* faint until the mouse is on it (or its menu is open), so that it does not cover the video */
    .btn{opacity:.4;transition:opacity .15s,transform .12s}
    .btn:hover,.btn.on{opacity:1}
    @media (hover:none){.btn{opacity:.8}}
    .btn:hover{transform:scale(1.1);box-shadow:0 6px 18px rgba(0,0,0,.55)}
    /* the logo moves only to tell something: the ribbon unfolds when it opens (.open), the letter fills with the
       downloads' progress (.part, or .wait without a known size), the ribbon turns into a check mark at the end (.done) */
    .lg{display:inline-block;flex:none;background:linear-gradient(#1F8A71,#0C4638);border-radius:22%}
    .lg svg{display:block;width:100%;height:100%}
    .lg-dim{opacity:0;transition:opacity .4s}
    .lg-on{clip-path:inset(0 0 0 0);transition:clip-path .8s linear}
    .lg.part .lg-dim,.lg.wait .lg-dim{opacity:.26}
    .lg.wait .lg-on{animation:lg-wait 2.4s ease-in-out infinite}
    .lg-l{transform-origin:0 372px;transition:opacity .35s,transform .35s}
    .lg-v{transform-origin:283px 249px;transition:transform .5s cubic-bezier(.3,1.5,.5,1)}
    .lg-a{clip-path:inset(0 0 0 0);transition:clip-path .4s}
    .lg.done .lg-l{opacity:0;transform:scaleY(.6)}
    .lg.done .lg-v{transform:translate(-27px,7px) scale(1.16)}
    .lg.done .lg-a{clip-path:inset(38.8% 0 0 0)}
    @keyframes lg-wait{0%{clip-path:inset(100% 0 0 0)}70%,100%{clip-path:inset(0 0 0 0)}}
    @media (prefers-reduced-motion: reduce){.lg *{transition:none!important;animation:none!important}}
    .btn .lg{width:100%;height:100%;border-radius:9px;pointer-events:none}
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
    <span class="lg"><svg viewBox="0 0 512 512" aria-hidden="true"><path class="lg-dim" d="M108 146H196L256 226L316 146H404V372H332V249L256 352L180 249V372H108Z" fill="#fff"/><g class="lg-on"><path class="lg-l" d="M108 146H180V372H108Z" fill="#fff"/><path class="lg-l lg-l2" d="M332 146H404V372H332Z" fill="#fff"/><g class="lg-v"><path class="lg-a" d="M108 146H196L256 226V352Z" fill="#FFD067"/><path class="lg-b" d="M404 146H316L256 226V352Z" fill="#F2A71B"/></g></g></svg></span>
  </div>
  <div class="menu"><div class="hd">MO Downloader</div></div>
  <div class="toast"></div>`;
  const btn = root.querySelector(".btn"), menu = root.querySelector(".menu"), toastEl = root.querySelector(".toast");
  for (const [id, label] of OPTIONS) {
    const b = document.createElement("button");
    b.textContent = label;
    b.addEventListener("click", (e) => { e.stopPropagation(); choose(id); });
    menu.append(b);
  }

  // The logo's letter fills with the progress: 0–100, -1 = running without a known size, null = nothing runs.
  // finished = a download has just been completed: the ribbon shows a check mark for a moment.
  function logoState(el, p, finished) {
    const known = p != null && p >= 0;
    el.classList.toggle("part", known);
    el.classList.toggle("wait", p === -1);
    el.querySelector(".lg-on").style.clipPath = known ? `inset(${(100 - Math.min(100, p)).toFixed(1)}% 0 0 0)` : "";
    if (p != null) el.classList.remove("done");
    else if (finished) {
      el.classList.add("done");
      clearTimeout(el.lgTimer);
      el.lgTimer = setTimeout(() => el.classList.remove("done"), 2600);
    }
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
    if (current !== v) { menuOpen = false; btn.classList.remove("on"); menu.style.display = "none"; keepUntil = 0; btn.querySelector(".lg").classList.remove("done"); }
    current = v;
    currentKind = kind;
    btn.title = kind === "image" ? "تنزيل الصورة بواسطة MO Downloader" : "تنزيل بواسطة MO Downloader";
    btn.setAttribute("aria-label", btn.title);
    btn.style.display = "flex";
    place();
    paintLogo();
  }

  // After a click on the button, its logo fills with that download's progress (only on the video it was for).
  const sent = new WeakMap(); // video or image -> the progress of its download
  function paintLogo(finished) {
    logoState(btn.querySelector(".lg"), (current && sent.get(current)) ?? null, finished);
  }
  async function follow(el, kind, id) {
    if (!el || !id) return;
    const peek = (ms) => { // show the button for a moment, unless another video or its menu is in use
      if (!el.isConnected || menuOpen || (current && current !== el)) return false;
      show(el, kind);
      keepUntil = Date.now() + ms;
      scheduleHide();
      return true;
    };
    sent.set(el, -1);
    peek(5000);
    let status = "", misses = 0;
    while (misses < 4 && el.isConnected) {
      const r = await send({ type: "jobs", id });
      const j = (r.jobs || [])[0];
      if (!j) misses++;
      else {
        misses = 0;
        status = j.status;
        if (["done", "error", "cancelled"].includes(status)) break;
        if (["starting", "downloading", "processing"].includes(status)) sent.set(el, j.percent ?? -1);
        else sent.delete(el); // waiting in the queue, or paused
        if (current === el) paintLogo();
      }
      await new Promise((ok) => setTimeout(ok, current === el ? 1000 : 3000));
    }
    sent.delete(el);
    if (status === "done" ? peek(3200) : current === el) paintLogo(status === "done");
  }

  let keepUntil = 0; // moving the mouse away does not hide the button before this time
  function scheduleHide() {
    clearTimeout(hideTimer);
    hideTimer = setTimeout(() => {
      if (menuOpen) return;
      btn.style.display = "none";
      current = null;
    }, Math.max(900, keepUntil - Date.now()));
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
    btn.classList.toggle("on", menuOpen);
    menu.style.display = menuOpen ? "block" : "none";
    place();
  });
  menu.addEventListener("pointerenter", () => clearTimeout(hideTimer));
  document.addEventListener("pointerdown", (e) => {
    if (menuOpen && !e.composedPath().includes(host)) closeMenu();
  }, true);
  function closeMenu() {
    menuOpen = false;
    btn.classList.remove("on");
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
    else { toast("✓ أُضيفت الصورة إلى التنزيلات", "ok"); follow(img, "image", res.id); }
  }

  async function choose(id) {
    const el = current;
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
    if (!res.error && id !== "choose") follow(el, "video", res.id);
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
