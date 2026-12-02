# DesertForestGen, after the user refined the desert half by hand (Tech, supplies, docks, roads, outposts, a small Arabic town, terrain and
# texture edits): the upper-right half is redone from it, mirrored across the anti-diagonal, in a European temperate style.
# - objects: every lower-left object except plants is mirrored (position, facing; buildings turned 90 degrees where the European
#   building's footprint lies the other way), Arabic templates swapped for European ones (OBJECTS); the upper right's old objects
#   (except plants and starts) are deleted first; drawbridges keep their deck on the quays (z corrected by the ground under the pivot);
# - roads: lower-left road segments mirrored with European types (ROADS), the upper right's old roads deleted;
# - water areas the user added in the lower left (a pond) mirrored;
# - terrain: where the user changed heights in the lower left (against the generated map, diff_base), the mirrored cells take those
#   heights, feathered; where the user repainted, the mirrored cells take the European counterpart (TEXTURES);
# - plants: the upper right keeps its woods except where they now stand on roads, buildings, Tech or supplies; desert plants are not
#   mirrored.
# Then reblend, cliff mapping (fit), save under a new name.
# Usage: desert_forest_europe_mirror.py <user map> <generated map before the user's edits (same size)> <out map> <work dir>
import json, math, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(HERE))
from wb_bridge import WorldBuilderBridge

user_map, base_map, out_map, work = sys.argv[1:5]
CELL, RAW = 10.0, 0.625
AXIS = 40.0  # objects this close to the mirror axis are shared, not mirrored
# Arabic -> European, with an extra turn (degrees) where the footprint lies the other way (geo.json half extents).
OBJECTS = {"MogadishuHouse01": ("GermanTownHouse2", 0), "MogadishuHouse04": ("GermanCotage01", 0), "MogadishuHouse05": ("GermanTownHouse1", 0),
           "MogadishuHouse07": ("Chalet", 90), "MogadishuHouse09": ("GermanCotage01", 0), "MogadishuHouse10": ("GermanTownHouse2", 0),
           "MogadishuHouse15": ("GermanPub02", 90), "MogadishuHouse16": ("GermanTownHouse1", 90), "MogadishuArchedHouse": ("GermanPub01", 90),
           "MogadishuDome": ("GermanPub01", 0), "MogadishuGarage": ("BarnShed", 0), "MogadishuGarage02": ("BarnShed", 0),
           "MogadishuShop01": ("GermanPub01", 0), "MogadishuShop02": ("GermanPub02", 0), "MogadishuSmallApartment": ("GermanTownHouse1", 0),
           "StanGasStation": ("GasStation", 0), "StanHanger01": ("BarnCoop", 90), "JunkDealerStand": ("Haystack", 0),
           "MarketVender01": ("Haystack", 0), "StoneWall06": ("StoneWall01", 0), "StoneWall06_Arch": ("StoneWall01", 0),
           "StoneWall06_Corner": ("StoneWall01_Column", 0)}
ROADS = {"TwoLaneOld": "TwoLaneDarkDotted", "DirtRoad": "DirtRoad2", "Sidewalk4": "Sidewalk"}
TEXTURES = {"SandMediumType3": "GrassMediumType21", "SandLargeType3Rocky&Grassy": "GrassMediumType30", "SandLargeType3Rocky3": "GrassMediumType30",
            "GrassMediumType32": "GrassMediumType6", "GrassLargeType2": "GrassLargeType1", "DirtMediumType10": "DirtType1",
            "DirtMediumType11": "DirtType1", "SandType4": "SandMediumType6", "SandMediumType13b": "SandMediumType6",
            "RocksMediumType1": "RocksType3", "RocksType5": "RocksType3", "CliffLargeType12": "CliffMediumType5b"}
PLANTS = ("Tree", "Bush", "Shrub")
geo = json.load(open(os.path.join(os.path.dirname(HERE), "town", "work", "gamedata", "geo.json")))
out = os.path.join(work, "europe_redo")
os.makedirs(out, exist_ok=True)
wb = WorldBuilderBridge(port=int(os.environ.get("TOWN_WB_PORT", 47810)), timeout=900)


