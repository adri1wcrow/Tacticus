# Scripts

从仓库根目录执行命令。使用 Python 3.9 或更高版本，刷新脚本依赖 Unix 的 `fcntl` 文件锁，适用于 macOS 和 Linux。下载图标还需要 `curl` 和网络连接。

## 新版本更新顺序

1. 核对手动导出的 `resource/TextAsset/GameConfig.json`、`resource/MonoBehaviour/I2Languages_zh-CN.json` 和 `resource/MonoBehaviour/I2Languages_en.json`。本地图标读取自 `resource/Sprite/`。
2. 检查已有 `output/generated/index.json` 的 `source`。如有 `scheduleFile`，定位原排期文件并在每次刷新时传入 `--schedule`。索引只记录文件名，省略参数会使新快照失去外部排期。
3. 按下方说明刷新并核对记录数。需要补图时，先生成数据，再下载对应类别，最后重新刷新。常规刷新只读取本地文件。
4. 校验两份快照，使用 HTTP 服务预览受影响的页面。

刷新会替换 `output/generated/` 和 `consumers/web/data/generated/`。排查新配置时可同时指定两个临时输出根目录。自定义输出时，图标缓存从 `--output` 指定目录下的 `tacticusdb-icons/` 读取。

## 刷新标准化数据

从仓库根目录运行 `python3 scripts/refresh.py`。可用 `--config` 指定配置文件，
重复使用 `--language` 指定语言包，用 `--output` 和 `--web-data` 指定两个输出根目录。

`game_data/source.py` 读取输入并按完整词条键索引语言包。
`game_data/domains.py` 按 GameConfig 路径提取共享领域数据，保留原始 ID、字段和数组顺序。
`game_data/views.py` 把它们组织为七个页面索引，索引中的引用可从共享领域文件取回。
活动索引中的 `index` 指向同一快照的活动数组。输出入口 `generated/index.json` 记录输入文件名、配置元数据、文件路径和每个页面依赖的模块。

素材索引目前覆盖 `upgrades` 中的材料。它保留直接关卡奖励、活动奖牌奖励和嵌套掉落表的渠道，
并将旧升级页已使用的 `奖励ID%分子/分母` 保留为有理数。
嵌套掉落表的触发条件和权重仍待核对，页面将这类概率标为待确认。

### 活动排期

原始配置里的冒险活动条目未提供可关联的排期。可用 `--schedule` 传入单独的 JSON 文件，
以活动的 `eventName` 为键，每项填写来源已经核实的 `start` 和 `end`，格式均为 `YYYY-MM-DD`。
刷新脚本校验日期顺序，页面按活动 ID 读取排期。没有排期的活动会标明日期缺失。

## 浏览器动态计算

[hero-stats.mjs](../consumers/web/js/hero-stats.mjs) 提供 `getProgressionOptions`、
`calculateHeroStats`、`calculateWeaponDamage` 和 `calculateAbilityValues`。
英雄计算以 `units.json`、`equipment.json` 和英雄 ID 为输入。
`rarity` 和 `stars` 选择成长步骤，`level` 用于升级槽位解锁，
`rank` 表示已完整投入的档位数，`slots` 表示下一档已投入的槽位数。
技能数值使用成长步骤和技能等级实时计算。

## 导出图标

根据需要选择命令。下载目录默认为 `output/tacticusdb-icons/`。技能导出固定读取 `output/generated/domains/`，导出脚本的 `--output` 只改变图片保存位置。

```sh
# 技能
python3 scripts/export_tacticusdb_icons.py --category abilities
# 素材
python3 scripts/export_tacticusdb_icons.py --category upgrades
# 仅圣物
python3 scripts/export_tacticusdb_icons.py --relics-only
# 全部装备
python3 scripts/export_tacticusdb_icons.py --category items
```

省略类别默认下载装备和素材。素材可指定 `--size 48`、`96` 或 `192`，默认 192。可用 `--limit 2` 抽查每类开头两项。脚本跳过已有且格式有效的文件，失败后可重跑。下载完成后运行 `python3 scripts/refresh.py`，如使用排期则附上原参数。

## 验证与排错

默认路径下运行以下检查。第一条比较两个目录中的全部文件，第二条检查索引引用、JSON 解析和图标文件，并打印版本标识及页面记录数。

```sh
diff -qr output/generated consumers/web/data/generated
python3 - <<'PY'
import json
from pathlib import Path

root = Path("output/generated")
def read(path):
    return json.loads((root / path).read_text(encoding="utf-8"))

index = read("index.json")
print(index["source"])
for path in index["domains"].values():
    read(path)
for name, view in index["views"].items():
    for domain in view["domains"]:
        assert domain in index["domains"], (name, domain)
    print(name, len(read(view["path"])))
for group, icons in index["icons"].items():
    for filename in icons.values():
        assert (root / "sprites" / filename).is_file(), (group, filename)
    print(group, len(icons))
PY
```

本地预览使用 `python3 -m http.server 8000 --bind 127.0.0.1 --directory consumers/web`。访问 `http://127.0.0.1:8000/#heroes`。端口被占用时可换端口或复用已确认指向此目录的服务。

| 页面或问题 | 检查位置与验证方式 |
|---|---|
| 英雄、圣物、素材、商店 | `atlas-catalogs.mjs`。点击英雄头像调整等级，检查属性与技能，验证圣物和商店关联跳转。 |
| 传说之路、冒险活动、英雄发布 | `atlas-events.mjs`。切换活动，检查路线、敌军或礼包选择。`hre-calculator.mjs` 负责积分门槛计算。 |
| 词条、技能和轮换 | 检查 `atlas-ui.mjs`、`atlas-abilities.mjs`、`shop-terms.mjs` 和 `shop-schedule.mjs`。 |
| 数据加载失败 | 检查服务根目录和 `data/generated/index.json`，核对 `views.py` 的 `VIEW_DEPENDENCIES` 与浏览器请求。 |
| 图标缺失 | 在索引的 `icons` 中按实体 ID 查找文件名，核对 `sprites/`、`game_data/sprites.py` 的别名和下载目录。 |
