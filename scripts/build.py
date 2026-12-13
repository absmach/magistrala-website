#!/usr/bin/env python3
"""Build the Magistrala website into dist/.

Sources:
  site/static/        copied as-is (CSS, JS, fonts, images)
  site/pages/         hand-written page bodies (home page)
  site/partials/      shared fragments (icon sprite)
  data/*.json         solutions, FAQ, protocol samples
  content/docs/       documentation (MDX, Fumadocs-style meta.json navigation)

Output: a fully static site in dist/ (pages, docs, search index, sitemap, llms.txt).
Requires: markdown-it-py, mdit-py-plugins, PyYAML (see requirements-build.txt).
"""

from __future__ import annotations

import html
import json
import os
import re
import shutil
import textwrap
from pathlib import Path
from typing import Any

import yaml

import art
import live
from markdown_it import MarkdownIt
from mdit_py_plugins.anchors import anchors_plugin

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
STATIC = SITE / "static"
DOCS_SRC = ROOT / "content" / "docs"
DATA = ROOT / "data"
DIST = ROOT / "dist"

BASE_URL = "https://magistrala.absmach.eu"
REPO = "https://github.com/absmach/magistrala"
SITE_REPO = "https://github.com/absmach/magistrala-website"
COMPANY = "https://www.absmach.eu"
BLOG = "https://www.absmach.eu/blog/?category=magistrala"
GITHUB_STARS = live.stars()  # fetched once per build; see scripts/live.py
MATRIX = "https://matrix.to/#/#supermq:matrix.org"

esc = html.escape


def icon(name: str, cls: str = "ic") -> str:
    return f'<svg class="{cls}" aria-hidden="true"><use href="#i-{name}"/></svg>'


def kebab(name: str) -> str:
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", name)
    s = re.sub(r"([A-Z])([A-Z][a-z])", r"\1-\2", s)
    s = re.sub(r"([a-zA-Z])([0-9])", r"\1-\2", s)
    return s.lower()


MARK = '<i class="mk" aria-hidden="true"><b></b><b></b><b></b></i>'

GITHUB_SVG = (
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 0 0-3.16 19.49c.5.09.68-.22.68-.48v-1.86c-2.78.61-3.37-1.18-3.37-1.18-.45-1.16-1.11-1.47-1.11-1.47-.91-.62.07-.61.07-.61 1 .07 1.53 1.03 1.53 1.03.89 1.52 2.34 1.08 2.91.82.09-.65.35-1.08.64-1.33-2.22-.25-4.56-1.11-4.56-4.94 0-1.09.39-1.99 1.03-2.69-.1-.25-.45-1.27.1-2.65 0 0 .84-.27 2.75 1.03a9.58 9.58 0 0 1 5 0c1.91-1.3 2.75-1.03 2.75-1.03.55 1.38.2 2.4.1 2.65.64.7 1.03 1.6 1.03 2.69 0 3.84-2.34 4.68-4.57 4.93.36.31.68.92.68 1.85v2.76c0 .27.18.58.69.48A10 10 0 0 0 12 2Z"/></svg>'
)
SOCIAL = [
    ("GitHub", "https://github.com/absmach", GITHUB_SVG),
    (
        "Matrix chat",
        MATRIX,
        '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M1 1v22h2.5v-1H2V2h1.5V1H1Zm20.5 0v1H23v20h-1.5v1H24V1h-2.5ZM7.2 7.9v1.1h.1a3 3 0 0 1 2.6-1.3c1 0 1.8.4 2.2 1.2.5-.8 1.4-1.2 2.4-1.2 1.8 0 2.8 1 2.8 2.9V16h-2.2v-4.9c0-1-.3-1.6-1.3-1.6-1 0-1.6.7-1.6 1.8V16H10v-4.9c0-1-.3-1.6-1.3-1.6-1.1 0-1.6.8-1.6 1.8V16H5V7.9h2.2Z"/></svg>',
    ),
    (
        "LinkedIn",
        "https://www.linkedin.com/company/abstract-machines",
        '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M20.45 20.45h-3.55v-5.57c0-1.33-.03-3.04-1.85-3.04-1.86 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28ZM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13ZM7.12 20.45H3.56V9h3.56v11.45ZM22.22 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0Z"/></svg>',
    ),
    (
        "X",
        "https://twitter.com/absmach",
        '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M18.24 2.25h3.31l-7.23 8.26 8.5 11.24h-6.65l-5.21-6.82-5.97 6.82H1.68l7.73-8.84L1.25 2.25h6.83l4.71 6.23 5.45-6.23Zm-1.16 17.52h1.83L7.08 4.13H5.12l11.96 15.64Z"/></svg>',
    ),
    (
        "YouTube",
        "https://www.youtube.com/@absmach",
        '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M23.5 6.19a3.02 3.02 0 0 0-2.12-2.14C19.5 3.55 12 3.55 12 3.55s-7.5 0-9.38.5A3.02 3.02 0 0 0 .5 6.19C0 8.07 0 12 0 12s0 3.93.5 5.81a3.02 3.02 0 0 0 2.12 2.14c1.87.5 9.38.5 9.38.5s7.5 0 9.38-.5a3.02 3.02 0 0 0 2.12-2.14C24 15.93 24 12 24 12s0-3.93-.5-5.81ZM9.55 15.57V8.43L15.82 12l-6.27 3.57Z"/></svg>',
    ),
]

NAV = [
    ("Overview", "/", "home"),
    ("Platform", "/platform/", "platform"),
    ("Security", "/security/", "security"),
    ("Solutions", "/solutions/", "solutions"),
    ("Get started", "/get-started/", "get-started"),
    ("Community", "/community/", "community"),
    ("Docs", "/docs/", "docs"),
    ("About", "/about/", "about"),
]


