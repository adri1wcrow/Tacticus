# Tacticus 基础展示计划

每项按「确认输入 → 生成数据 → 实现页面 → 对照验收」推进。勾选项用于记录进度。原始字段见 [GameConfig 路径索引](game-config-paths.md)，已有页面和脚本作为解析参考。

## 共用数据流程

- [ ] 确认每个页面的数据字段、引用关系和衍生计算。把核实的字段含义补入路径索引。
- [x] 统一读取 `resource/TextAsset/GameConfig.json` 和 `resource/MonoBehaviour/` 的语言包，保留内部 ID、完整词条键和配置来源。
- [x] 建立正式刷新入口。用 Python 脚本生成 `output/` 的标准化数据，校验成功后将网页需要的数据写入 `consumers/web/data/`。
- [ ] 用同一份配置验证各页面的数据版本、关联结果和缺失字段的显示。

七个基础页面已接入 `consumers/web/index.html`。掉落表概率和冒险活动的已核实排期继续按各节待办补充。

## 1. 英雄列表

**目标**。展示英雄列表，支持一键调整整张列表的稀有度、等级和品阶。筛选项包括大阵营（帝国、混沌、异形）、小阵营、特性和近战／远程。

- [ ] 复核旧属性页的成长计算，明确稀有度、等级和品阶各自控制哪些字段，以及超出英雄可达范围时如何显示。
- [x] 导出英雄基础属性、成长数据和筛选字段。用 `GrandAllianceId` 和 `FactionId` 建立两级阵营关系，从 `weapons[]` 提取攻击方式，并保留同时具有近战和远程的情况。
- [x] 实现列表、全局调整和组合筛选。抽样对照旧页的属性结果，并验证大阵营改变后小阵营选项随之更新。

**读取**。`units.lineup`、`units.factions`、`units.damageProfiles`、`units.heroProgressionSteps`、`units.heroProgressionStepsPerUnit`、`units.xpLevels`、顶层 `upgrades` 和语言包。参考 [英雄属性页](../tacticus-lib/heroStat.html)、[英雄升级页](../tacticus-lib/heroUpgrade.html)和[英雄导出脚本](../scripts/export_heroes_manifest.py)。

## 2. 圣物列表

**目标**。以现有圣物页为基准，展示圣物属性、特殊效果、适配英雄和获取来源。

- [x] 从 `items` 筛出圣物，关联技能、可装备英雄和语言词条。
- [ ] 复用现有导出逻辑，核对商店、任务和活动等奖励来源，生成圣物列表数据。
- [ ] 对照旧页抽查圣物效果、可用英雄和获取来源。

**读取**。`items.*.isRelic`、`levels`、`abilityId`、`allowedUnits`、`allowedFactions`，以及 `units.abilities`、`units.lineup`、`shop.merchants`、`quests.groups`、`liveEvents`、`loot` 和语言包。参考 [圣物页](../tacticus-lib/relic.html)和[圣物导出脚本](../scripts/update_relics_full_data.py)。

## 3. 素材掉落

**目标**。按素材列出掉落关卡和掉落几率，覆盖常规战役与限时战役。

- [x] 从战役关卡的 `loot` 追踪奖励 ID 和掉落表，区分可重复掉落、固定奖励和首次或奖牌奖励。
- [x] 关联限时战役活动中的关卡 ID，保留所属活动和关卡类型。
- [ ] 核实掉落表的权重、数量范围和条件如何影响概率。只有计算口径得到确认的记录才显示百分比，其余标为概率待确认。
- [x] 构建「素材 → 战役 → 关卡」索引，按阵营英雄的升级需求和制作原料筛选素材。

**读取**。`battles.campaigns.*[].battles[].loot`、`loot.dropTables`、`loot.dropTableRewardViews`、`upgrades`、`resourceCrafting.recipes` 和语言包。限时战役另查 `eventType = campaignEvent` 的 `campaigns[]`，重点核对 `standardBattles`、`extremisBattles` 与 `campaignBattleId`。参考 [旧英雄升级页](../tacticus-lib/heroUpgrade.html)。

## 4. 商店列表

**目标**。按商店展示商品，列出配置可确定的价格、货币、内容和轮换条件。

- [x] 盘点商人商店、常规商品分组和活动商店，确认各自的栏目和商品来源。
- [x] 关联商品、奖励、宝箱和价格配置，解析老兵商店等已知轮换规则。
- [ ] 对照旧商人页核对商品槽位与星期筛选，再抽查其他商店及可见条件。

**读取**。`shop.merchants`、`shop.products`、`shop.realMoneyProducts`、`shop.segments`、`shop.shopSectionConfigs`、`shop.offers`、`loot.chests`、`loot.dropTables` 和语言包。参考 [旧商人页](../tacticus-lib/merchants.html)和[商店检查脚本](../scripts/check_merchants.py)。

## 5. 传说人物活动（LRE）

**目标**。按活动、路线和关卡展示关卡条件及敌人列表。

- [x] 从 `legendaryHeroEvent` 提取活动与路线，通过 `lanes[].battleSetId` 关联关卡组。
- [x] 复用旧页解析路线和关卡条件的方式，核对敌人名单、数量和波次的来源；按现有配置能确认的粒度呈现。
- [ ] 对照旧页抽查多条路线，验证条件和敌人属于正确关卡。

**读取**。`liveEvents.idunLiveEventConfigs[]`、`battles.battleSets`、`units.npc`、语言包，以及路线或关卡引用的棋盘与敌人配置。参考 [旧 LRE 页](../tacticus-lib/legend.html)和[条件解析工具](../tacticus-lib/js/parseUtils.js)。

## 6. 冒险活动（「某某的任务」）

**目标**。展示活动日期、允许阵营、关卡和每关限制条件。

- [ ] 从 `linearHeroEvent` 样本核对本地化名称，确认它与游戏内「某某的任务」的对应关系。
- [x] 解析 `allowedFactions` 和 `tiers`，追踪关卡引用、限制条件及适用层级。
- [ ] 核实活动起止日期来自哪份配置或排期。日期缺失时显示待确认，记录已确认日期的来源和时区。
- [ ] 选一期活动，逐关验收阵营筛选和条件展示。

**读取**。`liveEvents.idunLiveEventConfigs[]` 中的 `linearHeroEvent`、`units.factions`、语言包及 `tiers` 引用的关卡配置。排期先查 [周期活动脚本](../scripts/generate_cycle_events.py)，再确认是否需要独立的活动排期输入。

## 7. 英雄发布活动（HRE）

**目标**。按期展示发布英雄、礼包、活动任务和宝箱奖励。

- [x] 从 `heroReleaseEvent` 提取英雄、任务组和商店分组。
- [x] 关联礼包商品、价格和实际奖励，拆开显示直接发放内容、宝箱内容与任务奖励。
- [ ] 对照旧页，验证同一期活动的礼包、任务及宝箱都关联到对应活动。

**读取**。`liveEvents.idunLiveEventConfigs[]` 中的 `heroReleaseEvent`、`units.lineup`、`quests.groups`、`shop.segments`、`shop.products`、`shop.offers`、`shop.realMoneyProducts`、`loot.chests`、`loot.dropTables` 和语言包。参考 [旧 HRE 页](../tacticus-lib/heroRelease.html)、[活动页](../tacticus-lib/event.html)和[活动奖励检查脚本](../scripts/check_events_and_rewards.py)。