def read(path):
    wb.call("map.new", width=32, height=32, discard_changes=True)
    info = wb.call("map.open", path=path, discard_changes=True)
    hm = info["heightmap"]
    rows = []
    while len(rows) < hm["y_extent"]:
        h = min(hm["y_extent"] - len(rows), 60000 // hm["x_extent"])
        rows += wb.call("terrain.get_heights", x0=0, y0=len(rows), w=hm["x_extent"], h=h)["heights"]
    names = [t["name"] for t in wb.call("map.usage")["textures"]]
    tex = np.full((hm["y_extent"] - 1, hm["x_extent"] - 1), "", object)
    for n in names:
        p = os.path.join(out, "_mask.png")
        wb.call("terrain.export_mask", kind="texture", texture=n, path=p, include_border=True)
        m = np.array(Image.open(p).convert("L"))[::-1] > 127
        tex[:m.shape[0], :m.shape[1]][m[:tex.shape[0], :tex.shape[1]]] = n
    return info, np.array(rows, np.float64), tex


binfo, zb, tb = read(base_map)
info, zu, tu = read(user_map)  # left open: the edits go into this one
hm = info["heightmap"]
B, N = hm["border"], hm["x_extent"] - 1
L = info["world"]["playable_max_x"]
assert hm["x_extent"] == hm["y_extent"] == binfo["heightmap"]["x_extent"], "square maps of the same size"


def mir(a):
    # Mirror an array across the anti-diagonal: element (iy, ix) takes (n - ix, n - iy), n = its last index.
    return a.T[::-1, ::-1]


def mpt(x, y):
    return L - y, L - x


def mangle(a):
    r = math.radians(a)
    return math.degrees(math.atan2(-math.cos(r), -math.sin(r))) % 360


def side(x, y):
    return (x + y - L) / math.sqrt(2)


# Terrain: the user's height edits, mirrored and feathered.
vy, vx = np.indices(zu.shape)
upper_v = (vx - B) + (vy - B) > (L / CELL)
changed = (np.abs(zu - zb) * RAW > 0.3) & ~upper_v
cm = mir(changed)
w = np.maximum(cm.astype(float), np.clip(ndimage.gaussian_filter(ndimage.binary_dilation(cm, iterations=2).astype(float), 1.5) * 1.3, 0, 1))
w = np.where(upper_v, w, 0)
znew = zu * (1 - w) + mir(zu) * w
top = 255 * hm["height_map_scale"]
hp = os.path.join(out, "heights.png")
Image.fromarray(np.round(np.clip(znew, 0, top) / top * 65535).astype(np.uint16)[::-1]).save(hp)
# Textures: the user's repaints, mirrored, in the European counterpart.
cy, cx = np.indices(tu.shape)
upper_c = (cx - B + 0.5) + (cy - B + 0.5) > (L / CELL)
tch = (tu != tb) & ~upper_c & (tu != "")
tm, tchm = mir(tu), mir(tch) & upper_c
paint = {}
for n in set(tm[tchm].tolist()):
    paint.setdefault(TEXTURES.get(n, n), np.zeros(tu.shape, bool))
    paint[TEXTURES.get(n, n)] |= tchm & (tm == n)
print(json.dumps({"height_vertices_copied": int((w > 0.5).sum()), "texture_cells": {k: int(v.sum()) for k, v in paint.items()}}))

wb.call("terrain.import_heightmap", path=hp, fit="exact", range=[0, top])
for n, m in sorted(paint.items(), key=lambda kv: -kv[1].sum()):
    p = os.path.join(out, f"paint_{n.replace('&', 'and')}.png")
    Image.fromarray((m[::-1] * 255).astype(np.uint8)).save(p)
    wb.call("terrain.import_mask", path=p, target="texture", texture=n, fit="exact")


def ground(x, y):
    fx, fy = x / CELL + B, y / CELL + B
    j, i = int(fx), int(fy)
    tx, ty = fx - j, fy - i
    return float(znew[i, j] * (1 - tx) * (1 - ty) + znew[i, j + 1] * tx * (1 - ty) + znew[i + 1, j] * (1 - tx) * ty + znew[i + 1, j + 1] * tx * ty) * RAW


# Objects.
objs = wb.call("objects.list", include_waypoints_and_roads=True, limit=50000)["objects"]
things = [o for o in objs if o["kind"] == "object"]
roads = [o for o in objs if o["kind"] == "road_point"]
segs = list(zip(roads[0::2], roads[1::2]))
dele = [o["id"] for o in things if side(o["x"], o["y"]) > AXIS and not o["template"].startswith(PLANTS)]
for a, b in segs:
    if side((a["x"] + b["x"]) / 2, (a["y"] + b["y"]) / 2) > 0:
        dele += [a["id"], b["id"]]
if dele:
    wb.call("objects.delete", ids=dele)
placed, kept_clear = [], []
for o in things:
    if side(o["x"], o["y"]) >= -AXIS or o["template"].startswith(PLANTS):
        continue
    t, turn = OBJECTS.get(o["template"], (o["template"], 0))
    x, y = mpt(o["x"], o["y"])
    z = o.get("z", 0) or 0
    if o["template"].startswith("IndustrialDrawBridge"):
        z = z + ground(o["x"], o["y"]) - ground(x, y)
    wb.call("objects.place", template=t, x=x, y=y, z=z, angle_deg=(mangle(o["angle_deg"]) + turn) % 360, owner=o["owner"])
    placed.append((t, x, y))
segs_new = []
for a, b in segs:
    if side((a["x"] + b["x"]) / 2, (a["y"] + b["y"]) / 2) >= 0:
        continue
    t = ROADS.get(a["template"], a["template"])
    pa, pb = mpt(a["x"], a["y"]), mpt(b["x"], b["y"])
    wb.call("roads.add", type=t, points=[list(pa), list(pb)])
    segs_new.append((t, pa, pb))
polys = []
for p in wb.call("polygons.list", include_points=True)["polygons"]:
    pts = p.get("points", [])
    if p.get("kind") == "water" and pts and all(side(q[0], q[1]) < -AXIS for q in pts):
        wb.call("polygons.add", kind="water", water_height=p["water_height"], points=[list(mpt(q[0], q[1])) for q in pts][::-1],
                name=(p.get("name") or "") + ("_eu" if p.get("name") else ""))
        polys.append(p["water_height"])

# Plants in the upper right that now stand on the new layout.
clear = []
for t, x, y in placed:
    r = max(geo.get(t, [30, 30])) + 25
    if t.startswith("Tech"):
        r = max(r, 90)
    if t.startswith("Supply"):
        r = max(r, 60 if "Pile" in t else 100)
    clear.append((x, y, r))


def near_road(x, y):
    for _, (ax, ay), (bx, by) in segs_new:
        dx, dy = bx - ax, by - ay
        tt = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy + 1e-9)))
        if math.hypot(x - ax - tt * dx, y - ay - tt * dy) < 45:
            return True
    return False


objs = wb.call("objects.list", include_waypoints_and_roads=False, limit=50000)["objects"]
gone = [o["id"] for o in objs if o["template"].startswith(PLANTS) and side(o["x"], o["y"]) > 0 and
        (any(math.hypot(o["x"] - x, o["y"] - y) < r for x, y, r in clear) or near_road(o["x"], o["y"]))]
if gone:
    wb.call("objects.delete", ids=gone)
blend = wb.call("terrain.reblend")
c = wb.call("terrain.cliff_map", repair="fit")
wb.call("map.save", path=out_map, overwrite=False)
counts = {}
for t, _, _ in placed:
    counts[t] = counts.get(t, 0) + 1
print(json.dumps({"deleted_upper_right": len(dele), "placed": len(placed), "templates": counts, "road_segments": len(segs_new),
                  "water_areas": polys, "plants_cleared": len(gone),
                  "blend": {k: blend.get(k) for k in ("three_way_tiles", "hard_edges")},
                  "cliffs": {k: c.get(k) for k in ("cliff_cells", "outside_u", "outside_v")}, "saved": out_map}))