# ------------------------------------------------------------------ layout
def layout(
    *,
    title: str,
    description: str,
    path: str,
    body: str,
    section: str = "",
    body_class: str = "",
    over_hero: bool = False,
    themed: bool = False,
    scripts: list[str] | None = None,
    og_type: str = "website",
) -> str:
    canonical = BASE_URL + path
    nav_links = "".join(
        f'<a href="{href}"{" aria-current=\"page\"" if key == section else ""}>{esc(label)}</a>'
        for label, href, key in NAV
    )
    # Marketing pages are light unless the reader picked dark; the docs also follow the system setting.
    follow_system = "true" if themed else "false"
    page_scripts = list(scripts or []) if themed else [f"/fx.js?v={ASSET_VERSION}", *(scripts or [])]
    extra_scripts = "".join(f'<script src="{s}" defer></script>' for s in page_scripts)
    header_cls = "header is-over-hero" if over_hero else "header"
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <meta name="theme-color" content="#050d1c" />
    <title>{esc(title)}</title>
    <meta name="description" content="{esc(description)}" />
    <link rel="canonical" href="{canonical}" />
    <meta property="og:title" content="{esc(title)}" />
    <meta property="og:description" content="{esc(description)}" />
    <meta property="og:type" content="{og_type}" />
    <meta property="og:url" content="{canonical}" />
    <meta property="og:site_name" content="Magistrala" />
    <meta property="og:image" content="{BASE_URL}/assets/og-image.png?v=2" />
    <meta property="og:image:type" content="image/png" />
    <meta property="og:image:width" content="1200" />
    <meta property="og:image:height" content="630" />
    <meta property="og:image:alt" content="Magistrala, the open-source IoT platform: connect devices, control access, own your data." />
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="twitter:image" content="{BASE_URL}/assets/og-image.png?v=2" />
    <link rel="icon" type="image/svg+xml" href="/assets/favicon.svg" />
    <link rel="preload" href="/assets/geist.woff2" as="font" type="font/woff2" crossorigin />
    <link rel="stylesheet" href="/styles.css?v={ASSET_VERSION}" />
    <script>document.documentElement.classList.add("js");(function(){{try{{var t=localStorage.getItem("mg-theme");if(t==="dark"||(!t&&{follow_system}&&matchMedia("(prefers-color-scheme: dark)").matches))document.documentElement.dataset.theme="dark";}}catch(e){{}}}})();</script>
    <script src="/app.js?v={ASSET_VERSION}" defer></script>{extra_scripts}
  </head>
  <body class="{body_class}">
    {ICONS}
    <a class="skip-link" href="#main">Skip to content</a>
    <header class="{header_cls}">
      <div class="container nav">
        <a class="brand" href="/" aria-label="Magistrala home"
          ><img class="logo-light" src="/assets/magistrala-wordmark.svg" alt="Magistrala" width="163" height="26"
          /><img class="logo-dark" src="/assets/magistrala-wordmark-dark.svg" alt="Magistrala" width="163" height="26"
        /></a>
        <button class="menu-toggle" aria-expanded="false" aria-controls="navigation" aria-label="Open navigation"><span></span><span></span></button>
        <nav id="navigation" aria-label="Main navigation">
          {nav_links}
          <a class="github-link" href="{REPO}" aria-label="Magistrala on GitHub, {GITHUB_STARS} stars">{GITHUB_SVG}<span class="gh-stars">★ {GITHUB_STARS}</span></a>
          <button type="button" class="theme-toggle" id="theme-toggle" aria-label="Toggle dark theme">
            <svg class="icon-moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z" /></svg>
            <svg class="icon-sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4" /><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32 1.41-1.41" /></svg>
          </button>
          <a class="button button-small" href="/get-started/">Get started</a>
        </nav>
      </div>
    </header>
{body}
{footer()}
  </body>
</html>
"""


def footer() -> str:
    social = "".join(
        f'<a href="{href}" aria-label="{esc(label)}" rel="noopener">{svg}</a>' for label, href, svg in SOCIAL
    )
    return f"""    <footer class="footer">
      <div class="container footer-grid">
        <div class="footer-brand">
          <img class="logo-light" src="/assets/magistrala-wordmark.svg" alt="Magistrala" width="163" height="26" />
          <img class="logo-dark" src="/assets/magistrala-wordmark-dark.svg" alt="Magistrala" width="163" height="26" />
          <p>The open-source IoT platform for cloud and edge. Apache 2.0, built in the open by
          <a href="{COMPANY}" rel="noopener">Abstract Machines</a> and the community.</p>
          <div class="footer-social">{social}</div>
        </div>
        <div class="footer-col">
          <h4>Platform</h4>
          <ul>
            <li><a href="/platform/">Overview</a></li>
            <li><a href="/solutions/">Solution Packs</a></li>
            <li><a href="/security/">Security</a></li>
            <li><a href="/about/">About</a></li>
            <li><a href="/platform/#architecture">Architecture</a></li>
            <li><a href="/get-started/#faq">FAQ</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>Developers</h4>
          <ul>
            <li><a href="/docs/">Documentation</a></li>
            <li><a href="/get-started/">Get started</a></li>
            <li><a href="/docs/dev-guide/api/">API reference</a></li>
            <li><a href="{REPO}/releases">Releases</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>Community</h4>
          <ul>
            <li><a href="/community/">Community</a></li>
            <li><a href="{REPO}">GitHub</a></li>
            <li><a href="{MATRIX}">Matrix chat</a></li>
            <li><a href="{REPO}/blob/main/CONTRIBUTING.md">Contributing</a></li>
            <li><a href="{BLOG}">Blog</a></li>
          </ul>
        </div>
      </div>
      <div class="container footer-bottom">
        <span>© Abstract Machines · Magistrala is open source under the Apache 2.0 license.</span>
        <nav aria-label="Legal">
          <a href="{REPO}/blob/main/LICENSE">License</a>
          <a href="{COMPANY}/privacy/">Privacy</a>
          <a href="{COMPANY}/terms/">Terms</a>
          <a href="{COMPANY}/imprint/">Imprint</a>
        </nav>
      </div>
    </footer>"""


def write(rel: str, content: str) -> None:
    out = DIST / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")


# -------------------------------------------------------------- home page
def solution_card(s: dict[str, Any]) -> str:
    badge = '<span class="badge"><i></i>Docs</span>' if s.get("docsPath") else ""
    return f"""<a class="sol-card" href="/solutions/{s['slug']}/">
  <div class="sol-card-img"><img src="{s['image']}" alt="" loading="lazy" width="640" height="480" />{badge}</div>
  <div class="sol-card-body">
    <h3>{icon(kebab(s['icon']))}{esc(s['title'])}</h3>
    <p>{esc(s['summary'])}</p>
    <span class="link-arrow">Explore pack {icon('arrow-right')}</span>
  </div>
