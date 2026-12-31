# Tacticus

Tacticus 游戏资料查询和规划工具。

AI 接手项目时先读 [项目规则与任务入口](AGENTS.md)，常用命令见 [脚本执行指南](scripts/README.md)。

[基础展示计划](docs/plan.md)记录功能、实施步骤和数据来源。

| 目录 | 用途 |
|---|---|
| `resource/` | 手动导出的游戏原始文件，包括 `GameConfig.json` 和语言包。 |
| `scripts/` | 数据处理、导出和校验脚本。 |
| `output/` | 标准化数据的中间输出目录。 |
| `consumers/web/` | 静态网页及其使用的数据快照，数据位于 `data/`。 |
| `tacticus-lib/` | 旧站备份，供迁移时对照。 |

## GameConfig

原始配置位于 [resource/TextAsset/GameConfig.json](resource/TextAsset/GameConfig.json)，
业务字段位于 `clientGameConfig`，内部通过英雄、技能、装备、关卡和奖励等 ID 关联。
读取时保留字段大小写，以及技能数值、升级槽位和关卡数组的顺序。字段类型、用途及待确认项见
[GameConfig 路径索引](docs/game-config-paths.md)。

中英文语言包位于 [resource/MonoBehaviour/](resource/MonoBehaviour/)。
现有脚本从 `mSource.mTerms[]` 建立 `Term → Languages[0]` 的索引，
再根据配置中的 `locaKey` 或实体 ID 查找词条，并填入技能数值或任务参数。
商店和奖励页面共用 [通用商品与货币词表](consumers/web/js/shop-terms.mjs)，涵盖素材品质、技能章、晋升宝珠和活动代币等。

旧站的 `GameConfig.js` 和 `GameConfigBak.json` 是同一份旧快照。
原始文件与旧快照的 `clientGameConfigVersion` 均为 `"000"`。
刷新时应显式选择原始配置和语言包，并记录输入路径和配置的 `fullConfigHash`，
避免部分旧脚本因输入缺失回退到旧快照。

## 数据刷新与本地预览

运行 `python3 scripts/refresh.py` 从 `resource/` 读取原始配置和中英文语言包，
生成 `output/generated/`，再将同一快照发布到 `consumers/web/data/generated/`。
页面通过 `data/generated/index.json` 查找共享数据和页面索引。
输入参数、活动排期格式和动态计算接口见 [脚本说明](scripts/README.md)。

从仓库根目录运行 `python3 -m http.server --directory consumers/web 8000`，
然后打开 `http://localhost:8000/`，从顶部导航进入英雄、圣物、素材掉落、商店、传说之路、冒险活动或英雄发布。
