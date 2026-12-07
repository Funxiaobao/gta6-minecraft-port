# -*- coding: utf-8 -*-
"""在体素壳基础上补地形与实心建筑，输出 .schem。"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_schem as B  # noqa: E402
import vox_fast as V  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glb", required=True)
    ap.add_argument("--hm", required=True, help="heightmap.png")
    ap.add_argument("--bbox", required=True)
    ap.add_argument("--zmin", type=float, default=0)
    ap.add_argument("--zmax", type=float, default=130)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    minx, miny, maxx, maxy = [float(x) for x in a.bbox.split(",")]
    W = int(round(maxx - minx))
    zmin = a.zmin
    H = int(round(a.zmax - zmin))

    occ, ntri = V.voxelize(a.glb, (minx, miny), W, zmin, H, step=1.0)
    print("shell voxels", int(occ.sum()), "tris", ntri)

    from PIL import Image
    hm = np.array(Image.open(a.hm)).astype(np.float32)
    zz = -50 + hm / 65535.0 * 550.0
    mpp = 9.765625

    # 每列顶面高度
    idx = np.argmax(occ[::-1], axis=0)  # from top
    has = occ.any(axis=0)
    top_idx = np.where(has, H - 1 - idx, -1)

    # 地面高度（9.8 m 采样，最近邻放大）
    gy = np.floor(np.arange(W) + miny).astype(int)
    gx = np.floor(np.arange(W) + minx).astype(int)
    r = np.clip(np.round((11000 - (gy + 0.5)) / mpp).astype(int), 0, 2047)
    c = np.clip(np.round(((gx + 0.5) + 13000) / mpp).astype(int), 0, 2047)
    ground = zz[np.ix_(r, c)]
    gz = np.clip(np.round(ground - zmin), 2, H - 3).astype(np.int32)

    solid = np.zeros_like(occ)
    for y in range(W):
        row_top = top_idx[y]
        for x in range(W):
            g = gz[y, x]
            t = row_top[x]
            solid[max(0, g - 1):g + 1, y, x] = True  # 地面
            if t > g + 2:
                solid[g:t + 1, y, x] = True

    ids = np.zeros(solid.shape, dtype=np.uint8)
    surf = solid.copy()
    surf[:-1] &= ~solid[1:]
    ids[solid] = 1       # 内部：石头
    ids[surf] = 2        # 表面：混凝土
    # 地面顶层用草方块（列高很低的视为地面）
    top_solid = surf.copy()
    ids[top_solid & (solid.sum(axis=0)[None, :, :] <= 3)] = 3

    palette = ["minecraft:air", "minecraft:stone", "minecraft:light_gray_concrete", "minecraft:grass_block"]
    n = B.write_schem(a.out, solid, palette, ids)
    tp = np.where(solid.any(axis=0), np.argmax(solid[::-1], axis=0) * -1 + (H - 1), 0)
    v = np.percentile(tp[tp > 0], 97) if (tp > 0).any() else 1
    img = np.clip(tp / max(v, 1) * 255, 0, 255).astype(np.uint8)
    Image.fromarray(img[::-1]).resize((900, 900), Image.NEAREST).save(
        os.path.splitext(a.out)[0] + "_preview.png")
    print("solid voxels", int(solid.sum()), "blockdata", n, "->", a.out)


if __name__ == "__main__":
    main()
