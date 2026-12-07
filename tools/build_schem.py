# -*- coding: utf-8 -*-
"""GLB（SixNG collision 导出）→ 体素 → Sponge .schem v2 + 俯视预览 PNG。"""
import argparse
import gzip
import io
import json
import os
import struct
import sys

import numpy as np


# ---------- GLB ----------
def read_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, ver, total = struct.unpack("<III", data[:12])
    if magic != 0x46546C67:
        raise ValueError("not glb")
    off = 12
    js = None
    bin_chunk = None
    while off < total:
        clen, ctype = struct.unpack("<II", data[off:off + 8])
        chunk = data[off + 8:off + 8 + clen]
        if ctype == 0x4E4F534A:
            js = json.loads(chunk.decode("utf-8"))
        elif ctype == 0x004E4942:
            bin_chunk = chunk
        off += 8 + clen + ((4 - clen % 4) % 4 if clen % 4 else 0)
    return js, bin_chunk


COMP = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2),
        5125: ("I", 4), 5126: ("f", 4)}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def accessor(js, bin_chunk, idx):
    acc = js["accessors"][idx]
    bv = js["bufferViews"][acc["bufferView"]]
    fmt, size = COMP[acc["componentType"]]
    n = NCOMP[acc["type"]]
    count = acc["count"]
    start = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride") or (size * n)
    out = np.zeros((count, n), dtype=np.dtype(fmt))
    raw = bin_chunk
    if stride == size * n:
        arr = np.frombuffer(raw, dtype=np.dtype(fmt), count=count * n, offset=start)
        out = arr.reshape(count, n)
    else:
        for i in range(count):
            out[i] = np.frombuffer(raw, dtype=np.dtype(fmt), count=n, offset=start + i * stride)
    return out


def mat_from_node(node):
    if "matrix" in node:
        return np.array(node["matrix"], dtype=np.float64).reshape(4, 4).T
    m = np.eye(4)
    t = node.get("translation", [0, 0, 0])
    r = node.get("rotation", [0, 0, 0, 1])
    s = node.get("scale", [1, 1, 1])
    x, y, z, w = r
    R = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    m[:3, :3] = R @ np.diag(s)
    m[:3, 3] = t
    return m


YUP = True  # glTF: X right, Y up, Z forward  ->  RAGE: (x, -z, y)


def triangles(path):
    js, binc = read_glb(path)
    nodes = js.get("nodes", [])
    scene = js.get("scenes", [{}])[js.get("scene", 0)]
    world = {}

    def walk(ni, parent):
        node = nodes[ni]
        m = parent @ mat_from_node(node)
        world[ni] = m
        for c in node.get("children", []):
            walk(c, m)

    for ni in scene.get("nodes", []):
        walk(ni, np.eye(4))

    out = []
    for ni, node in enumerate(nodes):
        if "mesh" not in node or ni not in world:
            continue
        M = world[ni]
        mesh = js["meshes"][node["mesh"]]
        for prim in mesh.get("primitives", []):
            if prim.get("mode", 4) != 4:
                continue
            pos = accessor(js, binc, prim["attributes"]["POSITION"]).astype(np.float64)
            if "indices" in prim:
                idx = accessor(js, binc, prim["indices"]).ravel().astype(np.int64)
            else:
                idx = np.arange(len(pos))
            pts = np.c_[pos, np.ones(len(pos))] @ M.T
            pts = pts[:, :3]
            if YUP:
                pts = np.c_[pts[:, 0], -pts[:, 2], pts[:, 1]]
            out.append((pts, idx))
    return out


# ---------- 体素 ----------
def voxelize(glb_dir, origin, size_xy, zmin, zmax, step=0.75):
    ox, oy = origin
    W = size_xy
    H = int(zmax - zmin) + 1
    occ = np.zeros((H, W, W), dtype=bool)
    ntri = 0
    files = [os.path.join(glb_dir, f) for f in os.listdir(glb_dir) if f.lower().endswith(".glb")]
    for fi, path in enumerate(files):
        try:
            tris = triangles(path)
        except Exception as e:
            print("skip", os.path.basename(path), e, file=sys.stderr)
            continue
        for pts, idx in tris:
            tri = pts[idx].reshape(-1, 3, 3)
            # 只保留与 bbox 相交的
            mx = tri.max(axis=1)
            mn = tri.min(axis=1)
            keep = (mx[:, 0] >= ox) & (mn[:, 0] <= ox + W) & (mx[:, 1] >= oy) & (mn[:, 1] <= oy + W)
            tri = tri[keep]
            if not len(tri):
                continue
            ntri += len(tri)
            for t in tri:
                pts_xy = t[:, :2] - [ox, oy]
                if np.any(pts_xy.min(axis=0) > W) or np.any(pts_xy.max(axis=0) < 0):
                    continue
                edge = np.linalg.norm(np.roll(t, -1, axis=0) - t, axis=1)
                n = int(np.clip(np.ceil(edge.max() / step), 1, 400))
                u = np.linspace(0, 1, n + 1)
                A, B = np.meshgrid(u, u, indexing="ij")
                mask = (A + B) <= 1.0
                a = A[mask][:, None]
                b = B[mask][:, None]
                p = t[0] + a * (t[1] - t[0]) + b * (t[2] - t[0])
                vx = np.floor(p[:, 0] - ox).astype(np.int32)
                vy = np.floor(p[:, 1] - oy).astype(np.int32)
                vz = np.floor(p[:, 2] - zmin).astype(np.int32)
                ok = (vx >= 0) & (vx < W) & (vy >= 0) & (vy < W) & (vz >= 0) & (vz < H)
                occ[vz[ok], vy[ok], vx[ok]] = True
        if fi % 50 == 0:
            print("glb %d/%d  tris=%d  voxels=%d" % (fi, len(files), ntri, occ.sum()), flush=True)
    return occ, ntri


