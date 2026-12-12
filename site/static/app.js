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
})();
