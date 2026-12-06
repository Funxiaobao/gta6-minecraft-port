import json

meta = json.load(open('meta.json', encoding='utf-8-sig'))
S = {f['path']: f['size'] for f in meta['files']}

def gb(n): return '%.2f GB' % (n / 1e9)
def mib(n): return '%.0f MB' % (n / 2**20)

def sz(n): return gb(n) if n >= 1e9 else mib(n)

P0 = [
    ('levels.rpf', '世界几何主体：地图 drawable（.ydr/.yft）、类型定义 .ytyp、碰撞 .ybn、地图摆放 .ymap、LOD'),
    ('textures.rpf', '全局共享贴图字典（.ytd），建筑/道路/招牌的公共材质都在这'),
    ('data.rpf', '资源元数据 .meta/.dat：决定资源类型、材质绑定、路由规则，解包时靠它还原结构'),
    ('common.rpf', '共享基础资源（通用材质、粒子、基础模型）'),
    ('packs.rpf', 'pack 清单/索引：告诉你城市各片区在哪个包里，避免盲拆 20 GB 的 story000'),
]
P1 = [
    ('pack/story000/story000.rpf', '剧情关卡/室内资产：Vice City 主城区部分建筑、可进入室内'),
    ('pack/core_restofworld/core_restofworld.rpf', '城市外围与共享区域资产（含大量复用模型）'),
    ('pack/core_restofworld/data/ttdb/textures_loose.ttpf', '散装贴图索引（微缩贴图、贴花、招牌）'),
    ('pack/core_restofworld/data/ttdb/props/ttdb_props.ttpf', '外围 props 索引'),
    ('pack/core_restofworld/data/ttdb/peds/ttdb_peds.ttpf', '外围 peds 索引（NPC 外观，可选）'),
    ('pack/story000_restofworld/story000_restofworld.rpf', '剧情区外围资产'),
    ('pack/shared_minigame000/shared_minigame000.rpf', '小游戏场景资产（可选）'),
]
P2 = [
    ('data/ttdb/maps/ttdb_maps_*.ttpf', '地图页数据：极可能就是建筑/道路的摆放表（.ymap 等价物）'),
    ('data/ttdb/terrain/ttdb_terrain_*.ttpf', '地形高度 + 地表虚拟贴图'),
    ('pack/story000/data/ttdb/maps/ttdb_maps.ttpf', '剧情区地图页'),
]
SKIP = [
    ('audio.rpf', '音频，MC 里没意义'),
    ('movies.rpf', 'Bink 过场视频'),
    ('anim.rpf', '动画剪辑 .ycd'),
    ('pack/core_bvh4/core_bvh4.rpf', '骨骼 BVH，静态建筑用不上'),
    ('navmeshes.rpf', '寻路网格，MC 用自己寻路'),
    ('script.rpf', '脚本 .ysc'),
    ('shaders.rpf', 'GTA 着色器，MC 用自己的 shader（只用材质参数时可参考）'),
]

def expand(pat):
    import fnmatch
    return sorted([p for p in S if fnmatch.fnmatch(p, pat)])

L = []
w = L.append
w('# 把 GTA6 城市移植进 Minecraft —— 需要的文件清单\n')
w('对象：`GTA6.Xbox.v1.0.2.1-CYBERLEEK`（223.88 GB / 108 文件），目标：只取"城市"部分做 MC 地图。\n')
w('**关键前提**：整个种子里没有可直接使用的模型/贴图文件，全部封在 `.rpf` / `.ttpf` 里。所以"需要哪些文件"= 需要下载哪几个容器 + 一套解包转换工具链。\n')

w('## 一、必须下载（P0，约 %s）\n' % gb(sum(S[p] for p, _ in P0)))
w('| 文件 | 大小 | 在移植里干什么 |')
w('|---|---:|---|')
for p, r in P0:
    w('| `%s` | %s | %s |' % (p, sz(S[p]), r))
w('')

tot1 = 0
w('## 二、强烈建议（P1，城市细节/室内/外围）\n')
w('| 文件 | 大小 | 用途 |')
w('|---|---:|---|')
for p, r in P1:
    if p not in S:
        continue
    tot1 += S[p]
    w('| `%s` | %s | %s |' % (p, sz(S[p]), r))
w('')
w('P1 小计 %s。\n' % gb(tot1))

tt = expand('data/ttdb/terrain/*.ttpf')
mp = expand('data/ttdb/maps/*.ttpf')
w('## 三、按需（P2，地形与摆放数据）\n')
w('| 文件 | 大小 | 用途 |')
w('|---|---:|---|')
w('| `data/ttdb/maps/*.ttpf`（%d 个） | %s | 地图页：建筑/道路的坐标、旋转、LOD 引用。**没有它，模型会散落而无从拼装** |' % (len(mp), gb(sum(S[p] for p in mp))))
w('| `data/ttdb/terrain/*.ttpf`（%d 个） | %s | 地形高程 + 地表贴图；MC 有 384 高度限制，需要缩放或改用 MC 地形生成替代 |' % (len(tt), gb(sum(S[p] for p in tt))))
w('')
w('如果你只想先跑通"一栋楼/一条街"，P0 + maps 就够；整城必须带地形和 maps。\n')

