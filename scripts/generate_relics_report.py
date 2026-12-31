import json
import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "resource", "TextAsset", "GameConfig.json")
LANG_PATH = os.path.join(BASE_DIR, "resource", "MonoBehaviour", "I2Languages_zh-CN.json")

def clean_text(s):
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
            text_dict[term] = clean_text(langs[0])

    return cfg, text_dict

def get_trans(text_dict, key):
    if not key:
        return ""
    if key in text_dict:
        return text_dict[key]
    for pfx in ["Items/", "Units/", "UnitDetails/", "Quests/", "UI/", "HomeScreenEvents/", "SeasonalEvents/"]:
        if pfx + key in text_dict:
            return text_dict[pfx + key]
    return key

def analyze():
    cfg, text_dict = load_data()
    items = cfg.get("items", {})
    heroes = cfg.get("units", {}).get("lineup", {})
    factions = cfg.get("units", {}).get("factions", {})
    merchants = cfg.get("shop", {}).get("merchants", {})
    quests_pool = cfg.get("quests", {}).get("groups", {}).get("hero", {}).get("quests", [])
    live_events = cfg.get("liveEvents", {}).get("idunLiveEventConfigs", [])
    tiered_rewards = cfg.get("loot", {}).get("tieredProgressRewards", {})
    real_money = cfg.get("shop", {}).get("realMoneyProducts", {})

    relics = {}
    for item_id, item in items.items():
        if item.get("isRelic"):
            name = get_trans(text_dict, f"Items/{item_id}_name")
            desc = get_trans(text_dict, f"Items/{item_id}_description")
            rarity = item.get("rarity", "")
            item_type = item.get("itemType", "")
            allowed_factions = item.get("allowedFactions", [])
            faction_names = [get_trans(text_dict, f"UnitDetails/Faction_{fac}") for fac in allowed_factions]

            # stats
            levels = item.get("levels", [])
            lvl1_stats = levels[0].get("stats", {}) if len(levels) > 0 else {}
            lvl_max_stats = levels[-1].get("stats", {}) if len(levels) > 0 else {}

            relics[item_id] = {
                "id": item_id,
                "name": name,
                "rarity": rarity,
                "item_type": item_type,
                "allowed_factions": allowed_factions,
                "faction_names": faction_names,
                "desc": desc,
                "lvl1_stats": lvl1_stats,
                "lvl_max_stats": lvl_max_stats,
                "sources": []
            }

    # 1. 英雄神话任务 (Hero Mythic Quests)
    for q_idx, q in enumerate(quests_pool):
        q_name = q.get("name", "")
        rewards = q.get("rewards", [])
        for r in rewards:
            for rid in relics:
                if rid == r or rid in str(r):
                    # 识别英雄
                    h_short = ""
                    for h_id, h in heroes.items():
                        if q_name.startswith(f"mythic_{h_id}_"):
                            h_name = get_trans(text_dict, f"Units/{h_id}_ShortName")
                            h_short = f"{h_name} ({h_id})"
                            break
                    relics[rid]["sources"].append({
                        "category": "神话晋升任务",
                        "title": f"英雄「{h_short}」神话任务第 5 步",
                        "condition": f"完成角色神话任务最终阶段 (击杀/伤害目标达成后必得)",
                        "detail": f"任务标识: `{q_name}`"
                    })

    # 2. 限时战役 (Campaign Events / Extremis Battles)
    ce_names = {
        0: "黑暗天使限时战役 (CE_DarkAngels)",
        1: "战斗修女限时战役 (CE_Sororitas)",
        2: "死亡守卫限时战役 (CE_Death)",
        3: "钛族限时战役 (CE_Tau)",
        4: "泰伦虫族限时战役 (CE_Tyranids)",
        5: "机械修会限时战役 (CE_AdMech)"
    }
    for evt in live_events:
        campaigns = evt.get("campaigns", [])
        if not campaigns:
            continue
        for c_idx, camp in enumerate(campaigns):
            camp_title = ce_names.get(c_idx, f"限时战役 {c_idx+1}")
            extremis = camp.get("extremisBattles", [])
            for b_idx, b in enumerate(extremis):
                loot = b.get("loot", {})
                b_num = b_idx + 1
                for loot_key, loot_val in loot.items():
                    for rid in relics:
                        if rid == loot_val:
                            relics[rid]["sources"].append({
                                "category": "限时战役·极限难度首通",
                                "title": f"【{camp_title}】极限关卡 第 {b_num} 关",
                                "condition": f"通关并取得金牌 (Gold Medal) 评价首通必定获取",
                                "detail": f"关卡编号: Extremis {b_num}"
                            })

    # 3. 主界面限时活动 (Home Screen Events / HSE 里程碑)
    hse_titles = {
        "hse_warp_surge_tier_high": "「亚空间涌动」(Warp Surge) 限时活动",
        "hse_for_the_dark_gods_tier_high": "「为了黑暗诸神！」(For The Dark Gods) 限时活动",
        "hse_for_the_emperor_tier_high": "「为了帝皇！」(For The Emperor) 限时活动",
        "hse_faction_boost_adeptus_mechanicus_tier_high": "「阵营增益：机械修会」限时活动",
        "hse_faction_boost_space_wolves_tier_high": "「阵营增益：太空野狼」限时活动",
        "hse_faction_boost_dark_angels_tier_high": "「阵营增益：黑暗天使」限时活动"
    }
    for hse_id, reward_tiers in tiered_rewards.items():
        if hse_id not in hse_titles:
            continue
        hse_display = hse_titles[hse_id]
        for t_idx, tier in enumerate(reward_tiers):
            chest_reward = tier.get("chestRewardId", "")
            for rid in relics:
                if rid == chest_reward:
                    points = tier.get("scoreNeeded", tier.get("points", t_idx + 1))
                    relics[rid]["sources"].append({
                        "category": "主界面限时活动 (HSE) 里程碑",
                        "title": f"【{hse_display}】第 {t_idx+1} 档最终奖励",
                        "condition": f"活动期间累计获取指定积分 ({points} 点数) 即可领取",
                        "detail": f"里程碑档位: 档位 {t_idx+1}"
                    })

    # 4. 老兵商店 / 流浪商人 (Rogue Trader / Elder Shop)
    elder_shop = merchants.get("elderShop", {})
    elder_products = elder_shop.get("products", [])
    elder_relic_costs = {}
    for group in elder_products:
        if isinstance(group, list):
            for p in group:
                rew = p.get("reward", "")
                if rew in relics:
                    cost = p.get("cost", {}).get("amount", 285)
                    curr = p.get("cost", {}).get("type", "elderShopCurrency")
                    elder_relic_costs[rew] = (cost, curr)

    for rid, (cost, curr) in elder_relic_costs.items():
        relics[rid]["sources"].append({
            "category": "流浪商人 (老兵商店)",
            "title": "流浪商人 / 老兵商店 (Rogue Trader / Elder Shop)",
            "condition": "拥有至少 1 名神话满星英雄解锁流浪商人后，货架周期性随机轮换刷新",
            "detail": f"兑换价格: {cost} 老兵古物碎片 (Archeotech)"
        })

    # 5. 远征商店 (Crusade Shop / War Shop)
    crusade_shop = merchants.get("crusadeShop", {})
    crusade_products = crusade_shop.get("products", [])
    for group in crusade_products:
        if isinstance(group, list):
            for p in group:
                rew = p.get("reward", "")
                if rew in relics:
                    cost = p.get("cost", {}).get("amount", 3570)
                    relics[rid]["sources"].append({
                        "category": "远征商店 (Crusade Shop)",
                        "title": "远征商店 (Crusade Shop)",
                        "condition": "参与公会战/远征获取专属战争代币，货架固定/周期出现",
                        "detail": f"兑换价格: {cost} 远征代币 (Crusade Currency)"
                    })

    # 6. 限时主题活动商店 (如 June2026Week3EventShop)
    for m_id, m_cfg in merchants.items():
        if "EventShop" in m_id:
            for group in m_cfg.get("products", []):
                if isinstance(group, list):
                    for p in group:
                        rew = p.get("reward", "")
                        if rew in relics:
                            cost = p.get("cost", {})
                            cost_str = ", ".join([f"{v} {k}" for k, v in cost.items()])
                            relics[rew]["sources"].append({
                                "category": "限时庆典/赛季活动商店",
                                "title": f"限时庆典商店 ({m_id})",
                                "condition": "在特定周年庆/大型限时庆典活动期间用代币兑换",
                                "detail": f"兑换消耗: {cost_str}"
                            })

    # 7. 商城直购/日历专属礼包
    for p_id, p in real_money.items():
        rewards = p.get("rewards", [])
        for r in rewards:
            for rid in relics:
                if rid in str(r):
                    relics[rid]["sources"].append({
                        "category": "官方商城/赛季日历礼包",
                        "title": f"限时礼包/网页商店专属日历 ({p_id})",
                        "condition": "游戏内直购或官方 Webstore 专属促销礼包",
                        "detail": f"包含内容: 圣物 `{relics[rid]['name']}` + 升级材料/体力"
                    })

    return relics

if __name__ == "__main__":
    relics = analyze()
    out_file = os.path.join(BASE_DIR, "output", "relics_full_report.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(relics, f, ensure_ascii=False, indent=2)
    print(f"Generated {out_file} with {len(relics)} relics.")
