"""
生成《战锤40K：行商浪人/战术》（Warhammer 40,000: Tacticus）5周（35天）大周期固定活动日程。
根据用户设定的每5周大周期内固定活动规则，自动推导并生成当前周期、下个周期或指定日期的活动排期表。

固定周期活动排期规则（每周自周日开始至周六结束）：
- 第一周周三到第一周周六：锦标赛 (Tournament Arena 1)
- 第一周周四到第三周周三：限时战役 (Campaign Event)
- 第二周周日到第三周周六：新英雄登场活动 (HRE - Hero Release Event)
- 第二周周三到第二周周五：英雄冒险 1 (Hero Quest 1)
- 第二周周六到第四周周六：公会战 (Guild War)
- 第三周周二到第三周周五：锦标赛 (Tournament Arena 2)
- 第四周周一到第四周周六：战争机器 (Machine of War Event)
- 第五周周日到第五周周六：传说之路 (LRE - Legendary Release Event)
- 第五周周三到第五周周五：英雄冒险 2 (Hero Quest 2)
- 全周期贯穿 (Day 1 ~ Day 35)：战斗通行证 (Battle Pass) & 7轮神圣征召卡池 (Blessed Requisitions)
"""

import argparse
import datetime
import json
import os
import re
import sys

# 设置标准输出编码为 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# 文件与目录路径
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME_CONFIG_PATH = os.path.join(BASE_DIR, "resource", "TextAsset", "GameConfig.json")
LANG_EN_PATH = os.path.join(BASE_DIR, "resource", "MonoBehaviour", "I2Languages_en.json")
if not os.path.exists(LANG_EN_PATH):
    LANG_EN_PATH = os.path.join(BASE_DIR, "tacticus-lib", "json", "I2Languages_en.json")
LANG_CN_PATH = os.path.join(BASE_DIR, "resource", "MonoBehaviour", "I2Languages_zh-CN.json")

# 周期常量（固定 5 周 = 35 天，每周日 00:00 起至周六 23:59 止）
CYCLE_DAYS = 35
ANCHOR_DATE = datetime.date(2026, 8, 2)  # 基准锚点日期（Cycle 1 第一天，周日）

# 5周周期内固定的 9 项核心活动模板
FIXED_CYCLE_EVENTS_TEMPLATE = [
    {
        "id": "tournament_arena_1",
        "name_cn": "锦标赛 (TA 1)",
        "name_en": "Tournament Arena 1",
        "code": "TA-1",
        "week_desc": "第一周周三到第一周周六",
        "day_start": 4,   # Week 1 Wed
        "day_end": 7,     # Week 1 Sat
        "duration_days": 4,
        "type": "实时对决 (Live PvP)",
        "description_cn": "实时同步 PvP 锦标赛竞技场。根据不同稀有度上限匹配对决，配置专属对决战术与特质增益，积累点数夺取最终宝箱与精通奖励。",
    },
    {
        "id": "campaign_event",
        "name_cn": "限时战役 (CE)",
        "name_en": "Campaign Event",
        "code": "CE",
        "week_desc": "第一周周四到第三周周三",
        "day_start": 5,   # Week 1 Thu
        "day_end": 18,    # Week 3 Wed
        "duration_days": 14,
        "type": "限时关卡 (Special Campaign)",
        "description_cn": "持续 14 天的专属限时战役活动。消耗活动战役专属体力攻克各阶段挑战关卡，收集并解锁特定英雄与稀有升级材料。",
    },
    {
        "id": "hero_release_event",
        "name_cn": "新英雄活动 (HRE)",
        "name_en": "Hero Release Event (HRE)",
        "code": "HRE",
        "week_desc": "第二周周日到第三周周六",
        "day_start": 8,   # Week 2 Sun
        "day_end": 21,    # Week 3 Sat
        "duration_days": 14,
        "type": "新英雄解锁 (Hero Unlock)",
        "description_cn": "核心新角色首发活动，持续 14 天。通过完成日常任务包、消耗普通战役体力、参与竞技场及突袭等全游戏行为获取活动代币，直接解锁新英雄并冲击更高星级军衔。",
    },
    {
        "id": "hero_quest_1",
        "name_cn": "英雄冒险 (Quest 1)",
        "name_en": "Hero Quest 1",
        "code": "Quest-1",
        "week_desc": "第二周周三到第二周周五",
        "day_start": 11,  # Week 2 Wed
        "day_end": 13,    # Week 2 Fri
        "duration_days": 3,
        "type": "英雄挑战 (Hero Quest)",
        "description_cn": "指定特定稀有/史诗英雄的主题闯关副本（为期 3 天）。限制指定阵容入场，通关普通/罕见/史诗难度可获取该英雄碎片及海量技能勋章。",
    },
    {
        "id": "guild_war",
        "name_cn": "公会战 (GW)",
        "name_en": "Guild War",
        "code": "GW",
        "week_desc": "第二周周六到第四周周六",
        "day_start": 14,  # Week 2 Sat
        "day_end": 28,    # Week 4 Sat
        "duration_days": 15,
        "type": "公会对决 (Guild PvP)",
        "description_cn": "跨度为期 15 天的公会阵营战（包含备战布防期与多轮作战对抗）。全公会成员协同攻防争夺战场要塞，产出大量公会商店代币与高阶战略物资。",
    },
    {
        "id": "tournament_arena_2",
        "name_cn": "锦标赛 (TA 2)",
        "name_en": "Tournament Arena 2",
        "code": "TA-2",
        "week_desc": "第三周周二到第三周周五",
        "day_start": 17,  # Week 3 Tue
        "day_end": 20,    # Week 3 Fri
        "duration_days": 4,
        "type": "实时对决 (Live PvP)",
        "description_cn": "大周期内的第二轮实时锦标赛竞技场。各段位公平战力机制，测试阵容搭配深度与实时临场调度能力。",
    },
    {
        "id": "machine_of_war",
        "name_cn": "战争机器 (MoW)",
        "name_en": "Machine of War Event",
        "code": "MoW",
        "week_desc": "第四周周一到第四周周六",
        "day_start": 23,  # Week 4 Mon
        "day_end": 28,    # Week 4 Sat
        "duration_days": 6,
        "type": "兵器突袭 (MoW Event)",
        "description_cn": "专属战争兵器（Machine of War）解锁与强化活动（为期 6 天）。挑战特殊防卫关卡，收集战争兵器组件、高阶弹药以及专属升级材料。",
    },
    {
        "id": "legendary_release_event",
        "name_cn": "传说之路 (LRE)",
        "name_en": "Legendary Release Event (LRE)",
        "code": "LRE",
        "week_desc": "第五周周日到第五周周六",
        "day_start": 29,  # Week 5 Sun
        "day_end": 35,    # Week 5 Sat
        "duration_days": 7,
        "type": "传说解锁 (Legendary Event)",
        "description_cn": "顶级传说英雄专属试炼活动（整整 7 天，压轴登场）。分 Alpha、Beta、Gamma 三大轨道，包含多种苛刻队伍特质限制，考验全卡池广度，通关高层轨道兑换当期传说英雄。",
    },
    {
        "id": "hero_quest_2",
        "name_cn": "英雄冒险 (Quest 2)",
        "name_en": "Hero Quest 2",
        "code": "Quest-2",
        "week_desc": "第五周周三到第五周周五",
        "day_start": 32,  # Week 5 Wed
        "day_end": 34,    # Week 5 Fri
        "duration_days": 3,
        "type": "英雄挑战 (Hero Quest)",
        "description_cn": "大周期内的第二轮英雄冒险活动（为期 3 天），助力玩家突击特定核心角色碎片与特质强化材料。",
    },
]