# ---------- NBT ----------
class NBT:
    def __init__(self):
        self.b = io.BytesIO()

    def tag(self, tid, name):
        self.b.write(struct.pack(">B", tid))
        self.b.write(struct.pack(">H", len(name)))
        self.b.write(name.encode("utf-8"))

    def end(self):
        self.b.write(b"\x00")

    def int(self, name, v):
        self.tag(3, name)
        self.b.write(struct.pack(">i", v))

    def string(self, name, v):
        self.tag(8, name)
        e = v.encode("utf-8")
        self.b.write(struct.pack(">H", len(e)))
        self.b.write(e)

    def byte_array(self, name, arr):
        self.tag(7, name)
        self.b.write(struct.pack(">i", len(arr)))
        self.b.write(arr.tobytes())

    def compound(self, name):
        self.tag(10, name)

    def list_compound(self, name, n):
        self.tag(9, name)
        self.b.write(struct.pack(">B", 10))
        self.b.write(struct.pack(">i", n))

    def int_array(self, name, arr):
        self.tag(11, name)
        self.b.write(struct.pack(">i", len(arr)))
        self.b.write(arr.astype(">i4").tobytes())


def write_schem(path, occ, palette_names, block_ids):
    H, W, _ = occ.shape
    palette = {n: i for i, n in enumerate(palette_names)}
    flat = block_ids.reshape(-1)
    # varint
    out = bytearray()
    for v in flat.tolist():
        v = int(v)
        while True:
            b = v & 0x7F
            v >>= 7
            if v:
                out.append(b | 0x80)
            else:
                out.append(b)
                break
    n = NBT()
    n.compound("")
    n.int("Version", 2)
    n.int("DataVersion", 3955)
    n.compound("Metadata")
    n.string("Name", "GTA6 blockout")
    n.string("Author", "dsh")
    n.end()
    n.int("Width", W)
    n.int("Height", H)
    n.int("Length", W)
    n.int_array("Offset", np.array([0, 0, 0]))
    n.int("PaletteMax", len(palette_names))
    n.compound("Palette")
    for name, i in palette.items():
        n.int(name, i)
    n.end()
    n.byte_array("BlockData", np.frombuffer(bytes(out), dtype=np.uint8))
    n.list_compound("BlockEntities", 0)
    n.end()
    with gzip.open(path, "wb") as f:
        f.write(n.b.getvalue())
    return len(out)


def preview(occ, path, block_ids):
    H, W, _ = occ.shape
    top = np.zeros((W, W), dtype=np.int32)
    for z in range(H):
        layer = occ[z]
        top[layer] = z
    img = (top / max(1, top.max()) * 255).astype(np.uint8)
    from PIL import Image
    Image.fromarray(img[::-1]).resize((900, 900), Image.NEAREST).save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glb", required=True)
    ap.add_argument("--bbox", required=True, help="minx,miny,maxx,maxy")
    ap.add_argument("--zmin", type=float, default=-10)
    ap.add_argument("--zmax", type=float, default=200)
    ap.add_argument("--out", required=True)
    ap.add_argument("--step", type=float, default=0.75)
    a = ap.parse_args()
    minx, miny, maxx, maxy = [float(x) for x in a.bbox.split(",")]
    W = int(round(maxx - minx))
    H = int(round(a.zmax - a.zmin))
    occ, ntri = voxelize(a.glb, (minx, miny), W, a.zmin, a.zmin + H, step=a.step)
    print("triangles", ntri, "voxels", int(occ.sum()))

    # 分类：顶层 = 无上方体素
    up = np.zeros_like(occ)
    up[:-1] = occ[1:]
    top = occ & ~up
    ids = np.zeros(occ.shape, dtype=np.uint8)
    ids[occ] = 0
    ids[top] = 1
    palette = ["minecraft:stone", "minecraft:polished_deepslate"]
    nbytes = write_schem(a.out, occ, palette, ids)
    preview(occ, os.path.splitext(a.out)[0] + "_preview.png", ids)
    print("schem bytes(blockdata)", nbytes, "->", a.out)


if __name__ == "__main__":
    main()
