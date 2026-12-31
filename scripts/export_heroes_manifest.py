"""
导出《战锤40K：战术》（Warhammer 40,000: Tacticus）全英雄、召唤物与NPC全维属性与技能图鉴 Manifest。
参考 tacticus-lib/heroStat.html 算法与公式：
1. 英雄三维属性与晋升装备成长 (Health, Damage, FixedArmor)
2. 武器伤害机制 (近战/远程/攻击次数/穿透率/底伤/满伤/2400高护甲实战伤)
3. 技能机制与成长数值动态解析 (主动/被动/装备传说技能)
4. 支持 6 档品阶 (※2神话、D3钻石III、D1钻石I、G1黄金I、S1白银I、B1青铜I)
5. 导出结构化的 heroes_manifest.js 和 heroes_manifest.json 供现代网页极速秒开渲染。
"""

import json
import os
import re
import sys
from typing import Any, Dict, List, Optional

# 设置控制台输出编码
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DEFAULT_TXT_PATH = os.path.join(BASE_DIR, "resource", "TextAsset", "GameConfig.txt")
DEFAULT_CONFIG_PATH = os.path.join(BASE_DIR, "resource", "TextAsset", "GameConfig.json")
BACKUP_CONFIG_PATH = os.path.join(BASE_DIR, "tacticus-lib", "json", "GameConfigBak.json")
DEFAULT_LANG_PATH = os.path.join(BASE_DIR, "resource", "MonoBehaviour", "I2Languages_zh-CN.json")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
WEB_JSON_DIR = os.path.join(BASE_DIR, "tacticus-lib", "json")

RANKS_PRESETS = [
    {
        "id": "mythic2",
        "name": "※2",
        "label": "神话 蓝星满配 (Lv.60 / 19阶 / 14★)",
        "short_label": "蓝星※2 (Lv.60)",
        "max_level": 60,
        "max_component": 19,
        "max_star": 14,
        "rarity": 5
    },
    {
        "id": "diamond3",
        "name": "D3",
        "label": "钻石 III 满阶 (Lv.50 / 17阶 / 11★)",
        "short_label": "钻石 D3 (Lv.50)",
        "max_level": 50,
        "max_component": 17,
        "max_star": 11,
        "rarity": 4
    },
    {
        "id": "diamond1",
        "name": "D1",
        "label": "钻石 I 进阶 (Lv.44 / 15阶 / 9★)",
        "short_label": "钻石 D1 (Lv.44)",
        "max_level": 44,
        "max_component": 15,
        "max_star": 9,
        "rarity": 4
    },
    {
        "id": "gold1",
        "name": "G1",
        "label": "黄金 I (Lv.35 / 12阶 / 8★)",
        "short_label": "黄金 G1 (Lv.35)",
        "max_level": 35,
        "max_component": 12,
        "max_star": 8,
        "rarity": 3
    },
    {
        "id": "silver1",
        "name": "S1",
        "label": "白银 I (Lv.26 / 9阶 / 6★)",
        "short_label": "白银 S1 (Lv.26)",
        "max_level": 26,
        "max_component": 9,
        "max_star": 6,
        "rarity": 2
    },
    {
        "id": "bronze1",
        "name": "B1",
        "label": "青铜 I (Lv.17 / 6阶 / 4★)",
        "short_label": "青铜 B1 (Lv.17)",
        "max_level": 17,
        "max_component": 6,
        "max_star": 4,
        "rarity": 1
    }
]