# 各周期的 7 轮神圣征召卡池配置（每轮持续 5 天，共 35 天）
CYCLE_BANNER_PRESETS = [
    # Cycle 1
    [
        "sp_spec_banner_Faction_Necrons",
        "sp_spec_banner_CommunityChoice",
        "sp_spec_banner_Crusade_Imperial",
        "sp_spec_banner_Faction_ThousandSons",
        "sp_spec_banner_GW_Xenos",
        "sp_spec_banner_LEG_astarLysander",
        "sp_spec_banner_Trait_Terminator",
    ],
    # Cycle 2
    [
        "sp_spec_banner_Faction_Orks",
        "sp_spec_banner_Artillery",
        "sp_spec_banner_Trait_Terrifying",
        "sp_spec_banner_Trait_Mechanical",
        "sp_spec_banner_GW_Imperial",
        "sp_spec_banner_LEG_votanUthar",
        "sp_spec_banner_Trait_RapidAssault",
    ],
    # Cycle 3 (2026-10-11 ~ 2026-11-14)
    [
        "sp_spec_banner_Crusade_Crescendo",
        "sp_spec_banner_Faction_Orks",
        "sp_spec_banner_Trait_Psyker",
        "sp_spec_banner_Faction_DeathGuard",
        "sp_spec_banner_GW_Chaos",
        "sp_spec_banner_LEG_lostaBile",
        "sp_spec_banner_Faction_AdeptusMechanicus",
    ],
    # Cycle 4
    [
        "sp_spec_banner_Faction_Ultramarines",
        "sp_spec_banner_LEG_bloodDante",
        "sp_spec_banner_Faction_AdeptusMechanicus",
        "sp_spec_banner_HealerAndMechanics",
        "sp_spec_banner_Faction_WorldEaters",
        "sp_spec_banner_Trait_BigTarget",
        "sp_spec_banner_Faction_Aeldari",
    ],
]

