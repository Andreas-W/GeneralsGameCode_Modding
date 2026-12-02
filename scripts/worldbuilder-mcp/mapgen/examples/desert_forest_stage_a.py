# Stage A of DesertForestGen (8 players, 4 vs 4, naval): the user's template Templates\8pContinents4.map, its lower-left half mirrored
# across the anti-diagonal (x + y = playable size) onto the upper right, then the terrain from those heights, each half in its own style.
# The template: a sea at 1.25 (water 60) with a gentle shelf (25 to 58) along the inner coasts, an L-shaped continent at 62.5 with a
# plateau at 125 and a mountain block at 156 in the corner, two islets on the diagonal joined to the continent by drawbridges, four
# TempBuildingSize markers as starts (two on the plateau, two on the main land).
# - mirror: heights (z.T flipped both ways beyond the diagonal), starts and drawbridges; the islets straddle the diagonal and stay whole;
# - levels: main land and islets 76, plateau 120, mountains above 140 (the corner block); beaches where the template has a shelf in front
#   of the coast: 64 at the coast rising to the main land over 400 inland (gentle, so stage A keeps it as a slope), other coasts cliffs;
# - ramps as road hints across the plateau step, three per plateau, worked out on the lower-left one and mirrored;
# - stage A twice, with each half's cliff recipe and seed (plan halves), blended across the diagonal over seam_band with a wandering seam;
# - drawbridge quays at the deck height (68) and channels under them, as SnakeIslandsGen.
# Writes mock/ (heights, mock.json, layout.json, half.npy, desert_cells.npy, europe_cells.npy) and stageA/ (the blend).
# Usage: desert_forest_stage_a.py <plan.json> <template dir> <work dir>
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
plan_path, src, work = sys.argv[1:4]
plan = json.load(open(plan_path))
CELL, RAW = 10.0, 0.625
B, L = plan["border"], plan["playable_max"]
WATER = plan["water"]["height"]
BEACH, MAIN, HIGH = (l["z"] for l in plan["levels"])
DECK = 68.0
DRAW_HALF = 142.5
rng = np.random.default_rng(plan.get("seed", 1))

z = np.load(os.path.join(src, "heights_template.npy")).astype(np.float64) * RAW
ny, nx = z.shape
assert ny == nx, "the diagonal mirror needs a square map"
N = nx - 1  # vertex index of the far edge; (ix, iy) mirrors to (N - iy, N - ix) when the border is the same on all sides
yy, xx = np.indices(z.shape)
X, Y = (xx - B) * CELL, (yy - B) * CELL
upper = xx + yy > N
z = np.where(upper, z.T[::-1, ::-1], z)
FLOOR = float(np.median(z[z < 20]))


def mirror(x, y):
    return L - y, L - x


def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def field(sigma, r=rng):
    n = ndimage.gaussian_filter(r.standard_normal(z.shape), sigma)
    return n / (n.std() + 1e-9)


def cell(x, y):
    return int(round(y / CELL + B)), int(round(x / CELL + B))


objs = json.load(open(os.path.join(src, "mock.json")))["objects"]["objects"]
marks = [o for o in objs if o["template"] == "TempBuildingSize" and o["x"] + o["y"] < L]
# Team 1 (lower left) counterclockwise from the bottom edge: along the bottom left to right, then up the left edge; team 2 mirrored.
marks.sort(key=lambda o: (o["y"] > o["x"], o["x"] if o["y"] <= o["x"] else -o["y"]))
marks.sort(key=lambda o: math.atan2(o["y"], o["x"]))
starts = {}
for k, o in enumerate(marks):
    starts[f"Player_{k + 1}_Start"] = (o["x"], o["y"])
    starts[f"Player_{k + 1 + len(marks)}_Start"] = mirror(o["x"], o["y"])
