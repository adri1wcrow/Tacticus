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

def trans(k):
    if not k:
        return ""
    if k in text_dict:
        return text_dict[k]
    for pfx in ["Items/", "Units/", "UnitDetails/", "Quests/", "UI/", "HomeScreenEvents/", "SeasonalEvents/"]:
        if pfx + k in text_dict:
            return text_dict[pfx + k]
    return k

items = cfg.get("items", {})
heroes = cfg.get("units", {}).get("lineup", {})
merchants = cfg.get("shop", {}).get("merchants", {})
quests_pool = cfg.get("quests", {}).get("groups", {}).get("hero", {}).get("quests", [])
live_events = cfg.get("liveEvents", {}).get("idunLiveEventConfigs", [])
tiered_rewards = cfg.get("loot", {}).get("tieredProgressRewards", {})
real_money = cfg.get("shop", {}).get("realMoneyProducts", {})

relics = {}
for item_id, item in items.items():
    if not item.get("isRelic"):
        continue

    name = trans(f"Items/{item_id}_name")
    desc = trans(f"Items/{item_id}_description")
    item_type = item.get("itemType", "")
    allowed_factions = item.get("allowedFactions", [])
    faction_names = [trans(f"UnitDetails/Faction_{fac}") for fac in allowed_factions]

    levels = item.get("levels", [])
    lvl1 = levels[0].get("stats", {}) if levels else {}
    lvl11 = levels[-1].get("stats", {}) if levels else {}

    relics[item_id] = {
        "id": item_id,
        "name": name,
        "item_type": item_type,
        "allowed_factions": allowed_factions,
        "faction_names": faction_names,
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
                # 寻找英雄
                h_name = "未知英雄"
                for h_id in heroes:
                    if q_name.startswith(f"mythic_{h_id}_"):
                        h_name = f"{trans(h_id + '_ShortName')} ({trans(h_id + '_Title')})"
                        break
                relics[rid]["sources"].append({
                    "channel": "神话晋升任务",
                    "source_name": f"英雄「{h_name}」神话任务第5阶段",
                    "cost": "免费达成任务奖励",
                    "note": f"任务标识: {q_name}"
                })

# 2. 限时战役 (Campaign Events)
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
                            "cost": "消耗关卡体力首通获取",
                            "note": f"首通金牌 (Gold Medal) 奖励"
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
                    "cost": f"达成 {tier.get('scoreNeeded', t_idx+1)} 活动点数",
                    "note": h_rule
                })

# 4. 老兵商店 (Rogue Trader / Elder Shop)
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
                    "cost": f"{cost} 老兵古物碎片 (Archeotech)",
                    "note": "需解锁流浪商人后周期性随机刷新上架"
                })

# 5. 远征商店 (Crusade Shop)
crusade_products = merchants.get("crusadeShop", {}).get("products", [])
crusade_done = set()
for grp in crusade_products:
    if isinstance(grp, list):
        for p in grp:
            rew = p.get("reward")
            if rew in relics and rew not in crusade_done:
                crusade_done.add(rew)
                cost = p.get("cost", {}).get("amount", 3570)
                relics[rew]["sources"].append({
                    "channel": "远征商店 (Crusade Shop)",
                    "source_name": "远征商店货架 (Crusade Shop)",
                    "cost": f"{cost} 远征代币 (Crusade Currency)",
                    "note": "公会战/远征赛季代币兑换"
                })

# 6. 限时主题活动商店 (June2026Week3EventShop)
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
                    "note": "周年庆典等限时大型活动兑换"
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
            "cost": "直购付费 / 网页商店特惠",
            "note": "官方特定活动期间的限定礼包"
        })

# 导出格式化报告
output_path = os.path.join(BASE_DIR, "output", "relics_detailed_manifest.json")
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(relics, f, ensure_ascii=False, indent=2)

print(f"Successfully generated detailed manifest: {output_path}")

# 统计概况
print(f"总计圣物数: {len(relics)}")
has_free_count = sum(1 for r in relics.values() if any(s["channel"] in ["神话晋升任务", "限时战役·极限关卡首通", "主界面限时活动 (HSE)"] for s in r["sources"]))
print(f"拥有免费任务/战役/活动白嫖渠道的圣物数: {has_free_count}")
print(f"仅能通过商店(老兵商店/远征商店)或礼包兑换获取的圣物数: {len(relics) - has_free_count}")
