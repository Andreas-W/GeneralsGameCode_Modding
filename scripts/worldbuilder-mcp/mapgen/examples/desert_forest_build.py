# DesertForestGen after stage A (desert_forest_stage_a.py): relief per half (relief.py with each half's numbers and seed: low dunes in
# the desert, rolling hills in Europe), blended across the diagonal; then the map in the second WorldBuilder as snake_islands_build.py:
# heights, passability, one water area, the eight starts, map.ini (ships, underwater light), the drawbridges with z set so the deck
# meets the quays. No ground stays at the exact water height (it flickers on gentle beaches).
# Usage: desert_forest_build.py <plan.json> <work dir (mapgen_work)> [--save]
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
plan_path, work = sys.argv[1:3]
plan = json.load(open(plan_path))
CELL, B, RAW = 10.0, plan["border"], 0.625
W, H = plan["playable_cells"]
WATER = plan["water"]["height"]
stage_a = os.path.join(work, "stageA")
z = np.load(os.path.join(stage_a, "heights_world.npy")).astype(np.float64)
ny, nx = z.shape
cells = np.array(Image.open(os.path.join(stage_a, "impassable.png")).convert("L"))[::-1] > 127
layout = json.load(open(os.path.join(work, "mock", "layout.json")))
half = np.load(os.path.join(work, "mock", "half.npy")).astype(np.float64)
starts = layout["starts"]

keep = [{"kind": "waypoint", "x": s[0], "y": s[1]} for s in starts.values()]
json.dump(keep, open(os.path.join(work, "relief_objects.json"), "w"), indent=0)
quays = []
for d in layout["drawbridges"]:
    a = math.radians(d["angle_deg"])
    quays += [(d["x"] + s * 200 * math.cos(a), d["y"] + s * 200 * math.sin(a)) for s in (-1, 1)]
zr = {}
for name in ("desert", "europe"):
    h = plan["halves"][name]
    p = dict(plan, seed=h["seed"], relief=dict(h["relief"], keep=[{"at": [round(x), round(y)], "flat": 110, "fade": 220} for x, y in quays]))
    pp = os.path.join(work, f"plan_relief_{name}.json")
    json.dump(p, open(pp, "w"), indent=1)
    subprocess.run([sys.executable, os.path.join(HERE, "relief.py"), pp, os.path.join(stage_a, "heights_world.npy"),
                    os.path.join(work, "relief_objects.json"), os.path.join(work, f"relief_{name}"), "--seed", str(h["seed"])], check=True)
    zr[name] = np.load(os.path.join(work, f"relief_{name}", "heights_world.npy")).astype(np.float64)
z2 = zr["desert"] * (1 - half) + zr["europe"] * half
# Land stays land: stage A ground 1.5 or more above the water is kept there.
z2 = np.where((z >= WATER + 1.5) & (z2 < WATER + 1.5), WATER + 1.5, z2)
step = RAW * plan["height_scale"]
z2 = np.round(z2 / step) * step
z2 = np.where(np.abs(z2 - WATER) < step / 2, np.where(z >= WATER, WATER + step, WATER - step), z2)
gy, gx = np.gradient(z2, CELL)
sl = np.hypot(gx, gy)
cs = np.maximum.reduce([sl[:-1, :-1], sl[1:, :-1], sl[:-1, 1:], sl[1:, 1:]])
imp_cells = (cs >= 0.4) | cells
top = 255 * RAW * plan["height_scale"]
Image.fromarray(np.round(np.clip(z2, 0, top) / top * 65535).astype(np.uint16)[::-1]).save(os.path.join(work, "heights.png"))
Image.fromarray((imp_cells.astype(np.uint8) * 255)[::-1]).save(os.path.join(work, "impassable.png"))
np.save(os.path.join(work, "heights_world.npy"), z2.astype(np.float32))


def at(x, y):
    fx, fy = x / CELL + B, y / CELL + B
    j, i = int(fx), int(fy)
    tx, ty = fx - j, fy - i
    return float(z2[i, j] * (1 - tx) * (1 - ty) + z2[i, j + 1] * tx * (1 - ty) + z2[i + 1, j] * (1 - tx) * ty + z2[i + 1, j + 1] * tx * ty)