</a>"""


def screen(name: str, path: str, alt: str, loading: str = "lazy") -> str:
    """A real product screenshot inside the site's own window frame."""
    w, h = SCREENS[name]
    crumbs = " <i>/</i> ".join(esc(p.strip()) for p in path.split("/"))
    return (
        f'<figure class="screen"><div class="screen-bar" aria-hidden="true"><span class="console-dots"><i></i><i></i><i></i></span>'
        f'<span class="screen-path mono">{crumbs}</span></div>'
        f'<button type="button" class="screen-shot" data-zoom="/screens/{name}.webp" aria-label="Enlarge screenshot">'
        f'<img src="/screens/{name}.webp" alt="{esc(alt)}" width="{w}" height="{h}" loading="{loading}" decoding="async" /></button></figure>'
    )


def expand_screens(body: str) -> str:
    def repl(m: re.Match[str]) -> str:
        parts = m.group(1).split("|")
        return screen(parts[0], parts[1], parts[2], parts[3] if len(parts) > 3 else "lazy")

    def close_up(m: re.Match[str]) -> str:
        name, alt, *cls = m.group(1).split("|")
        w, h = SCREENS[name]
        extra = f" {cls[0]}" if cls else ""
        return (
            f'<img class="zshot{extra}" src="/screens/{name}.webp" alt="{esc(alt)}" '
            f'width="{w}" height="{h}" loading="lazy" decoding="async" />'
        )

    body = re.sub(r"\{\{screen:([^}]+)\}\}", repl, body)
    return re.sub(r"\{\{shot:([^}]+)\}\}", close_up, body)


def faq_html(items: list[dict[str, str]], with_schema: bool) -> str:
    parts = "".join(
        f"<details><summary>{esc(i['question'])}</summary><p>{esc(i['answer'])}</p></details>" for i in items
    )
    schema = ""
    if with_schema:
        data = {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": i["question"], "acceptedAnswer": {"@type": "Answer", "text": i["answer"]}}
                for i in items
            ],
        }
        schema = f'<script type="application/ld+json">{json.dumps(data)}</script>'
    return f'<div class="faq">{parts}</div>{schema}'


def protocols_html(protocols: list[dict[str, Any]]) -> str:
    tabs = []
    panes = []
    for i, p in enumerate(protocols):
        sel = "true" if i == 0 else "false"
        tabs.append(
            f'<button type="button" class="term-tab" role="tab" id="proto-tab-{p["id"]}" aria-controls="proto-{p["id"]}" '
            f'aria-selected="{sel}" style="--dot:{p["color"]}">{esc(p["label"])}</button>'
        )
        code = "".join(f'<span class="{x["cls"].replace("term-", "t-")}">{esc(x["text"])}</span>' for x in p["parts"])
        hidden = "" if i == 0 else " hidden"
        panes.append(
            f'<pre role="tabpanel" id="proto-{p["id"]}" aria-labelledby="proto-tab-{p["id"]}"{hidden}><code>{code}</code></pre>'
        )
    return f"""<div class="term" data-tabs>
  <div class="term-bar" role="tablist" aria-label="Protocol">
    <span class="console-dots" aria-hidden="true"><i></i><i></i><i></i></span>
    {''.join(tabs)}
    <button type="button" class="term-copy" data-copy>{icon('copy')}<span>Copy</span></button>
  </div>
  {''.join(panes)}
</div>"""


PAGES = [
    # slug, section, title, description
    (
        "platform",
        "platform",
        "Platform — Magistrala",
        "How Magistrala works: multi-protocol messaging on FluxMQ with MQTT QoS 0/1/2, identity and access with Atom, rules, alarms, reports and dashboards — cloud-native, Kubernetes-ready, horizontally scalable and highly available, from edge to cloud.",
    ),
    (
        "security",
        "security",
        "Security — Magistrala",
        "Zero trust from the device to the dashboard: mTLS and DTLS on every protocol, Atom identity and online RBAC and ABAC, multi-tenant workspaces and group hierarchies, managed X.509 PKI with HSM support, scoped tokens, sandboxed rules and a persisted audit trail.",
    ),
    (
        "get-started",
        "get-started",
        "Get started — Magistrala",
        "Run Magistrala on your machine in minutes: three commands, sign in, and send your first message over HTTP or MQTT. Then pick a deployment path.",
    ),
    (
        "about",
        "about",
        "About — Magistrala",
        "Magistrala is built by Abstract Machines, an engineering company with telecom roots, together with FluxMQ and Atom. Open source since 2015, Apache 2.0, with commercial support available.",
    ),
    (
        "community",
        "community",
        "Community — Magistrala",
        "Magistrala has been built in the open since 2015. Every line is Apache 2.0. Find out how to contribute, where to ask questions, and who runs it in production.",
    ),
]


