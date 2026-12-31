import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_TXT_PATH = os.path.join(BASE_DIR, "resource", "TextAsset", "GameConfig.txt")
CONFIG_JSON_PATH = os.path.join(BASE_DIR, "resource", "TextAsset", "GameConfig.json")
CONFIG_PATH = CONFIG_TXT_PATH if os.path.exists(CONFIG_TXT_PATH) else CONFIG_JSON_PATH
LANG_PATH = os.path.join(BASE_DIR, "resource", "MonoBehaviour", "I2Languages_zh-CN.json")

def clean_html(s):
    if not s:
        return ""
    cleaned = re.sub(r"<[^>]+>", "", s)
    if "[i2p_One]" in cleaned and "[i2p_Plural]" in cleaned:
        cleaned = cleaned.split("[i2p_One]")[0].replace("[i2p_Plural]", "")
    return cleaned.strip()

def load_data():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f).get("clientGameConfig", {})
    with open(LANG_PATH, "r", encoding="utf-8") as f:
        lang_data = json.load(f)

    text_dict = {}
    for t in lang_data.get("mSource", {}).get("mTerms", []):
        term = t.get("Term", "")
        langs = t.get("Languages", [])
        if langs and langs[0]:
            text_dict[term] = langs[0]

    return cfg, text_dict

def trans(text_dict, k):
    if not k:
        return ""
    if k in text_dict:
        return clean_html(text_dict[k])
    for pfx in ["Abilities/", "Units/", "UnitDetails/", "Items/", "Traits/", "Quests/", "UI/", "HomeScreenEvents/"]:
        if pfx + k in text_dict:
            return clean_html(text_dict[pfx + k])
    return k

def resolve_placeholders(text_dict, text):
    if not text:
        return ""
    for _ in range(5):
        matches = re.findall(r"\{\[([A-Za-z0-9_/]+)\]\}", text)
        if not matches:
            break
        for m in matches:
            val = trans(text_dict, m)
            if val == m and "/" in m:
                val = trans(text_dict, m.split("/", 1)[1])
            text = text.replace(f"{{[{m}]}}", val)
    return text

type_labels = {
    "I_Crit": "暴击装备 (Crit)",
    "I_Booster_Crit": "暴击增幅器 (Booster Crit)",
    "I_Block": "格挡装备 (Block)",
    "I_Booster_Block": "格挡增幅器 (Booster Block)",
    "I_Defensive": "防御装备 (Defensive)"
}

alliance_labels = {
    "Imperial": "帝国",
    "Chaos": "混沌",
    "Xenos": "异形"
}