w('## 四、明确不要下（省 %s）\n' % gb(sum(S[p] for p, _ in SKIP)))
w('| 文件 | 大小 | 为什么不要 |')
w('|---|---:|---|')
for p, r in SKIP:
    w('| `%s` | %s | %s |' % (p, sz(S[p]), r))
w('')
w('另外 24 个 `.dll` / `.xvd` / `appxmanifest.xml` / `resources.pri`（共约 0.35 GB）是 Xbox GDK 运行文件，移植完全用不到，而且不要执行。\n')

w('## 五、工具链：比文件更容易卡住的地方\n')
w('| 步骤 | 输入 | 输出 | 工具 | 状态 |')
w('|---|---|---|---|---|')
w('| 1 解包 RPF | `.rpf` | `.ydr/.yft/.ybn/.ytd/.ytyp/.ymap` | CodeWalker RPF Explorer / RPF 解析脚本 | ⚠ GTA6 格式无公开支持 |')
w('| 2 模型转中间格式 | `.ydr/.yft` | `.obj` / `.gltf` / Blender 场景 | Sollumz（Blender 插件，支持 GTA V 版 RSC7） | ⚠ 版本未知 |')
w('| 3 贴图解包 | `.ytd` | `.dds` → `.png` | CodeWalker / ytd 提取脚本 + BC7 解码 | ⚠ Xbox 纹理可能 tiled/swizzled，需 detile |')
w('| 4 组装 | `.obj` + 摆放表 | 体素 `.schem` 或渲染网格 | Blender + 自写脚本 / Amulet / WorldEdit | 可做 |')
w('| 5 进游戏 | `.schem` / 资源包 | MC 世界 | Amulet、WorldEdit/FAWE、Distant Horizons（远景 LOD） | 可做 |')
w('')
w('**三个硬门槛**（我在本地实测过的）：\n')
w('1. `levels.rpf` 前 4 KB 全 0，之后即高熵数据，前 64 MB 与末尾 4 MB 都找不到明文 `RPF` 魔数 —— 头部/TOC 已加密或是新版本容器，现有工具大概率直接报 unknown version。')
w('2. Xbox GDK 构建的纹理常见 tiled/swizzled 布局，`.ytd` 里抠出来的 DDS 直接看会是花屏，得先 detile。')
w('3. 贴图是 PBR（basecolor/normal/roughness/metallic 分离），MC 只有 diffuse + 少量 shader 通道，必须烘焙；法线只能靠资源包 shader 近似。\n')

w('## 六、体量换算（决定你能不能真做出来）\n')
w('| 项 | 数量级 | 说明 |')
w('|---|---|---|')
w('| 原始几何 | 千万～上亿三角面 | `levels.rpf` 76 GB，按 GTA V 同类资产密度估算 |')
w('| 1:1 体素化（1 格 = 1 m） | 10^8～10^9 方块 | 一栋 30 层楼约 3～5 万方块；一个街区百万级 |')
w('| 建议缩放 | 整城 1:8，街区 1:2，地标 1:1 | 高楼按 1:8 后仍有 30～40 格高，视觉可接受 |')
w('| 区块压力 | 单区块 16×16；城市 10 km 跨度 | 必须分区 + Distant Horizons LOD，否则加载即卡死 |')
w('')
w('结论：整城 1:1 不现实；"选一个片区（几平方公里）+ 1:4～1:8 + 远景 LOD"才是能落地的方案。\n')

w('## 七、怎么只下这些文件\n')
w('迅雷只能整包下，选文件要用 qBittorrent / 比特彗星：\n')
w('1. 磁力链添加后**先暂停**（勾选"添加后不自动下载"）。')
w('2. 内容页只勾 P0 五个 + 需要的 P1/P2，保存路径建议 `E:\\GTA6_city`（现在 E: 空出 235.73 GB，完整包也放得下）。')
w('3. 单文件优先：`levels.rpf` 是整块 76 GB，**不能只下前几 MB**（目录在文件尾部）。')
w('4. P0+P1+maps 合计约 %s，比整包省约 %s。\n'
  % (gb(sum(S[p] for p, _ in P0) + tot1 + sum(S[p] for p in mp)), gb(sum(S.values()) - sum(S[p] for p, _ in P0) - tot1 - sum(S[p] for p in mp))))

w('## 八、现实评估与替代路线\n')
w('| 路线 | 可行性 | 工作量 |')
w('|---|---|---|')
w('| GTA6 城市 → MC（本方案） | 低：RPF 格式未公开、无解包器、纹理 swizzle、PBR→MC | 需先逆向容器格式，前置工期不可估 |')
w('| GTA5 Los Santos → MC | 高：CodeWalker + Sollumz + 社区已有成功案例 | 选片区 + 体素化，周级 |')
w('| GTA6 只做地标模型展示 | 中：拿到少量 drawable 后当作静态 mesh 展示 | 需自研渲染 mod 或实体模型承载 |')
w('')
w('务实建议：先用 **GTA5 的 Los Santos** 跑通"解包 → OBJ → 体素化 → Amulet 导入 → LOD"整条管线，再把同一套脚本套到 GTA6 上；等 GTA6 RPF 工具出现后，P0/P1 文件可直接复用。\n')
w('---\n注：素材版权归原厂，自用/私服研究可以，公开发布资源包或地图大概率侵权。Xbox 构建里的可执行文件不要运行。')

open('MC城市移植_文件清单.md', 'w', encoding='utf-8').write('\n'.join(L))
print('ok', len('\n'.join(L)))