def render(body: str, solutions: list[dict[str, Any]], home: dict[str, Any]) -> str:
    """Expand the placeholders shared by all hand-written pages."""
    globe = live.globe()
    top = globe["countries"][:6]
    peak = top[0][1]
    country_list = "\n".join(
        f'          <li style="--w:{n / peak:.3f}"><span>{esc(c)}</span><b>{n}</b></li>' for c, n in top
    )
    body = body.replace("<!--@solutions-->", "\n".join(solution_card(s) for s in solutions))
    body = body.replace("<!--@faq-->", faq_html(home["faq"], with_schema=True))
    body = body.replace("<!--@protocols-->", protocols_html(home["protocols"]))
    body = body.replace("{{country-list}}", country_list)
    body = body.replace("{{deployments}}", str(globe["total"])).replace("{{countries}}", str(len(globe["countries"])))
    body = body.replace("{{years}}", str(live.years())).replace("{{years-word}}", live.years_word())
    body = expand_screens(body)
    body = re.sub(r"\{\{art:([a-z0-9-]+)\}\}", lambda m: art.render(m.group(1)), body)
    body = re.sub(r"\{\{icon:([a-z0-9-]+)\}\}", lambda m: icon(m.group(1)), body)
    body = body.replace("{{mark}}", MARK).replace("{{repo}}", REPO).replace("{{company}}", COMPANY)
    body = body.replace("{{github}}", GITHUB_SVG).replace("{{stars}}", GITHUB_STARS).replace("{{matrix}}", MATRIX)
    if "data-globe" in body:
        globe_data = {k: globe[k] for k in ("w", "h", "land", "points")}
        body += f'\n<script type="application/json" id="globe-data">{json.dumps(globe_data, separators=(",", ":"))}</script>'
    return body


def build_home(solutions: list[dict[str, Any]], home: dict[str, Any]) -> None:
    body = render((SITE / "pages" / "home.html").read_text(encoding="utf-8"), solutions, home)
    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "SoftwareApplication",
                "name": "Magistrala",
                "alternateName": ["Mainflux"],
                "applicationCategory": "DeveloperApplication",
                "operatingSystem": "Linux, Docker, Kubernetes",
                "url": BASE_URL,
                "description": "Open-source IoT platform you run yourself: multi-protocol messaging, device management, access control, rules engine, alarms, reports and dashboards.",
                "license": "https://www.apache.org/licenses/LICENSE-2.0",
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
                "author": {"@type": "Organization", "name": "Abstract Machines", "url": COMPANY},
            },
            {
                "@type": "SoftwareSourceCode",
                "name": "Magistrala",
                "codeRepository": REPO,
                "programmingLanguage": "Go",
                "license": "https://www.apache.org/licenses/LICENSE-2.0",
            },
        ],
    }
    body += f'\n<script type="application/ld+json">{json.dumps(jsonld)}</script>'
    write(
        "index.html",
        layout(
            title="Magistrala — Open-source IoT platform for cloud and edge",
            description="Magistrala is the open-source IoT platform you run yourself: connect devices over MQTT, CoAP, HTTP, WebSocket and AMQP, control access, process data with rules, raise alarms, build dashboards and reports. Apache 2.0.",
            path="/",
            body=body,
            section="home",
        ),
    )


def build_pages(solutions: list[dict[str, Any]], home: dict[str, Any]) -> list[str]:
    urls = []
    for slug, section, title, description in PAGES:
        body = render((SITE / "pages" / f"{slug}.html").read_text(encoding="utf-8"), solutions, home)
        write(
            f"{slug}/index.html",
            layout(title=title, description=description, path=f"/{slug}/", body=body, section=section, over_hero=True),
        )
        urls.append(f"/{slug}/")
    return urls


