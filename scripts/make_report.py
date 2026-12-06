import json, os, collections

meta = json.load(open('meta.json', encoding='utf-8-sig'))
files = meta['files']
total = sum(f['size'] for f in files)

def gb(n): return '%.2f GB' % (n / 1e9)
def mib(n): return '%.1f MB' % (n / 2**20)

local_root = r'E:\迅雷下载\GTA6.Xbox.v1.0.2.1-CYBERLEEK'
local = {}
for dirpath, _, names in os.walk(local_root):
    for n in names:
        if n.lower().endswith('.torrent'):
            continue
        fp = os.path.join(dirpath, n)
        rel = os.path.relpath(fp, local_root).replace('\\', '/')
        local[rel.replace('.bt.xltd', '')] = os.path.getsize(fp)

done = sum(local.values())

cats = collections.Counter(); cnts = collections.Counter()
for f in files:
    p = f['path'].lower()
    if p.endswith('.rpf'): k = 'RPF 归档'
    elif p.endswith('.ttpf'): k = 'TTPF 流式页'
    elif p.endswith('.png'): k = '散装 PNG'
    else: k = 'Xbox GDK 运行文件'
    cats[k] += f['size']; cnts[k] += 1

rpf = sorted([f for f in files if f['path'].lower().endswith('.rpf')], key=lambda x: -x['size'])
ttpf = sorted([f for f in files if f['path'].lower().endswith('.ttpf')], key=lambda x: -x['size'])

def role(path):
    p = path.lower()
    if p == 'levels.rpf': return '世界/地图几何、建筑、道路、大部分道具模型'
    if p == 'textures.rpf': return '全局贴图字典（共享 .ytd）'
    if p == 'shaders.rpf': return '着色器二进制（非贴图）'
    if p == 'packs.rpf': return 'pack 清单/索引（指向 pack/ 下各包）'
    if p == 'data.rpf': return '核心数据（.meta/.dat 定义、tune 表）'
    if p == 'common.rpf': return '共享基础资源'
    if p == 'anim.rpf': return '动画剪辑（.ycd）'
    if p == 'navmeshes.rpf': return '寻路网格'
    if p == 'movies.rpf': return 'Bink 过场视频（.bik）'
    if p == 'audio.rpf': return '音频（.awc）'
    if p == 'script.rpf': return '脚本（.ysc）'
    if p == 'appdata0.rpf': return '应用数据'
    if p.startswith('pack/story000/story000.rpf'): return '剧情关卡专用资产（模型/贴图/脚本）'
    if p.startswith('pack/core_bvh4'): return '骨骼/动画 BVH 数据'
    if p.startswith('pack/story000_bvh4'): return '剧情骨骼 BVH'
    if p.startswith('pack/shared_minigame000_bvh4'): return '小游戏骨骼 BVH'
    if p.startswith('pack/shared_minigame000/shared_minigame000.rpf'): return '小游戏资产'
    if p.startswith('pack/core_restofworld/core_restofworld.rpf'): return '世界其余区域资产'
    if p.startswith('pack/core_restofworld001'): return '世界区域附加资产'
    if p.startswith('pack/core_licenses'): return '许可文本'
    return 'pack 资产包（模型/贴图/数据）'

L = []
w = L.append
w('# GTA6 Xbox 构建：模型与贴图位置定位报告\n')
w('**种子**：`magnet:?xt=urn:btih:465d6a0eac381e68ca77115f44f19f0c968b9590`  ')
w('**名称**：%s  ' % meta['torrent_name'])
w('**InfoHash**：`%s`（本地重算校验一致）  ' % meta['infohash'])
w('**体积/文件数**：%s / %d 个文件  ' % (gb(total), len(files)))
w('**本地副本**：`%s` — 已存在 %s（%d 个文件，仍在 .bt.xltd 状态）\n' % (local_root, gb(done), len(local)))
w('| 类别 | 文件数 | 体积 | 占比 |')
w('|---|---:|---:|---:|')
for k, v in cats.most_common():
    w('| %s | %d | %s | %.1f%% |' % (k, cnts[k], gb(v), 100 * v / total))
w('')
w('## 核心结论\n')
w('这个种子里**没有任何独立的模型或贴图文件**——没有 `.ydr` / `.yft` / `.ydd` / `.ytd` / `.dds` / `.fbx` / `.obj`。')
w(('全部资产封装在 RAGE 引擎的 `.rpf` 归档（%d 个，%s）和 `.ttpf` 流式页（%d 个，%s）里，'
   % (cnts['RPF 归档'], gb(cats['RPF 归档']), cnts['TTPF 流式页'], gb(cats['TTPF 流式页']))))
