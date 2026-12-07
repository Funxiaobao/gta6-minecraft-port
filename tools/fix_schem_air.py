# -*- coding: utf-8 -*-
"""修正 .schem：补 minecraft:air（索引 0），其余方块索引 +1。"""
import sys

import nbtlib
import numpy as np
from nbtlib.tag import ByteArray, Compound, Int, List, String

path = sys.argv[1]
nbt = nbtlib.load(path)
pal = {str(k): int(v) for k, v in nbt["Palette"].items()}
raw = np.frombuffer(bytes(nbt["BlockData"]), dtype=np.uint8)

# 解 varint
vals = []
i = 0
while i < len(raw):
    b = raw[i]
    i += 1
    shift = 0
    v = 0
    while True:
        v |= (b & 0x7F) << shift
        if not (b & 0x80):
            break
        b = raw[i]
        i += 1
        shift += 7
    vals.append(v)
vals = np.array(vals, dtype=np.int64)
print("encoded entries", len(vals), "palette", pal, "max idx", vals.max())

shifted = vals + 1
# 写 varint
out = bytearray()
for v in shifted.tolist():
    v = int(v)
    while True:
        b = v & 0x7F
        v >>= 7
        if v:
            out.append(b | 0x80)
        else:
            out.append(b)
            break

newpal = Compound({"minecraft:air": Int(0)})
for k, v in pal.items():
    newpal[k] = Int(v + 1)
nbt["Palette"] = newpal
nbt["PaletteMax"] = Int(len(pal) + 1)
nbt["BlockData"] = ByteArray(np.frombuffer(bytes(out), dtype=np.uint8))
nbt.save(path, gzipped=True)
print("fixed ->", path, "paletteMax", len(pal) + 1)