# --------------------------------------------------------- solution pages
def build_solutions(solutions: list[dict[str, Any]], home: dict[str, Any]) -> None:
    cards = "\n".join(solution_card(s) for s in solutions)
    body = f"""<main id="main">
  <section class="page-hero">
    <div class="container">
      <span class="eyebrow">{MARK} Solution Packs</span>
      <h1>Pick a solution.<br />Deploy in minutes.</h1>
      <p class="lead">Every Solution Pack ships pre-configured — devices, channels, rules, dashboards, reports and alarms included. Install one on your own Magistrala, then adapt every layer. All packs are open source under Apache 2.0.</p>
    </div>
  </section>
  <section class="section is-tight">
    <div class="container"><div class="sol-grid">{cards}</div></div>
  </section>
  <section class="section is-tight is-pale" id="faq">
    <div class="container">
      <div class="section-head is-center"><span class="eyebrow">{MARK} FAQ</span><h2>About Solution Packs</h2></div>
      {faq_html(home['solutionsFaq'], with_schema=True)}
    </div>
  </section>
  {cta_band("Don’t see your industry?", "Magistrala is protocol-agnostic and fully extensible. Build your own solution on the same core that powers every pack — and contribute it back.")}
</main>"""
    write(
        "solutions/index.html",
        layout(
            title="Solution Packs — Magistrala",
            description="Open-source, pre-configured IoT Solution Packs for water metering, irrigation, energy, cold storage, oil and gas, smart cities and air quality — built on Magistrala.",
            path="/solutions/",
            body=body,
            section="solutions",
        ),
    )

    for idx, s in enumerate(solutions):
        prev_s = solutions[idx - 1] if idx > 0 else None
        next_s = solutions[idx + 1] if idx + 1 < len(solutions) else None
        docs = s.get("docsPath")
        primary = (
            f'<a class="button" href="{docs}">{icon("book-open")}Install the pack</a>'
            if docs
            else f'<a class="button" href="/get-started/">{icon("terminal")}Run Magistrala</a>'
        )
        secondary = f'<a class="button button-outline" href="{REPO}">{GITHUB_SVG.replace("<svg", "<svg class=\"ic\"")}View on GitHub</a>'
        shots = "".join(
            f'<figure><button type="button" class="shot" data-zoom="{esc(x["src"])}" aria-label="Enlarge: {esc(x["alt"])}">'
            f'<img src="{esc(x["src"])}" alt="{esc(x["alt"])}" loading="lazy" /></button><figcaption>{esc(x["alt"])}</figcaption></figure>'
            for x in s["dashboardScreenshots"]
        )
        challenges = "".join(
            f'<div class="card"><div class="tab-ic is-amber">{icon(kebab(c["icon"]))}</div><h3>{esc(c["title"])}</h3><p>{esc(c["desc"])}</p></div>'
            for c in s["challenges"]["items"]
        )
        steps = "".join(
            f'<li><span class="step-num">0{i + 1}</span><h3>{esc(st["title"])}</h3><p>{esc(st["desc"])}</p></li>'
            for i, st in enumerate(s["howItWorks"]["steps"])
        )
        apps = "".join(
            f'<div class="card"><div class="tab-ic">{icon(kebab(a["icon"]))}</div><h3>{esc(a["title"])}</h3><p>{esc(a["desc"])}</p></div>'
            for a in s["applications"]["items"]
        )
        benefits = "".join(f"<li>{icon('circle-check')}<span>{esc(b)}</span></li>" for b in s["benefits"])
        pager = '<nav class="pager" aria-label="More solutions">'
        pager += (
            f'<a href="/solutions/{prev_s["slug"]}/"><span>← PREVIOUS</span><strong>{esc(prev_s["title"])}</strong></a>'
            if prev_s
            else "<span></span>"
        )
        pager += (
            f'<a class="is-next" href="/solutions/{next_s["slug"]}/"><span>NEXT →</span><strong>{esc(next_s["title"])}</strong></a>'
            if next_s
            else "<span></span>"
        )
        pager += "</nav>"
        body = f"""<main id="main">
  <section class="page-hero">
    <div class="container">
      <a class="crumb" href="/solutions/">{icon('chevron-left')}All solutions</a>
      <div class="sol-hero-grid">
        <div>
          <div class="sol-title"><div class="why-ic">{icon(kebab(s['icon']))}</div><h1>{esc(s['title'])}</h1></div>
          <p class="lead">{esc(s['description'])}</p>
          <div class="hero-actions">{primary}{secondary}</div>
        </div>
        <div class="sol-aside">
          <p>{esc(s['heroDetail'])}</p>
          <div class="why-box"><span class="eyebrow">{MARK} Why Magistrala</span><p>{esc(s['whyMagistrala'])}</p></div>
        </div>
      </div>
    </div>
  </section>

  <section class="section is-tight">
    <div class="container">
      <div class="section-head is-split">
        <div><span class="eyebrow">{MARK} Dashboards</span><h2>See it running</h2></div>
        <div class="gallery-nav"><button type="button" data-gallery="prev" aria-label="Previous screenshot">{icon('chevron-left')}</button><button type="button" data-gallery="next" aria-label="Next screenshot">{icon('chevron-right')}</button></div>
      </div>
      <div class="gallery"><div class="gallery-track" tabindex="0" aria-label="Dashboard screenshots">{shots}</div></div>
    </div>
  </section>

  <section class="section is-tight is-pale">
    <div class="container">
      <div class="section-head"><span class="eyebrow">{MARK} The challenge</span><h2>{esc(s['challenges']['title'])}</h2><p>{esc(s['challenges']['subtitle'])}</p></div>
      <div class="card-grid">{challenges}</div>
    </div>
  </section>

  <section class="section is-tight">
    <div class="container">
      <div class="section-head"><span class="eyebrow">{MARK} How it works</span><h2>From sensor to decision</h2><p>{esc(s['howItWorks']['subtitle'])}</p></div>
      <ol class="flow">{steps}</ol>
    </div>
  </section>

  <section class="section is-tight is-pale">
    <div class="container">
      <div class="section-head"><span class="eyebrow">{MARK} Applications</span><h2>{esc(s['applications']['title'])}</h2><p>{esc(s['applications']['subtitle'])}</p></div>
      <div class="card-grid is-4">{apps}</div>
    </div>
  </section>

  <section class="section is-tight">
    <div class="container">
      <div class="section-head"><span class="eyebrow">{MARK} Benefits</span><h2>What you get</h2></div>
      <ul class="benefits">{benefits}</ul>
    </div>
  </section>

  <section class="section is-tight is-pale">
    <div class="container">
      <div class="section-head is-center"><span class="eyebrow">{MARK} FAQ</span><h2>{esc(s['title'])} questions</h2></div>
      {faq_html(s['faq'], with_schema=True)}
    </div>
  </section>

  {cta_band(f"Run the {s['title']} pack", "Preconfigured devices, channels, rules, dashboards, reports and alarms — on your own infrastructure, in minutes.", primary_href=docs or "/get-started/", primary_label="Install the pack" if docs else "Get started")}

  <section class="section is-tight"><div class="container">{pager}</div></section>
</main>"""
        write(
            f"solutions/{s['slug']}/index.html",
            layout(
                title=f"{s['title']} Solution Pack — Magistrala",
                description=s["metaDescription"],
                path=f"/solutions/{s['slug']}/",
                body=body,
                section="solutions",
            ),
        )


def cta_band(title: str, text: str, primary_href: str = "/get-started/", primary_label: str = "Get started") -> str:
    return f"""<section class="section is-tight">
    <div class="container">
      <div class="cta">
        <h2>{esc(title)}</h2>
        <p>{esc(text)}</p>
        <div class="hero-actions">
          <a class="button button-accent" href="{primary_href}">{esc(primary_label)} {icon('arrow-right')}</a>
          <a class="button button-ghost-dark" href="{REPO}/discussions">{icon('messages-square')}Discuss on GitHub</a>
        </div>
        <p class="cta-aside">Need managed hosting, SLAs or commercial support? <a href="{COMPANY}/products/magistrala/">Abstract Machines can help</a>.</p>
      </div>
    </div>
  </section>"""


# ------------------------------------------------------------------- docs
def slugify(text: str) -> str:
    """GitHub-style heading ids (github-slugger), as the docs were written against."""
    s = re.sub(r"<[^>]+>", "", text)
    s = html.unescape(s).strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-") or "section"


def parse_frontmatter(raw: str) -> tuple[dict[str, Any], str]:
    m = re.match(r"^---\r?\n([\s\S]*?)\r?\n---\r?\n?", raw)
    if m:
        return (yaml.safe_load(m.group(1)) or {}), raw[m.end() :]
    return {}, raw


def collect_docs() -> dict[str, Path]:
    return {
        p.relative_to(DOCS_SRC).with_suffix("").as_posix(): p
        for p in sorted(DOCS_SRC.rglob("*"))
        if p.is_file() and p.suffix in (".md", ".mdx")
    }


