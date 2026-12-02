# DesertForestGen, stage B land: textures by role, each half after its own reference (texture_roles.py on both):
# - desert (lower left), Cairo Commandos: main ground SandMediumType3 with SandLargeType3Rocky&Grassy, SandLargeType3Rocky3, dry grass
#   (GrassMediumType32) toward the coast and DirtMediumType10 patches; plateaus rockier; RocksMediumType1 along cliff edges and on the
#   mountains; cliffs CliffLargeType12; beaches SandType4 with RocksType5 patches;
# - Europe (upper right), Leipzig Lowlands: main ground GrassMediumType21 with GrassMediumType30, GrassMediumType3, GrassMediumType6,
#   GrassMediumType11b, grassy sand (SandLargeType4Grassy) toward the coast; plateaus GrassMediumType30 with GrassMediumType6,
#   GrassLargeType1, GrassMediumType12; forest floor (GrassMediumType13Leaves, Forgotten Forest) in large blobs away from the starts,
#   where woods can go later; cliffs CliffMediumType5b, CliffMediumType2, CliffMediumType5; beaches SandMediumType6.
# The seam follows stage A's wandering half line, broken up by small noise. Dirt under the starts, cobblestone on the drawbridge quays.
# Water cells take the texture of the nearest land cell (the sea script leaves the cells next to land to this painter).
# Writes masks and masks.json (largest first) for import_masks.py.
# Usage: desert_forest_paint.py <plan.json> <work dir (mapgen_work)>
import json, math, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

plan_path, work = sys.argv[1:3]
plan = json.load(open(plan_path))
WATER, B, CELL = plan["water"]["height"], plan["border"], 10.0
BEACH, MAIN, HIGH = (l["z"] for l in plan["levels"])
z = np.load(os.path.join(work, "heights_world.npy")).astype(np.float64)
zc = (z[:-1, :-1] + z[1:, :-1] + z[:-1, 1:] + z[1:, 1:]) / 4
cs = np.maximum.reduce([np.abs(z[1:, 1:] - z[:-1, :-1]), np.abs(z[1:, :-1] - z[:-1, 1:]), np.abs(z[1:, :-1] - z[:-1, :-1]),
                        np.abs(z[:-1, 1:] - z[:-1, :-1])]) / CELL
shape = zc.shape
cy, cx = np.indices(shape)
X, Y = (cx - B + 0.5) * CELL, (cy - B + 0.5) * CELL
rng = np.random.default_rng(plan.get("seed", 1) + 9)


def noise(size):
    n = ndimage.gaussian_filter(rng.standard_normal(shape), size)
    return n / (n.std() + 1e-9)


half = np.load(os.path.join(work, "mock", "half.npy"))
hc = (half[:-1, :-1] + half[1:, 1:]) / 2
eu = (hc + 0.12 * noise(3)) >= 0.5
de = ~eu
sea = zc < WATER
land = ~sea
steep = land & (cs >= 0.5)
gentle = land & ~steep
mountain = land & (ndimage.maximum_filter(zc, size=5) > 140)
plateau = gentle & (zc > (MAIN + HIGH) / 2) & ~mountain
low = gentle & ~plateau & ~mountain
d_sea = ndimage.distance_transform_edt(land) * CELL
d_steep = ndimage.distance_transform_edt(~steep) * CELL
beach = gentle & (zc < BEACH + 2 + 1.2 * noise(3)) & (d_sea < 300)
layout = json.load(open(os.path.join(work, "mock", "layout.json")))
d_start = np.full(shape, 1e9)
for sx, sy in layout["starts"].values():
    d_start = np.minimum(d_start, np.hypot(X - sx, Y - sy))
names, tex = [], np.full(shape, -1, np.int32)


def put(name, mask):
    global tex
    if name not in names:
        names.append(name)
    tex = np.where(mask, names.index(name), tex)