# 周期定制活动详情覆盖（根据官方公告更新具体主题、规则与盟友阵容）
CYCLE_EVENT_DETAILS_OVERRIDE = {
    3: {
        "tournament_arena_1": {
            "name_cn": "锦标赛 TA 1 (阵营战·征服)",
            "name_en": "Tournament Arena 1: Faction war Conquest",
            "description_cn": "实时同步 PvP 锦标赛 (持续 80 小时)。模式：阵营战·征服模式 (Faction war Conquest)。上限：传说 (Legendary)。规则：禁止部署战争机器 (No MoW)。根据阵营协同占点获取点数夺取最终宝箱。",
        },
        "tournament_arena_2": {
            "name_cn": "锦标赛 TA 2 (能量符文·积分赛)",
            "name_en": "Tournament Arena 2: Power-Ups",
            "description_cn": "实时同步 PvP 锦标赛 (持续 80 小时)。模式：能量符文争夺 (Power-Ups)。上限：传说 (Legendary)。规则：允许部署战争机器 (Allows MoW)。宝箱奖励：包含阿玛吉多顿补给物资 (Armageddon Supplies)。",
        },
        "hero_quest_1": {
            "name_cn": "英雄冒险 1 (努巴里·沙尔达)",
            "name_en": "Hero Quest 1: Nubari Shal'Dar",
            "description_cn": "火蜥蜴阵营新英雄【努巴里·沙尔达】(Salamanders Nubari Shal'Dar) 主题挑战副本 (为期 3 天)。限制出战盟友阵营：极限战士 (Ultramarines)、战斗修女会 (Adepta Sororitas)、圣血天使 (Blood Angels)。",
        },
        "hero_quest_2": {
            "name_cn": "英雄冒险 2 (金姆·斯卡斯特伦)",
            "name_en": "Hero Quest 2: Kimm Skârstreng",
            "description_cn": "沃坦同盟英雄【金姆·斯卡斯特伦】(Leagues of Votann Kimm Skârstreng) 主题挑战副本 (为期 3 天)。限制出战盟友阵营：极限战士 (Ultramarines)、钛族 (T'au)。",
        },
        "legendary_release_event": {
            "name_cn": "传说之路 LRE (法比乌斯·拜尔)",
            "name_en": "Legendary Release Event: Chosen of the Dark Gods (Fabius Bile)",
            "description_cn": "顶级混沌传说英雄【法比乌斯·拜尔】(Fabius Bile) 专属传说之路活动【黑暗诸神选民】(Chosen of the Dark Gods)。分三大轨道多种队伍特质限制，通关高层轨道兑换传说英雄碎片直接解锁！",
        },
    }
}

# 周期官方定制卡池起止排期覆盖
CYCLE_BANNER_SCHEDULE_OVERRIDES = {
    3: [
        {"start_date": "2026-10-10", "end_date": "2026-10-14", "banner_id": "sp_spec_banner_Crusade_Crescendo"},
        {"start_date": "2026-10-15", "end_date": "2026-10-19", "banner_id": "sp_spec_banner_Faction_Orks"},
        {"start_date": "2026-10-20", "end_date": "2026-10-24", "banner_id": "sp_spec_banner_Trait_Psyker"},
        {"start_date": "2026-10-25", "end_date": "2026-10-29", "banner_id": "sp_spec_banner_Faction_DeathGuard"},
        {"start_date": "2026-10-30", "end_date": "2026-11-04", "banner_id": "sp_spec_banner_GW_Chaos"},
        {"start_date": "2026-11-05", "end_date": "2026-11-09", "banner_id": "sp_spec_banner_LEG_lostaBile"},
        {"start_date": "2026-11-10", "end_date": "2026-11-14", "banner_id": "sp_spec_banner_Faction_AdeptusMechanicus"},
    ]
}

# 周期主界面运营与增益事件 (Home Screen Events)
CYCLE_HOMESCREEN_EVENTS = {
    3: [
        {
            "id": "against_the_tide",
            "name_cn": "逆潮之战",
            "name_en": "Against the Tide",
            "start_date": "2026-10-10",
            "end_date": "2026-10-16",
            "description_cn": "击败各模式敌方波次获取积分，兑换军械、情报、远征圣战积分、随机角色碎片以及用于'终点站 (Terminus)'生存活动的专属代币（需要玩家等级20+）。",
        },
        {
            "id": "psyker_boost",
            "name_cn": "灵能者增幅",
            "name_en": "Psyker Boost",
            "start_date": "2026-10-19",
            "end_date": "2026-10-22",
            "description_cn": "竞技场中灵能者属性 +20%（生命、伤害、护甲），且在竞技场、突袭与打捞中获得 3 倍经验值 (3x XP)；使用灵能者击败非召唤敌人获取活动积分。",
        },
        {
            "id": "operation_imperator",
            "name_cn": "全服统御行动",
            "name_en": "Operation Imperator",
            "start_date": "2026-10-26",
            "end_date": "2026-11-01",
            "description_cn": "全服合作世界事件。在竞技场、锦标赛竞技场、突袭与打捞中使用星界军、黑色圣堂或太空野狼击败非召唤单位获取积分，全服玩家共享进度达成里程碑大奖。",
        },
        {
            "id": "faction_focus",
            "name_cn": "阵营聚焦",
            "name_en": "Faction Focus",
            "start_date": "2026-10-26",
            "end_date": "2026-11-01",
            "description_cn": "队伍中每多一个同阵营出战角色，该阵营角色获得 +100% 经验值（最高 +400% 即 5 倍经验，覆盖竞技场、锦标赛、突袭、打捞）；依据队伍中出战人数最多的阵营人数获取活动积分。",
        },
        {
            "id": "warp_surge",
            "name_cn": "亚空间涌动",
            "name_en": "Warp Surge",
            "start_date": "2026-11-05",
            "end_date": "2026-11-08",
            "description_cn": "竞技场混沌角色属性 +20%（伤害、生命、护甲），并根据稀有度获得高额经验倍率（普通2.5x、罕见3x、稀有3.5x、史诗4x、传说4.5x、神话5x）；竞技场开局双方战场各刷出 2 只随机恶魔；击败竞技场与战役中的混沌敌人累积积分。",
        },
    ]
}


