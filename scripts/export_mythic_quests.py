"""
导出《战锤40K：战术》（Warhammer 40,000: Tacticus）所有英雄对应的神话任务中文介绍。
参考 tacticus-lib/mythicQuest.html 及其解析工具 js/parseUtils.js 的解析逻辑，
读取游戏底层配置与中文语言包，将全部英雄的神话任务解析为通顺易读的中文介绍，
按大阵营（帝国、混沌、异形）与细分派系进行结构化分类导出。

同时将任务分为 3 大类型：
1. 强度型：限制 1 回合或 1 场战斗完成，需要达到某种数值（伤害或治疗）
2. 技巧型：限制 1 回合或 1 场战斗完成，需要达到某种条件
3. 耐力型：不限场次完成。

支持导出格式：Markdown (.md)、JSON (.json)、CSV (.csv) 以及 Web Manifest (.js/.json)
"""

import argparse
import csv
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

# 设置控制台输出编码
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 默认配置与语言包路径
DEFAULT_TXT_PATH = os.path.join(BASE_DIR, "resource", "TextAsset", "GameConfig.txt")
DEFAULT_CONFIG_PATH = os.path.join(BASE_DIR, "resource", "TextAsset", "GameConfig.json")
BACKUP_CONFIG_PATH = os.path.join(BASE_DIR, "tacticus-lib", "json", "GameConfigBak.json")
DEFAULT_LANG_PATH = os.path.join(BASE_DIR, "resource", "MonoBehaviour", "I2Languages_zh-CN.json")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
WEB_JSON_DIR = os.path.join(BASE_DIR, "tacticus-lib", "json")

# 大阵营排序优先级与显示名
ALLIANCE_ORDER = ["Imperial", "Chaos", "Xenos"]
ALLIANCE_NAME_MAP = {
    "Imperial": "帝国 (Imperial)",
    "Chaos": "混沌 (Chaos)",
    "Xenos": "异形 (Xenos)",
}


