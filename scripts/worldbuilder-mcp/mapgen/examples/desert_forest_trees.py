# DesertForestGen, stage C: plants per half, after the references' mixes and densities (map.usage on them: Golden Oasis about 17 plants
# per million square units, Cairo Commandos 39, Leipzig Lowlands and Heartland Shield 57):
# - desert (lower left), few: palm groves of Golden Oasis's mix by the water, single palms along the beaches, a thin scatter of palms and
#   bushes inland;
# - Europe (upper right), forest: dense woods on the forest floor the painter laid (GrassMediumType13Leaves, read back from the map),
#   Leipzig Lowlands' dogwoods with Heartland Shield's spruces (more spruce on the plateau and the mountains), a fringe of single trees
#   around each wood, copses on open ground where a noise is high, and a scatter over open grass.
# Kept clear: the starts (to START_CLEAR, thinning in to START_FADE), the roads (ROAD_CLEAR from their centre line), the drawbridges and
# quays, the ramps, steep dry ground and its edge, water.
# Places through the second WorldBuilder and saves; writes stageC/trees.json and trees.png.
# Usage: desert_forest_trees.py <plan.json> <work dir (mapgen_work)> [--place]
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(HERE))
from wb_bridge import WorldBuilderBridge

plan_path, work = sys.argv[1:3]
plan = json.load(open(plan_path))
WATER, B, CELL = plan["water"]["height"], plan["border"], 10.0
MAIN, HIGH = plan["levels"][1]["z"], plan["levels"][2]["z"]
START_CLEAR, START_FADE, ROAD_CLEAR = 360.0, 540.0, 45.0
PALMS = {"TreePalm1short": 76, "TreePalm03": 58, "TreePalm04": 47, "TreePalm2": 43, "TreePalm1": 30, "TreePalm2short": 24,
         "TreeWillow03": 21, "TreeWillow02": 11}
DESERT_SCATTER = {"TreePalm1short": 3, "TreePalm2": 2, "Bush10": 3, "Bush11": 3}
WOOD = {"TreeDogwood5": 134, "TreeDogwood8": 107, "TreeDogwood7": 97, "TreeDogwood6": 82, "TreeDogwood2": 73, "TreeSpruce": 120,
        "TreeSpruce03": 40, "TreeOakFall4": 23}
HIGH_WOOD = {"TreeSpruce": 349, "TreeSpruce03": 80, "TreeSpruce04": 35, "TreeDogwood5": 60, "TreeDogwood7": 40}
EU_SCATTER = {"TreeDogwood5": 3, "TreeDogwood2": 2, "TreeSpruce": 2, "Bush11": 2}
rng = np.random.default_rng(plan.get("seed", 1) + 23)

