> [!WARNING]
> **项目已停止（2026-12-07）— 烂尾**
>
> 容器层（RPF9）、数据层（2.25M 地图实体）都打通了，卡在**外观还原**：用的是碰撞网格，只保留挡人的面，没有窗洞、装饰，也没有贴图与 UV，所以产出是“碎片化的单色 blockout”。
> 完整复盘与后续正确路线：[POSTMORTEM.md](POSTMORTEM.md)

# GTA6 → Minecraft 移植研究

GTA6（Xbox Series 泄露构建 `v1.0.2.1`）的城市资产如何取出、并转成 Minecraft 地图的调研记录与方案。

> 仅供个人研究。素材版权归 Rockstar，不提供游戏文件，不分发资源包。

## 文档

| 文档 | 内容 |
|---|---|
| [docs/gta6-to-minecraft.md](docs/gta6-to-minecraft.md) | **主方案**：规模选择、所需文件、容器现状、处理管线、时间估算、限制与风险 |
| [docs/gta6/01-asset-locations.md](docs/gta6/01-asset-locations.md) | 种子 108 个文件全量清单，22 个 RPF 容器逐个说明 |
| [docs/gta6/02-download-plan.md](docs/gta6/02-download-plan.md) | 分阶段下载清单（探针 → 小件 → 索引 → 主体）、磁盘规划 |
| [docs/gta6/03-rpf9-probe.md](docs/gta6/03-rpf9-probe.md) | RPF9 容器探测：头部字段、条目数验证、名字表不可读的证据 |
| [docs/gta6/04-file-requirements.md](docs/gta6/04-file-requirements.md) | 移植所需文件分级（必需/建议/按需/不要）与工具链表格 |
| [docs/gta6-rpf9-toolchain.md](docs/gta6-rpf9-toolchain.md) | 12 个逆向工具调研：能力、平台、许可、是否需 exe 密钥 |

## 关键结论

- 容器是 **RPF9**（GTA5 为 RPF7，RDR2 为 RPF8），目录表 AES 加密。
- 需要**同构建**的 `game_scarlett_master.exe` 提供密钥；已实测指纹命中，`common.rpf` 418 条、`levels.rpf` 2078 条可列。
- 条目名是 64 位哈希，需名字字典；不影响流程。
- 1000×1000 m、1:1 出 `.litematic`：首次 4–6 小时，熟练后 1–1.5 小时/街区。
- 全城 1:1 不现实；先做 200×200 m 样片验证观感。

## 脚本

| 脚本 | 用途 |
|---|---|
| [scripts/bt_parse.py](scripts/bt_parse.py) | 解析 `.torrent` 的 bencode，输出文件清单 JSON 并校验 InfoHash |
| [scripts/make_report.py](scripts/make_report.py) | 由文件清单生成容器/角色对照报告 |
| [scripts/make_mc_list.py](scripts/make_mc_list.py) | 生成 MC 移植所需的文件分级清单 |

## 流程

```
levels.rpf --(exe 密钥)--> 目录表 + placements(2.25M 实体)
        --(bbox 筛选)--> 目标街区模型
        --(GLB/PNG 导出)--> 体素化 --(1 格 = 1 m)--> .litematic
```

## 已产出的投影（500×500 m，1:1）

| 文件 | 用途 |
|---|---|
| [schematics/gta6_500x500_1to1.litematic](schematics/gta6_500x500_1to1.litematic) | Litematica 原生投影，直接放 .minecraft/schematics/ |
| [schematics/gta6_500x500_1to1.schem](schematics/gta6_500x500_1to1.schem) | WorldEdit / FAWE / Axiom / Amulet（Sponge v2） |
| [schematics/README.md](schematics/README.md) | 规格、用法、校验记录 |

目标版本 **Minecraft Java 26.3**（DataVersion 5023）；尺寸 500×134×500，1,088,870 方块。

![top](docs/images/preview_top.png)