bridges = []
for d in layout["drawbridges"]:
    a = math.radians(d["angle_deg"])
    ground = at(d["x"], d["y"])
    ends = [round(at(d["x"] + s * 150 * math.cos(a), d["y"] + s * 150 * math.sin(a)), 1) for s in (-1, 1)]
    bridges.append(dict(d, z=round(d["deck"] - ground, 2), ground=round(ground, 1), end_heights=ends))
print(json.dumps({"drawbridges": [{k: b[k] for k in ("x", "y", "z", "ground", "end_heights")} for b in bridges]}))
json.dump({"drawbridges": bridges}, open(os.path.join(work, "bridges.json"), "w"), indent=1)
land = np.zeros(z.shape, bool)
land[:-1, :-1] = ~imp_cells
land &= z2 >= WATER
for b in bridges:
    a = math.radians(b["angle_deg"])
    for t in range(-160, 161, 5):
        x, y = b["x"] + t * math.cos(a), b["y"] + t * math.sin(a)
        i, j = int(round(y / CELL + B)), int(round(x / CELL + B))
        land[i - 1:i + 2, j - 1:j + 2] = True
lab, n = ndimage.label(land)
piece = lambda x, y: int(lab[int(round(y / CELL + B)), int(round(x / CELL + B))])
print("pieces of the starts (drawbridges joined)", {k: piece(*s) for k, s in sorted(starts.items())})
if "--save" not in sys.argv:
    sys.exit(0)

sys.path.insert(0, os.path.dirname(HERE))
from wb_bridge import WorldBuilderBridge
path = plan["map"]
wb = WorldBuilderBridge(port=int(os.environ.get("TOWN_WB_PORT", 47810)), timeout=900)
info = wb.call("map.new", width=W + 1, height=H + 1, border=B, initial_height=40, discard_changes=True)
assert info["heightmap"]["x_extent"] == nx and info["heightmap"]["y_extent"] == ny, info["heightmap"]
wb.call("map.save", path=path, overwrite=True)
with open(os.path.join(os.path.dirname(path), "map.ini"), "w") as f:
    f.write(f"MapData\n  HeightMapScale = {plan['height_scale']}\n  EnableShips = Yes\n"
            "  TerrainHeightAmbientLightColor1 = R:196 G:225 B:255\n  TerrainHeightAmbientLightColor2 = R:128 G:128 B:196\n"
            f"  TerrainHeightAmbientLightStart = {WATER - 2:g}\n  TerrainHeightAmbientLightHeight1 = {WATER - 17:g}\n"
            f"  TerrainHeightAmbientLightHeight2 = {WATER - 37:g}\nEnd\n"
            # See-through water for ships (adapt-map-for-navy): the DX12 water of other maps is opaque and hid the seabed.
            "\nWaterRendering\n  OceanMaterial = OceanShips\n  LakeMaterial = OceanShips\nEnd\n")
# The DX8 water's transparency, through the navy skill's helper (it adds the WaterTransparency block).
subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), ".claude", "skills",
                "adapt-map-for-navy", "navy_tool.py"), "dx8water", os.path.join(os.path.dirname(path), "map.ini")], check=True)
wb.call("map.new", width=60, height=60, border=10, initial_height=10, discard_changes=True)
info = wb.call("map.open", path=path, discard_changes=True)
assert abs(info["heightmap"]["height_map_scale"] - plan["height_scale"]) < 1e-3, info["heightmap"]
wb.call("terrain.import_heightmap", path=os.path.join(work, "heights.png"), fit="exact", range=[0, 255 * plan["height_scale"]])
wb.call("terrain.import_mask", path=os.path.join(work, "impassable.png"), target="passability", fit="exact")
for p in wb.call("polygons.list").get("polygons", []):
    if p.get("kind") == "water":
        wb.call("polygons.delete", id=p["id"])
w = info["world"]
wb.call("polygons.add", kind="water", water_height=WATER, name="Sea",
        points=[[w["min_x"], w["min_y"]], [w["max_x"], w["min_y"]], [w["max_x"], w["max_y"]], [w["min_x"], w["max_y"]]])
for name, (x, y) in sorted(starts.items()):
    wb.call("waypoints.add", name=name, x=x, y=y)
for b in bridges:
    wb.call("objects.place", template=b["template"], x=b["x"], y=b["y"], z=b["z"], angle_deg=b["angle_deg"], owner="team")
wb.call("map.set_info", time_of_day="AFTERNOON", weather="NORMAL")
wb.call("map.save", path=path, overwrite=True)
print("saved", path, wb.call("map.info")["counts"])
wb.close()