class MythicQuestExporter:
    """神话任务解析与导出器"""

    def __init__(self, config_path: Optional[str] = None, lang_path: str = DEFAULT_LANG_PATH):
        if config_path and os.path.exists(config_path):
            self.config_path = config_path
        elif os.path.exists(DEFAULT_TXT_PATH):
            self.config_path = DEFAULT_TXT_PATH
        elif os.path.exists(DEFAULT_CONFIG_PATH):
            self.config_path = DEFAULT_CONFIG_PATH
        else:
            self.config_path = BACKUP_CONFIG_PATH
        self.lang_path = lang_path
        self.text_dict: Dict[str, str] = {}
        self.game_config: Dict[str, Any] = {}
        self.heroes: Dict[str, Any] = {}
        self.factions: Dict[str, Any] = {}
        self.quests_pool: List[Dict[str, Any]] = []

    def load_data(self) -> None:
        """加载游戏配置文件与多语言包"""
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"未找到游戏配置文件: {self.config_path}")
        if not os.path.exists(self.lang_path):
            raise FileNotFoundError(f"未找到语言包文件: {self.lang_path}")

        print(f"[1/4] 正在加载语言包: {self.lang_path}")
        with open(self.lang_path, "r", encoding="utf-8") as f:
            lang_raw = json.load(f)
        self._build_text_dict(lang_raw)

        print(f"[2/4] 正在加载游戏配置: {self.config_path}")
        with open(self.config_path, "r", encoding="utf-8") as f:
            raw_cfg = json.load(f)
        cfg = raw_cfg.get("clientGameConfig", raw_cfg)
        self.game_config = cfg
        self.heroes = cfg.get("units", {}).get("lineup", {})
        self.factions = cfg.get("units", {}).get("factions", {})

        # 收集任务池
        groups = cfg.get("quests", {}).get("groups", {})
        self.quests_pool = []
        for g in groups.values():
            if isinstance(g, dict) and "quests" in g and isinstance(g["quests"], list):
                self.quests_pool.extend(g["quests"])

    def _build_text_dict(self, lang_raw: Dict[str, Any]) -> None:
        """解析并扁平化 I2Languages 语言词条"""
        self.text_dict = {}
        terms = lang_raw.get("mSource", {}).get("mTerms", [])
        for t in terms:
            term = t.get("Term", "")
            languages = t.get("Languages", [])
            if not languages or not languages[0]:
                continue
            # 清理 Unity 富文本标签
            cleaned = self._clean_rich_text(languages[0])
            self.text_dict[term] = cleaned

            # 兼容带有特定前缀的简称
            prefixes = [
                ("Abilities/", 10),
                ("Units/", 6),
                ("UnitDetails/", 12),
                ("Traits/", 7),
                ("Quests/", 7),
                ("UnitEffects/", 12),
                ("Items/", 6),
                ("Damage/", 7),
                ("Upgrades/", 9),
            ]
            for pfx, pfx_len in prefixes:
                if term.startswith(pfx):
                    short_key = term[pfx_len:]
                    self.text_dict[short_key] = cleaned
                    break

    @staticmethod
    def _clean_rich_text(text: str) -> str:
        """剥除 Unity 富文本标签保留纯文本"""
        if not text:
            return ""
        cleaned = re.sub(r"<[^>]+>", "", text)
        return cleaned.strip()

    def trans(self, key: str) -> str:
        """翻译词条，若未找到则多前缀回退"""
        if not key:
            return ""
        if key in self.text_dict:
            return self.text_dict[key]
        for pfx in [
            "Quests/",
            "Units/",
            "UnitDetails/",
            "Traits/",
            "UnitEffects/",
            "Abilities/",
            "Damage/",
            "Items/",
        ]:
            full_key = pfx + key
            if full_key in self.text_dict:
                return self.text_dict[full_key]
        return key

    def _resolve_nested_placeholders(self, text: str) -> str:
        """递归解析文本中遗留的 {[Key]} 占位符"""
        for _ in range(6):
            matches = re.findall(r"\{\[([A-Za-z0-9_/]+)\]\}", text)
            if not matches:
                break
            for raw_key in matches:
                rep = self.trans(raw_key)
                if rep == raw_key and "/" in raw_key:
                    rep = self.trans(raw_key.split("/", 1)[1])
                text = text.replace(f"{{[{raw_key}]}}", rep)
        return text

    def parse_task_desc(
        self,
        loca_key: Optional[str],
        name: Optional[str],
        target: Any,
        task_params: Optional[Dict[str, Any]],
        hero_id: str,
    ) -> str:
        """
        解析单个神话任务目标的中文描述
        参考 parseUtils.js 与 commonParseUtils 逻辑
        """
        hero_short_name = self.trans(f"{hero_id}_ShortName")
        d = dict(task_params or {})
        d["heroName"] = hero_short_name
        d["target"] = target
        d["targetAmount"] = target

        # 优先使用 locaKey，缺失则退回 name
        lookup_key = loca_key if loca_key else (f"{name}_description" if name else "")
        tpl = self.trans(lookup_key)
        if not tpl or tpl == lookup_key:
            if name:
                tpl = self.trans(f"{name}_description")
            if not tpl or tpl == f"{name}_description":
                return f"{lookup_key or name} {target}"

        # 处理复数/单数选择器标记 [i2p_Plural] ... [i2p_One]
        if tpl.startswith("[i2p_Plural]") and "[i2p_One]" in tpl:
            tpl = tpl[12 : tpl.index("[i2p_One]")]

        # 第一轮：替换已知名单参数
        for k, v in d.items():
            key_trans = re.sub(r"([A-Z])", r"_\1", k).upper()
            val_trans = str(v)

            if key_trans == "UNIT_EFFECT":
                eff = str(v)
                if eff.startswith("MindControl"):
                    eff = "MindControl"
                eff_name = self.trans(f"{eff}_Name")
                val_trans = eff_name
            elif key_trans == "TRAIT":
                val_trans = self.trans(f"{v}_Name")
            elif k == "damageProfileType":
                val_trans = self.trans(f"DamageProfile_Raw_{v}_Name")

            tpl = tpl.replace(f"{{[{key_trans}]}}", str(val_trans))

        # 第二轮：通用嵌套占位符递归解析
        tpl = self._resolve_nested_placeholders(tpl)
        return self._clean_rich_text(tpl)

    def parse_reward(self, reward_str: str, hero_short_name: str = "") -> str:
        """
        解析单个任务奖励字符串，例如 'mythicShards_ultraTigurius:4' 或 'I_Crit_M002'
        参考 parseUtils.js 的 parseItem 函数
        """
        if ":" in reward_str:
            item, count_str = reward_str.split(":", 1)
            count = int(count_str) if count_str.isdigit() else count_str
        else:
            item = reward_str
            count = 1

        if item.startswith("mythicShards_"):
            prefix = f"{hero_short_name}" if hero_short_name else ""
            return f"{prefix}神话碎片 x{count}"
        elif item == "heroAscensionOrbMythic_Imperial":
            return f"帝国神话宝珠 x{count}"
        elif item == "heroAscensionOrbMythic_Xenos":
            return f"异形神话宝珠 x{count}"
        elif item == "heroAscensionOrbMythic_Chaos":
            return f"混沌神话宝珠 x{count}"
        elif item.startswith("heroAscensionOrbMythic_"):
            return f"神话宝珠 x{count}"
        elif item == "xpMythic":
            return f"神话经验书 x{count}"
        elif item == "gold":
            cnt_fmt = f"{count:,}" if isinstance(count, int) else str(count)
            return f"金币 x{cnt_fmt}"
        elif item == "abilityTokenMythic_Imperial":
            return f"帝国神话徽章 x{count}"
        elif item == "abilityTokenMythic_Xenos":
            return f"异形神话徽章 x{count}"
        elif item == "abilityTokenMythic_Chaos":
            return f"混沌神话徽章 x{count}"
        elif item.startswith("abilityTokenMythic_"):
            return f"神话徽章 x{count}"
        else:
            # 武器/装备/遗物
            name = self.trans(f"{item}_name")
            if name == f"{item}_name" or not name:
                name = self.trans(item)
            return f"{name} x{count}"

    def classify_quest(self, tasks: List[Dict[str, Any]]) -> Dict[str, str]:
        """
        将神话任务分成 3 大类：
        1. 强度型：限制 1 回合或 1 场战斗完成，需要达到某种数值（伤害或治疗）
        2. 技巧型：限制 1 回合或 1 场战斗完成，需要达到某种条件
        3. 耐力型：不限场次完成（跨场次累加）
        """
        if not tasks:
            return {
                "category": "耐力型",
                "category_code": "endurance",
                "category_badge": "bg-success text-white",
                "sub_type": "通用任务",
                "limit_rule": "不限场次 (跨战役累计)",
                "limit_tag": "不限场次",
            }

        first_task = tasks[0]
        t_name = first_task.get("name", "")
        params = first_task.get("taskParameters", {}) or {}

        is_in_one_turn = "InOneTurn" in t_name
        is_in_one_battle = "InOneBattle" in t_name
        is_limited = is_in_one_turn or is_in_one_battle
        limit_type = "单回合" if is_in_one_turn else ("单场战斗" if is_in_one_battle else "不限场次")

        # 3. 耐力型：不限场次跨战役累加
        if not is_limited:
            sub_type = "累计伤害"
            if "DamageOfProfileType" in t_name:
                sub_type = "特定类型伤害累计"
            elif "DealDamage" in t_name:
                sub_type = "英雄总伤累计"
            elif "Overkill" in t_name:
                sub_type = "超量毁伤累计"
            elif "SlayEnemies" in t_name:
                sub_type = "击败敌人累计"
            elif "Summon" in t_name:
                sub_type = "召唤单位累计"
            elif "UseAbility" in t_name:
                sub_type = "技能释放累计"

            return {
                "category": "耐力型",
                "category_code": "endurance",
                "category_badge": "bg-success text-white",
                "sub_type": sub_type,
                "limit_rule": "不限场次 (跨战役累计)",
                "limit_tag": "不限场次",
            }

        # 限制单回合或单场战斗
        is_numeric = (
            ("damageAmount" in params)
            or ("healAmount" in params)
            or t_name.startswith("DealDamage")
            or t_name.startswith("HealHealth")
        )

        # 1. 强度型：限制单回合或单场对战，需达到指定数值（伤害/治疗）
        if is_numeric:
            val_type = "治疗数值" if "Heal" in t_name else "伤害爆发"
            sub_type = f"{limit_type}{val_type}"
            return {
                "category": "强度型",
                "category_code": "power",
                "category_badge": "bg-danger text-white",
                "sub_type": sub_type,
                "limit_rule": f"限{limit_type}内达到指定{val_type}",
                "limit_tag": f"限{limit_type}",
            }

        # 2. 技巧型：限制单回合或单场对战，需达成特定条件
        sub_type = f"{limit_type}达成条件"
        if "ScoreHits" in t_name:
            sub_type = f"{limit_type}多段命中"
        elif "SlayEnemiesWithHeroToTrait" in t_name:
            trait_raw = params.get("trait", "")
            trait_name = self.trans(f"{trait_raw}_Name")
            if trait_name == f"{trait_raw}_Name":
                trait_name = self.trans(trait_raw)
            trait_name = self._resolve_nested_placeholders(trait_name)
            sub_type = f"{limit_type}击杀特定特性({trait_name})"
        elif "UnitEffect" in t_name:
            ue = params.get("unitEffect", "")
            eff_name = self.trans(f"{ue}_Name")
            if eff_name == f"{ue}_Name":
                if "Taunted" in ue:
                    eff_name = "嘲讽"
                else:
                    eff_name = self.trans(ue)
            eff_name = self._resolve_nested_placeholders(eff_name)
            sub_type = f"{limit_type}状态机制({eff_name})"
        elif "Summon" in t_name:
            sub_type = f"{limit_type}召唤数量"
        elif "Overkill" in t_name:
            sub_type = f"{limit_type}超量毁伤"
        elif "SlayEnemies" in t_name:
            sub_type = f"{limit_type}连杀目标"

        sub_type = self._resolve_nested_placeholders(sub_type)

        return {
            "category": "技巧型",
            "category_code": "skill",
            "category_badge": "bg-warning text-dark",
            "sub_type": sub_type,
            "limit_rule": f"限{limit_type}内达成战术条件",
            "limit_tag": f"限{limit_type}",
        }

    def detect_ability_effect(
        self, hero_id: str, tasks: List[Dict[str, Any]], desc: str
    ) -> Tuple[Optional[str], Optional[str]]:
        """
        判断任务中“拥有xxxx效果”是否是当前英雄的技能效果。
        返回 (技能类型: '主动技能效果' | '被动技能效果' | None, 技能名称: str | None)
        """
        hero_cfg = self.heroes.get(hero_id, {})
        actives = hero_cfg.get("activeAbilities", [])
        passives = hero_cfg.get("passiveAbilities", [])

        act_names = {
            a: self._resolve_nested_placeholders(self.trans(f"{a}_Name")) for a in actives
        }
        pas_names = {
            p: self._resolve_nested_placeholders(self.trans(f"{p}_Name")) for p in passives
        }

        # 1. 优先从 taskParameters 的 unitEffect 研判
        for t in tasks:
            params = t.get("taskParameters", {}) or {}
            ue = params.get("unitEffect", "")
            if ue:
                # 匹配主动技能 ID
                for a in actives:
                    if a.lower() in ue.lower() or ue.lower().startswith(a.lower()):
                        return "主动技能效果", act_names.get(a, a)
                # 匹配被动技能 ID
                for p in passives:
                    if p.lower() in ue.lower() or ue.lower().startswith(p.lower()):
                        return "被动技能效果", pas_names.get(p, p)

                # 匹配技能本地化名称
                ue_cn = self._resolve_nested_placeholders(self.trans(f"{ue}_Name"))
                for a, an in act_names.items():
                    if an and (an in ue_cn or ue_cn in an):
                        return "主动技能效果", an
                for p, pn in pas_names.items():
                    if pn and (pn in ue_cn or ue_cn in pn):
                        return "被动技能效果", pn

        # 2. 从任务描述文本中“拥有...效果”提取并与英雄技能名称交叉校验
        effects = re.findall(r"拥有(.*?)效果", desc)
        for eff in effects:
            eff_clean = eff.strip()
            for a, an in act_names.items():
                if an and (an in eff_clean or eff_clean in an):
                    return "主动技能效果", an
            for p, pn in pas_names.items():
                if pn and (pn in eff_clean or eff_clean in pn):
                    return "被动技能效果", pn

        return None, None

    def detect_hero_agnostic(
        self, hero_short_name: str, tasks: List[Dict[str, Any]], desc: str
    ) -> Tuple[bool, str]:
        """
        判断任务是否不限制当前英雄参与（即任务条件中未提到当前英雄名称）
        返回 (is_agnostic: bool, note: str)
        """
        has_hero_in_task_name = any("WithHero" in t.get("name", "") for t in tasks)
        hero_in_desc = hero_short_name in desc

        if not has_hero_in_task_name or not hero_in_desc:
            return True, "特别注明：任务条件未限定当前英雄，队伍中任意满足条件的友军均可计入完成度"
        return False, ""

    def extract_mythic_quests(
        self, hero_filter: Optional[str] = None, faction_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        抽取并组织所有英雄的神话任务
        返回结构化字典列表
        """
        print("[3/4] 正在解析所有英雄对应的神话任务...")
        results = []

        # 预先按 heroId 索引任务
        hero_quests_map: Dict[str, List[Dict[str, Any]]] = {}
        for q in self.quests_pool:
            q_name = q.get("name", "")
            if not q_name.startswith("mythic_"):
                continue
            for h_id in self.heroes:
                if q_name.startswith(f"mythic_{h_id}_"):
                    hero_quests_map.setdefault(h_id, []).append(q)
                    break

        for hero_id, hero_data in self.heroes.items():
            quests = hero_quests_map.get(hero_id, [])
            if not quests:
                continue

            hero_short_name = self.trans(f"{hero_id}_ShortName")
            hero_title = self.trans(f"{hero_id}_Title")
            if hero_title == f"{hero_id}_Title":
                hero_title = ""

            hero_display_name = (
                f"{hero_short_name} - {hero_title}" if hero_title else hero_short_name
            )

            faction_id = hero_data.get("FactionId", "Unknown")
            faction_cfg = self.factions.get(faction_id, {})
            alliance_id = faction_cfg.get(
                "GrandAlliance", hero_data.get("GrandAllianceId", "Unknown")
            )

            alliance_name = self._clean_rich_text(
                self.trans(f"Grand_Alliance_{alliance_id}")
            )
            faction_name = self._clean_rich_text(
                self.trans(f"Faction_{faction_id}")
            )

            # 筛选条件判断
            if hero_filter:
                match_id = hero_filter.lower() in hero_id.lower()
                match_name = (
                    hero_filter in hero_short_name
                    or hero_filter in hero_title
                    or hero_filter in hero_display_name
                )
                if not (match_id or match_name):
                    continue

            if faction_filter:
                match_faction = (
                    faction_filter.lower() in faction_id.lower()
                    or faction_filter in faction_name
                    or faction_filter.lower() in alliance_id.lower()
                    or faction_filter in alliance_name
                )
                if not match_faction:
                    continue

            # 任务排序：按 positionInSuccessorQuests 或 name 编号
            def get_sort_key(q_item: Dict[str, Any]) -> int:
                pos = q_item.get("positionInSuccessorQuests")
                if pos and str(pos).isdigit():
                    return int(pos)
                name_suffix = q_item.get("name", "").split("_")[-1]
                if name_suffix.isdigit():
                    return int(name_suffix)
                return 0

            sorted_quests = sorted(quests, key=get_sort_key)

            parsed_quests = []
            for q in sorted_quests:
                q_name = q.get("name", "")
                step_idx = get_sort_key(q)
                total_steps = q.get("totalLengthOfSuccessorQuestChain", len(sorted_quests))
                tasks_raw = q.get("tasks", [])

                # 分类研判
                cat_info = self.classify_quest(tasks_raw)

                # 解析任务目标说明
                task_descs = []
                for t in tasks_raw:
                    desc = self.parse_task_desc(
                        loca_key=t.get("locaKey"),
                        name=t.get("name"),
                        target=t.get("target"),
                        task_params=t.get("taskParameters"),
                        hero_id=hero_id,
                    )
                    task_descs.append(desc)
                quest_desc_text = "；".join(task_descs) if task_descs else "无特定目标"

                # 技能效果判定与不限英雄判定
                ability_type, ability_name = self.detect_ability_effect(
                    hero_id=hero_id, tasks=tasks_raw, desc=quest_desc_text
                )
                is_agnostic, agnostic_note = self.detect_hero_agnostic(
                    hero_short_name=hero_short_name, tasks=tasks_raw, desc=quest_desc_text
                )

                # 解析任务奖励
                rewards_list = []
                for r in q.get("rewards", []):
                    reward_text = self.parse_reward(r, hero_short_name=hero_short_name)
                    rewards_list.append(reward_text)

                parsed_quests.append(
                    {
                        "step": step_idx,
                        "total_steps": int(total_steps) if str(total_steps).isdigit() else 5,
                        "step_label": f"第 {step_idx}/{total_steps} 步",
                        "quest_id": q_name,
                        "category": cat_info["category"],
                        "category_code": cat_info["category_code"],
                        "category_badge": cat_info["category_badge"],
                        "sub_type": cat_info["sub_type"],
                        "limit_rule": cat_info["limit_rule"],
                        "limit_tag": cat_info["limit_tag"],
                        "ability_effect_type": ability_type,
                        "ability_effect_name": ability_name,
                        "is_hero_agnostic": is_agnostic,
                        "hero_agnostic_note": agnostic_note,
                        "description": quest_desc_text,
                        "task_list": task_descs,
                        "rewards": rewards_list,
                        "rewards_text": "，".join(rewards_list),
                    }
                )

            results.append(
                {
                    "hero_id": hero_id,
                    "short_name": hero_short_name,
                    "title": hero_title,
                    "display_name": hero_display_name,
                    "alliance_id": alliance_id,
                    "alliance_name": alliance_name,
                    "faction_id": faction_id,
                    "faction_name": faction_name,
                    "quests_count": len(parsed_quests),
                    "quests": parsed_quests,
                }
            )

        # 综合排序：先大阵营，后细分派系，再英雄
        def hero_order_key(item: Dict[str, Any]) -> Tuple[int, str, str]:
            alliance_idx = (
                ALLIANCE_ORDER.index(item["alliance_id"])
                if item["alliance_id"] in ALLIANCE_ORDER
                else 99
            )
            return (alliance_idx, item["faction_name"], item["display_name"])

        results.sort(key=hero_order_key)
        return results

    def export_all(
        self,
        output_dir: str = OUTPUT_DIR,
        formats: Optional[List[str]] = None,
        hero_filter: Optional[str] = None,
        faction_filter: Optional[str] = None,
    ) -> Dict[str, str]:
        """执行导出流程并保存指定格式文件"""
        self.load_data()
        hero_list = self.extract_mythic_quests(
            hero_filter=hero_filter, faction_filter=faction_filter
        )

        if not hero_list:
            print("警告: 未匹配到任何符合条件的英雄神话任务！")
            return {}

        os.makedirs(output_dir, exist_ok=True)
        os.makedirs(WEB_JSON_DIR, exist_ok=True)

        if not formats:
            formats = ["markdown", "json", "csv"]

        out_files = {}
        total_quests = sum(h["quests_count"] for h in hero_list)
        print(f"[4/4] 抽取完成！共找到 {len(hero_list)} 位英雄，{total_quests} 个神话任务。正在导出文件...")

        if "markdown" in formats or "md" in formats or "all" in formats:
            md_path = os.path.join(output_dir, "mythic_quests.md")
            self._export_markdown(hero_list, md_path)
            out_files["markdown"] = md_path
            print(f" -> 已生成 Markdown 文件: {md_path}")

        if "json" in formats or "all" in formats:
            json_path = os.path.join(output_dir, "mythic_quests.json")
            self._export_json(hero_list, json_path)
            out_files["json"] = json_path
            print(f" -> 已生成 JSON 文件: {json_path}")

        if "csv" in formats or "all" in formats:
            csv_path = os.path.join(output_dir, "mythic_quests.csv")
            self._export_csv(hero_list, csv_path)
            out_files["csv"] = csv_path
            print(f" -> 已生成 CSV 文件: {csv_path}")

        # 同时导出 Web 前端所用的 manifest 数据
        self._export_web_manifest(hero_list)

        self._print_summary(hero_list)
        return out_files

    def _export_markdown(self, hero_list: List[Dict[str, Any]], filepath: str) -> None:
        """导出结构美观的 Markdown 报告"""
        lines = []
        lines.append("# 《战锤40K：战术》全英雄神话任务中文总览\n")
        lines.append("> 自动生成自游戏配置 `GameConfig.json` 与中文本地化语言包 `I2Languages_zh-CN.json`。\n")
        lines.append("> 涵盖所有英雄的神话升阶任务（共 5 阶段），按阵营结构化分类整理，并标注任务类型（强度型/技巧型/耐力型）。\n")

        # 统计面板
        total_heroes = len(hero_list)
        total_quests = sum(h["quests_count"] for h in hero_list)

        cat_counts = {"强度型": 0, "技巧型": 0, "耐力型": 0}
        for h in hero_list:
            for q in h["quests"]:
                cat = q.get("category", "耐力型")
                cat_counts[cat] = cat_counts.get(cat, 0) + 1

        # 阵营分组
        alliances: Dict[str, Dict[str, List[Dict[str, Any]]]] = {}
        for h in hero_list:
            a_name = h["alliance_name"]
            f_name = h["faction_name"]
            alliances.setdefault(a_name, {}).setdefault(f_name, []).append(h)

        lines.append("## 总体统计概览\n")
        lines.append(f"- **总计英雄数**: {total_heroes} 位")
        lines.append(f"- **总计神话任务数**: {total_quests} 个")
        lines.append(f"- **任务类型分布**: 💥 **强度型**: {cat_counts.get('强度型', 0)} 个 | 🎯 **技巧型**: {cat_counts.get('技巧型', 0)} 个 | 🛡️ **耐力型**: {cat_counts.get('耐力型', 0)} 个\n")

        lines.append("### 大阵营分布表\n")
        lines.append("| 大阵营 | 细分派系数 | 英雄人数 | 神话任务总数 |")
        lines.append("| :--- | :---: | :---: | :---: |")
        for a_name, f_dict in alliances.items():
            h_count = sum(len(hl) for hl in f_dict.values())
            q_count = sum(sum(h["quests_count"] for h in hl) for hl in f_dict.values())
            lines.append(f"| **{a_name}** | {len(f_dict)} | {h_count} | {q_count} |")
        lines.append("")

        # 快捷导航目录
        lines.append("## 快捷导航目录\n")
        for a_name, f_dict in alliances.items():
            lines.append(f"- [{a_name}](#{self._slugify(a_name)})")
            for f_name, h_list in f_dict.items():
                hero_names_str = "、".join(h["short_name"] for h in h_list)
                lines.append(f"  - [{f_name}](#{self._slugify(f_name)}) ({len(h_list)} 位: {hero_names_str})")
        lines.append("\n---\n")

        # 阵营正文
        for a_name, f_dict in alliances.items():
            lines.append(f"## {a_name}\n")
            for f_name, h_list in f_dict.items():
                lines.append(f"### 派系：{f_name}\n")
                for hero in h_list:
                    lines.append(f"#### {hero['display_name']} (`{hero['hero_id']}`)\n")
                    lines.append("| 阶段 | 类型与机制 | 任务目标介绍 | 限制与特别说明 | 阶段奖励 |")
                    lines.append("| :---: | :--- | :--- | :--- | :--- |")
                    for q in hero["quests"]:
                        step_label = f"第 {q['step']}/{q['total_steps']} 步"
                        cat_label = f"**{q['category']}**<br><small>{q['sub_type']}</small>"
                        if q.get("ability_effect_type"):
                            cat_label += f"<br><small><b>【{q['ability_effect_type']}: {q['ability_effect_name']}】</b></small>"

                        desc = q["description"].replace("|", "\\|")
                        if q.get("is_hero_agnostic"):
                            desc += f"<br><small style='color:#b45309;'>💡 <b>特别注明:</b> {q['hero_agnostic_note']}</small>"

                        limit_info = q["limit_rule"]
                        if q.get("is_hero_agnostic"):
                            limit_info += "<br>**👥 不限击杀英雄**"

                        rewards = "<br>".join(q["rewards"])
                        lines.append(f"| {step_label} | {cat_label} | {desc} | {limit_info} | {rewards} |")
                    lines.append("")
                lines.append("---\n")

        content = "\n".join(lines).rstrip() + "\n"
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

    def _export_json(self, hero_list: List[Dict[str, Any]], filepath: str) -> None:
        """导出结构化的 JSON 数据"""
        alliances: Dict[str, Dict[str, List[Dict[str, Any]]]] = {}
        for h in hero_list:
            a_key = h["alliance_id"]
            f_key = h["faction_id"]
            alliances.setdefault(a_key, {}).setdefault(f_key, []).append(h)

        cat_counts = {"强度型": 0, "技巧型": 0, "耐力型": 0}
        flat_quests = []
        for h in hero_list:
            for q in h["quests"]:
                cat = q.get("category", "耐力型")
                cat_counts[cat] = cat_counts.get(cat, 0) + 1
                item = dict(q)
                item["hero_id"] = h["hero_id"]
                item["hero_name"] = h["short_name"]
                item["hero_title"] = h["title"]
                item["hero_display"] = h["display_name"]
                item["alliance_id"] = h["alliance_id"]
                item["alliance_name"] = h["alliance_name"]
                item["faction_id"] = h["faction_id"]
                item["faction_name"] = h["faction_name"]
                flat_quests.append(item)

        data = {
            "meta": {
                "title": "战锤40K战术-全英雄神话任务中文数据表",
                "total_heroes": len(hero_list),
                "total_quests": sum(h["quests_count"] for h in hero_list),
                "categories_count": cat_counts,
                "source_config": os.path.basename(self.config_path),
                "source_language": os.path.basename(self.lang_path),
            },
            "by_alliance": alliances,
            "heroes": hero_list,
            "flat_quests": flat_quests,
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def _export_csv(self, hero_list: List[Dict[str, Any]], filepath: str) -> None:
        """导出方便 Excel 打开的 CSV 表格"""
        with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "大阵营ID",
                    "大阵营",
                    "派系ID",
                    "派系名称",
                    "英雄ID",
                    "英雄名",
                    "英雄头衔",
                    "任务阶段",
                    "任务类别",
                    "子分类说明",
                    "英雄技能效果标签",
                    "限制规则",
                    "是否不限出战英雄",
                    "特别注明说明",
                    "任务ID",
                    "任务中文介绍",
                    "任务奖励",
                ]
            )
            for h in hero_list:
                for q in h["quests"]:
                    ability_tag = (
                        f"{q['ability_effect_type']}: {q['ability_effect_name']}"
                        if q.get("ability_effect_type")
                        else ""
                    )
                    writer.writerow(
                        [
                            h["alliance_id"],
                            h["alliance_name"],
                            h["faction_id"],
                            h["faction_name"],
                            h["hero_id"],
                            h["short_name"],
                            h["title"],
                            f"{q['step']}/{q['total_steps']}",
                            q["category"],
                            q["sub_type"],
                            ability_tag,
                            q["limit_rule"],
                            "是 (不限击杀者)" if q.get("is_hero_agnostic") else "否 (限本英雄)",
                            q.get("hero_agnostic_note", ""),
                            q["quest_id"],
                            q["description"],
                            q["rewards_text"],
                        ]
                    )

    def _export_web_manifest(self, hero_list: List[Dict[str, Any]]) -> None:
        """导出供前端 HTML 使用的 JS/JSON 静态数据清单"""
        cat_counts = {"强度型": 0, "技巧型": 0, "耐力型": 0}
        flat_quests = []
        for h in hero_list:
            for q in h["quests"]:
                cat = q.get("category", "耐力型")
                cat_counts[cat] = cat_counts.get(cat, 0) + 1
                item = dict(q)
                item["hero_id"] = h["hero_id"]
                item["hero_name"] = h["short_name"]
                item["hero_title"] = h["title"]
                item["hero_display"] = h["display_name"]
                item["alliance_id"] = h["alliance_id"]
                item["alliance_name"] = h["alliance_name"]
                item["faction_id"] = h["faction_id"]
                item["faction_name"] = h["faction_name"]
                flat_quests.append(item)

        web_data = {
            "meta": {
                "total_heroes": len(hero_list),
                "total_quests": len(flat_quests),
                "categories": cat_counts,
            },
            "heroes": hero_list,
            "quests": flat_quests,
        }

        # 写入 JSON
        json_path = os.path.join(WEB_JSON_DIR, "mythic_quests_classified.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(web_data, f, ensure_ascii=False, indent=2)

        # 写入 JS (window.MYTHIC_QUESTS_MANIFEST)
        js_path = os.path.join(WEB_JSON_DIR, "mythic_quests_manifest.js")
        with open(js_path, "w", encoding="utf-8") as f:
            f.write("window.MYTHIC_QUESTS_MANIFEST = ")
            json.dump(web_data, f, ensure_ascii=False, indent=2)
            f.write(";\n")

        print(f" -> 已生成 Web 前端数据清单: {js_path}")

    def _print_summary(self, hero_list: List[Dict[str, Any]]) -> None:
        """在控制台打印精美的汇总概览"""
        alliances: Dict[str, Dict[str, int]] = {}
        cat_counts = {"强度型": 0, "技巧型": 0, "耐力型": 0}

        for h in hero_list:
            a_name = h["alliance_name"]
            f_name = h["faction_name"]
            alliances.setdefault(a_name, {}).setdefault(f_name, 0)
            alliances[a_name][f_name] += 1
            for q in h["quests"]:
                cat = q.get("category", "耐力型")
                cat_counts[cat] = cat_counts.get(cat, 0) + 1

        print("\n" + "=" * 60)
        print("              神话任务导出与分类汇总")
        print("=" * 60)
        print(f"总英雄数: {len(hero_list)} 位 | 总任务数: {sum(h['quests_count'] for h in hero_list)} 个")
        print(f"三大分类: 💥 强度型 ({cat_counts['强度型']}) | 🎯 技巧型 ({cat_counts['技巧型']}) | 🛡️ 耐力型 ({cat_counts['耐力型']})")

        for a_name, f_dict in alliances.items():
            total_alliance_heroes = sum(f_dict.values())
            print(f"\n【{a_name}】共 {len(f_dict)} 个派系，{total_alliance_heroes} 位英雄：")
            for f_name, count in f_dict.items():
                print(f"  - {f_name:<14} : {count} 位英雄 ({count * 5} 个任务)")
        print("\n" + "=" * 60 + "\n")

    @staticmethod
    def _slugify(text: str) -> str:
        """生成 Markdown 锚点 slug"""
        slug = text.lower().strip()
        slug = re.sub(r"[^\w\u4e00-\u9fa5]+", "-", slug)
        return slug.strip("-")


def main():
    parser = argparse.ArgumentParser(
        description="导出《战锤40K：战术》全英雄神话任务的中文介绍，按阵营分类并划分为强度型、技巧型、耐力型。"
    )
    parser.add_argument(
        "--format",
        "-f",
        choices=["all", "markdown", "md", "json", "csv"],
        default="all",
        help="导出文件格式 (默认: all，同时生成 markdown/json/csv)",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        default=OUTPUT_DIR,
        help=f"导出文件目录 (默认: {OUTPUT_DIR})",
    )
    parser.add_argument(
        "--hero",
        default=None,
        help="按英雄ID或中文名筛选指定英雄 (如: ultraTigurius, 提古里乌斯)",
    )
    parser.add_argument(
        "--faction",
        default=None,
        help="按阵营或派系名称筛选 (如: 帝国, 极限战士, Ultramarines)",
    )
    parser.add_argument(
        "--config",
        default=DEFAULT_CONFIG_PATH,
        help="自定义 GameConfig.json 路径",
    )
    parser.add_argument(
        "--lang",
        default=DEFAULT_LANG_PATH,
        help="自定义 I2Languages_zh-CN.json 路径",
    )

    args = parser.parse_args()

    exporter = MythicQuestExporter(config_path=args.config, lang_path=args.lang)
    exporter.export_all(
        output_dir=args.output_dir,
        formats=[args.format],
        hero_filter=args.hero,
        faction_filter=args.faction,
    )


if __name__ == "__main__":
    main()