draws = []
for o in objs:
    if o["template"].startswith("IndustrialDrawBridge") and o["x"] + o["y"] < L:
        draws.append({"template": o["template"], "x": o["x"], "y": o["y"], "angle_deg": o["angle_deg"]})
        mx, my = mirror(o["x"], o["y"])
        # A direction (c, s) mirrors to (-s, -c).
        a = math.radians(o["angle_deg"])
        draws.append({"template": o["template"], "x": mx, "y": my, "angle_deg": math.degrees(math.atan2(-math.cos(a), -math.sin(a))) % 360})

# Levels and beaches.
land = z > 30
shelf = ~land & (z > 20)
mount = z > 140
plateau = (z > 95) & ~mount
coast = land & ndimage.binary_dilation(~land)
shelf_coast = coast & ndimage.binary_dilation(shelf, iterations=4)
_, (cy, cx) = ndimage.distance_transform_edt(~coast, return_indices=True)
coast_in = ndimage.distance_transform_edt(land) * CELL
beach_zone = land & ~plateau & ~mount & shelf_coast[cy, cx] & (coast_in < 400)
beach_zone = ndimage.binary_opening(beach_zone, iterations=2)
along = ndimage.gaussian_filter(beach_zone.astype(float), 4)
zm = np.where(land, MAIN, np.minimum(z, WATER - 2))
zm = np.where(plateau, HIGH, zm)
zm = np.where(mount, 175.0, zm)
zb = BEACH + (MAIN - BEACH) * smoothstep((coast_in - 80) / 320)
zm = np.where(land & ~plateau & ~mount, MAIN + (zb - MAIN) * np.where(beach_zone, 1.0, along * 0.0), zm)

# Ramps across the plateau step on the lower-left plateau, mirrored.
step = plateau & ndimage.binary_dilation(land & ~plateau & ~mount, iterations=1) & ~upper
d_sea = ndimage.distance_transform_edt(land) * CELL
far = np.ones(z.shape, bool)
for sx, sy in starts.values():
    far &= np.hypot(X - sx, Y - sy) > 380
far &= ndimage.distance_transform_edt(~mount) * CELL > 250
far &= (X > 250) & (Y > 250)  # the plateau runs into the map edge; a ramp there stood in the border
cand =np.argwhere(step & (d_sea > 250) & far)
sdh = ndimage.gaussian_filter((ndimage.distance_transform_edt(plateau) - ndimage.distance_transform_edt(~plateau)) * CELL, 3)
ghy, ghx = np.gradient(sdh)
roads, ramps = [], []
pts = cand.astype(float)
c = pts.mean(0)
u = np.linalg.svd(pts - c, full_matrices=False)[2][0]
proj = (pts - c) @ u
for q in plan.get("ramp_quantiles", [0.1, 0.5, 0.9]):
    i, j = cand[np.argmin(abs(proj - np.quantile(proj, q)))]
    nrm = math.hypot(ghx[i, j], ghy[i, j]) + 1e-9
    ux, uy = ghx[i, j] / nrm, ghy[i, j] / nrm
    x, y = X[i, j], Y[i, j]
    for (px, py), (vx, vy) in [((x, y), (ux, uy)), (mirror(x, y), (-uy, -ux))]:
        roads += [{"kind": "road_point", "template": "hint", "x": px - 110 * vx, "y": py - 110 * vy},
                  {"kind": "road_point", "template": "hint", "x": px + 110 * vx, "y": py + 110 * vy}]
        ramps.append([round(px), round(py)])
print(json.dumps({"ramps": ramps, "beach_cells": int(beach_zone.sum()), "plateau_cells": int(plateau.sum()), "mountain_cells": int(mount.sum())}))

out = os.path.join(work, "mock")
os.makedirs(out, exist_ok=True)
np.save(os.path.join(out, "heights_new.npy"), np.clip(np.round(zm / RAW), 0, 255 * plan["height_scale"]).astype(np.float32))
Image.fromarray(np.zeros((ny - 1, nx - 1), np.uint8)).save(os.path.join(out, "passability.png"))
ends = []
for d in draws:
    a = math.radians(d["angle_deg"])
    ends += [(d["x"] + s * DRAW_HALF * math.cos(a), d["y"] + s * DRAW_HALF * math.sin(a)) for s in (-1, 1)]
