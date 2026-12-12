/* Magistrala website — motion for the marketing pages.
   The deployments globe, count-ups and the pointer light on cards.
   No dependencies. Everything pauses off screen and respects reduced motion. */
(() => {
  "use strict";
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

  /** Run `draw(time, dt)` every frame while `el` is on screen and the tab is visible. */
  function animate(el, draw) {
    let visible = false;
    let raf = 0;
    let last = 0;
    const frame = (now) => {
      raf = 0;
      const dt = last ? Math.min(0.05, (now - last) / 1000) : 0.016;
      last = now;
      draw(now / 1000, dt);
      if (visible && !document.hidden && !reduce) raf = requestAnimationFrame(frame);
    };
    const kick = () => {
      if (!raf && visible && !document.hidden) {
        last = 0;
        raf = requestAnimationFrame(frame);
      }
    };
    new IntersectionObserver(
      ([entry]) => {
        visible = entry.isIntersecting;
        kick();
      },
      { rootMargin: "80px" },
    ).observe(el);
    document.addEventListener("visibilitychange", kick);
    return kick;
  }

  // ------------------------------------------------ pointer light on cards
  document.querySelectorAll(".sol-card, .story, .why, .qs-link, .trio li, .card").forEach((el) => {
    el.dataset.spot = "";
    el.addEventListener("pointermove", (e) => {
      const r = el.getBoundingClientRect();
      el.style.setProperty("--mx", `${e.clientX - r.left}px`);
      el.style.setProperty("--my", `${e.clientY - r.top}px`);
    });
  });

  // -------------------------------------------------------------- count-up
  const counters = document.querySelectorAll("[data-count]");
  if (counters.length && !reduce) {
    const io = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (!entry.isIntersecting) continue;
          io.unobserve(entry.target);
          const el = entry.target;
          const target = Number(el.dataset.count);
          const suffix = el.dataset.suffix || "";
          const start = performance.now();
          const tick = (now) => {
            const t = clamp((now - start) / 1400, 0, 1);
            el.textContent = Math.round(target * (1 - Math.pow(1 - t, 3))).toLocaleString("en") + suffix;
            if (t < 1) requestAnimationFrame(tick);
          };
          requestAnimationFrame(tick);
        }
      },
      { threshold: 0.6 },
    );
    counters.forEach((el) => io.observe(el));
  }

  // ------------------------------------------------------------------ globe
  const globe = document.querySelector("[data-globe]");
  const globeData = document.getElementById("globe-data");
  if (globe && globeData) {
    const data = JSON.parse(globeData.textContent);
    const mask = Uint8Array.from(atob(data.land), (c) => c.charCodeAt(0));
    const rowBytes = data.w / 8;
    const isLand = (lat, lon) => {
      const x = Math.floor(((lon + 540) % 360) * (data.w / 360));
      const y = clamp(Math.floor((90 - lat) * (data.h / 180)), 0, data.h - 1);
      return (mask[y * rowBytes + (x >> 3)] >> (7 - (x & 7))) & 1;
    };
    const RAD = Math.PI / 180;
    const vec = (lat, lon) => [Math.cos(lat * RAD) * Math.sin(lon * RAD), Math.sin(lat * RAD), Math.cos(lat * RAD) * Math.cos(lon * RAD)];
    const land = [];
    const STEP = 1.7;
    for (let lat = -58; lat <= 84; lat += STEP) {
      const n = Math.max(1, Math.round((360 * Math.cos(lat * RAD)) / STEP));
      for (let i = 0; i < n; i++) {
        const lon = -180 + (360 * i) / n;
        if (isLand(lat, lon)) land.push(vec(lat, lon));
      }
    }
    const sites = data.points.map(([lat, lon, n], i) => ({ v: vec(lat, lon), n, phase: (i * 0.618) % 1 }));

    const ctx = globe.getContext("2d");
    const onDark = !!globe.closest(".is-dark");
    let size = 0;
    let rot = -32 * RAD; // start over Europe, Africa and the Middle East
    let tilt = 0.36;
    let dragging = false;
    let idle = 0;
    let px = 0;
    let py = 0;
    const resize = () => {
      size = globe.clientWidth;
      globe.width = globe.height = size * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    const draw = (time, dt) => {
      if (!size) resize();
      if (!dragging) {
        idle += dt;
        if (idle > 1.5) rot += dt * 0.07; // west to east, as Earth turns
      }
      const c = size / 2;
      const R = size * 0.45;
      const cr = Math.cos(rot);
      const sr = Math.sin(rot);
      const ct = Math.cos(tilt);
      const st = Math.sin(tilt);
      const project = (v) => {
        const x = v[0] * cr + v[2] * sr;
        const z1 = -v[0] * sr + v[2] * cr;
        const y = v[1] * ct - z1 * st;
        const z = v[1] * st + z1 * ct;
        return [c + x * R, c - y * R, z];
      };
      const dark = onDark || document.documentElement.dataset.theme === "dark";
      ctx.clearRect(0, 0, size, size);
      // sphere
      const g = ctx.createRadialGradient(c - R * 0.35, c - R * 0.45, R * 0.1, c, c, R);
      if (dark) {
        g.addColorStop(0, "#18191f");
        g.addColorStop(1, "#0a0a0c");
      } else {
        g.addColorStop(0, "#ffffff");
        g.addColorStop(1, "#e8eef6");
      }
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(c, c, R, 0, 6.283);
      ctx.fill();
      ctx.strokeStyle = dark ? "#2e3139" : "#d8dade";
      ctx.lineWidth = 1;
      ctx.stroke();
      // land
      const dot = Math.max(1.3, size / 340);
      ctx.fillStyle = dark ? "#7fa6dc" : "#8795ad";
      for (const v of land) {
        const [x, y, z] = project(v);
        if (z <= 0.02) continue;
        ctx.globalAlpha = 0.25 + 0.7 * z;
        ctx.fillRect(x - dot / 2, y - dot / 2, dot, dot);
      }
      ctx.globalAlpha = 1;
      // deployments
      const rgb = dark ? "125,151,255" : "47,91,255";
      for (const s of sites) {
        const [x, y, z] = project(s.v);
        if (z <= 0.04) continue;
        const r = (1.6 + Math.log2(s.n + 1) * 0.9) * (size / 560);
        const pulse = (time * 0.45 + s.phase) % 1;
        ctx.beginPath();
        ctx.arc(x, y, r + pulse * (9 + r * 2), 0, 6.283);
        ctx.strokeStyle = `rgba(${rgb},${(0.6 * (1 - pulse) * z).toFixed(3)})`;
        ctx.lineWidth = 1.2;
        ctx.stroke();
        ctx.fillStyle = `rgba(${rgb},${(0.22 * z).toFixed(3)})`;
        ctx.beginPath();
        ctx.arc(x, y, r * 2.4, 0, 6.283);
        ctx.fill();
        ctx.fillStyle = `rgba(${rgb},${Math.min(1, 0.35 + z).toFixed(3)})`;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, 6.283);
        ctx.fill();
      }
    };
    const kick = animate(globe, draw);
    resize();
    if (reduce) draw(0, 0);
    window.addEventListener("mg:themechange", () => reduce && draw(0, 0));
    window.addEventListener("resize", () => {
      resize();
      if (reduce) draw(0, 0);
      else kick();
    });
    globe.addEventListener("pointerdown", (e) => {
      if (e.pointerType === "touch") return; // keep the page scrollable on phones
      dragging = true;
      px = e.clientX;
      py = e.clientY;
      globe.setPointerCapture(e.pointerId);
    });
    globe.addEventListener("pointermove", (e) => {
      if (!dragging) return;
      // 1:1 with the pointer: the spot under the cursor follows it
      const R = Math.max(1, size * 0.45);
      rot += (e.clientX - px) / R;
      tilt = clamp(tilt + (e.clientY - py) / R, -0.9, 0.9);
      px = e.clientX;
      py = e.clientY;
      if (reduce) draw(0, 0);
    });
    const release = () => {
      dragging = false;
      idle = 0;
    };
    globe.addEventListener("pointerup", release);
    globe.addEventListener("pointercancel", release);
  }
})();