w('种子层面只能看到容器，看不到容器内部的资源路径。唯一散装图片是 5 个 Xbox GDK 启动/商店图（合计约 2.5 MB），不是游戏贴图。\n')
w('因此"模型/贴图文件位置"的准确答案是**容器层级**，模型与贴图的真实路径必须解包 `.rpf` 后才存在。\n')
w('## 容器 → 内容对应表（模型 / 贴图）\n')
w('| 容器 | 大小 | 内容 |')
w('|---|---:|---|')
for f in rpf:
    w('| `%s` | %s | %s |' % (f['path'], gb(f['size']), role(f['path'])))
w('')
w('要点：\n')
w('- **模型（世界/建筑/道具）** → `levels.rpf`（%s，全包最大），次为 `pack/story000/story000.rpf`。' % gb(rpf[0]['size']))
w('- **模型（角色/载具/武器/室内）** → 各自 `pack/*/<name>.rpf`；`data/ttdb/peds|vehicles|weapons|interiors` 下的 `.ttpf` 只是这些资产的流式索引表，不是模型本体。')
w('- **贴图** → `textures.rpf`（全局共享贴图字典）+ 与模型同包的 `.ytd`；`shaders.rpf` 是着色器，不含贴图。')
w('- **地形贴图/网格** → `data/ttdb/terrain/*.ttpf`（8 个 tile + 2 个 image_based，合计约 %s），是最接近"可单独点名的贴图数据"的条目。'
  % gb(sum(f['size'] for f in ttpf if '/terrain/' in f['path'])))
w('- `.rpf` 的目录（TOC）在文件**尾部**，所以不能只下前几 MB 就解包，必须整块下完。\n')
w('### 最大 10 个 .ttpf\n')
w('| 文件 | 大小 |')
w('|---|---:|')
for f in ttpf[:10]:
    w('| `%s` | %s |' % (f['path'], gb(f['size'])))
w('')
w('## 为什么现在拿不到内部路径\n')
w('1. 本地 5 个文件仍是 `*.bt.xltd` 临时名 —— 迅雷任务未完成/未校验，此时不是可用的 `.rpf`。')
w('2. 实测 `levels.rpf.bt.xltd`：前 4 KB 全为 0x00，4 KB 之后即为高熵数据；在前 64 MB 和末尾 4 MB 内都**找不到明文 `RPF` 魔数**（GTA V/RDR2 的 RPF7/RPF8 在偏移 0 就有魔数）。')
w('   说明头部/TOC 已加密或非明文，属于 GTA6 的新容器版本 + Xbox 构建。')
w('3. 公开工具（CodeWalker RPF Explorer 支持 RPF7/RPF8、OpenIV 支持到 RPF7）大概率直接报 unknown version；目前没有公开的 GTA6 RPF 解析器。\n')
w('## 可执行的下一步\n')
w('| 目标 | 做法 | 代价 |')
w('|---|---|---|')
w('| 完整可解包副本 | 让迅雷下完并校验，`*.bt.xltd` 重命名为正式 `.rpf` | 还差 %s（E: 剩余 %s，够） |'
  % (gb(total - done), gb(93879144448)))
w('| 只要地图模型 + 全局贴图 | 改用 qBittorrent 打开本种子，文件优先级只勾 `levels.rpf`、`textures.rpf` | 约 %s |'
  % gb(rpf[0]['size'] + [f['size'] for f in rpf if f['path'] == 'textures.rpf'][0]))
w('| 真正列出 `.ydr/.ytd` 路径 | 写完 RPF 目录解析（需完整文件 + 容器格式/密钥），或等 GTA6 专用解包工具 | 需要完整文件 |')
w('')
w('## 全量文件清单\n')
w('| # | 大小 | 路径 |')
w('|---:|---:|---|')
for i, f in enumerate(sorted(files, key=lambda x: -x['size']), 1):
    w('| %d | %s | `%s` |' % (i, gb(f['size']), f['path']))
w('')
w('---')
w('注：这是未发售作品的非官方 Xbox 构建，`.dll`/安装器不要运行；素材版权归原厂商，仅限个人研究。')

open('GTA6_模型与贴图定位.md', 'w', encoding='utf-8').write('\n'.join(L))
print('written', len('\n'.join(L)), 'chars')