mock = [{"kind": "waypoint", "template": "Waypoint", "waypoint_name": k, "x": x, "y": y} for k, (x, y) in starts.items()]
mock += [{"kind": "waypoint", "template": "Waypoint", "waypoint_name": f"BridgeEnd{k}", "x": x, "y": y} for k, (x, y) in enumerate(ends)]
mock += roads
json.dump({"objects": {"objects": mock}}, open(os.path.join(out, "mock.json"), "w"), indent=1)
json.dump({"starts": starts, "drawbridges": [dict(d, deck=DECK) for d in draws], "ramps": ramps}, open(os.path.join(out, "layout.json"), "w"), indent=1)

# Halves: 1 = Europe (upper right), 0 = desert, blended over seam_band; the seam wanders so the islets split along a natural line.
band = plan["halves"]["seam_band"]
seam = (X + Y - L) / math.sqrt(2) + 120 * field(30) + 40 * field(8)
half = smoothstep(seam / band + 0.5)
np.save(os.path.join(out, "half.npy"), half.astype(np.float32))
hc = (half[:-1, :-1] + half[1:, 1:]) / 2
np.save(os.path.join(out, "europe_cells.npy"), hc >= 0.5)
np.save(os.path.join(out, "desert_cells.npy"), hc < 0.5)

zs = {}
for name in ("desert", "europe"):
    h = plan["halves"][name]
    p = dict(plan, seed=h["seed"], styles=dict(plan["styles"], cliff_params=h["cliff_params"]))
    pp = os.path.join(work, f"plan_{name}.json")
    json.dump(p, open(pp, "w"), indent=1)
    subprocess.run([sys.executable, os.path.join(HERE, "terrain_from_mockup.py"), pp, os.path.join(out, "heights_new.npy"),
                    os.path.join(out, "mock.json"), os.path.join(out, "passability.png"), os.path.join(work, f"stageA_{name}")], check=True)
    zs[name] = np.load(os.path.join(work, f"stageA_{name}", "heights_world.npy")).astype(np.float64)
za = zs["desert"] * (1 - half) + zs["europe"] * half

# Coasts for ships (plan "coast"; user: smooth shorelines, seafloor for navy). The waterline follows a smoothed outline of the land
# (more on beaches, less on cliffs so they keep their shape): beaches ease from their ground down to the water over beach_in;
# land sticking out past a cliff's smoothed outline is cut, small inlets are filled just above the water. The seabed is the navy
# skill's profile, depth * sin(min(d / ramp, 1) * 90 degrees) from the smoothed waterline, with a longer ramp off beaches; off cliffs
# the deeper of the two stays, so their underwater faces keep dropping. Stage A had reached full depth within 10 to 20 cells.
cst = plan["coast"]
land = za >= WATER
coast_l = land & ndimage.binary_dilation(~land)
_, (ky, kx) = ndimage.distance_transform_edt(~coast_l, return_indices=True)
typ_b = ndimage.gaussian_filter(beach_zone[ky, kx].astype(float), 4)
# The waterline is the zero line of the land's signed distance, smoothed as a continuous field: a distance taken from a thresholded,
# smoothed mask still stepped from cell to cell (v2, "too jagged").
sd_raw = (ndimage.distance_transform_edt(land) - ndimage.distance_transform_edt(~land)) * CELL
sd = ndimage.gaussian_filter(sd_raw, cst["beach_sigma"]) * typ_b + ndimage.gaussian_filter(sd_raw, cst["cliff_sigma"]) * (1 - typ_b)
ramp = (cst["ramp_cliff"] * (1 - typ_b) + cst["ramp_beach"] * typ_b) * CELL
depth = WATER - cst["floor"]
z_sea = WATER - 0.75 - (depth - 0.75) * np.sin(np.clip(-sd / ramp, 0, 1) * math.pi / 2)
base = np.maximum(za, BEACH)
# Ease-out from the water (t * (2 - t)): the beach leaves the water at a definite slope. A smoothstep left it flat at the waterline,
# where height rounding made the waterline wander.
tb = np.clip(sd / cst["beach_in"], 0, 1)
z_beach = np.where(sd >= 0, WATER + 0.75 + (base - WATER - 0.75) * tb * (2 - tb), z_sea)
z_cliff = np.where(sd >= 0, np.maximum(za, WATER + 1.5), np.minimum(za, z_sea))
near = sd < cst["beach_in"]
za = np.where(near, z_beach * typ_b + z_cliff * (1 - typ_b), za)
print(json.dumps({"coast": {"beach_shore_cells": int((coast_l & (typ_b > 0.5)).sum()), "cliff_shore_cells": int((coast_l & (typ_b <= 0.5)).sum())}}))

