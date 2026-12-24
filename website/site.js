// Fluxion website: the moving point on the lemniscate, and download links
// pointing at the files of the latest GitHub release.
(() => {
  "use strict";

  // ── the living logo: a galaxy ribbon on Bernoulli's lemniscate ─────────
  // A canvas repaints the ∞ ribbon every frame: a dense core of glowing
  // filament curves and thousands of star particles twinkling along it.
  // Static frame under reduced motion.
  const canvas = document.getElementById("flux-canvas");
  const W = 600, H = 340;              // logical canvas size
  const CX = 300, CY = 170, A = 250;   // lemniscate centre and half-width
  const RIBBON_W = 34;                 // ribbon half-width, px
  const FILAMENTS = 64;               // glowing curves inside the ribbon
  const STARS = 1500;                  // drifting particles
  const rand = (min, max) => min + Math.random() * (max - min);

  // ── новогоднее: шапка Деда Мороза на правой петле и снег ──
  const HAT_W = 190;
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

  // filament offset and colour are fixed per curve; palette matches the brand
  const PALETTE = [
    [139, 75, 255],   // violet
    [0, 229, 255],    // cyan
    [255, 196, 96],   // warm gold
    [255, 110, 199],  // pink
  ];
  const filaments = Array.from({ length: FILAMENTS }, (_, i) => ({
    off: (i / (FILAMENTS - 1) - 0.5) * 2 * RIBBON_W,
    hue: PALETTE[i % PALETTE.length],
    width: rand(0.6, 1.8),
    phase: rand(0, Math.PI * 2),
  }));
  const stars = Array.from({ length: STARS }, () => ({
    off: (Math.random() * 2 - 1) * RIBBON_W * rand(0.2, 1.15),
    t: rand(0, Math.PI * 2),
    speed: rand(0.02, 0.14) * (Math.random() < 0.5 ? 1 : -1),
    size: rand(0.5, 2.2),
    hue: PALETTE[Math.floor(Math.random() * PALETTE.length)],
    alpha: rand(0.25, 1),
    twinkle: rand(1.5, 6),
    phase: rand(0, Math.PI * 2),
  }));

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

    // ── filaments: glowing curves layered along the ribbon ──
    g.globalCompositeOperation = "lighter";
    for (const f of filaments) {
      const [cr, cg, cb] = f.hue;
      g.beginPath();
      for (let i = 0; i <= 160; i++) {
        const t = (i / 160) * Math.PI * 2;
        const off = f.off + Math.sin(t * 3 + f.phase + time * 0.7) * 2.6;
        const [x, y] = at(t, off);
        if (i === 0) g.moveTo(x, y); else g.lineTo(x, y);
      }
      g.strokeStyle = `rgba(${cr},${cg},${cb},0.55)`;
      g.lineWidth = f.width * 1.4;
      g.stroke();
    }

    // ── star particles drifting along the ribbon ──
    for (const s of stars) {
      s.t += s.speed / 60;
      const t = s.t % (Math.PI * 2);
      const tw = 0.55 + 0.45 * Math.sin(time * s.twinkle + s.phase);
      const [x, y] = at(t, s.off + Math.sin(t * 2 + s.phase) * 2.5);
      const [cr, cg, cb] = s.hue;
      const dist = Math.abs(s.off) / RIBBON_W;
      const a = s.alpha * tw * (1.15 - dist * 0.45);
      if (a <= 0.03) continue;
      const glowR = s.size * (s.size > 1.4 ? 5 : 3);
      const glow = g.createRadialGradient(x, y, 0, x, y, glowR);
      glow.addColorStop(0, `rgba(${cr},${cg},${cb},${Math.min(1, a * 0.9)})`);
      glow.addColorStop(1, `rgba(${cr},${cg},${cb},0)`);
      g.fillStyle = glow;
      g.fillRect(x - glowR, y - glowR, glowR * 2, glowR * 2);
      g.fillStyle = `rgba(255,255,255,${a * 0.85})`;
      g.beginPath();
      g.arc(x, y, s.size * 0.5, 0, Math.PI * 2);
      g.fill();
    }

    // ── core glow: soft nebula light inside the ribbon ──
    g.globalCompositeOperation = "lighter";
    for (let i = 0; i < 2; i++) {
      const t = time * 0.15 + i * Math.PI;
      const [x, y] = at(t);
      const halo = g.createRadialGradient(x, y, 0, x, y, 90);
      halo.addColorStop(0, "rgba(120,80,255,0.10)");
      halo.addColorStop(0.6, "rgba(60,40,160,0.05)");
      halo.addColorStop(1, "rgba(0,0,0,0)");
      g.fillStyle = halo;
      g.fillRect(x - 90, y - 90, 180, 180);
    }

    // ── twinkle: sparks orbiting the ribbon core ──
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

    // ── новогоднее: снег и шапка Деда Мороза на правой петле ──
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
      const hx = 468, hy = 22;                    // шапка поверх правого края лемнискаты
      g.save();
      g.translate(hx + hatW * 0.55, hy + hatW * 0.4);
      g.rotate(0.14);
      g.drawImage(hatImg, -hatW * 0.55, -hatW * 0.4, hatW, hatW);
      g.restore();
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