class HeroManifestExporter:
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
        self.load_data()

    def load_data(self) -> None:
        print(f"Loading config from {self.config_path}...")
        with open(self.config_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        self.game_config = raw.get("clientGameConfig", raw)

        print(f"Loading language from {self.lang_path}...")
        with open(self.lang_path, "r", encoding="utf-8") as f:
            lang_raw = json.load(f)

        terms = lang_raw.get("mSource", {}).get("mTerms", [])
        for t in terms:
            term = t.get("Term", "")
            langs = t.get("Languages", [])
            if langs and langs[0]:
                val = langs[0]
                self.text_dict[term] = val
                # 兼容常见前缀
                for pfx in [
                    "Abilities/",
                    "Units/",
                    "UnitDetails/",
                    "Traits/",
                    "Quests/",
                    "Items/",
                    "Faction_"
                ]:
                    if term.startswith(pfx):
                        short_k = term[len(pfx):]
                        if short_k not in self.text_dict:
                            self.text_dict[short_k] = val

    def trans(self, key: str) -> str:
        if not key:
            return ""
        if key in self.text_dict:
            return self.text_dict[key]
        for pfx in [
            "UnitDetails/",
            "Abilities/",
            "Units/",
            "Traits/",
            "Faction_",
            "Items/",
            "Damage/"
        ]:
            if pfx + key in self.text_dict:
                return self.text_dict[pfx + key]
        return key

    @staticmethod
    def clean_rich_text(text: str) -> str:
        if not text:
            return ""
        return re.sub(r"<[^>]+>", "", text).strip()

    def get_damage_profile_info(self, prof_key: str) -> Dict[str, Any]:
        profiles = self.game_config.get("units", {}).get("damageProfiles", {})
        prof = profiles.get(prof_key, {})
        pr = prof.get("PiercingRatio", 0)

        # 尝试获取中文名与颜色
        raw_key = f"DamageProfile_Raw_{prof_key}_Name"
        raw_val = self.trans(raw_key)
        color_m = re.search(r"color=(#[0-9a-fA-F]+)", raw_val)
        color = color_m.group(1) if color_m else "#64748b"
        name = self.clean_rich_text(raw_val) or prof_key

        return {
            "key": prof_key,
            "name": name,
            "color": color,
            "pr": pr
        }

    def calc_component(
        self,
        upgrade_list: List[List[str]],
        upgrades_cfg: Dict[str, Any],
        max_component: int,
        stat_inc: List[List[int]]
    ) -> List[int]:
        hp = 0
        dmg = 0
        arm = 0
        if not upgrade_list or not stat_inc:
            return [0, 0, 0]

        for x in range(min(max_component, len(upgrade_list))):
            if x >= len(upgrade_list) or len(upgrade_list[x]) == 0 or x == len(upgrade_list) - 1:
                break
            up_row = upgrade_list[x]
            for i in range(min(6, len(up_row))):
                item = up_row[i]
                up = upgrades_cfg.get(item, {})
                st = up.get("statType")
                if x < len(stat_inc) and i < len(stat_inc[x]):
                    val = stat_inc[x][i]
                    if st == "hp":
                        hp += val
                    elif st == "dmg":
                        dmg += val
                    elif st == "fixedArmor":
                        arm += val
        return [hp, dmg, arm]

    def parse_skill_value(
        self,
        skill_id: str,
        abilities_cfg: Dict[str, Any],
        max_level: int,
        rarity: int,
        tank: bool = False
    ) -> Dict[str, Any]:
        if not skill_id or skill_id not in abilities_cfg:
            return {}

        skill = abilities_cfg[skill_id]
        skill_name = self.clean_rich_text(self.trans(f"{skill_id}_Name")) or skill_id

        skill_dict = {}
        rarity_bonus_vars = skill.get("variablesAffectedByRarityBonus", [])

        # 解析变量
        variables = skill.get("variables", {})
        for var_name, var_vals in variables.items():
            if not var_vals:
                continue
            if tank:
                if len(var_vals) == 4:
                    val = var_vals[3]
                    skill_dict[var_name] = str(val)
                    continue
                else:
                    idx = min(max_level - 1, len(var_vals) - 1)
                    val = var_vals[idx] if idx >= 0 else 0
            else:
                idx = min(max_level - 1, len(var_vals) - 1)
                val = var_vals[idx] if idx >= 0 else 0

            # 稀有度加成计算
            bonus_rate = 0.05 if tank else 0.2
            if isinstance(val, str):
                parts = val.split(",")
                for p_idx, p_val in enumerate(parts):
                    try:
                        num = float(p_val)
                        if var_name in rarity_bonus_vars:
                            num = num * (1 + bonus_rate * rarity)
                        skill_dict[f"{var_name}[{p_idx}]"] = str(int(round(num - 0.5)))
                    except Exception:
                        skill_dict[f"{var_name}[{p_idx}]"] = p_val
            else:
                try:
                    num = float(val)
                    if var_name in rarity_bonus_vars:
                        num = num * (1 + bonus_rate * rarity)
                    skill_dict[var_name] = str(int(round(num - 0.5)))
                except Exception:
                    skill_dict[var_name] = str(val)

        # 常量
        constants = skill.get("constants", {})
        for c_k, c_v in constants.items():
            skill_dict[c_k] = str(c_v)

        # 描述文本替换
        desc_key = f"{skill_id}_CurrentLevelDescription"
        desc_key_alt = f"Abilities/{skill_id}_CurrentLevelDescription"
        desc_raw = self.trans(desc_key)
        if not desc_raw or desc_raw == desc_key:
            desc_raw = self.trans(desc_key_alt)

        desc_text = desc_raw if desc_raw and desc_raw not in (desc_key, desc_key_alt) else ""

        # 替换变量占位符 {[var]}
        for word, w_val in skill_dict.items():
            desc_text = desc_text.replace(f"{{[{word}]}}", str(w_val))

        # 替换嵌套语言词条
        for _ in range(4):
            matches = re.findall(r"\{\[([A-Za-z0-9_/]+)\]\}", desc_text)
            if not matches:
                break
            for m in matches:
                rep = self.trans(m)
                if rep == m and "/" in m:
                    rep = self.trans(m.split("/", 1)[1])
                rep_clean = self.clean_rich_text(rep)
                desc_text = desc_text.replace(f"{{[{m}]}}", rep_clean)

        clean_desc = self.clean_rich_text(desc_text)

        return {
            "id": skill_id,
            "name": skill_name,
            "level": max_level,
            "desc": clean_desc,
            "raw_desc": desc_text
        }

    def get_equip_skill(
        self,
        hero_id: str,
        abilities_cfg: Dict[str, Any],
        items_cfg: Dict[str, Any]
    ) -> Dict[str, Any]:
        aid = None
        for item in items_cfg.values():
            if "abilityId" in item and "allowedUnits" in item:
                if hero_id in item["allowedUnits"]:
                    aid = item["abilityId"]
                    break
        if not aid or aid not in abilities_cfg:
            return {}

        skill = abilities_cfg[aid]
        skill_name = self.clean_rich_text(self.trans(f"{aid}_Name")) or aid

        skill_dict = {}
        for n, vals in skill.get("variables", {}).items():
            idx = min(9, len(vals) - 1)
            skill_dict[n] = str(vals[idx] if idx >= 0 else 0)
        for n, c_v in skill.get("constants", {}).items():
            skill_dict[n] = str(c_v)

        desc_key = f"{aid}_CurrentLevelDescription"
        desc_raw = self.trans(desc_key)
        desc_text = desc_raw if desc_raw else ""
        for word, w_val in skill_dict.items():
            desc_text = desc_text.replace(f"{{[{word}]}}", str(w_val))

        for _ in range(4):
            matches = re.findall(r"\{\[([A-Za-z0-9_/]+)\]\}", desc_text)
            if not matches:
                break
            for m in matches:
                rep = self.trans(m)
                if rep == m and "/" in m:
                    rep = self.trans(m.split("/", 1)[1])
                desc_text = desc_text.replace(f"{{[{m}]}}", self.clean_rich_text(rep))

        return {
            "id": aid,
            "name": skill_name,
            "level": 10,
            "desc": self.clean_rich_text(desc_text),
            "raw_desc": desc_text
        }

    def build_all_manifest(self) -> Dict[str, Any]:
        game_cfg = self.game_config
        upgrades_cfg = game_cfg.get("upgrades", {})
        items_cfg = game_cfg.get("items", {})
        lineup_cfg = game_cfg.get("units", {}).get("lineup", {})
        summons_cfg = game_cfg.get("units", {}).get("summons", {})
        npc_cfg = game_cfg.get("units", {}).get("npc", {})
        factions_cfg = game_cfg.get("units", {}).get("factions", {})
        abilities_cfg = game_cfg.get("units", {}).get("abilities", {})

        manifest_heroes = []
        manifest_summons = []
        manifest_npcs = []

        # 1. 英雄 Lineup
        print(f"Processing {len(lineup_cfg)} lineup heroes...")
        hero_index = 1
        for hid, h in lineup_cfg.items():
            short_name = self.clean_rich_text(self.trans(f"{hid}_ShortName")) or hid
            title = self.clean_rich_text(self.trans(f"{hid}_Title")) or ""
            full_name = f"{short_name} - {title}" if title else short_name

            faction_id = h.get("FactionId", "Unknown")
            faction_cfg = factions_cfg.get(faction_id, {})
            faction_name = self.clean_rich_text(self.trans(f"Faction_{faction_id}")) or faction_id

            # 阵营大类
            traits_list = faction_cfg.get("traits", [])
            alliance_id = traits_list[0] if traits_list else h.get("GrandAllianceId", "Imperial")
            alliance_names = {
                "Imperial": "帝国",
                "Chaos": "混沌",
                "Xenos": "异形"
            }
            alliance_name = alliance_names.get(alliance_id, alliance_id)

            # 特性
            traits_raw = h.get("traits", [])
            hero_traits = []
            for tr in traits_raw:
                if tr == "Hero":
                    continue
                tr_name = self.clean_rich_text(self.trans(f"Traits/{tr}_Name")) or tr
                hero_traits.append({"id": tr, "name": tr_name})

            # 武器配置
            weapons = h.get("weapons", [])
            melee_info = None
            ranged_info = None
            range_val = 1
            if weapons and len(weapons) > 0:
                # 近战武器
                w0 = weapons[0]
                dp0 = self.get_damage_profile_info(w0.get("DamageProfile", "Physical"))
                melee_info = {
                    "hits": w0.get("hits", 1),
                    "profile": dp0
                }
                # 远程武器
                if len(weapons) > 1:
                    w1 = weapons[1]
                    dp1 = self.get_damage_profile_info(w1.get("DamageProfile", "Projectile"))
                    ranged_info = {
                        "range": w1.get("Range", 2),
                        "hits": w1.get("hits", 1),
                        "profile": dp1
                    }
                    range_val = w1.get("Range", 2)

            # 预计算 6 档品阶下的属性与伤害
            ranks_data = {}
            for rp in RANKS_PRESETS:
                max_comp = rp["max_component"]
                max_lvl = rp["max_level"]
                max_star = rp["max_star"]
                rarity = rp["rarity"]
                star_mult = 1 + max_star * 0.1

                comp = self.calc_component(
                    h.get("upgrades", []),
                    upgrades_cfg,
                    max_comp,
                    h.get("upgradesStatIncrease", [])
                )

                base_stats = h.get("stats", {})
                hp = int(round((comp[0] + base_stats.get("Health", 0)) * star_mult + 0.5 - 0.5))
                dmg = int(round((comp[1] + base_stats.get("Damage", 0)) * star_mult + 0.5 - 0.5))
                arm = int(round((comp[2] + base_stats.get("FixedArmor", 0)) * star_mult + 0.5 - 0.5))

                # 伤害计算
                m_least = 0
                m_best = 0
                m_2400 = 0
                r_least = 0
                r_best = 0
                r_2400 = 0

                if melee_info:
                    m_hits = melee_info["hits"]
                    m_pr = melee_info["profile"]["pr"]
                    m_least = int(round(dmg * m_hits * m_pr / 100))
                    m_best = int(round(dmg * m_hits))
                    m_2400 = int(round((dmg - 2400) * m_hits))
                    if m_2400 < m_least:
                        m_2400 = m_least

                if ranged_info:
                    r_hits = ranged_info["hits"]
                    r_pr = ranged_info["profile"]["pr"]
                    r_least = int(round(dmg * r_hits * r_pr / 100))
                    r_best = int(round(dmg * r_hits))
                    r_2400 = int(round((dmg - 2400) * r_hits))
                    if r_2400 < r_least:
                        r_2400 = r_least

                if ranged_info:
                    best_least = max(m_least, r_least)
                    best_best = max(m_best, r_best)
                    best_2400 = max(m_2400, r_2400)
                else:
                    best_least = m_least
                    best_best = m_best
                    best_2400 = m_2400

                is_war_machine = "MachineOfWar" in h.get("traits", [])

                # 技能计算
                act_skills = h.get("activeAbilities", []) or []
                pass_skills = h.get("passiveAbilities", []) or []
                act_parsed = {}
                act2_parsed = {}
                pass_parsed = {}

                if is_war_machine:
                    # 战争兵器：2个主动技能，0个被动技能
                    # 技能计算规则遵循 tank 机制，rarity 使用 max_star + rarity
                    tank_rarity = max_star + rarity
                    if len(act_skills) > 0:
                        act_parsed = self.parse_skill_value(act_skills[0], abilities_cfg, max_lvl, tank_rarity, tank=True)
                    if len(act_skills) > 1:
                        act2_parsed = self.parse_skill_value(act_skills[1], abilities_cfg, max_lvl, tank_rarity, tank=True)
                else:
                    if act_skills:
                        act_parsed = self.parse_skill_value(act_skills[0], abilities_cfg, max_lvl, rarity, tank=False)
                    if pass_skills:
                        pass_parsed = self.parse_skill_value(pass_skills[0], abilities_cfg, max_lvl, rarity, tank=False)

                ranks_data[rp["id"]] = {
                    "rank_id": rp["id"],
                    "rank_name": rp["name"],
                    "level": max_lvl,
                    "hp": hp,
                    "dmg": dmg,
                    "arm": arm,
                    "melee_least": m_least,
                    "melee_best": m_best,
                    "melee_2400": m_2400,
                    "ranged_least": r_least,
                    "ranged_best": r_best,
                    "ranged_2400": r_2400,
                    "best_least": best_least,
                    "best_best": best_best,
                    "best_2400": best_2400,
                    "active_skill": act_parsed,
                    "active_skill_2": act2_parsed,
                    "passive_skill": pass_parsed
                }

            # 传说/神话装备技能
            equip_skill = self.get_equip_skill(hid, abilities_cfg, items_cfg)

            manifest_heroes.append({
                "type": "hero",
                "index": hero_index,
                "id": hid,
                "short_name": short_name,
                "title": title,
                "name": full_name,
                "alliance_id": alliance_id,
                "alliance_name": alliance_name,
                "faction_id": faction_id,
                "faction_name": faction_name,
                "movement": h.get("Movement", 2),
                "range": range_val,
                "is_war_machine": "MachineOfWar" in h.get("traits", []),
                "traits": hero_traits,
                "melee": melee_info,
                "ranged": ranged_info,
                "ranks_data": ranks_data,
                "equip_skill": equip_skill,
                "base_stats": h.get("stats", {})
            })
            hero_index += 1

        # 2. 召唤物 Summons
        print(f"Processing {len(summons_cfg)} summons...")
        summon_index = 1
        for sid, s in summons_cfg.items():
            vis_id = s.get("visualId", sid)
            s_name = self.clean_rich_text(self.trans(f"{vis_id}_Name")) or sid
            faction_id = s.get("FactionId", "Unknown")
            faction_cfg = factions_cfg.get(faction_id, {})
            faction_name = self.clean_rich_text(self.trans(f"Faction_{faction_id}")) or faction_id
            traits_list = faction_cfg.get("traits", [])
            alliance_id = traits_list[0] if traits_list else "Imperial"
            alliance_names = {"Imperial": "帝国", "Chaos": "混沌", "Xenos": "异形"}
            alliance_name = alliance_names.get(alliance_id, alliance_id)

            s_traits = []
            for tr in s.get("traits", []):
                if tr == "Hero":
                    continue
                tr_name = self.clean_rich_text(self.trans(f"Traits/{tr}_Name")) or tr
                s_traits.append({"id": tr, "name": tr_name})

            weapons = s.get("weapons", [])
            melee_info = None
            ranged_info = None
            range_val = 1
            if weapons and len(weapons) > 0:
                w0 = weapons[0]
                dp0 = self.get_damage_profile_info(w0.get("DamageProfile", "Physical"))
                melee_info = {"hits": w0.get("hits", 1), "profile": dp0}
                if len(weapons) > 1:
                    w1 = weapons[1]
                    dp1 = self.get_damage_profile_info(w1.get("DamageProfile", "Projectile"))
                    ranged_info = {"range": w1.get("Range", 2), "hits": w1.get("hits", 1), "profile": dp1}
                    range_val = w1.get("Range", 2)

            # 召唤物技能
            s_traits_raw = s.get("traits", [])
            s_is_war_machine = "MachineOfWar" in s_traits_raw
            s_act_skills = s.get("activeAbilities", []) or []
            s_pass_skills = s.get("passiveAbilities", []) or []

            act_parsed = {}
            act2_parsed = {}
            pass_parsed = {}

            if s_is_war_machine or len(s_act_skills) > 1:
                tank_flag = s_is_war_machine
                tank_rarity = 14 + 5 if s_is_war_machine else 5
                if len(s_act_skills) > 0:
                    act_parsed = self.parse_skill_value(s_act_skills[0], abilities_cfg, 60, tank_rarity, tank=tank_flag)
                if len(s_act_skills) > 1:
                    act2_parsed = self.parse_skill_value(s_act_skills[1], abilities_cfg, 60, tank_rarity, tank=tank_flag)
                if s_pass_skills:
                    pass_parsed = self.parse_skill_value(s_pass_skills[0], abilities_cfg, 60, 5, tank=False)
            else:
                if s_act_skills:
                    act_parsed = self.parse_skill_value(s_act_skills[0], abilities_cfg, 60, 5)
                elif s_pass_skills and len(s_pass_skills) == 2:
                    act_parsed = self.parse_skill_value(s_pass_skills[1], abilities_cfg, 60, 5)

                if s_pass_skills:
                    pass_parsed = self.parse_skill_value(s_pass_skills[0], abilities_cfg, 60, 5)

            manifest_summons.append({
                "type": "summon",
                "index": summon_index,
                "id": sid,
                "name": s_name,
                "alliance_id": alliance_id,
                "alliance_name": alliance_name,
                "faction_id": faction_id,
                "faction_name": faction_name,
                "movement": s.get("Movement", 2),
                "range": range_val,
                "is_war_machine": s_is_war_machine,
                "traits": s_traits,
                "melee": melee_info,
                "ranged": ranged_info,
                "active_skill": act_parsed,
                "active_skill_2": act2_parsed,
                "passive_skill": pass_parsed
            })
            summon_index += 1

        # 3. NPC
        print("Processing NPCs...")
        npc_dict = {}
        manifest_npcs = []
        npc_index = 1
        for nid, n in npc_cfg.items():
            vis_id = n.get("visualId")
            if not vis_id or vis_id in summons_cfg or vis_id in npc_dict or vis_id in lineup_cfg or "Boss" in nid:
                continue
            npc_dict[vis_id] = 1

            n_name = self.clean_rich_text(self.trans(f"{vis_id}_Name")) or nid
            faction_id = n.get("FactionId", "Unknown")
            faction_cfg = factions_cfg.get(faction_id, {})
            faction_name = self.clean_rich_text(self.trans(f"Faction_{faction_id}")) or faction_id
            traits_list = faction_cfg.get("traits", [])
            alliance_id = traits_list[0] if traits_list else "Imperial"
            alliance_names = {"Imperial": "帝国", "Chaos": "混沌", "Xenos": "异形"}
            alliance_name = alliance_names.get(alliance_id, alliance_id)

            n_traits = []
            for tr in n.get("traits", []):
                if tr == "Hero":
                    continue
                tr_name = self.clean_rich_text(self.trans(f"Traits/{tr}_Name")) or tr
                n_traits.append({"id": tr, "name": tr_name})

            stats_list = n.get("stats", [])
            stat_last = stats_list[-1] if stats_list else {}
            hp = stat_last.get("Health", 0)
            dmg = stat_last.get("Damage", 0)
            arm = stat_last.get("FixedArmor", 0)

            weapons = n.get("weapons", [])
            melee_info = None
            ranged_info = None
            range_val = 1
            m_least = 0
            m_best = 0
            m_2400 = 0
            r_least = 0
            r_best = 0
            r_2400 = 0

            if weapons and len(weapons) > 0:
                w0 = weapons[0]
                dp0 = self.get_damage_profile_info(w0.get("DamageProfile", "Physical"))
                m_hits = w0.get("hits", 1)
                m_pr = dp0["pr"]
                m_least = int(round(dmg * m_hits * m_pr / 100))
                m_best = int(round(dmg * m_hits))
                m_2400 = max(m_least, int(round((dmg - 2400) * m_hits)))
                melee_info = {"hits": m_hits, "profile": dp0}

                if len(weapons) > 1:
                    w1 = weapons[1]
                    dp1 = self.get_damage_profile_info(w1.get("DamageProfile", "Projectile"))
                    r_hits = w1.get("hits", 1)
                    r_pr = dp1["pr"]
                    r_least = int(round(dmg * r_hits * r_pr / 100))
                    r_best = int(round(dmg * r_hits))
                    r_2400 = max(r_least, int(round((dmg - 2400) * r_hits)))
                    ranged_info = {"range": w1.get("Range", 2), "hits": r_hits, "profile": dp1}
                    range_val = w1.get("Range", 2)

            best_least = max(m_least, r_least) if ranged_info else m_least
            best_best = max(m_best, r_best) if ranged_info else m_best
            best_2400 = max(m_2400, r_2400) if ranged_info else m_2400

            n_traits_raw = n.get("traits", [])
            n_is_war_machine = "MachineOfWar" in n_traits_raw
            n_act_skills = n.get("activeAbilities", []) or []
            n_pass_skills = n.get("passiveAbilities", []) or []

            act_parsed = {}
            act2_parsed = {}
            pass_parsed = {}

            if n_is_war_machine or len(n_act_skills) > 1:
                tank_flag = n_is_war_machine
                tank_rarity = 14 + 5 if n_is_war_machine else 5
                if len(n_act_skills) > 0:
                    act_parsed = self.parse_skill_value(n_act_skills[0], abilities_cfg, 60, tank_rarity, tank=tank_flag)
                if len(n_act_skills) > 1:
                    act2_parsed = self.parse_skill_value(n_act_skills[1], abilities_cfg, 60, tank_rarity, tank=tank_flag)
                if n_pass_skills:
                    pass_parsed = self.parse_skill_value(n_pass_skills[0], abilities_cfg, 60, 5, tank=False)
            else:
                if n_act_skills:
                    act_parsed = self.parse_skill_value(n_act_skills[0], abilities_cfg, 60, 5)
                elif n_pass_skills and len(n_pass_skills) == 2:
                    act_parsed = self.parse_skill_value(n_pass_skills[1], abilities_cfg, 60, 5)

                if n_pass_skills:
                    pass_parsed = self.parse_skill_value(n_pass_skills[0], abilities_cfg, 60, 5)

            manifest_npcs.append({
                "type": "npc",
                "index": npc_index,
                "id": nid,
                "visual_id": vis_id,
                "name": n_name,
                "alliance_id": alliance_id,
                "alliance_name": alliance_name,
                "faction_id": faction_id,
                "faction_name": faction_name,
                "movement": n.get("Movement", 2),
                "range": range_val,
                "hp": hp,
                "dmg": dmg,
                "arm": arm,
                "is_war_machine": n_is_war_machine,
                "traits": n_traits,
                "melee": melee_info,
                "ranged": ranged_info,
                "melee_least": m_least,
                "melee_best": m_best,
                "melee_2400": m_2400,
                "ranged_least": r_least,
                "ranged_best": r_best,
                "ranged_2400": r_2400,
                "best_least": best_least,
                "best_best": best_best,
                "best_2400": best_2400,
                "active_skill": act_parsed,
                "active_skill_2": act2_parsed,
                "passive_skill": pass_parsed
            })
            npc_index += 1

        return {
            "meta": {
                "total_heroes": len(manifest_heroes),
                "total_summons": len(manifest_summons),
                "total_npcs": len(manifest_npcs),
                "rank_presets": RANKS_PRESETS
            },
            "heroes": manifest_heroes,
            "summons": manifest_summons,
            "npcs": manifest_npcs
        }

    def export(self) -> None:
        data = self.build_all_manifest()
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        os.makedirs(WEB_JSON_DIR, exist_ok=True)

        json_out = os.path.join(OUTPUT_DIR, "heroes_manifest.json")
        web_json_out = os.path.join(WEB_JSON_DIR, "heroes_manifest.json")
        web_js_out = os.path.join(WEB_JSON_DIR, "heroes_manifest.js")

        print(f"Writing {json_out}...")
        with open(json_out, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        print(f"Writing {web_json_out}...")
        with open(web_json_out, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        print(f"Writing {web_js_out}...")
        with open(web_js_out, "w", encoding="utf-8") as f:
            f.write("window.HEROES_MANIFEST = ")
            json.dump(data, f, ensure_ascii=False)
            f.write(";\n")

        print("Export completed successfully!")
        print(f"Heroes: {data['meta']['total_heroes']}")
        print(f"Summons: {data['meta']['total_summons']}")
        print(f"NPCs: {data['meta']['total_npcs']}")


if __name__ == "__main__":
    exporter = HeroManifestExporter()
    exporter.export()