# Desert.
n1, n2, n3, n4 = noise(12), noise(9), noise(7), noise(5)
put("SandMediumType3", de & land)
put("SandLargeType3Rocky&Grassy", de & low & (n1 > 0.5))
put("SandLargeType3Rocky3", de & low & (n2 > 0.8))
put("GrassMediumType32", de & low & (n3 > 0.7) & (d_sea < 600))
put("DirtMediumType10", de & gentle & (n4 > 1.3))
put("SandLargeType3Rocky3", de & plateau & (n2 > 0.0))
put("DirtMediumType10", de & plateau & (n4 > 0.9))
put("RocksMediumType1", de & gentle & ~beach & (d_steep < 35 + 20 * noise(3)) & (noise(4) > -0.3))
put("SandType4", de & beach)
put("RocksType5", de & beach & (noise(3) > 1.4))
nm = noise(4)
put("RocksMediumType1", de & mountain & ~steep & (nm > -0.3))
put("DirtMediumType10", de & mountain & ~steep & (nm <= -0.3))
put("CliffLargeType12", de & steep)
put("RocksMediumType1", de & steep & (noise(3) > 1.2))

# Europe.
m1, m2, m3, m4, m5 = noise(14), noise(10), noise(8), noise(6), noise(20)
put("GrassMediumType21", eu & land)
put("GrassMediumType30", eu & low & (m1 > 0.2))
put("GrassMediumType3", eu & low & (m2 > 1.0))
put("GrassMediumType6", eu & low & (m3 > 0.9))
put("GrassMediumType11b", eu & low & (m4 > 1.4))
put("SandLargeType4Grassy", eu & low & (d_sea < 220 + 60 * noise(5)) & (zc < MAIN + 1))
put("GrassMediumType30", eu & plateau)
put("GrassMediumType6", eu & plateau & (m1 > 0.4))
put("GrassLargeType1", eu & plateau & (m2 > 0.6))
put("GrassMediumType12", eu & plateau & (m3 > 0.9))
put("GrassMediumType12", eu & gentle & ~beach & (d_steep < 30 + 15 * noise(3)))
put("GrassMediumType13Leaves", eu & gentle & ~beach & (m5 > 0.8) & (d_start > 420) & (d_steep > 30))
put("SandMediumType6", eu & beach)
nm = noise(4)
put("GrassMediumType12", eu & mountain & ~steep & (nm > 0.3))
put("SandMediumType6", eu & mountain & ~steep & (nm <= -0.6))
nc = noise(6)
put("CliffMediumType5b", eu & steep)
put("CliffMediumType2", eu & steep & (nc < -0.2))
put("CliffMediumType5", eu & steep & (nc > 1.1))

# Starts and quays.
for sx, sy in layout["starts"].values():
    d = np.hypot(X - sx, Y - sy) / (1 + 0.2 * noise(2.5))
    put("DirtMediumType11", de & gentle & (d <= 95))
    put("DirtType1", eu & gentle & (d <= 95))
for b in layout["drawbridges"]:
    a = math.radians(b["angle_deg"])
    t = np.abs((X - b["x"]) * math.cos(a) + (Y - b["y"]) * math.sin(a))
    s = np.abs(-(X - b["x"]) * math.sin(a) + (Y - b["y"]) * math.cos(a))
    put("CobblestoneType1", land & (t > 100) & (t < 200 + 15 * noise(2)) & (s < 50 + 10 * noise(2)))

_, (ly, lx) = ndimage.distance_transform_edt(~land, return_indices=True)
tex = np.where(sea, tex[ly, lx], tex)
out = os.path.join(work, "stageB")
os.makedirs(out, exist_ok=True)
masks = []
for k, n in enumerate(names):
    m = tex == k
    if not m.any():
        continue
    p = os.path.join(out, f"{n.replace('&', 'and')}.png")
    Image.fromarray((m[::-1] * 255).astype(np.uint8)).save(p)
    masks.append({"texture": n, "path": p, "cells": int(m.sum())})
masks.sort(key=lambda m: -m["cells"])
json.dump({"masks": masks}, open(os.path.join(out, "masks.json"), "w"), indent=1)
print({m["texture"]: m["cells"] for m in masks})
