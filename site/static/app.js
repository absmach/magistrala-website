(() => {
  const root = document.documentElement;
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ---------------------------------------------------------------- theme
  const themeToggle = document.getElementById("theme-toggle");
  if (themeToggle) {
    const sync = () => {
      const dark = root.dataset.theme === "dark";
      themeToggle.setAttribute("aria-pressed", String(dark));
      themeToggle.setAttribute("aria-label", dark ? "Switch to light theme" : "Switch to dark theme");
    };
    sync();
    themeToggle.addEventListener("click", () => {
      const dark = root.dataset.theme !== "dark";
      if (dark) root.dataset.theme = "dark";
      else delete root.dataset.theme;
      try {
        localStorage.setItem("mg-theme", dark ? "dark" : "light");
      } catch {}
      sync();
      window.dispatchEvent(new CustomEvent("mg:themechange"));
    });
  }

  // ----------------------------------------------------------- mobile menu
  const menuToggle = document.querySelector(".menu-toggle");
  const nav = document.getElementById("navigation");
  if (menuToggle && nav) {
    menuToggle.addEventListener("click", () => {
      const open = menuToggle.getAttribute("aria-expanded") !== "true";
      menuToggle.setAttribute("aria-expanded", String(open));
      menuToggle.setAttribute("aria-label", open ? "Close navigation" : "Open navigation");
      nav.classList.toggle("is-open", open);
    });
    nav.addEventListener("click", (e) => {
      if (e.target.closest("a")) {
        nav.classList.remove("is-open");
        menuToggle.setAttribute("aria-expanded", "false");
      }
    });
  }

  // ------------------------------------------ header over the dark hero
  const header = document.querySelector(".header.is-over-hero");
  const hero = document.querySelector(".hero, .hx");
  if (header && hero) {
    const onScroll = () => {
      const past = hero.getBoundingClientRect().bottom < header.offsetHeight + 1;
      header.classList.toggle("is-over-hero", !past);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  // ------------------------------------------------------------------ tabs
  document.querySelectorAll("[data-tabs]").forEach((group) => {
    const tabs = [...group.querySelectorAll('[role="tab"]')].filter(
      (t) => t.closest("[data-tabs]") === group,
    );
    const select = (tab, focus) => {
      tabs.forEach((t) => {
        const on = t === tab;
        t.setAttribute("aria-selected", String(on));
        t.tabIndex = on ? 0 : -1;
        const panel = document.getElementById(t.getAttribute("aria-controls"));
        if (panel) panel.hidden = !on;
      });
      if (focus) tab.focus();
    };
    tabs.forEach((tab, i) => {
      tab.addEventListener("click", () => select(tab, false));
      tab.addEventListener("keydown", (e) => {
        const keys = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 };
        if (e.key in keys) {
          e.preventDefault();
          select(tabs[(i + keys[e.key] + tabs.length) % tabs.length], true);
        } else if (e.key === "Home") {
          e.preventDefault();
          select(tabs[0], true);
        } else if (e.key === "End") {
          e.preventDefault();
          select(tabs[tabs.length - 1], true);
        }
      });
    });
  });

  // ------------------------------------------------------------- copy
  document.querySelectorAll("[data-copy]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const term = btn.closest(".term");
      const pre = term && [...term.querySelectorAll("pre")].find((p) => !p.hidden);
      if (!pre) return;
      const clone = pre.cloneNode(true);
      clone.querySelectorAll(".prompt").forEach((p) => p.remove());
      const label = btn.querySelector("span");
      try {
        await navigator.clipboard.writeText(clone.textContent.trim());
        if (label) label.textContent = "Copied";
      } catch {
        if (label) label.textContent = "Press Ctrl+C";
      }
      clearTimeout(btn._t);
      btn._t = setTimeout(() => label && (label.textContent = "Copy"), 2000);
    });
  });

  // --------------------------------------------------------- lightbox
  let lightbox;
  const openZoom = (src, alt) => {
    if (!lightbox) {
      lightbox = document.createElement("div");
      lightbox.className = "lightbox";
      lightbox.setAttribute("role", "dialog");
      lightbox.setAttribute("aria-modal", "true");
      lightbox.setAttribute("aria-label", "Enlarged image");
      lightbox.tabIndex = -1;
      lightbox.innerHTML = "<img alt='' />";
      lightbox.addEventListener("click", () => (lightbox.hidden = true));
      document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && lightbox && !lightbox.hidden) lightbox.hidden = true;
      });
      document.body.appendChild(lightbox);
    }
    const img = lightbox.querySelector("img");
    img.src = src;
    img.alt = alt || "";
    lightbox.hidden = false;
    lightbox.focus();
  };
  document.addEventListener("click", (e) => {
    const zoom = e.target.closest("[data-zoom]");
    if (zoom) {
      openZoom(zoom.dataset.zoom, zoom.querySelector("img")?.alt);
      return;
    }
    const docImg = e.target.closest(".doc-prose img");
    if (docImg && !docImg.closest("a")) openZoom(docImg.currentSrc || docImg.src, docImg.alt);
  });

  // ---------------------------------------------------------- gallery
  document.querySelectorAll("[data-gallery]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const track = btn.closest("section").querySelector(".gallery-track");
      if (!track) return;
      const step = track.firstElementChild?.getBoundingClientRect().width || track.clientWidth;
      track.scrollBy({ left: btn.dataset.gallery === "next" ? step + 18 : -(step + 18), behavior: "smooth" });
    });
  });

  // ----------------------------------------------------------- reveal
  const reveals = document.querySelectorAll(".reveal");
  if (reveals.length && "IntersectionObserver" in window && !reduceMotion) {
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((en) => {
          if (en.isIntersecting) {
            en.target.classList.add("is-in");
            io.unobserve(en.target);
          }
        });
      },
      { rootMargin: "0px 0px -8% 0px" },
    );
    reveals.forEach((el, i) => {
      el.style.transitionDelay = `${(i % 4) * 50}ms`;
      io.observe(el);
    });
  } else {
    reveals.forEach((el) => el.classList.add("is-in"));
  }

  // ------------------------------------------------- live topology hero
  // Two layouts of the same diagram exist (wide and phone); animate the one on screen.
  const topo = [...document.querySelectorAll("[data-topo]")].find((s) => s.getClientRects().length);
  if (topo) liveTopology(topo);

  function liveTopology(svg) {
    const NS = "http://www.w3.org/2000/svg";
    const ins = [...svg.querySelectorAll("[data-in]")];
    const outs = [...svg.querySelectorAll("[data-out]")];
    const layer = svg.querySelector("[data-packets]");
    const alarmNode = svg.querySelector("[data-alarm-node]");
    const feed = document.querySelector("[data-feed]");
    const stat = (k) => document.querySelector(`[data-stat="${k}"]`);
    // One entry per source on the left of the diagram: protocol, device names, [metric, unit, min, max, decimals].
    const sources = [
      ["MQTT", ["plc-line-4", "press-12", "robot-arm-2"], [["vibration", "mm/s", 1.2, 4.8, 1], ["temp", "°C", 41, 68, 1]]],
      ["CoAP", ["truck-218", "van-044", "reefer-07"], [["speed", "km/h", 38, 92, 0], ["fuel", "%", 22, 87, 0]]],
      ["HTTP", ["meter-0142", "inverter-07", "feeder-3"], [["power", "kW", 112, 148, 0], ["voltage", "V", 228, 236, 1]]],
      ["WS", ["hvac-b2", "lighting-f3", "air-lobby"], [["temp", "°C", 19.5, 23.5, 1], ["co2", "ppm", 420, 780, 0]]],
      ["MQTT", ["rack-a14", "pdu-09", "crah-2"], [["inlet", "°C", 21, 27, 1], ["load", "kW", 4.2, 9.6, 1]]],
    ];
    const rules = ["threshold-check", "save_senml", "site-kpi", "daily-report", "forward-to-app"];
    const outLabel = ["dashboards", "alarms", "reports", "storage", "your app"];
    const ALARM = 1;
    let alarms = 3;
    let running = true;
    const packets = [];

    const pad = (n) => String(n).padStart(2, "0");
    const now = () => {
      const d = new Date();
      return `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
    };
    const pick = (a) => a[Math.floor(Math.random() * a.length)];
    const line = (html) => {
      if (!feed) return;
      const div = document.createElement("div");
      div.innerHTML = html;
      feed.appendChild(div);
      while (feed.children.length > 5) feed.firstElementChild.remove();
    };
    const escapeHtml = (s) => s.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]);

    function spawn() {
      const i = Math.floor(Math.random() * ins.length);
      const r = Math.random();
      const j = r < 0.34 ? 0 : r < 0.64 ? 3 : r < 0.78 ? 4 : r < 0.89 ? 2 : ALARM;
      const isAlarm = j === ALARM;
      const [proto, names, metrics] = sources[i];
      const m = pick(metrics);
      const val = (m[2] + Math.random() * (m[3] - m[2])).toFixed(m[4]);
      const dev = pick(names);
      const c = document.createElementNS(NS, "circle");
      c.setAttribute("r", "4.5");
      c.setAttribute("class", "packet");
      layer.appendChild(c);
      packets.push({ c, stage: 0, t: 0, i, j, isAlarm, dev, m, val });
      ins[i].classList.add("is-hot");
      setTimeout(() => ins[i].classList.remove("is-hot"), 900);
      line(
        `<span class="t">${now()}</span> <span class="p">${proto}</span> <span class="v">${escapeHtml(dev)}</span> ${m[0]}=${val}${escapeHtml(m[1])}`,
      );
    }

    function arrive(p) {
      if (p.isAlarm) {
        alarms += 1;
        const el = stat("alarms");
        if (el) el.textContent = String(alarms);
        alarmNode?.classList.add("is-alarm");
        setTimeout(() => alarmNode?.classList.remove("is-alarm"), 1600);
        line(
          `<span class="t">${now()}</span> <span class="a">ALARM</span> <span class="v">${escapeHtml(p.dev)}</span> ${p.m[0]} out of range · severity 72`,
        );
        setTimeout(() => {
          alarms = Math.max(2, alarms - 1);
          const e2 = stat("alarms");
          if (e2) e2.textContent = String(alarms);
        }, 7000);
      }
    }

    let last = performance.now();
    let acc = 0;
    function frame(ts) {
      const dt = Math.min(64, ts - last);
      last = ts;
      if (running) {
        acc += dt;
        if (acc > 520) {
          acc = 0;
          spawn();
        }
        for (let k = packets.length - 1; k >= 0; k--) {
          const p = packets[k];
          p.t += dt / 950;
          if (p.t >= 1) {
            if (p.stage === 0) {
              p.stage = 1;
              p.t = 0;
              outs[p.j].classList.add("is-hot");
              setTimeout(() => outs[p.j].classList.remove("is-hot"), 900);
              p.c.setAttribute("class", p.isAlarm ? "packet is-alarm" : "packet is-out");
              if (p.j !== ALARM)
                line(
                  `<span class="t">${now()}</span> rule <span class="v">${pick(rules)}</span> → ${outLabel[p.j]}`,
                );
            } else {
              arrive(p);
              p.c.remove();
              packets.splice(k, 1);
              continue;
            }
          }
          const path = p.stage === 0 ? ins[p.i] : outs[p.j];
          const len = path.getTotalLength();
          const ease = p.t < 0.5 ? 2 * p.t * p.t : 1 - Math.pow(-2 * p.t + 2, 2) / 2;
          const pt = path.getPointAtLength(ease * len);
          p.c.setAttribute("cx", pt.x.toFixed(1));
          p.c.setAttribute("cy", pt.y.toFixed(1));
        }
      }
      requestAnimationFrame(frame);
    }

    // live counters
    const rateEl = stat("rate");
    const devEl = stat("devices");
    let rate = 1284;
    let devs = 4812;
    const tick = () => {
      if (!running) return;
      rate = Math.max(980, Math.min(1620, rate + Math.round((Math.random() - 0.5) * 90)));
      devs = Math.max(4790, Math.min(4830, devs + Math.round((Math.random() - 0.5) * 4)));
      if (rateEl) rateEl.textContent = rate.toLocaleString("en-US");
      if (devEl) devEl.textContent = devs.toLocaleString("en-US");
    };

    // seed the feed so it never starts empty
    for (let k = 0; k < 4; k++) {
      const [proto, names, metrics] = sources[k];
      const m = metrics[0];
      line(
        `<span class="t">${now()}</span> <span class="p">${proto}</span> <span class="v">${names[0]}</span> ${m[0]}=${((m[2] + m[3]) / 2).toFixed(m[4])}${m[1]}`,
      );
    }

    if (reduceMotion) return;

    if ("IntersectionObserver" in window) {
      new IntersectionObserver((entries) => {
        running = entries[0].isIntersecting && !document.hidden;
      }).observe(svg);
    }
    document.addEventListener("visibilitychange", () => {
      running = !document.hidden;
    });
    setInterval(tick, 1100);
    requestAnimationFrame(frame);
  }
  // ----------------------------------------------- live dashboard widgets
  // The home dashboards card shows real widget screenshots. These overlays keep them receiving
  // readings: the gauge needle and value move, the counter grows, the bar chart and the area chart
  // stream. Coordinates are the screenshots' own pixels. Without scripts, or with reduced motion,
  // the screenshots show as captured.
  const city = document.querySelector(".is-city");
  if (city && !reduceMotion) {
    const NS = "http://www.w3.org/2000/svg";
    const el = (tag, attrs, parent) => {
      const n = document.createElementNS(NS, tag);
      for (const k in attrs) n.setAttribute(k, attrs[k]);
      parent.appendChild(n);
      return n;
    };
    const layer = (sel) => {
      const box = city.querySelector(sel);
      const img = box && box.querySelector("img");
      if (!img) return null;
      return el("svg", {
        class: "d-live",
        viewBox: `0 0 ${img.getAttribute("width")} ${img.getAttribute("height")}`,
        preserveAspectRatio: "none",
        "aria-hidden": "true",
      }, box);
    };
    const rnd = (a, b) => a + Math.random() * (b - a);
    const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
    let running = false;
    const every = (ms, fn) => setInterval(() => running && !document.hidden && fn(), ms);
    const frames = [];
    const stops = [];
    const tween = (from, to, ms, fn) => {
      const t0 = performance.now();
      const step = (now) => {
        const k = Math.min(1, (now - t0) / ms);
        fn(from + (to - from) * (1 - (1 - k) ** 3));
        if (k < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    };

    // Gauge: 0 to 120 over 270 degrees from 135; ring centre (279.7, 254.6), mid radius 241.
    const dial = layer(".d-dial");
    if (dial) {
      const cx = 279.7, cy = 254.6, r = 241, C = 2 * Math.PI * r, arc = C * 0.75;
      el("circle", { cx, cy, r, fill: "none", stroke: "#fff", "stroke-width": 24 }, dial);
      el("polygon", { points: "-24,-13 152,-5 152,5 -24,13", fill: "#fff", transform: `translate(${cx} ${cy}) rotate(302.85)` }, dial);
      el("rect", { x: 226, y: 328, width: 108, height: 46, fill: "#fff" }, dial);
      el("circle", { cx, cy, r, fill: "none", stroke: "#e9ecf0", "stroke-width": 14, "stroke-dasharray": `${arc} ${C}`, transform: `rotate(135 ${cx} ${cy})` }, dial);
      const prog = el("circle", { class: "d-prog", cx, cy, r, fill: "none", stroke: "#05097f", "stroke-width": 14, transform: `rotate(135 ${cx} ${cy})` }, dial);
      const needle = el("polygon", { class: "d-needle", points: "-17,-3.5 -9,-9 145,0 -9,9 -17,3.5", fill: "#05097f" }, dial);
      const text = el("text", { class: "d-val", x: cx, y: 366, "text-anchor": "middle" }, dial);
      let v = 74.6;
      const set = (val) => {
        prog.style.strokeDasharray = `${(arc * val) / 120} ${C}`;
        needle.style.transform = `translate(${cx}px, ${cy}px) rotate(${135 + val * 2.25}deg)`;
      };
      set(v);
      text.textContent = v.toFixed(1);
      every(2300, () => {
        const from = v;
        v = clamp(v + rnd(-11, 11) + (74.6 - v) * 0.3, 35, 112);
        set(v);
        tween(from, v, 1100, (x) => (text.textContent = x.toFixed(1)));
      });
    }

    // Counter: new meters keep joining.
    const count = layer(".d-count");
    if (count) {
      el("rect", { x: 376, y: 88, width: 296, height: 106, fill: "#fff" }, count);
      const text = el("text", { class: "d-num", x: 663.7, y: 159.7, "text-anchor": "end" }, count);
      let n = 12480;
      text.textContent = n.toLocaleString("en-US");
      every(1700, () => {
        if (Math.random() < 0.5) return;
        n += 1 + Math.floor(Math.random() * 3);
        text.textContent = n.toLocaleString("en-US");
      });
    }

    // Bar chart: each district's ten latest readings; a new one arrives and the rest move left.
    const bars = layer(".d-bars");
    if (bars) {
      const X = [129, 177, 225, 273, 321, 369, 417, 466, 514, 562, 589, 637, 685, 733, 781, 829, 877, 925, 974, 1022];
      const TOP = [61, 91, 86, 94, 79, 108, 85, 97, 104, 101, 92, 87, 94, 67, 113, 76, 106, 63, 69, 79];
      const base = 211.5, unit = 1.783;
      const vals = TOP.map((t) => (base - t) / unit);
      const rects = X.map((x, i) => {
        el("rect", { x: x - 2, y: 26, width: 21, height: base - 26 + 0.5, fill: "#fff" }, bars);
        for (const gy of [33.7, 78.3, 122.7, 167.2]) el("rect", { x: x - 2, y: gy - 0.6, width: 21, height: 1.2, fill: "#f1f1f1" }, bars);
        return el("rect", { class: "d-bar", x, y: base - 100 * unit, width: 16.5, height: 100 * unit, fill: i < 10 ? "#4d74b8" : "#fd3fc4" }, bars);
      });
      const draw = () => rects.forEach((r, i) => (r.style.transform = `scaleY(${vals[i] / 100})`));
      draw();
      every(2000, () => {
        for (const s of [0, 10]) {
          const last = vals[s + 9];
          vals.splice(s, 1);
          vals.splice(s + 9, 0, clamp(last + rnd(-18, 18) + (70 - last) * 0.35, 45, 95));
        }
        draw();
      });
    }

    // Area chart: both series stream in from the right, Retail slowly drifting, Warehouse in waves.
    const area = layer(".d-area");
    if (area) {
      const base = 311, unit = 2.81, step = 18.25, period = 950;
      const grid = { stroke: "#f0f0f0", "stroke-width": 1.5, "stroke-dasharray": "4 4" };
      const defs = el("defs", {}, area);
      const stream = (id, [c0, c1], [x0, x1], vlines, colours, vals, next) => {
        el("rect", { x: c0, y: 48, width: c1 - c0, height: base - 48, fill: "#fff" }, area);
        for (const gy of [100.4, 171, 241.6]) el("line", { x1: c0, x2: c1, y1: gy, y2: gy, ...grid }, area);
        for (const gx of vlines) el("line", { x1: gx, x2: gx, y1: 48, y2: base, ...grid }, area);
        el("rect", { x: x0, y: 0, width: x1 - x0, height: base }, el("clipPath", { id }, defs));
        const g = el("g", { "clip-path": `url(#${id})` }, area);
        const fill = el("path", { fill: colours[0] }, g);
        const line = el("path", { fill: "none", stroke: colours[1], "stroke-width": colours[2] }, g);
        let acc = 0, last = 0;
        const render = (off) => {
          const p = vals.map((v, i) => [x0 + (i - off) * step, base - v * unit]);
          let d = `M${p[0][0]},${p[0][1]}`;
          for (let i = 0; i < p.length - 1; i++) {
            const a = p[i - 1] || p[i], b = p[i], c = p[i + 1], f = p[i + 2] || c;
            d += `C${b[0] + (c[0] - a[0]) / 6},${b[1] + (c[1] - a[1]) / 6} ${c[0] - (f[0] - b[0]) / 6},${c[1] - (f[1] - b[1]) / 6} ${c[0]},${c[1]}`;
          }
          line.setAttribute("d", d);
          fill.setAttribute("d", `${d}L${p[p.length - 1][0]},${base}L${p[0][0]},${base}Z`);
        };
        render(0);
        frames.push((now) => {
          if (last) acc += Math.min(now - last, 100) / period;
          last = now;
          while (acc >= 1) {
            vals.shift();
            vals.push(next(vals[vals.length - 1]));
            acc -= 1;
          }
          render(acc);
        });
        stops.push(() => (last = 0));
      };
      let trend = 0;
      stream("d-retail", [75, 444], [75, 440], [196, 318.5, 440], ["#f4c8b0", "#ddb199", 1.6],
        [77.9, 77.2, 76.2, 75.4, 74.4, 73.7, 72.6, 71.9, 70.8, 70.1, 69, 67.3, 63.7, 59.1, 56.6, 55.2, 55.9, 61.2, 67.3, 71.2, 74.4, 76],
        (v) => {
          trend = trend * 0.75 + rnd(-2, 2);
          return clamp(v + trend + (67 - v) * 0.14, 50, 86);
        });
      let phase = -1.4;
      stream("d-warehouse", [478, 851], [482, 847], [563, 685, 848], ["#9066fb", "#3c10be", 2.2],
        [85.8, 82.6, 77.2, 65.1, 51.6, 54.8, 76.2, 80.8, 66.9, 57.7, 66.2, 75.4, 69, 57.3, 60.9, 75.1, 77.6, 65.8, 58.4, 57.3, 56.6, 56.6],
        () => {
          phase += 1.25 + rnd(-0.2, 0.2);
          return clamp(67 + 12 * Math.sin(phase) + rnd(-2.5, 2.5), 48, 86);
        });
    }

    const loop = (now) => {
      if (!running) return;
      frames.forEach((f) => f(now));
      requestAnimationFrame(loop);
    };
    new IntersectionObserver(([en]) => {
      const was = running;
      running = en.isIntersecting;
      if (running && !was) requestAnimationFrame(loop);
      if (!running) stops.forEach((f) => f());
    }).observe(city);
  }
})();
