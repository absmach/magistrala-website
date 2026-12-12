#!/usr/bin/env python3
"""Refresh data/globe.json: the land mask and deployment points for the home page globe.

Land outline: Natural Earth 1:110m via world-atlas (public domain).
Deployments: the public map at deployments.absmach.eu, aggregated to one
point per ~0.5 degree cell. Only coordinates and counts are kept.
Needs Pillow and network access; the output is committed.
"""
import base64
import collections
import json
import re
import urllib.request
from pathlib import Path


LAND = "https://cdn.jsdelivr.net/npm/world-atlas@2/land-110m.json"
DEPLOYMENTS = "https://deployments.absmach.eu/"
OUT = Path(__file__).resolve().parent.parent / "data" / "globe.json"
W, H = 360, 180
SHORT = {
    "United States of America": "United States",
    "United Kingdom of Great Britain and Northern Ireland": "United Kingdom",
    "Taiwan (Province of China)": "Taiwan",
    "Korea (the Republic of)": "South Korea",
    "Netherlands (Kingdom of the)": "Netherlands",
    "Viet Nam": "Vietnam",
}


def get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (site build)"})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8")


def land_mask() -> str:
    from PIL import Image, ImageDraw  # only needed to redraw the land mask

    topo = json.loads(get(LAND))
    (sx, sy), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
    arcs = []
    for arc in topo["arcs"]:
        x = y = 0
        pts = []
        for dx, dy in arc:
            x += dx
            y += dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)
    img = Image.new("1", (W * 4, H * 4), 0)
    draw = ImageDraw.Draw(img)
    for geom in topo["objects"]["land"]["geometries"]:
        polys = geom["arcs"] if geom["type"] == "MultiPolygon" else [geom["arcs"]]
        for poly in polys:
            for k, ring in enumerate(poly):
                pts = []
                for i in ring:
                    pts += arcs[i] if i >= 0 else arcs[~i][::-1]
                xy = [((lon + 180) / 360 * W * 4, (90 - lat) / 180 * H * 4) for lon, lat in pts]
                draw.polygon(xy, fill=1 if k == 0 else 0)
    img = img.resize((W, H), Image.Resampling.BOX)
    return base64.b64encode(img.tobytes()).decode("ascii")


def deployments() -> dict:
    page = get(DEPLOYMENTS)
    rows = re.findall(r"\{[^{}]*\"latitude\"[^{}]*\}", page)
    cells: collections.Counter = collections.Counter()
    countries: collections.Counter = collections.Counter()
    for raw in rows:
        try:
            row = json.loads(raw)
            lat, lon = float(row["latitude"]), float(row["longitude"])
        except (ValueError, KeyError, TypeError):
            continue
        cells[(round(lat * 2) / 2, round(lon * 2) / 2)] += 1
        countries[SHORT.get(row.get("country", ""), row.get("country", ""))] += 1
    return {
        "total": sum(cells.values()),
        "countries": [[c, n] for c, n in countries.most_common() if c],
        "points": [[lat, lon, n] for (lat, lon), n in sorted(cells.items(), key=lambda kv: -kv[1])],
    }


def main() -> None:
    data = {"w": W, "h": H, "land": land_mask(), **deployments()}
    OUT.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{data['total']} deployments, {len(data['countries'])} countries, {len(data['points'])} points -> {OUT}")


if __name__ == "__main__":
    main()
