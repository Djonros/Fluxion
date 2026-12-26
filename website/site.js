// Fluxion website: the moving point on the lemniscate, and download links
// pointing at the files of the latest GitHub release.
(() => {
  "use strict";

  // ── the living logo: готовая лента-«бесконечность» + движение поверх ──
  // Canvas repaints every frame: the ribbon image breathes, wandering halos
  // and sparks run along it. Static frame under reduced motion.
  const canvas = document.getElementById("flux-canvas");
  const W = 600, H = 340;              // logical canvas size
  const CX = 300, CY = 170, A = 250;   // ось ленты для искр и ореолов
  const RIBBON_W = 34;                 // ribbon half-width, px
  const rand = (min, max) => min + Math.random() * (max - min);

  // ── логотип: готовая лента-«бесконечность» + живое свечение поверх ──
  const logoImg = new Image();
  logoImg.src = "logo-ribbon.png";
  let logoReady = false;
  logoImg.onload = () => { logoReady = true; };

  // ── новогоднее: шапка Деда Мороза на правой петле и снег ──
  const hatImg = new Image();
  hatImg.src = "santa-hat.png";
  let hatReady = false;
  hatImg.onload = () => { hatReady = true; };
  const snowflakes = Array.from({ length: 90 }, () => ({
    x: rand(0, W),
    y: rand(0, H),
    r: rand(0.8, 2.6),
    speed: rand(12, 42),          // px per second
    drift: rand(-14, 14),
    phase: rand(0, Math.PI * 2),
    alpha: rand(0.35, 0.95),
  }));

  const at = (t, off = 0) => {
    const d = 1 + Math.sin(t) ** 2;
    const scale = 1 + (off / (A * 2.2));
    return [CX + (A * scale * Math.cos(t)) / d, CY + (A * scale * Math.sin(t) * Math.cos(t)) / d + off * 0.18];
  };

  // ── новогоднее отключение: 14 января шапка и снег убираются сами ──
  const holidayOn = (() => {
    const now = new Date();
    const m = now.getMonth() + 1, d = now.getDate();
    return (m === 12 && d >= 1) || (m === 1 && d <= 14);
  })();

  // искры: палитра бренда
  const PALETTE = [
    [139, 75, 255],   // violet
    [0, 229, 255],    // cyan
    [255, 196, 96],   // warm gold
    [255, 110, 199],  // pink
  ];

  const paint = (now) => {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = canvas.clientWidth || 600;
    const h = Math.round(w * H / W);
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
    }
    const g = canvas.getContext("2d");
    // рисуем в системе координат W×H; одна трансформация переводит её в
    // фактический размер канваса с учётом devicePixelRatio
    g.setTransform(canvas.width / W, 0, 0, canvas.height / H, 0, 0);
    g.clearRect(0, 0, W, H);
    const time = now / 1000;

    // ── логотип-лента: картинка + «дыхание» свечения ──
    if (logoReady) {
      const logoW = 560, logoH = logoW * logoImg.height / logoImg.width;
      const lx = (W - logoW) / 2, ly = (H - logoH) / 2;
      const breathe = 1 + Math.sin(time * 1.1) * 0.012;
      g.save();
      g.translate(W / 2, H / 2);
      g.scale(breathe, breathe);
      g.drawImage(logoImg, -logoW / 2, -logoH / 2, logoW, logoH);
      g.restore();
    }

    // ── живое свечение: блуждающие ореолы вдоль ленты ──
    g.globalCompositeOperation = "lighter";
    for (let i = 0; i < 3; i++) {
      const t = time * 0.22 + i * Math.PI * 2 / 3;
      const [x, y] = at(t);
      const halo = g.createRadialGradient(x, y, 0, x, y, 95);
      halo.addColorStop(0, i % 2 ? "rgba(255,180,90,0.14)" : "rgba(120,80,255,0.13)");
      halo.addColorStop(0.6, "rgba(80,50,180,0.05)");
      halo.addColorStop(1, "rgba(0,0,0,0)");
      g.fillStyle = halo;
      g.fillRect(x - 95, y - 95, 190, 190);
    }

    // ── twinkle: sparks бегут по ленте ──
    const SPARKS = 90;
    for (let i = 0; i < SPARKS; i++) {
      const seed = i * 2.399963;  // golden angle: even distribution
      const orbit = RIBBON_W * (0.25 + (i % 5) / 5 * 1.1);
      const speed = 0.25 + (i % 3) * 0.12;
      const base = time * speed + seed;
      const t = base % (Math.PI * 2);
      const [x, y] = at(t, Math.sin(seed * 7 + time * 0.8) * orbit);
      const tw = Math.max(0, Math.sin(time * (1.4 + (i % 4) * 0.5) + seed * 3));
      if (tw < 0.15) continue;
      const [sr, sg, sb] = PALETTE[i % PALETTE.length];
      const r = 1 + tw * 2.8;
      const flash = g.createRadialGradient(x, y, 0, x, y, r * 5);
      flash.addColorStop(0, `rgba(255,255,255,${tw * 0.9})`);
      flash.addColorStop(0.3, `rgba(${sr},${sg},${sb},${tw * 0.5})`);
      flash.addColorStop(1, `rgba(${sr},${sg},${sb},0)`);
      g.fillStyle = flash;
      g.fillRect(x - r * 5, y - r * 5, r * 10, r * 10);
    }

    if (holidayOn) {
      // ── новогоднее: снег и шапка Деда Мороза на правой петле (до 14 января) ──
      const dt = Math.min(0.05, 1 / 60);
      for (const f of snowflakes) {
        f.y += f.speed * dt;
        f.x += f.drift * dt + Math.sin(time * 1.4 + f.phase) * 8 * dt;
        if (f.y > H + 4) { f.y = -4; f.x = rand(0, W); }
        if (f.x < -4) f.x = W + 4; else if (f.x > W + 4) f.x = -4;
        g.fillStyle = `rgba(255,255,255,${f.alpha * 0.8})`;
        g.beginPath();
        g.arc(f.x, f.y, f.r, 0, Math.PI * 2);
        g.fill();
      }
      if (hatReady) {
        const hatW = 150;
        const hx = 468, hy = 22;                  // шапка поверх правого края ленты
        g.save();
        g.translate(hx + hatW * 0.55, hy + hatW * 0.4);
        g.rotate(0.14);
        g.drawImage(hatImg, -hatW * 0.55, -hatW * 0.4, hatW, hatW);
        g.restore();
      }
    }

    g.globalCompositeOperation = "source-over";
  };

  if (canvas) {
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    let frame = 0;
    const loop = (now) => {
      paint(now);
      frame = requestAnimationFrame(loop);
    };
    const apply = () => {
      cancelAnimationFrame(frame);
      if (reduced.matches) paint(0);  // a static frame
      else frame = requestAnimationFrame(loop);
    };
    reduced.addEventListener?.("change", apply);
    window.addEventListener("resize", apply, { passive: true });
    apply();
  }

  // ── scroll reveals and the tagline (IntersectionObserver, no scroll listeners) ──
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
  const revealed = document.querySelectorAll(".reveal");
  if (revealed.length && "IntersectionObserver" in window && !reduced.matches) {
    const revealObserver = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("in");
          revealObserver.unobserve(entry.target);
        }
      });
    }, { rootMargin: "0px 0px -10% 0px", threshold: 0.1 });
    revealed.forEach((el) => revealObserver.observe(el));
  } else {
    revealed.forEach((el) => el.classList.add("in"));
  }

  // tagline: words light up one by one as they cross the trigger line
  const tagline = document.getElementById("tagline");
  if (tagline && "IntersectionObserver" in window && !reduced.matches) {
    const words = tagline.querySelectorAll("span");
    const taglineObserver = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        taglineObserver.unobserve(entry.target);
        words.forEach((word, index) => {
          setTimeout(() => word.classList.add("on"), index * 140);
        });
      });
    }, { threshold: 0.4 });
    taglineObserver.observe(tagline);
  } else if (tagline) {
    tagline.querySelectorAll("span").forEach((word) => word.classList.add("on"));
  }

  // ── downloads from the latest release ───────────────────────────────────
  const body = document.body;
  const repo = body.dataset.repo;
  if (!repo || !window.fetch) return;

  const size = (bytes) => {
    if (!bytes) return "";
    if (bytes < 1e9) return `${Math.round(bytes / 1e6)} МБ`;
    return `${(bytes / 1e9).toFixed(1).replace(".", ",")} ГБ`;
  };

  const newest = (assets, kind) => {
    const re = kind === "Setup"
      ? /^FluxionSetup-.*\.exe$/i
      : new RegExp(`^FluxionBrowser-${kind}-.*\\.7z$`, "i");
    return assets
      .filter((a) => re.test(a.name))
      .sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)))[0];
  };

  const setBuild = (kind, href, sizeText, digest, name) => {
    document.querySelectorAll(`[data-asset="${kind}"]`).forEach((a) => { a.href = href; });
    const s = document.querySelector(`[data-size-for="${kind}"]`);
    if (s) s.textContent = sizeText;
    // GitHub gives the SHA-256 of every release file: to check the download
    const sha = String(digest || "").replace(/^sha256:/i, "");
    document.querySelectorAll(`[data-sha-for="${kind}"]`).forEach((el) => {
      if (!/^[0-9a-f]{64}$/i.test(sha)) return;
      el.textContent = `${name || kind} — SHA-256: ${sha}`;
      el.hidden = false;
    });
  };

  const applyRelease = (release) => {
    const assets = Array.isArray(release.assets) ? release.assets : [];
    const version = String(release.tag_name || "").replace(/^v/i, "");
    const setup = newest(assets, "Setup");
    const lite = newest(assets, "Lite");   // the portable .7z of the program

    if (lite) setBuild("Lite", lite.browser_download_url, size(lite.size), lite.digest, lite.name);
    // the installer is the main download; a release without it falls back to the .7z
    const main = setup || lite;
    if (main) {
      setBuild("Setup", main.browser_download_url, size(main.size), main.digest, main.name);
      const primary = document.getElementById("dl-primary");
      if (primary) primary.href = main.browser_download_url;
      const note = document.getElementById("dl-primary-note");
      if (note) {
        note.textContent = `Версия ${version}, ${size(main.size)}. Windows 10 и 11, 64 бит`;
      }
    }

  };

  // Fluxion Mobile ships as releases tagged mobile-vX.Y.Z, never marked latest.
  const applyMobile = (releases) => {
    const release = releases.find((r) => /^mobile-v/i.test(r.tag_name || "") && !r.draft);
    const apk = release && (release.assets || []).find((a) => /\.apk$/i.test(a.name));
    if (!apk) return;
    setBuild("Mobile", apk.browser_download_url, size(apk.size));
    const version = document.querySelector("[data-mobile-version]");
    if (version) version.textContent = `Ранняя версия ${release.tag_name.replace(/^mobile-v/i, "")}`;
  };

  fetch(`https://api.github.com/repos/${repo}/releases?per_page=30`, {
    headers: { Accept: "application/vnd.github+json" },
  })
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
    .then(applyMobile)
    .catch(() => {
      // The button already points at the list of mobile releases.
    });

  fetch(`https://api.github.com/repos/${repo}/releases/latest`, {
    headers: { Accept: "application/vnd.github+json" },
  })
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
    .then(applyRelease)
    .catch(() => {
      // Links already point at the latest release page: nothing to do.
    });
})();
