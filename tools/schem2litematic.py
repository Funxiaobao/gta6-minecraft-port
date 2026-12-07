# -*- coding: utf-8 -*-
"""Sponge .schem -> Litematica .litematic（用 litemapy 保证格式正确）。"""
import sys

import nbtlib
from litemapy import Region, Schematic

src, dst = sys.argv[1], sys.argv[2]
nbt = nbtlib.load(src)
reg, ver = Region.from_sponge_nbt(nbt)
print("sponge version", ver, "size", reg.width, reg.height, reg.length,
      "origin", reg.x, reg.y, reg.z, "blocks", reg.count_blocks())
schem = Schematic("GTA6 500x500 1to1", "dsh", "GTA6 collision blockout, 1 block = 1 m",
                  regions={"main": reg}, mc_version=3955)
schem.save(dst, update_meta=True)
print("saved", dst)

# 校验：重新读回
back = Schematic.load(dst)
r = list(back.regions.values())[0]
print("reload", back.width, back.height, back.length, "blocks", r.count_blocks())
print("palette", [str(b) for b in r.palette()][:5])
