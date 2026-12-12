#!/usr/bin/env python3
"""Prepare the product screens used on the marketing pages.

The sources in data/screens-src/ are 2x captures of a local Magistrala with
the Smart Water Metering Solution Pack installed and a simulated day of
telemetry (smart-city.png: the Smart City pack): dashboards at a 1680 x 1000 viewport (3360 x 2000), forms and
tables at 1280 x 800 (2560 x 1600) so their text stays legible when shown
small. This crops away the app's sidebar and breadcrumb bar and writes sharp
WebP files into site/static/screens/.
The site draws its own window frame around them. Needs ImageMagick (`magick`).
Outputs are committed, so this only runs when a source capture changes.
"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "screens-src"
OUT = ROOT / "site" / "static" / "screens"

# The sidebar is 512 px wide and the breadcrumb bar 118 px tall at 2x.
WIDE = 3360 - 512  # 1680-px viewport captures

# name: (source, crop WxH+X+Y)
SCREENS = {
    "dash-map": ("map.webp", f"{WIDE}x1882+512+118"),
    # Close-ups: one widget or one table, not a whole page.
    "z-gauge": ("kpi.webp", "1120x820+2150+390"),
    "z-alarms": ("realtime-alarms.webp", "1880x760+592+456"),
    "z-rules": ("rule-lua.webp", "2420x640+280+880"),
    # Smart City dashboard (2x, 2367 x 1615): bar chart, district map and gauge, below their titles.
    "z-bars": ("smart-city.png", "1082x312+1194+206"),
    "z-polygon": ("smart-city.png", "900x404+1378+642"),
    "z-dial": ("smart-city.png", "560x420+1080+1196"),
    "z-area": ("industrial-gateway.png", "866x400+100+212"),
    "z-count": ("smart-water.png", "690x372+78+868"),
}

# Demo values swapped in a close-up: (cover WxH+X+Y, text, right edge x, baseline y, point size).
# The Smart Water demo has two simulated meters; the card shows a city-scale demo fleet instead.
# Drawn in Inter Bold, the console's typeface. Needs the Inter font (texlive-fontsextra or similar).
INTER_BOLD = "/usr/share/texmf-dist/fonts/opentype/public/inter/Inter-Bold.otf"
NUMBER = {
    "z-count": ("110x96+500+92", "12,480", 662, 176, 80),
}

# Hue/saturation shift (ImageMagick -modulate) that moves the app's chart blues
# onto the site's cobalt accent. Greys are unaffected.
TINT = {
    "z-gauge": "100,110,103",
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    sizes = {}
    for name, (src, crop) in SCREENS.items():
        cmd = ["magick", str(SRC / src)]
        if crop:
            cmd += ["-crop", crop, "+repage"]
        if name in NUMBER:
            cover, text, right, base, size = NUMBER[name]
            w, h, x, y = (int(v) for v in cover.replace("+", "x").split("x"))
            label = subprocess.run(
                ["magick", "-background", "none", "-fill", "#0b0c0f", "-font", INTER_BOLD, "-pointsize", str(size),
                 f"label:{text}", "-trim", "-format", "%wx%h", "info:"], capture_output=True, text=True, check=True
            ).stdout
            lw, lh = (int(v) for v in label.split("x"))
            cmd += ["-fill", "white", "-draw", f"rectangle {x},{y} {x + w},{y + h}",
                    "(", "-background", "none", "-fill", "#0b0c0f", "-font", INTER_BOLD, "-pointsize", str(size),
                    f"label:{text}", "-trim", "+repage", ")",
                    "-geometry", f"+{right - lw}+{base - lh}", "-composite"]
        if name in TINT:
            cmd += ["-modulate", TINT[name]]
        cmd += ["-resize", "2400x>", "-quality", "82", "-define", "webp:method=6", str(OUT / f"{name}.webp")]
        subprocess.run(cmd, check=True)
        dims = subprocess.run(
            ["magick", "identify", "-format", "%wx%h", str(OUT / f"{name}.webp")], capture_output=True, text=True
        ).stdout
        print(f"{name}.webp {dims} {(OUT / f'{name}.webp').stat().st_size // 1024} KB")
        sizes[name] = [int(v) for v in dims.split("x")]
    (ROOT / "data" / "screens.json").write_text(json.dumps(sizes, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