def nav_tree(dir_path: Path, prefix: str, slugs: dict[str, Path]) -> list[dict[str, Any]]:
    meta_file = dir_path / "meta.json"
    entries: list[str] = []
    if meta_file.is_file():
        entries = json.loads(meta_file.read_text(encoding="utf-8")).get("pages", [])
    listed = set()
    items: list[dict[str, Any]] = []
    for entry in entries:
        rel = f"{prefix}/{entry}" if prefix else entry
        listed.add(rel)
        child = DOCS_SRC / rel
        if child.is_dir():
            title = entry.replace("-", " ").title()
            cm = child / "meta.json"
            if cm.is_file():
                title = json.loads(cm.read_text(encoding="utf-8")).get("title", title)
            items.append({"type": "group", "title": title, "slug": rel, "children": nav_tree(child, rel, slugs)})
        elif rel in slugs:
            fm, _ = parse_frontmatter(slugs[rel].read_text(encoding="utf-8"))
            items.append({"type": "page", "title": fm.get("title") or entry.replace("-", " ").title(), "slug": rel})
    # Pages present in the folder but missing from meta.json still get a nav entry.
    for rel in sorted(slugs):
        parent = rel.rsplit("/", 1)[0] if "/" in rel else ""
        if parent == prefix and rel not in listed and rel != "index":
            fm, _ = parse_frontmatter(slugs[rel].read_text(encoding="utf-8"))
            items.append({"type": "page", "title": fm.get("title") or rel.split("/")[-1], "slug": rel})
    return items


def flatten(items: list[dict[str, Any]], section: str) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    for it in items:
        if it["type"] == "page":
            out.append({"slug": it["slug"], "title": it["title"], "section": section})
        else:
            out.extend(flatten(it["children"], it["title"] if section == "Documentation" else section))
    return out


def doc_url(slug: str) -> str:
    return "/docs/" if slug in ("", "index") else f"/docs/{slug}/"


class DocRenderer:
    def __init__(self, slugs: dict[str, Path]):
        self.slugs = slugs
        self.md = (
            MarkdownIt("commonmark", {"html": True, "typographer": False})
            .enable("table")
            .enable("strikethrough")
            .use(anchors_plugin, min_level=2, max_level=4, slug_func=slugify, permalink=True, permalinkSymbol="#")
        )
        # Assign the bound methods directly: add_render_rule re-binds them to the renderer
        # on some Python versions (3.12), which loses self.
        self.md.renderer.rules["fence"] = self._fence
        self.md.renderer.rules["image"] = self._image
        self.md.renderer.rules["link_open"] = self._link_open
        self.current: Path = DOCS_SRC
        self.has_mermaid = False

    # --- render rules
    def _fence(self, tokens, idx, options, env):
        tok = tokens[idx]
        lang = (tok.info or "").strip().split()[0] if tok.info else ""
        code = tok.content
        if lang == "mermaid":
            self.has_mermaid = True
            return f"<div class='doc-mermaid'><pre class='mermaid'>{esc(code)}</pre></div>\n"
        label = esc(lang or "text")
        return (
            f"<div class='doc-code'><div class='doc-code-bar mono'><span>{label}</span>"
            f"<button type='button' class='doc-copy-btn'>Copy</button></div>"
            f"<pre><code class='language-{label}'>{esc(code)}</code></pre></div>\n"
        )

    def _image(self, tokens, idx, options, env):
        tok = tokens[idx]
        tok.attrSet("src", self.resolve_asset(tok.attrGet("src") or ""))
        tok.attrSet("alt", self.md.renderer.renderInlineAsText(tok.children or [], options, env))
        tok.attrSet("loading", "lazy")
        return self.md.renderer.renderToken(tokens, idx, options, env)

    def _link_open(self, tokens, idx, options, env):
        tok = tokens[idx]
        href = tok.attrGet("href") or ""
        if href.startswith(("http://", "https://")) and "magistrala.absmach.eu" not in href:
            tok.attrSet("rel", "noopener")
        tok.attrSet("href", self.resolve_href(href))
        return self.md.renderer.renderToken(tokens, idx, options, env)

    # --- url helpers
    def resolve_asset(self, src: str) -> str:
        if not src or src.startswith(("http://", "https://", "data:", "/")):
            return src
        target = (self.current.parent / src).resolve()
        try:
            return "/docs/" + target.relative_to(DOCS_SRC.resolve()).as_posix()
        except ValueError:
            return src

    def resolve_href(self, href: str) -> str:
        if not href or href.startswith(("http://", "https://", "mailto:", "#")):
            return href
        path, _, frag = href.partition("#")
        frag = f"#{frag}" if frag else ""
        if path.startswith("/"):
            norm = path.strip("/")
            if norm.split("/", 1)[0] in ("dev-guide", "user-guide"):
                norm = "docs/" + norm
            if norm == "docs":
                return "/docs/" + frag
            if norm.startswith("docs/"):
                rel = re.sub(r"\.mdx?$", "", norm[5:])
                if rel in self.slugs:
                    return doc_url(rel) + frag
                return f"/docs/{rel}/" + frag if "." not in rel.split("/")[-1] else path + frag
            return path + frag
        # relative link to a sibling doc
        target = (self.current.parent / re.sub(r"\.mdx?$", "", path)).resolve()
        try:
            rel = target.relative_to(DOCS_SRC.resolve()).as_posix()
        except ValueError:
            return href
        if rel in self.slugs:
            return doc_url(rel) + frag
        if (DOCS_SRC / rel).exists():
            return "/docs/" + rel + frag
        return href

    # --- MDX pre-processing
    def render(self, src: str, path: Path) -> tuple[str, list[dict[str, Any]]]:
        self.current = path
        stash: dict[str, str] = {}

        def put(snippet: str) -> str:
            key = f"MGSTASH{len(stash)}X"
            stash[key] = snippet
            return f"\n\n{key}\n\n"

        src = re.sub(r"\{/\*[\s\S]*?\*/\}", "", src)
        src = re.sub(r"\s*style=\{\{[^}]*\}\}", "", src)

        def callout(kind: str, title: str | None, inner: str) -> str:
            kind = (kind or "info").lower()
            cls = "is-warn" if kind in ("warn", "warning", "error", "danger", "caution") else "is-info"
            label = "Warning" if cls == "is-warn" else ("Note" if kind == "info" else kind.title())
            title_html = f"<em>{esc(title)}</em>" if title else ""
            body_html = self.md.render(textwrap.dedent(inner).strip("\n"), {})
            return put(
                f"<aside class='doc-callout {cls}'><span class='doc-callout-label mono'>{label}{' · ' if title else ''}{title_html}</span>"
                f"<div class='doc-callout-body'>{body_html}</div></aside>"
            )

        def repl_callout(m: re.Match[str]) -> str:
            attrs = m.group(1) or ""
            t = re.search(r'type="([^"]+)"', attrs)
            ti = re.search(r'title="([^"]+)"', attrs)
            return callout(t.group(1) if t else "info", ti.group(1) if ti else None, m.group(2))

        src = re.sub(r"<Callout([^>]*)>([\s\S]*?)</Callout>", repl_callout, src)
        src = re.sub(
            r"(?m)^:::(\w+)[ \t]*(.*)\n([\s\S]*?)^:::[ \t]*$",
            lambda m: callout(m.group(1), m.group(2).strip() or None, m.group(3)),
            src,
        )

        env: dict[str, Any] = {}
        tokens = self.md.parse(src, env)
        toc = []
        for i, tok in enumerate(tokens):
            if tok.type == "heading_open" and tok.tag in ("h2", "h3"):
                inline = tokens[i + 1]
                text = "".join(c.content for c in (inline.children or []) if c.type in ("text", "code_inline"))
                toc.append({"id": tok.attrGet("id"), "name": text, "level": int(tok.tag[1])})
        out = self.md.renderer.render(tokens, self.md.options, env)
        for key, val in stash.items():
            out = out.replace(f"<p>{key}</p>", val).replace(key, val)
        out = re.sub(r"<table>([\s\S]*?)</table>", r"<div class='doc-table-wrap'><table>\1</table></div>", out)
        out = re.sub(r'<a class="header-anchor"', '<a class="anchor" aria-hidden="true" tabindex="-1"', out)
        out = re.sub(r"^\s*<h1[^>]*>[\s\S]*?</h1>\s*", "", out, count=1)
        return out, toc


