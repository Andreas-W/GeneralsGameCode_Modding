# DesertForestGen, stage D roads, routed over the terrain (roads.route) through the second WorldBuilder. Per team, worked out on the
# lower-left side and mirrored across the anti-diagonal (each mirrored road is routed on its own, so it follows its own terrain):
# - main roads: each main-land base to its drawbridge's quay, and a coast road from one drawbridge to the other along the main land (a hub
#   in between, the main land nearest the quays' middle, sat in the bay's corner and bent the road into a detour);
# - base roads: the plateau bases to their main-land neighbours over the plateau ramps, and the two plateau bases to each other (a spur
#   from the middle ramp ran along the plateau edge and joined nothing new). Together a ring through all four bases and both bridges;
# - islet roads: from each drawbridge's islet end to the islet's middle, in the style of that drawbridge's half.
# Road types per half after the references: desert TwoLaneOld / DirtRoad (Golden Oasis), Europe TwoLaneDarkDotted / DirtRoad2
# (Leipzig Lowlands, Heartland Shield). Roads flatten the ground under them, so cliff mapping is redone (fit) before saving.
# Writes stageD/roads.json (the routes asked for and the road points made).
# Usage: desert_forest_roads.py <plan.json> <work dir (mapgen_work)>
import json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(HERE))
from wb_bridge import WorldBuilderBridge, WorldBuilderError

plan_path, work = sys.argv[1:3]
plan = json.load(open(plan_path))
CELL, B, L = 10.0, plan["border"], plan["playable_max"]
MAIN, HIGH = plan["levels"][1]["z"], plan["levels"][2]["z"]
TYPES = {"desert": {"main": "TwoLaneOld", "minor": "DirtRoad"}, "europe": {"main": "TwoLaneDarkDotted", "minor": "DirtRoad2"}}
layout = json.load(open(os.path.join(work, "mock", "layout.json")))
starts = layout["starts"]
z = np.load(os.path.join(work, "heights_world.npy")).astype(np.float64)


def mirror(p):
    return [L - p[1], L - p[0]]


def lower(p):
    return p[0] + p[1] < L


# Team 1's pieces (lower left).
t1 = {k: v for k, v in starts.items() if lower(v)}
on_plateau = {k: z[int(round(v[1] / CELL + B)), int(round(v[0] / CELL + B))] > (MAIN + HIGH) / 2 for k, v in t1.items()}
draws = [d for d in layout["drawbridges"] if lower((d["x"], d["y"]))]


def bridge_ends(d):
    a = math.radians(d["angle_deg"])
    e = [[d["x"] + s * 150 * math.cos(a), d["y"] + s * 150 * math.sin(a)] for s in (-1, 1)]
    # The continent end is the one farther from the diagonal.
    e.sort(key=lambda p: p[0] + p[1])
    return e[0], e[1]  # (continent quay, islet end)


quays = [bridge_ends(d)[0] for d in draws]
islet_ends = [bridge_ends(d)[1] for d in draws]
ramps = [r for r in layout["ramps"] if lower(r)]


def nearest(pts, p):
    return min(pts, key=lambda q: math.dist(q, p))


mains = [k for k in t1 if not on_plateau[k]]
highs = [k for k in t1 if on_plateau[k]]
routes = []
# Main roads: each main-land base to the nearest quay; the coast road quay to quay.
for k in mains:
    routes.append(("main", t1[k], nearest(quays, t1[k]), None))
routes.append(("main", quays[0], quays[1], None))
# Base roads: each plateau base to its nearest main-land base over the ramp nearest the pair, plateau base to plateau base.
for k in highs:
    m = min(mains, key=lambda n: math.dist(t1[n], t1[k]))
    r = min(ramps, key=lambda r: math.dist(r, t1[k]) + math.dist(r, t1[m]))
    routes.append(("minor", t1[k], t1[m], [r]))
if len(highs) == 2:
    routes.append(("minor", t1[highs[0]], t1[highs[1]], None))
# Islet roads: islet end to islet middle (the middle of the two drawbridges' islet ends, team 1's end and its mirror).
for e in islet_ends:
    me = mirror(e)
    routes.append(("main", e, [(e[0] + me[0]) / 2, (e[1] + me[1]) / 2], None))

wb = WorldBuilderBridge(port=int(os.environ.get("TOWN_WB_PORT", 47810)), timeout=900)
wb.call("map.new", width=32, height=32, discard_changes=True)
wb.call("map.open", path=plan["map"], discard_changes=True)
done = []


def route(kind, a, b, via, side):
    typ = TYPES[side][kind]
    if side == "europe":
        a, b = mirror(a), mirror(b)
        via = [mirror(v) for v in via] if via else None
    args = dict(type=typ, to=list(b), via=via, corners="auto", flatten=True, flatten_width=50, flatten_feather=40,
                object_clearance=0, snap=40, end_caps=False, **{"from": list(a)})
    try:
        r = wb.call("roads.route", **args)
        done.append({"side": side, "type": typ, "from": args["from"], "to": args["to"], "via": args["via"], "length": r.get("length"),
                     "points": r.get("points") if isinstance(r.get("points"), int) else len(r.get("points", []))})
        print(side, typ, [round(v) for v in args["from"]], "->", [round(v) for v in args["to"]], "ok", r.get("length"))
    except WorldBuilderError as e:
        done.append({"side": side, "type": typ, "from": args["from"], "to": args["to"], "error": str(e)})
        print(side, typ, [round(v) for v in args["from"]], "->", [round(v) for v in args["to"]], "FAILED", e)


for side in ("desert", "europe"):
    for r in routes:
        route(r[0], r[1], r[2], r[3], side)
c = wb.call("terrain.cliff_map", repair="fit")
print("cliffs", {k: c.get(k) for k in ("cliff_cells", "outside_u", "outside_v")})
wb.call("map.save", path=plan["map"], overwrite=True)
os.makedirs(os.path.join(work, "stageD"), exist_ok=True)
json.dump({"routes": done}, open(os.path.join(work, "stageD", "roads.json"), "w"), indent=1)
print("saved; failed:", sum(1 for d in done if "error" in d), "of", len(done))
