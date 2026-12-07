# GTA6 → Minecraft 500×500 投影（mod 可用版）

坐标 X -375…125、Y -1125…-625（游戏坐标），1 格 = 1 米。

## 文件

| 文件 | 给谁用 |
|---|---|
| `gta6_500x500_1to1.litematic` | **Litematica**（原生投影格式，直接放 `.minecraft/schematics/`） |
| `gta6_500x500_1to1.schem` | WorldEdit / FAWE / Axiom / Amulet（Sponge v2） |
| `preview_top.png` / `preview_iso.png` | 预览 |

## 规格

| 项 | 值 |
|---|---|
| 尺寸 | 500 × 134 × 500 |
| 方块数 | 1,088,870（空气 32,411,130） |
| 方块 | `minecraft:stone`（内部）/ `light_gray_concrete`（外表面）/ `grass_block`（地面） |
| 目标版本 | **Minecraft Java 26.3**（DataVersion 5023） |
| .litematic | 241 KB（Litematica Version 6 / SubVersion 1） |
| .schem | 195 KB |

## 用法

**Litematica**
1. `.litematic` 丢进 `.minecraft/schematics/`
2. 游戏内 `M` 打开菜单 → Load Schematic → 选中文件
3. 摆好放置原点 → `Paste`，先开 "Ignore existing blocks" 贴到空中检查

**WorldEdit**
```
//schem load gta6_500x500_1to1
//paste -o
```

## 校验记录

- `.schem` 回读：33,500,000 个 BlockData 条目，非空气 1,088,870
- `.litematic` 由 litemapy 从 `.schem` 转换，回读尺寸 500×134×500、方块数 1,088,870
- 随机抽 300 个非空气坐标，逐个比对 `.schem` 与 `.litematic` 的方块名：**0 处不一致**

## 限制

- 只有形状，没有原版贴图（碰撞网格不含材质），三种方块是占位
- 建筑实心，内部不可进入
- 地形来自 9.8 m/像素的全局高度图，比实际粗糙

## 换版本 / 换区域

- **换 MC 版本**：改 `schem2litematic.py` 里的 `mc_version` 与 `.schem` 的 `DataVersion`，重跑一次即可（约 3 分钟）
- **换区域**：改 bbox 重跑 `collision` + `solidify`，单块 8–10 分钟