def clean_loca_text(text):
    """清理多语言文本中的 Unity 富文本标签与占位符。"""
    if not text:
        return ""
    cleaned = re.sub(r"<[^>]+>", "", text)
    cleaned = re.sub(r"\{\[[^\]]+\]\}", "", cleaned)
    return cleaned.strip()


class TacticusCycleCalendar:
    """Tacticus 5周活动周期日历解析与构建引擎。"""

    def __init__(self):
        self.game_config = {}
        self.en_terms = {}
        self.cn_terms = {}
        self.hero_db = {}
        self.bp_cycles = []
        self.banner_units_map = {}
        self._load_game_assets()

    def _load_game_assets(self):
        """加载游戏配置与中英双语语言包。"""
        if os.path.exists(GAME_CONFIG_PATH):
            with open(GAME_CONFIG_PATH, "r", encoding="utf-8") as f:
                root_json = json.load(f)
                self.game_config = root_json.get("clientGameConfig", {})

        if os.path.exists(LANG_EN_PATH):
            with open(LANG_EN_PATH, "r", encoding="utf-8") as f:
                d = json.load(f)
                self.en_terms = {t["Term"]: t.get("Languages", [""])[0] for t in d["mSource"]["mTerms"]}

        if os.path.exists(LANG_CN_PATH):
            with open(LANG_CN_PATH, "r", encoding="utf-8") as f:
                d = json.load(f)
                self.cn_terms = {t["Term"]: t.get("Languages", [""])[0] for t in d["mSource"]["mTerms"]}

        # 构建英雄数据库
        if "units" in self.game_config:
            lineup = self.game_config["units"].get("lineup", {})
            for hid, h in lineup.items():
                short_en = clean_loca_text(self.en_terms.get(f"Units/{hid}_ShortName", ""))
                short_cn = clean_loca_text(self.cn_terms.get(f"Units/{hid}_ShortName", ""))
                title_en = clean_loca_text(self.en_terms.get(f"Units/{hid}_Title", ""))
                title_cn = clean_loca_text(self.cn_terms.get(f"Units/{hid}_Title", ""))
                name_en = clean_loca_text(self.en_terms.get(f"Units/{hid}_Name", ""))
                name_cn = clean_loca_text(self.cn_terms.get(f"Units/{hid}_Name", ""))

                self.hero_db[hid] = {
                    "id": hid,
                    "short_en": short_en or hid,
                    "short_cn": short_cn or hid,
                    "title_en": title_en,
                    "title_cn": title_cn,
                    "name_en": name_en,
                    "name_cn": name_cn,
                    "faction": h.get("FactionId", ""),
                    "rarity": h.get("BaseRarity", ""),
                }

        # 构建已知战令赛季列表
        if "player" in self.game_config:
            for p in self.game_config["player"].get("playerProfileAssets", []):
                if p.get("source") == "battlepass" and "sourceStartDate" in p:
                    s_dt = datetime.datetime.fromtimestamp(p["sourceStartDate"] / 1000, tz=datetime.timezone.utc).date()
                    e_dt = datetime.datetime.fromtimestamp(p["sourceEndDate"] / 1000, tz=datetime.timezone.utc).date()
                    hero_id = p.get("id")
                    self.bp_cycles.append({"start_date": s_dt, "end_date": e_dt, "hero_id": hero_id})
            self.bp_cycles.sort(key=lambda x: x["start_date"])

        # 构建神圣征召卡池掉落角色映射
        if "loot" in self.game_config:
            dt = self.game_config["loot"].get("dropTables", {})
            for tbl_name, tbl_data in dt.items():
                if tbl_name.startswith("sp_spec_banner_") and tbl_name.endswith("_featured_shards"):
                    root_name = tbl_name.replace("_featured_shards", "")
                    shards = [r.get("reward", "").replace("shards_", "") for r in tbl_data.get("rewards", [])]
                    self.banner_units_map[root_name] = shards

    def resolve_banner_name(self, banner_id):
        """解析神圣征召卡池的中英文名称。"""
        suffix = banner_id.replace("sp_spec_banner_", "")
        title_loca_key = f"UI/SpecialSummoningPortal_titleLocaKey_{suffix}"

        cn_raw = clean_loca_text(self.cn_terms.get(title_loca_key, ""))
        en_raw = clean_loca_text(self.en_terms.get(title_loca_key, ""))

        if banner_id == "sp_spec_banner_CommunityChoice":
            return "Community Choice Requisition", "社区之选神圣征召"
        if banner_id == "sp_spec_banner_Crusade_Imperial":
            return "Crusade Requisition", "远征圣战神圣征召"
        if banner_id == "sp_spec_banner_Crusade_Crescendo":
            return "Terminus Requisition", "终点站生存神圣征召"
        if banner_id == "sp_spec_banner_LEG_lostaBile":
            return "Fabius Bile Squad Requisition", "法比乌斯·拜尔小队神圣征召"
        if banner_id == "sp_spec_banner_Artillery":
            return "Artillery Requisition", "重炮火力神圣征召"
        if banner_id == "sp_spec_banner_MoWs":
            return "War Machines Requisition", "战争兵器神圣征召"
        if banner_id == "sp_spec_banner_Summoners":
            return "Summoners Requisition", "召唤师神圣征召"
        if banner_id == "sp_spec_banner_HeroesOfTheImperium":
            return "Heroes of the Imperium Requisition", "帝国英雄神圣征召"
        if banner_id == "sp_spec_banner_HealerAndMechanics":
            return "Healers & Mechanics Requisition", "医疗兵与机械师神圣征召"

        # 阵营卡池
        if banner_id.startswith("sp_spec_banner_Faction_"):
            faction = banner_id.replace("sp_spec_banner_Faction_", "")
            f_cn = clean_loca_text(self.cn_terms.get(f"UnitDetails/Faction_{faction}", faction))
            f_en = clean_loca_text(self.en_terms.get(f"UnitDetails/Faction_{faction}", faction))
            return f"{f_en} Requisition", f"{f_cn}神圣征召"

        # 公会战卡池
        if banner_id.startswith("sp_spec_banner_GW_"):
            alliance = banner_id.replace("sp_spec_banner_GW_", "")
            a_cn = {"Xenos": "无拘异形", "Imperial": "忠诚帝国", "Chaos": "异端混沌"}.get(alliance, alliance)
            a_en = {"Xenos": "Unbound Xenos", "Imperial": "Loyalist Imperial", "Chaos": "Heretic Chaos"}.get(alliance, alliance)
            return f"{a_en} Guild War Requisition", f"{a_cn}公会战神圣征召"

        # 特质卡池
        if banner_id.startswith("sp_spec_banner_Trait_"):
            trait = banner_id.replace("sp_spec_banner_Trait_", "")
            t_cn = clean_loca_text(self.cn_terms.get(f"Traits/{trait}_Name", trait))
            t_en = clean_loca_text(self.en_terms.get(f"Traits/{trait}_Name", trait))
            return f"{t_en} Trait Requisition", f"{t_cn}特质神圣征召"

        # 传奇英雄小队卡池
        if banner_id.startswith("sp_spec_banner_LEG_"):
            hid = banner_id.replace("sp_spec_banner_LEG_", "")
            h = self.hero_db.get(hid, {})
            h_cn = h.get("short_cn", hid)
            h_en = h.get("short_en", hid)
            return f"{h_en} Squad Requisition", f"{h_cn}小队神圣征召"

        name_cn = cn_raw if cn_raw else f"{suffix}神圣征召"
        name_en = en_raw if en_raw else f"{suffix} Requisition"
        return name_en, name_cn

    def get_cycle_dates(self, target="current", ref_date=None):
        """根据当前时间或指定基准日期推导周期起始日期。"""
        today = ref_date or datetime.date(2026, 10, 4)
        delta_days = (today - ANCHOR_DATE).days
        current_cycle_idx = delta_days // CYCLE_DAYS

        if target == "current":
            target_idx = current_cycle_idx
        elif target == "next":
            target_idx = current_cycle_idx + 1
        elif target == "prev":
            target_idx = current_cycle_idx - 1
        else:
            target_idx = current_cycle_idx

        start_date = ANCHOR_DATE + datetime.timedelta(days=target_idx * CYCLE_DAYS)
        end_date = start_date + datetime.timedelta(days=CYCLE_DAYS - 1)
        cycle_number = target_idx + 1
        return start_date, end_date, cycle_number

    def get_battle_pass_hero(self, start_date):
        """获取对应周期的战令特色英雄信息。"""
        for item in self.bp_cycles:
            if item["start_date"] == start_date:
                hero_id = item["hero_id"]
                hero = self.hero_db.get(hero_id)
                if hero:
                    return hero
                return {"id": hero_id, "short_cn": hero_id, "short_en": hero_id, "title_cn": "", "title_en": "", "faction": "", "rarity": ""}

        # 若配置未收录后续赛季英雄
        return {
            "id": "unknown_future_hero",
            "short_cn": "待游戏更新揭晓",
            "short_en": "To Be Announced",
            "title_cn": "未公开",
            "title_en": "TBA",
            "faction": "待定",
            "rarity": "Epic/Legendary",
        }

    def generate_cycle(self, start_date, cycle_number=1, ref_date=None):
        """构建完整的 5 周（35天）大周期固定活动日程。"""
        end_date = start_date + datetime.timedelta(days=CYCLE_DAYS - 1)
        today = ref_date or datetime.date(2026, 10, 4)

        # 计算当前进行到第几天
        if start_date <= today <= end_date:
            elapsed_days = (today - start_date).days + 1
            current_week = (elapsed_days - 1) // 7 + 1
            status = f"进行中 (Day {elapsed_days}/35，第 {current_week} 周)"
        elif today < start_date:
            days_until = (start_date - today).days
            status = f"未开始 (还有 {days_until} 天)"
        else:
            days_ago = (today - end_date).days
            status = f"已结束 (结束于 {days_ago} 天前)"

        # 战令主打英雄
        bp_hero = self.get_battle_pass_hero(start_date)

        # 构建 9 个周期固定核心活动
        fixed_events = []
        detail_overrides = CYCLE_EVENT_DETAILS_OVERRIDE.get(cycle_number, {})
        for tmpl in FIXED_CYCLE_EVENTS_TEMPLATE:
            ev_id = tmpl["id"]
            ev_override = detail_overrides.get(ev_id, {})
            name_cn = ev_override.get("name_cn", tmpl["name_cn"])
            name_en = ev_override.get("name_en", tmpl["name_en"])
            desc_cn = ev_override.get("description_cn", tmpl["description_cn"])

            ev_start = start_date + datetime.timedelta(days=tmpl["day_start"] - 1)
            ev_end = start_date + datetime.timedelta(days=tmpl["day_end"] - 1)
            is_active = ev_start <= today <= ev_end
            fixed_events.append({
                "id": ev_id,
                "name_cn": name_cn,
                "name_en": name_en,
                "code": tmpl["code"],
                "week_desc": tmpl["week_desc"],
                "type": tmpl["type"],
                "start_date": ev_start.strftime("%Y-%m-%d"),
                "end_date": ev_end.strftime("%Y-%m-%d"),
                "day_range": f"Day {tmpl['day_start']:02d} ~ Day {tmpl['day_end']:02d}",
                "duration_days": tmpl["duration_days"],
                "is_active": is_active,
                "description_cn": desc_cn,
            })

        # 构建 7 轮神圣征召卡池
        banner_schedule_override = CYCLE_BANNER_SCHEDULE_OVERRIDES.get(cycle_number)
        preset_idx = (cycle_number - 1) % len(CYCLE_BANNER_PRESETS)
        selected_banner_ids = CYCLE_BANNER_PRESETS[preset_idx]

        requisitions = []
        for i in range(7):
            if banner_schedule_override and i < len(banner_schedule_override):
                item = banner_schedule_override[i]
                b_id = item["banner_id"]
                r_start_str = item["start_date"]
                r_end_str = item["end_date"]
                r_start = datetime.datetime.strptime(r_start_str, "%Y-%m-%d").date()
                r_end = datetime.datetime.strptime(r_end_str, "%Y-%m-%d").date()
                duration = (r_end - r_start).days + 1
                day_start_idx = (r_start - start_date).days + 1
                day_end_idx = (r_end - start_date).days + 1
                day_range = f"Day {day_start_idx:02d} ~ Day {day_end_idx:02d}" if day_start_idx > 0 else f"{r_start.strftime('%m-%d')} ~ {r_end.strftime('%m-%d')}"
            else:
                r_start = start_date + datetime.timedelta(days=i * 5)
                r_end = r_start + datetime.timedelta(days=4)
                b_id = selected_banner_ids[i]
                duration = 5
                day_range = f"Day {i * 5 + 1:02d} ~ Day {i * 5 + 5:02d}"

            en_name, cn_name = self.resolve_banner_name(b_id)

            unit_ids = self.banner_units_map.get(b_id, [])
            units = []
            for uid in unit_ids:
                h = self.hero_db.get(uid)
                if h:
                    units.append(h)
                else:
                    units.append({
                        "id": uid,
                        "short_cn": uid,
                        "short_en": uid,
                        "title_cn": "",
                        "title_en": "",
                        "faction": "",
                        "rarity": "",
                    })

            is_req_active = r_start <= today <= r_end
            requisitions.append({
                "round": i + 1,
                "banner_id": b_id,
                "name_en": en_name,
                "name_cn": cn_name,
                "start_date": r_start.strftime("%Y-%m-%d"),
                "end_date": r_end.strftime("%Y-%m-%d"),
                "day_range": day_range,
                "duration_days": duration,
                "is_active": is_req_active,
                "featured_units": units,
            })

        # 构建主界面运营事件 (Home Screen Events)
        hse_list = CYCLE_HOMESCREEN_EVENTS.get(cycle_number, [])
        homescreen_events = []
        for hse in hse_list:
            s_dt = datetime.datetime.strptime(hse["start_date"], "%Y-%m-%d").date()
            e_dt = datetime.datetime.strptime(hse["end_date"], "%Y-%m-%d").date()
            homescreen_events.append({
                "id": hse["id"],
                "name_cn": hse["name_cn"],
                "name_en": hse["name_en"],
                "start_date": hse["start_date"],
                "end_date": hse["end_date"],
                "duration_days": (e_dt - s_dt).days + 1,
                "is_active": s_dt <= today <= e_dt,
                "description_cn": hse["description_cn"],
            })

        # 构建 5 周宏观每日排期表 (Week 1 ~ Week 5, Day 01 ~ Day 35)
        weekly_schedules = []
        for w in range(5):
            w_start = start_date + datetime.timedelta(days=w * 7)
            w_end = w_start + datetime.timedelta(days=6)
            week_days = []
            for d in range(7):
                curr_dt = w_start + datetime.timedelta(days=d)
                curr_day_in_cycle = w * 7 + d + 1

                # 查找当天处于生效期内的所有固定活动
                active_events = []
                for fe in fixed_events:
                    if fe["start_date"] <= curr_dt.strftime("%Y-%m-%d") <= fe["end_date"]:
                        active_events.append(fe["name_cn"])

                # 查找当天生效的神圣征召
                active_banner = None
                for req in requisitions:
                    if req["start_date"] <= curr_dt.strftime("%Y-%m-%d") <= req["end_date"]:
                        active_banner = f"{req['name_cn']} (第{req['round']}期)"
                        break

                # 查找当天生效的主界面运营事件
                active_hse = []
                for hse in homescreen_events:
                    if hse["start_date"] <= curr_dt.strftime("%Y-%m-%d") <= hse["end_date"]:
                        active_hse.append(hse["name_cn"])

                week_days.append({
                    "cycle_day": curr_day_in_cycle,
                    "date": curr_dt.strftime("%Y-%m-%d"),
                    "weekday": curr_dt.strftime("%a"),
                    "active_events": active_events,
                    "active_hse": active_hse,
                    "banner": active_banner or "-",
                    "is_today": curr_dt == today,
                })

            weekly_schedules.append({
                "week_num": w + 1,
                "date_range": f"{w_start.strftime('%Y-%m-%d')} ~ {w_end.strftime('%Y-%m-%d')}",
                "days": week_days,
            })

        return {
            "cycle_metadata": {
                "cycle_number": cycle_number,
                "start_date": start_date.strftime("%Y-%m-%d"),
                "end_date": end_date.strftime("%Y-%m-%d"),
                "total_days": CYCLE_DAYS,
                "weeks_count": 5,
                "start_weekday": start_date.strftime("%A"),
                "status": status,
                "battle_pass_hero": bp_hero,
            },
            "fixed_cycle_events": fixed_events,
            "blessed_requisitions": requisitions,
            "homescreen_events": homescreen_events,
            "weekly_schedule": weekly_schedules,
        }


