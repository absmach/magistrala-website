#!/usr/bin/env python3
"""Prepare the product screens used on the marketing pages.

The sources in data/screens-src/ are 2x captures of a local Magistrala with
the Smart Water Metering Solution Pack installed and a simulated day of
telemetry: dashboards at a 1680 x 1000 viewport (3360 x 2000), forms and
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
    "z-flow": ("realtime.webp", "1330x650+592+400"),
    "z-gauge": ("kpi.webp", "1120x820+2150+390"),
    "z-alarms": ("realtime-alarms.webp", "1880x760+592+456"),
    "z-rules": ("rule-leak.webp", "2080x720+640+740"),
}

# Hue/saturation shift (ImageMagick -modulate) that moves the app's chart blues
# onto the site's cobalt accent. Greys are unaffected.
TINT = {
    "z-flow": "100,125,111",
    "z-gauge": "100,110,103",
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    sizes = {}
    for name, (src, crop) in SCREENS.items():
        cmd = ["magick", str(SRC / src)]
        if crop:
            cmd += ["-crop", crop, "+repage"]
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
