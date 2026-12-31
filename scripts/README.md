# Scripts

此目录包含项目的核心脚本，用于数据分析、导出和检查。

## 刷新标准化数据

从仓库根目录运行 `python3 scripts/refresh.py`。可用 `--config` 指定配置文件，
重复使用 `--language` 指定语言包，用 `--output` 和 `--web-data` 指定两个输出根目录。

`game_data/source.py` 读取输入并按完整词条键索引语言包。
`game_data/domains.py` 按 GameConfig 路径提取共享领域数据，保留原始 ID、字段和数组顺序。
`game_data/views.py` 把它们组织为七个页面索引，索引中的引用可从共享领域文件取回。
活动索引中的 `index` 指向同一快照的活动数组。输出入口 `generated/index.json` 记录输入文件名、配置元数据、文件路径和每个页面依赖的模块。

素材索引目前覆盖 `upgrades` 中的材料。它保留直接关卡奖励和活动奖牌奖励的渠道，
并将旧升级页已使用的 `奖励ID%分子/分母` 保留为有理数。
掉落表中的权重、条件和嵌套引用保留在共享数据中，实际概率仍待核对。
圣物、商店与活动索引保留原始引用，礼包、任务、圣物获取来源和日期的展示规则可按页面继续完善。

## 浏览器动态计算

[hero-stats.mjs](../consumers/web/js/hero-stats.mjs) 提供 `getProgressionOptions`、
`calculateHeroStats`、`calculateWeaponDamage` 和 `calculateAbilityValues`。
英雄计算以 `units.json`、`equipment.json` 和英雄 ID 为输入。
`rarity` 和 `stars` 选择成长步骤，`level` 用于升级槽位解锁，
`rank` 表示已完整投入的档位数，`slots` 表示下一档已投入的槽位数。
技能数值使用成长步骤和技能等级实时计算。