def render_console_report(data):
    """格式化打印友好的控制台报告。"""
    meta = data["cycle_metadata"]
    bp_hero = meta.get("battle_pass_hero", {})
    bp_str = f"{bp_hero.get('short_cn')} ({bp_hero.get('title_cn')}) [{bp_hero.get('faction')} {bp_hero.get('rarity')}]"

    print("=" * 86)
    print(f"       Tacticus 5周活动周期日历 (第 {meta['cycle_number']} 周期: {meta['start_date']} ～ {meta['end_date']})")
    print("=" * 86)
    print(f"【周期起止】: {meta['start_date']} ({meta['start_weekday']}) 至 {meta['end_date']} (共 35 天，5周轮转)")
    print(f"【当前状态】: {meta['status']}")
    print(f"【战斗通行证主打英雄】: {bp_str}")

    print("\n" + "-" * 86)
    print("【第一部分：五周宏观日程表 (Weekly Overview - 包含每日活动与卡池)】")
    print("-" * 86)

    for week in data["weekly_schedule"]:
        print(f"\n* 第 {week['week_num']} 周 ({week['date_range']}):")
        for day in week["days"]:
            today_tag = " <==【今天】" if day["is_today"] else ""
            ev_str = f" | [固定活动]: {', '.join(day['active_events'])}" if day["active_events"] else " | [固定活动]: 无"
            print(f"   - Day {day['cycle_day']:02d} ({day['date']} {day['weekday']}){today_tag}: [卡池]: {day['banner']}{ev_str}")

    print("\n" + "-" * 86)
    print("【第二部分：每个大周期固定出现的 9 项核心活动详情】")
    print("-" * 86)

    for idx, ev in enumerate(data["fixed_cycle_events"], 1):
        status_tag = " 【当前进行中】" if ev["is_active"] else ""
        print(f"\n{idx}. {ev['name_cn']} / {ev['name_en']} [{ev['code']}]{status_tag}")
        print(f"   * 排期规则: {ev['week_desc']} ({ev['day_range']}，共 {ev['duration_days']} 天)")
        print(f"   * 具体日期: {ev['start_date']} 至 {ev['end_date']}")
        print(f"   * 活动形式: {ev['type']}")
        print(f"   * 详细说明: {ev['description_cn']}")

    print("\n" + "-" * 86)
    print("【第三部分：神圣征召轮换卡池 (Blessed Requisitions - 7期共35天)】")
    print("-" * 86)

    for req in data["blessed_requisitions"]:
        status_tag = " 【当前开启中】" if req["is_active"] else ""
        print(f"\n[第 {req['round']} 期] {req['name_cn']} ({req['name_en']}){status_tag}")
        print(f"   * 开启时间: {req['start_date']} ～ {req['end_date']} ({req['day_range']}，持续 {req['duration_days']} 天)")
        unit_names = []
        for u in req["featured_units"]:
            t_str = f" ({u['title_cn']})" if u["title_cn"] else ""
            unit_names.append(f"{u['short_cn']}{t_str}")
        print(f"   * 概率提升: {', '.join(unit_names)}")

    if data.get("homescreen_events"):
        print("\n" + "-" * 86)
        print("【第四部分：主界面运营与增益活动 (Home Screen Events)】")
        print("-" * 86)
        for hse in data["homescreen_events"]:
            status_tag = " 【当前进行中】" if hse["is_active"] else ""
            print(f"\n* {hse['name_cn']} ({hse['name_en']}){status_tag}")
            print(f"   * 活动时间: {hse['start_date']} 至 {hse['end_date']} (共 {hse['duration_days']} 天)")
            print(f"   * 规则说明: {hse['description_cn']}")

    print("\n" + "=" * 86)