wb = WorldBuilderBridge(port=int(os.environ.get("TOWN_WB_PORT", 47810)), timeout=900)
wb.call("map.new", width=32, height=32, discard_changes=True)
info = wb.call("map.open", path=plan["map"], discard_changes=True)
hm = info["heightmap"]
rows = []
while len(rows) < hm["y_extent"]:
    h = min(hm["y_extent"] - len(rows), 60000 // hm["x_extent"])
    rows += wb.call("terrain.get_heights", x0=0, y0=len(rows), w=hm["x_extent"], h=h)["heights"]
z = np.array(rows, np.float64) * 0.625  # heights after the roads flattened their ground
zc = (z[:-1, :-1] + z[1:, :-1] + z[:-1, 1:] + z[1:, 1:]) / 4
cs = np.maximum.reduce([np.abs(z[1:, 1:] - z[:-1, :-1]), np.abs(z[1:, :-1] - z[:-1, 1:]), np.abs(z[1:, :-1] - z[:-1, :-1]),
                        np.abs(z[:-1, 1:] - z[:-1, :-1])]) / CELL
shape = zc.shape
cy, cx = np.indices(shape)
X, Y = (cx - B + 0.5) * CELL, (cy - B + 0.5) * CELL
leaves_png = os.path.join(work, "stageC", "leaves.png")
os.makedirs(os.path.dirname(leaves_png), exist_ok=True)
wb.call("terrain.export_mask", kind="texture", texture="GrassMediumType13Leaves", path=leaves_png, include_border=True)
lv = np.array(Image.open(leaves_png).convert("L"))[::-1] > 127
leaves = np.zeros(shape, bool)
leaves[:min(shape[0], lv.shape[0]), :min(shape[1], lv.shape[1])] = lv[:shape[0], :shape[1]]
objs = wb.call("objects.list", include_waypoints_and_roads=True, limit=20000)["objects"]


def noise(size):
    n = ndimage.gaussian_filter(rng.standard_normal(shape), size)
    return n / (n.std() + 1e-9)


def pick(mix):
    names = list(mix)
    w = np.array([mix[n] for n in names], float)
    return names[rng.choice(len(names), p=w / w.sum())]


half = np.load(os.path.join(work, "mock", "half.npy"))
eu = ((half[:-1, :-1] + half[1:, 1:]) / 2) >= 0.5
de = ~eu
land = zc >= WATER + 1.5
steep = (cs >= 0.35) & (zc >= WATER + 3)
d_steep = ndimage.distance_transform_edt(~steep) * CELL
d_sea = ndimage.distance_transform_edt(zc >= WATER) * CELL
ok = land & (d_steep > 25)
# Roads: rasterise each segment of road points (they come in pairs).
road_img = Image.new("L", (shape[1], shape[0]), 0)
dr = ImageDraw.Draw(road_img)
rp = [o for o in objs if o["kind"] == "road_point"]
for a, b in zip(rp[0::2], rp[1::2]):
    dr.line([(a["x"] / CELL + B - 0.5, a["y"] / CELL + B - 0.5), (b["x"] / CELL + B - 0.5, b["y"] / CELL + B - 0.5)], fill=255, width=1)
road = np.array(road_img) > 0
ok &= ndimage.distance_transform_edt(~road) * CELL > ROAD_CLEAR
starts = [(o["x"], o["y"]) for o in objs if o["kind"] == "waypoint" and o.get("waypoint_name", "").startswith("Player_")]
d_start = np.full(shape, 1e9)
for sx, sy in starts:
    d_start = np.minimum(d_start, np.hypot(X - sx, Y - sy))
start_w = np.clip((d_start - START_CLEAR) / (START_FADE - START_CLEAR), 0, 1)
ok &= d_start > START_CLEAR
layout = json.load(open(os.path.join(work, "mock", "layout.json")))
for d in layout["drawbridges"]:
    a = math.radians(d["angle_deg"])
    t = np.abs((X - d["x"]) * math.cos(a) + (Y - d["y"]) * math.sin(a))
    s = np.abs(-(X - d["x"]) * math.sin(a) + (Y - d["y"]) * math.cos(a))
    ok &= ~((t < 320) & (s < 100))
for r in layout["ramps"]:
    ok &= np.hypot(X - r[0], Y - r[1]) > 120
high = zc > (MAIN + HIGH) / 2

trees, grid = [], {}


def add(x, y, mix, sp):
    gx, gy = int(x // 40), int(y // 40)
    for i in range(gx - 1, gx + 2):
        for j in range(gy - 1, gy + 2):
            for a, b in grid.get((i, j), ()):
                if (x - a) ** 2 + (y - b) ** 2 < sp * sp:
                    return
    grid.setdefault((gx, gy), []).append((x, y))
    trees.append({"template": pick(mix), "x": round(float(x), 1), "y": round(float(y), 1), "angle_deg": round(float(rng.uniform(0, 360)), 1)})


def fill(mask, mix, sp, step, keep):
    k = max(1, int(step / CELL))
    pts = np.argwhere(mask[::k, ::k]) * k
    rng.shuffle(pts)
    for i, j in pts:
        if rng.random() > keep * start_w[i, j]:
            continue
        x, y = X[i, j] + rng.uniform(-step / 2, step / 2), Y[i, j] + rng.uniform(-step / 2, step / 2)
        ii, jj = int(y / CELL + B - 0.5), int(x / CELL + B - 0.5)
        if 0 <= ii < shape[0] and 0 <= jj < shape[1] and mask[ii, jj]:
            add(x, y, mix if callable(mix) is False else mix(ii, jj), sp)


# Desert: few.
grove = de & ok & (noise(9) > 1.5) & (d_sea < 700)
fill(grove, PALMS, 28, 20, 0.45)
fill(de & ok & (zc < WATER + 8) & (noise(5) > 0.6), PALMS, 70, 30, 0.12)
fill(de & ok & ~grove, DESERT_SCATTER, 120, 40, 0.025)
n_de = len(trees)
# Europe: woods on the forest floor, a fringe around them, scatter.
wood = eu & ok & leaves
fill(wood & ~high, WOOD, 20, 10, 0.75)
fill(wood & high, HIGH_WOOD, 20, 10, 0.75)
fringe = eu & ok & ~leaves & (ndimage.distance_transform_edt(~leaves) * CELL < 70)
fill(fringe, WOOD, 32, 20, 0.35)
# Copses on open ground: the forest floor lies mostly on the plateau and in the corner, which left the main land bare.
copse = eu & ok & ~leaves & ~fringe & (noise(10) > 1.1)
fill(copse, WOOD, 24, 10, 0.5)
fill(eu & ok & ~leaves & ~fringe & ~copse, EU_SCATTER, 70, 30, 0.07)
n_eu = len(trees) - n_de
counts = {}
for t in trees:
    counts[t["template"]] = counts.get(t["template"], 0) + 1
print(json.dumps({"desert": n_de, "europe": n_eu, "templates": counts}))
out = os.path.join(work, "stageC")
json.dump(trees, open(os.path.join(out, "trees.json"), "w"), indent=0)
im = Image.fromarray(np.where(land, np.where(eu, 150, 200), 40).astype(np.uint8)[::-1]).convert("RGB")
d = ImageDraw.Draw(im)
for t in trees:
    d.point((t["x"] / CELL + B, shape[0] - 1 - (t["y"] / CELL + B)), fill=(0, 140, 0))
im.resize((shape[1] * 2, shape[0] * 2)).save(os.path.join(out, "trees.png"))
if "--place" in sys.argv:
    for t in trees:
        wb.call("objects.place", **t)
    wb.call("map.save", path=plan["map"], overwrite=True)
    print("placed and saved", plan["map"])
