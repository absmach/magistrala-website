(() => {
  // 1. Mobile docs sidebar drawer
  const sidebarToggle = document.getElementById("doc-sidebar-toggle");
  const sidebar = document.getElementById("doc-sidebar");
  if (sidebarToggle && sidebar) {
    sidebarToggle.addEventListener("click", () => {
      const open = sidebarToggle.getAttribute("aria-expanded") !== "true";
      sidebar.classList.toggle("is-open", open);
      sidebarToggle.setAttribute("aria-expanded", String(open));
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && sidebar.classList.contains("is-open")) {
        sidebar.classList.remove("is-open");
        sidebarToggle.setAttribute("aria-expanded", "false");
        sidebarToggle.focus();
      }
    });
  }

  // Keep the active page visible in a long sidebar.
  const current = sidebar?.querySelector('[aria-current="page"]');
  if (current && sidebar.scrollHeight > sidebar.clientHeight) {
    const top = current.offsetTop - sidebar.clientHeight / 3;
    sidebar.scrollTop = Math.max(0, top);
  }

  // 2. Copy buttons on code blocks
  document.querySelectorAll(".doc-copy-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const code = btn.closest(".doc-code")?.querySelector("code");
      if (!code) return;
      try {
        await navigator.clipboard.writeText(code.textContent || "");
        btn.textContent = "Copied";
      } catch {
        btn.textContent = "Copy failed";
      }
      clearTimeout(btn._t);
      btn._t = setTimeout(() => (btn.textContent = "Copy"), 2000);
    });
  });

  // 3. Instant client-side search
  const input = document.getElementById("doc-search-input");
  const results = document.getElementById("doc-search-results");
  let indexPromise;
  const loadIndex = () =>
    (indexPromise ||= fetch("/docs/search-index.json")
      .then((r) => (r.ok ? r.json() : []))
      .catch(() => []));

  const render = (items, query) => {
    results.replaceChildren();
    if (!query) {
      results.hidden = true;
      return;
    }
    const terms = query.toLowerCase().split(/\s+/).filter(Boolean);
    const scored = items
      .map((item) => {
        const title = item.title.toLowerCase();
        const desc = (item.description || "").toLowerCase();
        const body = (item.text || "").toLowerCase();
        let score = 0;
        for (const t of terms) {
          if (title.includes(t)) score += 10;
          else if (desc.includes(t)) score += 5;
          else if (body.includes(t)) score += 2;
          else return null;
        }
        return { item, score };
      })
      .filter(Boolean)
      .sort((a, b) => b.score - a.score)
      .slice(0, 8);

    if (!scored.length) {
      const empty = document.createElement("div");
      empty.className = "doc-search-empty";
      empty.textContent = `No docs matching “${query}”`;
      results.appendChild(empty);
    }
    for (const { item } of scored) {
      const a = document.createElement("a");
      a.className = "doc-search-item";
      a.href = item.url;
      const sec = document.createElement("span");
      sec.className = "mono doc-search-sec";
      sec.textContent = item.section;
      const strong = document.createElement("strong");
      strong.textContent = item.title;
      a.append(sec, strong);
      if (item.description) {
        const d = document.createElement("span");
        d.className = "doc-search-desc";
        d.textContent = item.description;
        a.appendChild(d);
      }
      results.appendChild(a);
    }
    results.hidden = false;
  };

  if (input && results) {
    input.addEventListener("focus", loadIndex);
    input.addEventListener("input", async () => {
      const q = input.value.trim();
      render(q ? await loadIndex() : [], q);
    });
    input.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") {
        const first = results.querySelector("a");
        if (first) {
          e.preventDefault();
          first.focus();
        }
      } else if (e.key === "Enter") {
        const first = results.querySelector("a");
        if (first) window.location.href = first.href;
      }
    });
    results.addEventListener("keydown", (e) => {
      const links = [...results.querySelectorAll("a")];
      const i = links.indexOf(document.activeElement);
      if (e.key === "ArrowDown" && i < links.length - 1) {
        e.preventDefault();
        links[i + 1].focus();
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        (i > 0 ? links[i - 1] : input).focus();
      }
    });
    document.addEventListener("keydown", (e) => {
      const tag = document.activeElement?.tagName;
      if (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(tag)) {
        e.preventDefault();
        if (sidebar && getComputedStyle(sidebar).display === "none") sidebarToggle?.click();
        input.focus();
      } else if (e.key === "Escape" && !results.hidden) {
        results.hidden = true;
        input.blur();
      }
    });
    document.addEventListener("click", (e) => {
      if (!e.target.closest(".doc-search-wrap")) results.hidden = true;
    });
  }

  // 4. Table-of-contents scroll-spy
  const tocLinks = [...document.querySelectorAll(".doc-toc-link")];
  if (tocLinks.length && "IntersectionObserver" in window) {
    const setActive = (id) =>
      tocLinks.forEach((l) => l.classList.toggle("is-active", l.getAttribute("href") === `#${id}`));
    const io = new IntersectionObserver(
      (entries) => {
        const visible = entries.find((e) => e.isIntersecting);
        if (visible) setActive(visible.target.id);
      },
      { rootMargin: "-90px 0px -70% 0px" },
    );
    tocLinks.forEach((l) => {
      const el = document.getElementById(decodeURIComponent(l.getAttribute("href").slice(1)));
      if (el) io.observe(el);
    });
  }

  // 5. Mermaid diagrams, themed to match and re-rendered on theme change
  const nodes = [...document.querySelectorAll(".mermaid")];
  if (nodes.length) {
    nodes.forEach((n) => (n.dataset.src ||= n.textContent || ""));
    const renderMermaid = () => {
      if (!window.mermaid) return false;
      const dark = document.documentElement.dataset.theme === "dark";
      const themeVariables = dark
        ? {
            fontFamily: "Inter, system-ui, sans-serif",
            fontSize: "14px",
            darkMode: true,
            background: "#121316",
            primaryColor: "#161b38",
            primaryTextColor: "#ededef",
            primaryBorderColor: "#7d97ff",
            lineColor: "#a9bbff",
            secondaryColor: "#101b2f",
            tertiaryColor: "#121316",
            textColor: "#c8cad0",
            edgeLabelBackground: "#121316",
            clusterBkg: "#111215",
            clusterBorder: "#2e3139",
            nodeTextColor: "#ededef",
            actorBkg: "#161b38",
            actorBorder: "#7d97ff",
            actorTextColor: "#ededef",
            signalColor: "#a9bbff",
            signalTextColor: "#ededef",
          }
        : {
            fontFamily: "Inter, system-ui, sans-serif",
            fontSize: "14px",
            primaryColor: "#eef2ff",
            primaryTextColor: "#0b0c0f",
            primaryBorderColor: "#2f5bff",
            lineColor: "#5d626d",
            secondaryColor: "#f6f6f7",
            tertiaryColor: "#ffffff",
            edgeLabelBackground: "#ffffff",
            clusterBkg: "#f6f6f7",
            clusterBorder: "#d8dade",
          };
      nodes.forEach((n) => {
        n.removeAttribute("data-processed");
        n.textContent = n.dataset.src;
      });
      window.mermaid.initialize({ startOnLoad: false, theme: "base", themeVariables, securityLevel: "strict" });
      window.mermaid.run({ nodes });
      return true;
    };
    if (!renderMermaid()) window.addEventListener("load", renderMermaid, { once: true });
    window.addEventListener("mg:themechange", renderMermaid);
  }
})();