def render_markdown_report(data):
    """生成 Markdown 格式文本报告。"""
    meta = data["cycle_metadata"]
    bp_hero = meta.get("battle_pass_hero", {})
    bp_str = f"**{bp_hero.get('short_cn')}** ({bp_hero.get('title_cn')}) `[{bp_hero.get('faction')} {bp_hero.get('rarity')}]`"

    lines = []
    lines.append(f"# Tacticus 5周活动周期日历（第 {meta['cycle_number']} 周期）\n")
    lines.append(f"- **周期起止时间**：`{meta['start_date']}` 至 `{meta['end_date']}`（共 35 天，5 周无缝轮转）")
    lines.append(f"- **当前进行状态**：{meta['status']}")
    lines.append(f"- **战斗通行证英雄**：{bp_str}\n")

    lines.append("## 一、大周期固定活动规则速查表\n")
    lines.append("| 序号 | 活动名称 | 英文名 / 代码 | 周期排期规则 | 本期起止时间 | 持续天数 | 活动类型 |")
    lines.append("| :---: | :--- | :--- | :--- | :--- | :---: | :--- |")
    for idx, ev in enumerate(data["fixed_cycle_events"], 1):
        lines.append(f"| {idx} | **{ev['name_cn']}** | {ev['name_en']} (`{ev['code']}`) | {ev['week_desc']} ({ev['day_range']}) | `{ev['start_date']}` ～ `{ev['end_date']}` | {ev['duration_days']} 天 | {ev['type']} |")

    lines.append("\n## 二、五周宏观日程排期表（每日活动与卡池）\n")
    lines.append("| 周期天数 | 日期 | 星期 | 当天固定活动 (Fixed Events) | 运营增益活动 (Home Screen Events) | 神圣征召轮换卡池 |")
    lines.append("| :--- | :--- | :--- | :--- | :--- | :--- |")

    for week in data["weekly_schedule"]:
        for day in week["days"]:
            ev_str = "<br>".join(day["active_events"]) if day["active_events"] else "-"
            hse_str = "<br>".join(day.get("active_hse", [])) if day.get("active_hse") else "-"
            today_mark = " **(今天)**" if day["is_today"] else ""
            lines.append(f"| Day {day['cycle_day']:02d} | `{day['date']}`{today_mark} | {day['weekday']} | {ev_str} | {hse_str} | **{day['banner']}** |")

    lines.append("\n## 三、固定活动详细规则与说明\n")
    for idx, ev in enumerate(data["fixed_cycle_events"], 1):
        lines.append(f"### {idx}. {ev['name_cn']} ({ev['name_en']} - `{ev['code']}`)")
        lines.append(f"- **排期规则**：{ev['week_desc']}（{ev['day_range']}，共 {ev['duration_days']} 天）")
        lines.append(f"- **具体时间**：`{ev['start_date']}` 至 `{ev['end_date']}`")
        lines.append(f"- **活动形式**：{ev['type']}")
        lines.append(f"- **详细说明**：{ev['description_cn']}\n")

    lines.append("## 四、神圣征召轮换卡池 (7 期共 35 天)\n")
    for req in data["blessed_requisitions"]:
        lines.append(f"### [第 {req['round']} 期] {req['name_cn']} ({req['name_en']})")
        lines.append(f"- **开启时间**：`{req['start_date']}` ～ `{req['end_date']}`（{req['day_range']}，共 {req['duration_days']} 天）")
        unit_strs = [f"`{u['short_cn']}`" + (f" ({u['title_cn']})" if u["title_cn"] else "") for u in req["featured_units"]]
        lines.append(f"- **概率提升人物**：{', '.join(unit_strs)}\n")

    if data.get("homescreen_events"):
        lines.append("## 五、主界面运营与增益活动 (Home Screen Events)\n")
        for hse in data["homescreen_events"]:
            lines.append(f"### * {hse['name_cn']} ({hse['name_en']})")
            lines.append(f"- **活动时间**：`{hse['start_date']}` 至 `{hse['end_date']}`（共 {hse['duration_days']} 天）")
            lines.append(f"- **活动规则与说明**：{hse['description_cn']}\n")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="生成《战锤40K：行商浪人/战术》5周大周期固定活动日程")
    parser.add_argument("-c", "--cycle", choices=["current", "next", "prev"], default="current", help="周期选择: current(当前), next(下个), prev(上个)")
    parser.add_argument("-d", "--date", help="指定基准日期 (YYYY-MM-DD)，自动计算所在周期")
    parser.add_argument("-s", "--start-date", help="直接指定周期的第1天日期 (YYYY-MM-DD)")
    parser.add_argument("-o", "--output", help="输出文件路径 (支持 .json 或 .md)")
    parser.add_argument("-m", "--markdown", action="store_true", help="在控制台直接输出 Markdown 格式")

    args = parser.parse_args()

    calendar_engine = TacticusCycleCalendar()

    if args.start_date:
        start_date = datetime.datetime.strptime(args.start_date, "%Y-%m-%d").date()
        cycle_num = ((start_date - ANCHOR_DATE).days // CYCLE_DAYS) + 1
        ref_dt = start_date
    else:
        ref_dt = datetime.datetime.strptime(args.date, "%Y-%m-%d").date() if args.date else None
        start_date, _, cycle_num = calendar_engine.get_cycle_dates(args.cycle, ref_dt)

    cycle_data = calendar_engine.generate_cycle(start_date, cycle_num, ref_dt)

    if args.markdown:
        md_text = render_markdown_report(cycle_data)
        print(md_text)
    else:
        render_console_report(cycle_data)

    if args.output:
        os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
        if args.output.endswith(".md"):
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(render_markdown_report(cycle_data))
        else:
            with open(args.output, "w", encoding="utf-8") as f:
                json.dump(cycle_data, f, ensure_ascii=False, indent=2)
        print(f"\n[OK] 周期日程已保存至: {args.output}")


if __name__ == "__main__":
    main()