# Drawbridge quays and channels.
for o in draws:
    a = math.radians(o["angle_deg"])
    t = (X - o["x"]) * math.cos(a) + (Y - o["y"]) * math.sin(a)
    s = -(X - o["x"]) * math.sin(a) + (Y - o["y"]) * math.cos(a)
    at = np.abs(t)
    ws = 1 - smoothstep((np.abs(s) - 45) / 60)
    wt = 1 - smoothstep((at - 170) / 110)
    target = np.where(at >= 120, DECK, WATER - 14 + (DECK - WATER + 14) * smoothstep((at - 95) / 25))
    quay = za + (target - za) * ws * wt
    za = np.where(at < 95, np.minimum(za, WATER - 18 + (za - WATER + 18) * (1 - ws)), quay)
# Ground below the water that is not joined to the sea: puddles behind the beaches (the beach's flat 64 strip with stage A's noise).
wet, nw = ndimage.label(za < WATER)
sizes = ndimage.sum(np.ones(z.shape), wet, range(1, nw + 1))
sea_id = int(np.argmax(sizes)) + 1
za = np.where((wet > 0) & (wet != sea_id), WATER + 1.5, za)
print(json.dumps({"puddles_filled": int(nw - 1), "puddle_vertices": int(((wet > 0) & (wet != sea_id)).sum())}))
TOP = 255 * RAW * plan["height_scale"]
step_h = TOP / 255
za = np.round(np.clip(za, 0, TOP) / step_h) * step_h
st =os.path.join(work, "stageA")
os.makedirs(st, exist_ok=True)
np.save(os.path.join(st, "heights_world.npy"), za.astype(np.float32))
Image.fromarray(np.round(za / TOP * 65535).astype(np.uint16)[::-1]).save(os.path.join(st, "heights.png"))
gy, gx = np.gradient(za, CELL)
slv = np.hypot(gx, gy)
imp = np.maximum.reduce([slv[:-1, :-1], slv[1:, :-1], slv[:-1, 1:], slv[1:, 1:]]) >= 0.4
Image.fromarray((imp[::-1] * 255).astype(np.uint8)).save(os.path.join(st, "impassable.png"))
rep = {"ramps": []}
for name in ("desert", "europe"):
    r = json.load(open(os.path.join(work, f"stageA_{name}", "report.json")))
    side = 0 if name == "desert" else 1
    rep["ramps"] += [x for x in r["ramps"] if (x["at"][0] + x["at"][1] > L) == bool(side)]
    rep[f"cut_off_{name}"] = r.get("cut_off")
json.dump(rep, open(os.path.join(st, "report.json"), "w"), indent=1)
print(json.dumps({"starts": {k: [round(v[0]), round(v[1])] for k, v in starts.items()},
                  "drawbridges": [[round(d["x"]), round(d["y"]), round(d["angle_deg"], 1)] for d in draws], "ramps_kept": len(rep["ramps"])}))
