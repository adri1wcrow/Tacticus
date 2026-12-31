# 项目规则

## AI 接手任务

从仓库根目录运行 `git status --short`，保留用户已有改动。根据任务选择入口，执行命令和验证步骤见 [脚本执行指南](scripts/README.md)。

| 用户意图 | 处理方式 |
|---|---|
| 同步新版本、刷新网页数据 | 核对原始配置、语言包和已有排期，运行 `python3 scripts/refresh.py`，校验两份快照。 |
| 补齐图标 | 检查 `resource/Sprite/` 和图标索引，按类别运行导出脚本，再刷新和验证。技能导出依赖最新的本地快照。 |
| 修改字段或跨表关联 | 从 `scripts/game_data/` 和 [字段索引](docs/game-config-paths.md) 追踪来源，修改解析后重新生成快照。 |
| 调整页面或计算 | 从 `consumers/web/js/atlas.mjs` 的路由定位模块。有有效快照时直接启动 HTTP 服务验证交互。 |

当前网页入口是 `consumers/web/index.html`，`tacticus-lib/` 是旧站备份。功能进度见 [开发计划](docs/plan.md)。生成目录会被整体替换，持久修改应写入解析脚本、前端源码或图标来源。完成后报告实际执行结果、缺失输入和验证范围。

## GameConfig 解析与数据标准化

- 用 Python 读取和校验 `resource/` 中导出的 GameConfig 和语言包。标准化产物先写入 `output/`，再由 `scripts/refresh.py` 将网页所需的数据发布到 `consumers/web/data/`。
- 在 `scripts/game_data/` 按 GameConfig 路径和数据领域维护可复用的解析逻辑。读取、语言包索引、领域提取和页面数据组织分别放在 `source.py`、`domains.py` 和 `views.py`。新增页面时，优先组合共享领域数据和页面索引。多个消费者共用的字段解析或跨表关联应放在共享模块里。
- 保留原始 ID、字段大小写、数组顺序及缺失或空值的含义。核实新的字段语义、类型或跨表引用后，更新 [GameConfig 路径索引](docs/game-config-paths.md)。

## 网页动态计算

- 用 JavaScript 实现会随用户选择变化的计算，例如英雄属性、技能数值和武器伤害。将公式放在 `consumers/web/js/` 的可复用模块，页面传入标准化数据和用户选择。
- Python 产物提供动态计算所需的输入，例如基础属性、成长参数、升级槽位和技能数值序列。新增计算时，将公式和舍入规则集中在 JavaScript 模块中，供相关页面复用。
