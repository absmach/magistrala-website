<p align="center">
  <img alt="Magistrala" src="site/static/assets/magistrala-wordmark.svg" width="360" />
</p>

<h1 align="center">Magistrala Website &amp; Documentation</h1>

<p align="center">
  Source for <a href="https://magistrala.absmach.eu">magistrala.absmach.eu</a> — the home of
  <a href="https://github.com/absmach/magistrala">Magistrala</a>, the open-source IoT platform for cloud and edge.
</p>

---

## Overview

A static site with no frontend framework or bundler. The pages use semantic HTML, one stylesheet and plain JavaScript.
Fonts (Geist, Geist Mono), icons, screenshots and the Mermaid renderer are all served locally.
There are no runtime CDN requests and no tracking.

- `/`: overview. A typographic hero over an animated flow of assets through FluxMQ and Atom to applications, the three pillars, a feature grid with close-ups of the real product, a security band, Solution Packs, a globe of deployments and a three-command quick start.
- `/platform/`: how it works. The model, the architecture, each capability in depth, deployment options and developer tooling.
- `/security/`: the security model. How a request is checked, tenancy and group hierarchies, identity and tokens, managed PKI, a per-protocol matrix and the safe defaults. Every claim is backed by the Atom, FluxMQ or Magistrala source; nothing post-quantum is claimed because none ships.
- `/get-started/`: from `git clone` to a first message over HTTP and MQTT, next steps and the FAQ.
- `/about/`: Abstract Machines, why Magistrala exists, and the three projects behind it (Magistrala, FluxMQ, Atom). Replaces the Blog link in the nav; the blog is linked from here and the footer.
- `/community/`: how to contribute, where to ask, the project history and who runs it in production.
- `/solutions/`: the eight Solution Packs, one page each.
- `/docs/`: the documentation portal, compiled from MDX in `content/docs/`. It has a sidebar, an on-this-page TOC, instant search (press `/`), copyable code blocks and themed Mermaid diagrams.
- **Theme**: light by default, with a dark toggle in the header that persists. The docs also follow the system setting.

## Run locally

Requires Python 3.10+ and Node (only for `npm run`).

```bash
npm run dev      # build into dist/ and serve it on http://127.0.0.1:3000
npm run check    # JS syntax + every internal link, image and #anchor in dist/
```

The build needs `markdown-it-py`, `mdit-py-plugins` and `PyYAML`. If they are not installed, `npm run build` installs
the pinned versions from `requirements-build.txt` into `.pydeps/`.

## Repository structure

```text
content/docs/          Documentation: MDX pages + Fumadocs-style meta.json navigation, images in img/ and diagrams/
data/solutions.json    Solution Pack pages (copy, screenshots, FAQ)
data/home.json         Home page FAQ, Solution Pack FAQ, protocol code samples
site/pages/*.html      Page bodies: home, platform, security, about, get-started, community
site/partials/         Icon sprite (Lucide, ISC)
site/static/           Copied to dist/ as-is: styles.css, app.js, fx.js (motion), docs-ui.js, assets/, screens/, screenshots/, logos/
scripts/build.py       Builds every page, the docs, search index, sitemap, robots.txt, llms.txt, llms-full.txt
scripts/check.py       Link and asset checker for dist/
scripts/screens.py     Crops data/screens-src/ captures into site/static/screens/*.webp (needs ImageMagick)
scripts/live.py        Figures that change over time, fetched on every build: deployments, countries and globe
                       points (deployments.absmach.eu), GitHub stars, years since 2015. Falls back to the
                       committed snapshot when offline; MG_OFFLINE=1 skips the network
scripts/globe_data.py  Rewrites the data/globe.json snapshot, including the land mask (needs Pillow, network)
scripts/og-card.html   Source for assets/og-image.png
```

### Writing docs

Add an `.mdx` file under `content/docs/` and list it in the folder's `meta.json`. The front matter needs a `title`, and
should have a `description`. Supported syntax:

- standard Markdown/GFM
- `<Callout type="info|warn" title="…">…</Callout>`
- `:::info … :::`
- ```` ```mermaid ```` diagrams

Link to other pages as `/docs/user-guide/...`. Reference images relative to the page, as `../img/...`. Heading anchors
follow GitHub's slug rules. Run `npm run check` before opening a pull request.

## Illustrations

The Security page, and the cloud-native sections on the Platform and home pages, explain themselves with small animations, all in the site's own look: flat cards, thin curved wires, ink and cobalt.

- CSS animations (`sx-*`, `mp`, `lane` in `styles.css`): the concept map, the per-transport lanes, the hero's request cards collecting stamps, the role cascading down a group tree, the permission check before and after a role is revoked, and a certificate's life from enrollment to revocation.
- Inline SVG with SMIL from `scripts/art.py`, placed with `{{art:name}}`: `atom-hub` (Security), where FluxMQ, the console, alarms and an AI agent each ask Atom and get an answer back; `cluster` (Platform and home), where a FluxMQ cluster scales out by one node, then rolls an upgrade through node 2 while its sessions move to the other nodes; `deploy-*` (Platform: one box, Kubernetes, edge, hybrid); and `safe-*` (Security: key rotation, sandboxed rules, stripped forged properties, audit trail, rate limits, self-hosting).

Every animation loops, follows the light/dark theme, and shows one still state when the visitor prefers reduced motion.

## Product screens

Pages show close-ups of the real UI, not whole pages: one widget, one table or one part of the rule canvas.
`{{shot:name|alt text|class}}` in `site/pages/*.html` becomes an `<img class="zshot">`, and the older
`{{screen:name|path label|alt text}}` adds a window frame. The sources in `data/screens-src/` are 2x captures of a local
Magistrala with the Smart Water Metering Solution Pack installed and simulated telemetry. `scripts/screens.py` crops
them; to add or change a screen, edit its table and run it. Its outputs and `data/screens.json` are committed, so the
normal build needs neither ImageMagick nor Pillow.

## Deployment

Cloudflare Workers static assets (`wrangler.jsonc`). There's no Worker code. Cloudflare builds from the connected
repository on every push to `main`:

- Build command: `npm run build`
- Deploy command: `npx wrangler deploy`

The deployment count, countries, globe points and GitHub stars are fetched during the build, so every deploy
shows current figures. Between deploys they stay as they were at the last build.

## License

Apache 2.0, the same as Magistrala. Fonts are under the SIL Open Font License 1.1, and icons are from
[Lucide](https://lucide.dev) under ISC.