def contains(item: dict[str, Any], slug: str) -> bool:
    if item["type"] == "page":
        return item["slug"] == slug
    return any(contains(c, slug) for c in item["children"])


def sidebar(items: list[dict[str, Any]], active: str, depth: int = 0) -> str:
    parts = []
    for it in items:
        if it["type"] == "page":
            cur = ' aria-current="page"' if it["slug"] == active else ""
            parts.append(f"<a class='doc-nav-link' href='{doc_url(it['slug'])}'{cur}>{esc(it['title'])}</a>")
        elif depth == 0:
            parts.append(
                f"<div class='doc-nav-group'><div class='doc-nav-heading mono'>{esc(it['title'])}</div>"
                f"<div class='doc-nav-children'>{sidebar(it['children'], active, 1)}</div></div>"
            )
        else:
            is_open = " open" if contains(it, active) else ""
            parts.append(
                f"<details class='doc-nav-group'{is_open}><summary class='doc-nav-heading'>{esc(it['title'])}</summary>"
                f"<div class='doc-nav-children'>{sidebar(it['children'], active, depth + 1)}</div></details>"
            )
    return "".join(parts)


def plain_text(html_str: str) -> str:
    t = re.sub(r"<div class='doc-mermaid'>[\s\S]*?</div>", " ", html_str)
    t = re.sub(r"<pre[\s\S]*?</pre>", " ", t)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def build_docs() -> list[str]:
    slugs = collect_docs()
    tree = nav_tree(DOCS_SRC, "", slugs)
    if "index" in slugs:
        tree.insert(0, {"type": "page", "title": "Introduction", "slug": "index"})
    ordered = flatten(tree, "Documentation")
    ordered_set = {p["slug"] for p in ordered}
    extras = [{"slug": s, "title": s.split("/")[-1], "section": "Documentation"} for s in slugs if s not in ordered_set]
    renderer = DocRenderer(slugs)
    index: list[dict[str, str]] = []
    llms_full: list[str] = []
    urls: list[str] = []

    for idx, info in enumerate(ordered + extras):
        slug = info["slug"]
        path = slugs[slug]
        fm, src = parse_frontmatter(path.read_text(encoding="utf-8"))
        title = fm.get("title") or info["title"]
        desc = fm.get("description") or ""
        renderer.has_mermaid = False
        body_html, toc = renderer.render(src, path)
        in_order = slug in ordered_set
        prev_p = ordered[idx - 1] if in_order and idx > 0 else None
        next_p = ordered[idx + 1] if in_order and idx + 1 < len(ordered) else None

        toc_html = ""
        if len(toc) > 1:
            links = "".join(
                f"<a class='doc-toc-link{' is-sub' if t['level'] == 3 else ''}' href='#{esc(t['id'])}'>{esc(t['name'])}</a>"
                for t in toc
            )
            toc_html = f"<aside class='doc-toc' aria-label='On this page'><div class='doc-toc-title mono'>ON THIS PAGE</div><nav>{links}</nav></aside>"
        pager = ""
        if prev_p or next_p:
            pager = "<nav class='doc-pager' aria-label='Documentation pages'>"
            pager += (
                f"<a class='doc-pager-link' href='{doc_url(prev_p['slug'])}'><span class='mono'>← PREVIOUS</span><strong>{esc(prev_p['title'])}</strong></a>"
                if prev_p
                else "<span></span>"
            )
            pager += (
                f"<a class='doc-pager-link is-next' href='{doc_url(next_p['slug'])}'><span class='mono'>NEXT →</span><strong>{esc(next_p['title'])}</strong></a>"
                if next_p
                else "<span></span>"
            )
            pager += "</nav>"
        edit = f"{SITE_REPO}/edit/main/content/docs/{path.relative_to(DOCS_SRC).as_posix()}"
        section = info["section"]
        body = f"""<div class="doc-mobile-bar"><div class="container doc-mobile-inner">
  <button type="button" class="doc-sidebar-toggle" id="doc-sidebar-toggle" aria-expanded="false" aria-controls="doc-sidebar">☰ Docs menu</button>
  <span class="mono doc-mobile-crumb">{esc(section)}</span>
</div></div>
<div class="container doc-shell">
  <aside class="doc-sidebar" id="doc-sidebar" aria-label="Documentation">
    <div class="doc-search-wrap">
      <label class="sr-only" for="doc-search-input">Search documentation</label>
      <input type="search" id="doc-search-input" class="doc-search-input" placeholder="Search docs  ( / )" autocomplete="off" />
      <div id="doc-search-results" class="doc-search-results" hidden></div>
    </div>
    <nav class="doc-nav">{sidebar(tree, slug)}</nav>
  </aside>
  <main id="main" class="doc-main">
    <header class="doc-header">
      <span class="eyebrow">{MARK} {esc(section)}</span>
      <h1>{esc(title)}</h1>
      {f'<p class="doc-lead">{esc(desc)}</p>' if desc else ''}
    </header>
    <article class="doc-prose">{body_html}</article>
    <a class="doc-edit" href="{edit}">{GITHUB_SVG}Edit this page on GitHub</a>
    {pager}
  </main>
  {toc_html}
</div>"""
        scripts = ["/docs-ui.js?v=" + ASSET_VERSION]
        if renderer.has_mermaid:
            scripts.insert(0, "/assets/mermaid.min.js")
        page_title = "Magistrala Documentation" if slug == "index" else f"{title} — Magistrala Docs"
        out = "docs/index.html" if slug == "index" else f"docs/{slug}/index.html"
        write(
            out,
            layout(
                title=page_title,
                description=desc or f"{title} — Magistrala documentation.",
                path=doc_url(slug),
                body=body,
                section="docs",
                body_class="docs-body",
                themed=True,
                scripts=scripts,
                og_type="article",
            ),
        )
        urls.append(doc_url(slug))
        if in_order:
            index.append(
                {"title": title, "description": desc, "section": section, "url": doc_url(slug), "text": plain_text(body_html)[:3000]}
            )
            llms_full.append(f"# {title}\n\nURL: {BASE_URL}{doc_url(slug)}\n\n{desc}\n\n{src.strip()}\n")

    write("docs/search-index.json", json.dumps(index, ensure_ascii=False))
    # Doc images and diagrams
    for sub in ("img", "diagrams"):
        if (DOCS_SRC / sub).is_dir():
            shutil.copytree(DOCS_SRC / sub, DIST / "docs" / sub, dirs_exist_ok=True)
    write("llms-full.txt", "\n\n---\n\n".join(llms_full))
    llms = [
        "# Magistrala",
        "",
        "> Open-source IoT platform for cloud and edge, Apache 2.0, by Abstract Machines.",
        "",
        "Magistrala (formerly Mainflux) connects devices over MQTT, CoAP, HTTP, WebSocket and AMQP, and adds device management, rules engine, alarms, reports, dashboards and fine-grained access control. Source: " + REPO,
        "",
        "## Docs",
        "",
    ]
    for p in ordered:
        llms.append(f"- [{p['title']}]({BASE_URL}{doc_url(p['slug'])})")
    llms += ["", "## Optional", "", f"- [Full documentation in one file]({BASE_URL}/llms-full.txt)", ""]
    write("llms.txt", "\n".join(llms))
    print(f"docs: {len(ordered) + len(extras)} pages, {len(index)} indexed")
    return urls


