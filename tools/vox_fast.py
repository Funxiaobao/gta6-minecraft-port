# -*- coding: utf-8 -*-
"""快速体素化：GLB 三角面 -> 占用网格（批量重心采样）。"""
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_schem as B  # noqa: E402


def collect(glb_dir, limit=None):
    files = sorted(glob.glob(os.path.join(glb_dir, "**", "*.glb"), recursive=True))
    if limit:
        files = files[:limit]
    for fi, path in enumerate(files):
        try:
            for pts, idx in B.triangles(path):
                tri = pts[idx].reshape(-1, 3, 3)
                yield tri
        except Exception as e:
            print("skip", os.path.basename(path), e, file=sys.stderr)


def voxelize(glb_dir, origin, W, zmin, H, step=1.0, batch=1500):
    ox, oy = origin
    occ = np.zeros((H, W, W), dtype=bool)
    tri_buf = []
    n_tri = 0

    def flush(tris):
        nonlocal n_tri
        if not len(tris):
            return 0
        t = np.concatenate(tris)
        n_tri += len(t)
        e = np.linalg.norm(np.roll(t, -1, axis=1) - t, axis=2).max(axis=1)
        n = np.clip(np.ceil(e / step), 1, 12).astype(np.int32)
        for k in np.unique(n):
            sel = t[n == k]
            if not len(sel):
                continue
            u = np.linspace(0.0, 1.0, k + 1)
            A, Bg = np.meshgrid(u, u, indexing="ij")
            mask = (A + Bg) <= 1.0
            a = A[mask][None, :, None]
            b = Bg[mask][None, :, None]
            p = sel[:, 0:1, :] + a * (sel[:, 1:2, :] - sel[:, 0:1, :]) + b * (sel[:, 2:3, :] - sel[:, 0:1, :])
            vx = np.floor(p[..., 0] - ox).astype(np.int32)
            vy = np.floor(p[..., 1] - oy).astype(np.int32)
            vz = np.floor(p[..., 2] - zmin).astype(np.int32)
            ok = (vx >= 0) & (vx < W) & (vy >= 0) & (vy < W) & (vz >= 0) & (vz < H)
            occ[vz[ok], vy[ok], vx[ok]] = True
        return len(t)

    done = 0
    for tri in collect(glb_dir):
        tri_buf.append(tri)
        done += len(tri)
        if done >= batch:
            n = flush(tri_buf)
            tri_buf = []
            done = 0
            print("tri", n_tri, "vox", int(occ.sum()), flush=True)
    flush(tri_buf)
    return occ, n_tri


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--glb", required=True)
    ap.add_argument("--bbox", required=True)
    ap.add_argument("--zmin", type=float, default=-5)
    ap.add_argument("--zmax", type=float, default=130)
    ap.add_argument("--step", type=float, default=1.0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--noshell", action="store_true")
    a = ap.parse_args()
    minx, miny, maxx, maxy = [float(x) for x in a.bbox.split(",")]
    W = int(round(max(maxy - miny, maxx - minx)))
    H = int(round(a.zmax - a.zmin))
    occ, ntri = voxelize(a.glb, (minx, miny), W, a.zmin, H, step=a.step)
    print("total tris", ntri, "voxels", int(occ.sum()))
    up = np.zeros_like(occ)
    up[:-1] = occ[1:]
    top = occ & ~up
    ids = np.zeros(occ.shape, dtype=np.uint8)
    ids[top] = 1
    palette = ["minecraft:stone", "minecraft:light_gray_concrete"]
    nbytes = B.write_schem(a.out, occ, palette, ids)
    # preview
    Hh, Ww, _ = occ.shape
    tp = np.zeros((Ww, Ww), dtype=np.float32)
    for z in range(Hh):
        tp[occ[z]] = z
    from PIL import Image
    v = np.percentile(tp[tp > 0], 98) if (tp > 0).any() else 1
    img = np.clip(tp / max(v, 1) * 255, 0, 255).astype(np.uint8)
    Image.fromarray(img[::-1]).resize((900, 900), Image.NEAREST).save(
        os.path.splitext(a.out)[0] + "_preview.png")
    print("blockdata bytes", nbytes, "->", a.out)