def generate_all():
    cfg, text_dict = load_data()
    items = cfg.get("items", {})
    heroes = cfg.get("units", {}).get("lineup", {})
    factions = cfg.get("units", {}).get("factions", {})
    abilities = cfg.get("units", {}).get("abilities", {})
    merchants = cfg.get("shop", {}).get("merchants", {})
    quests_pool = cfg.get("quests", {}).get("groups", {}).get("hero", {}).get("quests", [])
    live_events = cfg.get("liveEvents", {}).get("idunLiveEventConfigs", [])
    tiered_rewards = cfg.get("loot", {}).get("tieredProgressRewards", {})

    relics = {}
    for item_id, item in items.items():
        if not item.get("isRelic"):
            continue

        name = trans(text_dict, f"Items/{item_id}_name")
        desc = trans(text_dict, f"Items/{item_id}_description")
        item_type = item.get("itemType", "")
        item_type_label = type_labels.get(item_type, item_type)

        # 技能与特殊效果
        aid = item.get("abilityId", "")
        ab = abilities.get(aid, {})
        ab_name = trans(text_dict, f"{aid}_Name")
        raw_desc = text_dict.get(f"Abilities/{aid}_Description", "")
        if not raw_desc:
            raw_desc = text_dict.get(f"Abilities/{aid}_CurrentLevelDescription", "")
        desc_cleaned = clean_html(raw_desc)
        constants = ab.get("constants") or {}
        variables = ab.get("variables") or {}

        desc_formatted = desc_cleaned
        for ck, cv in constants.items():
            desc_formatted = desc_formatted.replace(f"{{[{ck}]}}", str(cv))
        for vk, vv in variables.items():
            if isinstance(vv, list) and len(vv) > 0:
                val_str = f"{vv[0]}~{vv[-1]}" if vv[0] != vv[-1] else str(vv[0])
                desc_formatted = desc_formatted.replace(f"{{[{vk}]}}", val_str)
        desc_formatted = resolve_placeholders(text_dict, desc_formatted)

        # 适配英雄
        allowed_units = item.get("allowedUnits", [])
        hero_details = []
        for hid in allowed_units:
            h_data = heroes.get(hid, {})
            h_name = trans(text_dict, f"{hid}_ShortName")
            h_title = trans(text_dict, f"{hid}_Title")
            fac_id = h_data.get("FactionId", "")
            fac_name = trans(text_dict, f"Faction_{fac_id}")
            ga_id = h_data.get("GrandAllianceId", factions.get(fac_id, {}).get("GrandAlliance", "Imperial"))
            ga_name = alliance_labels.get(ga_id, ga_id)
            hero_details.append({
                "hero_id": hid,
                "name": h_name,
                "title": h_title,
                "display": f"{h_name}（{h_title}）",
                "faction_id": fac_id,
                "faction_name": fac_name,
                "grand_alliance": ga_id,
                "grand_alliance_name": ga_name
            })

        levels = item.get("levels", [])
        lvl1 = levels[0].get("stats", {}) if levels else {}
        lvl11 = levels[-1].get("stats", {}) if levels else {}

        allowed_factions = item.get("allowedFactions", []) or []
        faction_names = [trans(text_dict, f"Faction_{fac}") for fac in allowed_factions]

        relics[item_id] = {
            "id": item_id,
            "name": name,
            "item_type": item_type,
            "item_type_label": item_type_label,
            "rarity": "Mythic",
            "ability_id": aid,
            "ability_name": ab_name,
            "ability_desc": desc_formatted,
            "allowed_factions": allowed_factions,
            "faction_names": faction_names,
            "allowed_units": hero_details,
            "desc": desc,
            "lvl1": lvl1,
            "lvl11": lvl11,
            "sources": []
        }

    # 1. 英雄神话任务
    for q in quests_pool:
        q_name = q.get("name", "")
        for r in q.get("rewards", []):
            for rid in relics:
                if rid == r or rid in str(r):
                    h_short = "未知英雄"
                    for h_id in heroes:
                        if q_name.startswith(f"mythic_{h_id}_"):
                            h_name = trans(text_dict, h_id + "_ShortName")
                            h_title = trans(text_dict, h_id + "_Title")
                            h_short = f"{h_name}（{h_title}）"
                            break
                    relics[rid]["sources"].append({
                        "channel": "神话晋升任务",
                        "source_name": f"英雄「{h_short}」神话任务第 5 阶段",
                        "cost": "达成任务免费领取",
                        "note": f"任务标识: {q_name}"
                    })

    # 2. 限时战役
    ce_names = {
        0: "黑暗天使限时战役 (CE_DarkAngels)",
        1: "战斗修女限时战役 (CE_Sororitas)",
        2: "死亡守卫限时战役 (CE_Death)",
        3: "钛族限时战役 (CE_Tau)",
        4: "泰伦虫族限时战役 (CE_Tyranids)",
        5: "机械修会限时战役 (CE_AdMech)"
    }
    for evt in live_events:
        for c_idx, camp in enumerate(evt.get("campaigns", [])):
            camp_name = ce_names.get(c_idx, f"战役 {c_idx+1}")
            for b_idx, b in enumerate(camp.get("extremisBattles", [])):
                b_num = b_idx + 1
                for lk, lv in b.get("loot", {}).items():
                    for rid in relics:
                        if rid == lv:
                            relics[rid]["sources"].append({
                                "channel": "限时战役·极限关卡首通",
                                "source_name": f"【{camp_name}】极限难度 第 {b_num} 关",
                                "cost": "消耗关卡体力",
                                "note": "首通金牌 (Gold Medal) 必得"
                            })

    # 3. 主界面限时活动 (HSE) 里程碑
    hse_map = {
        "hse_warp_surge_tier_high": ("「亚空间涌动」限时活动", "击败混沌敌人累积点数"),
        "hse_for_the_dark_gods_tier_high": ("「为了黑暗诸神！」限时活动", "使用混沌角色击杀累积点数"),
        "hse_for_the_emperor_tier_high": ("「为了帝皇！」限时活动", "使用帝国角色击杀累积点数"),
        "hse_faction_boost_adeptus_mechanicus_tier_high": ("「阵营增益：机械修会」限时活动", "出战机械修会累积点数"),
        "hse_faction_boost_space_wolves_tier_high": ("「阵营增益：太空野狼」限时活动", "出战太空野狼累积点数"),
        "hse_faction_boost_dark_angels_tier_high": ("「阵营增益：黑暗天使」限时活动", "出战黑暗天使累积点数"),
    }
    for hse_id, (h_title, h_rule) in hse_map.items():
        tiers = tiered_rewards.get(hse_id, [])
        for t_idx, tier in enumerate(tiers):
            for rid in relics:
                if rid == tier.get("chestRewardId"):
                    relics[rid]["sources"].append({
                        "channel": "主界面限时活动 (HSE)",
                        "source_name": f"【{h_title}】第 {t_idx+1} 档最终里程碑",
                        "cost": f"达成 {tier.get('scoreNeeded', t_idx+1)} 点数",
                        "note": h_rule
                    })

    # 4. 老兵商店
    elder_products = merchants.get("elderShop", {}).get("products", [])
    elder_done = set()
    for grp in elder_products:
        if isinstance(grp, list):
            for p in grp:
                rew = p.get("reward")
                if rew in relics and rew not in elder_done:
                    elder_done.add(rew)
                    cost = p.get("cost", {}).get("amount", 285)
                    relics[rew]["sources"].append({
                        "channel": "流浪商人 (老兵商店)",
                        "source_name": "流浪商人货架 (Rogue Trader)",
                        "cost": f"{cost} 古物碎片 (Archeotech)",
                        "note": "老兵商店随机轮换上架"
                    })

    # 5. 远征商店
    crusade_products = merchants.get("crusadeShop", {}).get("products", [])
    crusade_done = set()
    for grp in crusade_products:
        if isinstance(grp, list):
            for p in grp:
                rew = p.get("reward")
                if rew in relics and rew not in crusade_done:
                    crusade_done.add(rew)
                    cost = p.get("cost", {}).get("amount", 3570)
                    cond = p.get("conditions", {}) or {}
                    lock_id = cond.get("lockId", "")
                    season_note = ""
                    if "season2" in lock_id:
                        season_note = " · 第 2 赛季 (Season 2)"
                    elif "season1" in lock_id:
                        season_note = " · 第 1 赛季 (Season 1)"
                    relics[rew]["sources"].append({
                        "channel": "远征商店 (Crusade Shop)",
                        "source_name": f"远征商店货架 (Crusade Shop){season_note}",
                        "cost": f"{cost} 远征代币",
                        "note": "公会战/远征赛季专属代币"
                    })

    # 6. 限时庆典商店
    june_shop = merchants.get("June2026Week3EventShop", {}).get("products", [])
    june_done = set()
    for grp in june_shop:
        if isinstance(grp, list):
            for p in grp:
                rew = p.get("reward")
                if rew in relics and rew not in june_done:
                    june_done.add(rew)
                    cost = p.get("cost", {}).get("amount", 190)
                    relics[rew]["sources"].append({
                        "channel": "限时庆典商店",
                        "source_name": "六月活动商店 (June Event Shop)",
                        "cost": f"{cost} 庆典代币",
                        "note": "大型庆典兑换"
                    })

    # 7. 礼包/直购
    real_money_relics = {
        "R_Booster_Crit_KardiocoreGalvanus": "Webstore 专属机械修会圣物促销礼包",
        "R_Crit_Vitarus": "六月限时赛季日历礼包 (Day 16 特惠)",
        "R_Defensive_SupaCyborkBody": "六月限时赛季日历礼包 (Day 9 特惠)"
    }
    for rid, pack_name in real_money_relics.items():
        if rid in relics:
            relics[rid]["sources"].append({
                "channel": "直购/赛季日历礼包",
                "source_name": pack_name,
                "cost": "直购付费 / 网页特惠",
                "note": "限定活动促销礼包"
            })

    # 保存 JSON 文件
    out_json = os.path.join(BASE_DIR, "output", "relics_detailed_manifest.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(relics, f, ensure_ascii=False, indent=2)

    tacticus_json = os.path.join(BASE_DIR, "tacticus-lib", "json", "relics_detailed_manifest.json")
    with open(tacticus_json, "w", encoding="utf-8") as f:
        json.dump(relics, f, ensure_ascii=False, indent=2)

    js_file = os.path.join(BASE_DIR, "tacticus-lib", "json", "relics_manifest.js")
    with open(js_file, "w", encoding="utf-8") as f:
        f.write("window.RELICS_MANIFEST = ")
        json.dump(relics, f, ensure_ascii=False, indent=2)
        f.write(";\n")

    # 生成 Markdown 文档
    md_lines = []
    md_lines.append("# 《战锤40K：战术》（Tacticus）全圣物（Relic）全维度图鉴\n")
    md_lines.append(f"> 涵盖 {len(relics)} 件神话圣物的装备类型、适配英雄、特殊技能机制（成长区间）、满级属性及全部可能获取方式。\n")
    md_lines.append(f"## 一、全圣物图鉴详表 (共 {len(relics)} 件)\n")
    md_lines.append("| 序号 | 圣物名称与代码 | 类型与满级属性 | 适配英雄 (可装备角色) | 特殊技能与专属效果机制 | 可能获取方式与途径 |")
    md_lines.append("| :---: | :--- | :--- | :--- | :--- | :--- |")

    for idx, (rid, r) in enumerate(sorted(relics.items(), key=lambda x: (x[1]["item_type"], x[0]))):
        # 属性文本
        stats_list = []
        for sk, sv in r.get("lvl11", {}).items():
            if "Chance" in sk:
                stats_list.append(f"{sv}% 概率")
            elif "Ratio" in sk or "Multiplier" in sk:
                stats_list.append(f"+{sv}% 倍率")
            else:
                stats_list.append(f"{sk}: {sv}")
        stats_str = "<br>".join(stats_list) if stats_list else "特技加成"

        # 英雄列表
        heroes_str = "<br>".join([f"• **{h['name']}**（{h['title']} / {h['faction_name']}）" for h in r["allowed_units"]])

        # 特殊效果
        ability_str = f"**【{r['ability_name']}】**<br>{r['ability_desc']}"

        # 获取方式
        src_summaries = []
        for s in r["sources"]:
            src_summaries.append(f"• **{s['channel']}**: {s['source_name']} ({s['cost']})")
        src_str = "<br>".join(src_summaries) if src_summaries else "暂无记录"

        md_lines.append(f"| {idx+1} | **{r['name']}**<br>`{rid}` | **{r['item_type_label']}**<br>{stats_str} | {heroes_str} | {ability_str} | {src_str} |")

    md_lines.append("\n---\n")
    md_lines.append("## 二、按获取系统深度分类与解析\n")

    channels = [
        ("神话晋升任务 (Mythic Quests)", ["神话晋升任务"]),
        ("专属限时战役·极限难度首通 (Campaign Events - Extremis)", ["限时战役·极限关卡首通"]),
        ("主界面限时活动里程碑 (Home Screen Events, HSE)", ["主界面限时活动 (HSE)"]),
        ("远征商店 (Crusade Shop)", ["远征商店 (Crusade Shop)"]),
        ("流浪商人 / 老兵商店 (Rogue Trader / Elder Shop)", ["流浪商人 (老兵商店)"]),
        ("限定活动商店与直购礼包 (Event Shop & Real Money)", ["限时庆典商店", "直购/赛季日历礼包"]),
    ]

    for ch_title, ch_keys in channels:
        md_lines.append(f"### {ch_title}\n")
        matched = []
        for rid, r in sorted(relics.items(), key=lambda x: x[0]):
            for s in r["sources"]:
                if s["channel"] in ch_keys:
                    matched.append((r, s))
        if not matched:
            md_lines.append("*(暂无对应条目)*\n")
            continue

        md_lines.append("| 圣物名称 | 圣物 ID | 获取来源与位置 | 消耗/达成条件 | 附注说明 |")
        md_lines.append("| :--- | :--- | :--- | :--- | :--- |")
        for r, s in matched:
            md_lines.append(f"| **{r['name']}** | `{r['id']}` | {s['source_name']} | {s['cost']} | {s['note']} |")
        md_lines.append("\n")

    out_md = os.path.join(BASE_DIR, "output", "relics_sources.md")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))

    print(f"Data generation complete: {out_json}, {js_file}, {out_md}")

if __name__ == "__main__":
    generate_all()
