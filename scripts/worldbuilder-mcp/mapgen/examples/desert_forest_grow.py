# DesertForestGen, last step (user: the whole map so far becomes the playable area): the map grows by plan grow.cells on every side and
# keeps its border width, so the old border (real terrain: the continents run off the old edges) becomes playable and the new border
# continues the old edges. Equal growth on all sides keeps the anti-diagonal mirror. Objects, waypoints, roads and the whole-map water
# area move with the terrain (world offset +cells * 10). Then cliff mapping (fit) and save. The work files (heights, masks) stay in the
# old layout: rebuilding runs the earlier steps and this one again.
# Usage: desert_forest_grow.py <plan.json>
import json, os, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(HERE))
from wb_bridge import WorldBuilderBridge

plan_path = sys.argv[1]
plan = json.load(open(plan_path))
n = plan["grow"]["cells"]
wb = WorldBuilderBridge(port=int(os.environ.get("TOWN_WB_PORT", 47810)), timeout=900)
wb.call("map.new", width=32, height=32, discard_changes=True)
before = wb.call("map.open", path=plan["map"], discard_changes=True)
r = wb.call("map.resize", add_left=n, add_right=n, add_bottom=n, add_top=n, border=plan["border"])
c = wb.call("terrain.cliff_map", repair="fit")
wb.call("map.save", path=plan["map"], overwrite=True)
after = wb.call("map.info")
water = [p for p in wb.call("polygons.list", include_points=True).get("polygons", []) if p.get("kind") == "water"]
print(json.dumps({"before": {k: before[k] for k in ("heightmap", "world")}, "after": {k: after[k] for k in ("heightmap", "world", "boundaries", "counts")},
                  "resize": {k: v for k, v in r.items() if k != "heightmap"},
                  "water": [[p["name"], p["water_height"], p["points"]] for p in water],
                  "cliffs": {k: c.get(k) for k in ("cliff_cells", "outside_u", "outside_v")}}, indent=1))
