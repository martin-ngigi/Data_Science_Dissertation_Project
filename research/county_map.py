"""Turns a shapefile of Kenya's counties into the small outline file used by the dashboard map.
Usage: python county_map.py KenyaCounties.shp output.json   (needs shapely and pyshp; run once)
Source used: KenyaCounties.shp in the R package rKenyaCensus (Shelmith Kariuki, MIT licence), projected in UTM 37S."""
import json
import re
import sys

import shapefile
import shapely
from shapely.geometry import shape

from counties import NAMES

key = lambda s: re.sub(r"[^a-z]", "", s.lower())
codes = {key(n): int(c) for c, n in NAMES.items()} | {"keiyomarakwet": 28}
reader = shapefile.Reader(sys.argv[1])
found = {codes[key(r.record["county"])]: shapely.make_valid(shape(r.shape.__geo_interface__)) for r in reader.shapeRecords()}
assert sorted(found) == list(range(1, 48))
order = sorted(found)
# neighbours are simplified together so that no gaps open between them
simple = shapely.coverage_simplify(shapely.set_precision([found[c] for c in order], 1.0), 1500)
x0, y0, x1, y1 = shapely.total_bounds(simple)
scale = 800 / (x1 - x0)


def path(g):
    parts = [p for p in shapely.get_parts(g) if p.geom_type == "Polygon"]
    biggest = max(p.area for p in parts)
    out = ""
    for p in parts:
        if p.area < biggest * 0.002:
            continue  # tiny islets and slivers
        for ring in [p.exterior, *p.interiors]:
            pts = list(dict.fromkeys((round((x - x0) * scale, 1), round((y1 - y) * scale, 1)) for x, y in ring.coords))
            if len(pts) > 2:
                out += "M" + "L".join(f"{x:g} {y:g}" for x, y in pts) + "Z"
    return out


shapes = [{"code": c, "path": path(g)} for c, g in zip(order, simple)]
json.dump({"width": 800, "height": round((y1 - y0) * scale), "source": "County boundaries: rKenyaCensus (Shelmith Kariuki, MIT licence), simplified",
           "shapes": shapes}, open(sys.argv[2], "w"), separators=(",", ":"))