# ------------------------------------------------------------------ misc
def build_misc(urls: list[str]) -> None:
    body = f"""<main id="main" class="container notfound">
  <div>
    <span class="eyebrow">{MARK} Error 404</span>
    <h1>Lost signal.</h1>
    <p>This page didn’t make it to the broker. It may have moved when the docs were reorganised.</p>
    <div class="hero-actions"><a class="button" href="/">Back home</a><a class="button button-outline" href="/docs/">Browse the docs</a></div>
  </div>
</main>"""
    write("404.html", layout(title="Page not found — Magistrala", description="Page not found.", path="/404.html", body=body))
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sitemap += [f"  <url><loc>{BASE_URL}{u}</loc></url>" for u in urls]
    sitemap.append("</urlset>")
    write("sitemap.xml", "\n".join(sitemap) + "\n")
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}/sitemap.xml\n")


ICONS = ""
ASSET_VERSION = ""
SCREENS: dict[str, list[int]] = {}


def main() -> None:
    global ICONS, ASSET_VERSION
    SCREENS.update(json.loads((DATA / "screens.json").read_text(encoding="utf-8")))
    import hashlib

    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(STATIC, DIST)
    h = hashlib.sha256()
    for f in ("styles.css", "app.js", "docs-ui.js", "fx.js"):
        h.update((STATIC / f).read_bytes())
    ASSET_VERSION = h.hexdigest()[:10]
    ICONS = (SITE / "partials" / "icons.svg").read_text(encoding="utf-8").split("\n", 1)[1].strip()

    solutions = json.loads((DATA / "solutions.json").read_text(encoding="utf-8"))
    home = json.loads((DATA / "home.json").read_text(encoding="utf-8"))
    build_home(solutions, home)
    page_urls = build_pages(solutions, home)
    build_solutions(solutions, home)
    doc_urls = build_docs()
    urls = ["/", *page_urls, "/solutions/"] + [f"/solutions/{s['slug']}/" for s in solutions] + doc_urls
    build_misc(urls)
    print(f"built {len(urls)} pages into {DIST.relative_to(ROOT)}/")


if __name__ == "__main__":
    os.chdir(ROOT)
    main()
