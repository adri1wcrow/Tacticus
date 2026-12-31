import json
import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "resource", "TextAsset", "GameConfig.json")
LANG_PATH = os.path.join(BASE_DIR, "resource", "MonoBehaviour", "I2Languages_zh-CN.json")

def clean_text(s):
    if not s:
        return ""
    # remove unity rich text tags
    cleaned = re.sub(r"<[^>]+>", "", s)
    # clean i2p tags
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

def analyze():
    cfg, text_dict = load_data()
    items = cfg.get("items", {})
    heroes = cfg.get("units", {}).get("lineup", {})
    factions = cfg.get("units", {}).get("factions", {})
    merchants = cfg.get("shop", {}).get("merchants", {})
    quests_groups = cfg.get("quests", {}).get("groups", {})
    live_events = cfg.get("liveEvents", {}).get("idunLiveEventConfigs", [])
    tiered_rewards = cfg.get("loot", {}).get("tieredProgressRewards", {})
    real_money = cfg.get("shop", {}).get("realMoneyProducts", {})

    # 1. 找出所有圣物
    relics = {}
    for item_id, item in items.items():
        if item.get("isRelic"):
            name = text_dict.get(f"Items/{item_id}_name", item.get("name", item_id))
            desc = text_dict.get(f"Items/{item_id}_description", "")
            rarity = item.get("rarity", "")
            item_type = item.get("itemType", "")
            item_slot = item.get("itemSlot", "")
            allowed_factions = item.get("allowedFactions", [])
            faction_names = [text_dict.get(f"UnitDetails/Faction_{fac}", fac) for fac in allowed_factions]

            relics[item_id] = {
                "id": item_id,
                "name": name,
                "rarity": rarity,
                "item_type": item_type,
                "item_slot": item_slot,
                "allowed_factions": allowed_factions,
                "faction_names": faction_names,
                "desc": desc,
                "sources": []
            }

    # 2. 遍历英雄神话任务
    # 查找每个 quest 的所属英雄
    quest_to_hero = {}
    for hero_id, hero in heroes.items():
        hero_name = text_dict.get(f"Units/{hero_id}_ShortName", hero_id)
        # 英雄专属任务组或神话任务组
        # 看看 hero 中的 mythicQuestGroupId 或其他关联
        mythic_group_id = hero.get("mythicQuestGroupId")
        if mythic_group_id and mythic_group_id in quests_groups:
            g = quests_groups[mythic_group_id]
            for q_idx, q in enumerate(g.get("quests", [])):
                quest_to_hero[q.get("id", f"{mythic_group_id}_{q_idx}")] = (hero_id, hero_name, q_idx + 1)

    # 全局遍历 quests
    for g_id, group in quests_groups.items():
        for q_idx, q in enumerate(group.get("quests", [])):
            rewards = q.get("rewards", [])
            for r in rewards:
                for rid in relics:
                    if rid in str(r):
                        # 判断是否属于某个英雄神话任务
                        hero_info = quest_to_hero.get(q.get("id"))
                        q_name_term = q.get("name", "")
                        q_title = text_dict.get(q_name_term, text_dict.get(f"Quests/{q_name_term}", q_name_term))
                        desc_str = f"任务奖励: 任务组 `{g_id}` 第 {q_idx+1} 步 ({q.get('id')})"
                        if hero_info:
                            desc_str = f"【神话任务】英雄「{hero_info[1]}」第 {hero_info[2]} 阶段任务奖励 (ID: {q.get('id')})"
                        relics[rid]["sources"].append({
                            "type": "神话/成就任务",
                            "detail": desc_str,
                            "raw": {"group": g_id, "quest_id": q.get("id"), "reward": r}
                        })

    # 3. 遍历商店 (shop.merchants)
    merchant_names = {
        "elderShop": "流浪商人 / 老兵商店 (Rogue Trader / Elder Shop)",
        "crusadeShop": "远征商店 (Crusade Shop / War Shop)",
        "guild": "公会商店 (Guild Shop)",
        "daily": "每日商店 (Daily Shop)",
    }
    for m_id, m_cfg in merchants.items():
        m_display = merchant_names.get(m_id, f"商店 `{m_id}`")
        products = m_cfg.get("products", [])
        # products 可能是二维数组或一维列表
        def check_prod(prod, slot_info):
            if not isinstance(prod, dict):
                return
            reward = prod.get("reward", "")
            cost = prod.get("cost", {})
            for rid in relics:
                if rid == reward or rid in str(reward):
                    cost_str = ", ".join([f"{k}: {v}" for k, v in cost.items()]) if isinstance(cost, dict) else str(cost)
                    relics[rid]["sources"].append({
                        "type": "商店兑换",
                        "detail": f"【{m_display}】槽位: {slot_info}, 兑换消耗: {cost_str}",
                        "raw": {"merchant": m_id, "slot": slot_info, "cost": cost, "reward": reward}
                    })

        for i, item_group in enumerate(products):
            if isinstance(item_group, list):
                for j, p in enumerate(item_group):
                    check_prod(p, f"第 {i+1} 栏第 {j+1} 项")
            elif isinstance(item_group, dict):
                check_prod(item_group, f"第 {i+1} 项")

    # 4. 遍历进度奖励 (loot.tieredProgressRewards)
    for hse_id, reward_tiers in tiered_rewards.items():
        hse_name = text_dict.get(f"UI/{hse_id}", text_dict.get(hse_id, hse_id))
        for t_idx, tier in enumerate(reward_tiers):
            chest_reward = tier.get("chestRewardId", "")
            for rid in relics:
                if rid == chest_reward or rid in str(chest_reward):
                    points = tier.get("scoreNeeded", tier.get("points", t_idx + 1))
                    relics[rid]["sources"].append({
                        "type": "限时活动(HSE)里程碑",
                        "detail": f"【限时活动奖励】活动 `{hse_id}` ({hse_name}) 第 {t_idx+1} 档积分奖励 (需 {points} 分)",
                        "raw": {"hse_id": hse_id, "tier": t_idx + 1, "points": points}
                    })

    # 5. 遍历限时活动/专属战役关卡 (liveEvents.idunLiveEventConfigs)
    for evt_idx, evt in enumerate(live_events):
        campaigns = evt.get("campaigns", [])
        evt_id = evt.get("id", f"evt_{evt_idx}")
        evt_name = text_dict.get(f"SeasonalEvents/{evt_id}_title", text_dict.get(evt_id, evt_id))
        for c_idx, camp in enumerate(campaigns):
            camp_name = camp.get("name", f"战役 {c_idx+1}")
            extremis = camp.get("extremisBattles", [])
            for b_idx, b in enumerate(extremis):
                loot = b.get("loot", {})
                for loot_key, loot_val in loot.items():
                    for rid in relics:
                        if rid == loot_val or rid in str(loot_val):
                            b_num = b.get("battleIndex", b_idx + 1)
                            relics[rid]["sources"].append({
                                "type": "极限/战役关卡掉落",
                                "detail": f"【极限关卡首通】活动「{evt_name}」- {camp_name} 第 {b_num} 关 (`{loot_key}` 奖励)",
                                "raw": {"evt_id": evt_id, "campaign": camp_name, "battleIndex": b_num, "loot_key": loot_key}
                            })

    # 6. 遍历直购礼包/日历 (shop.realMoneyProducts)
    for prod_id, prod in real_money.items():
        rewards = prod.get("rewards", [])
        for r in rewards:
            for rid in relics:
                if rid in str(r):
                    relics[rid]["sources"].append({
                        "type": "商城直购/活动日历礼包",
                        "detail": f"【商城/活动礼包】产品ID: `{prod_id}` (奖励包含: {r})",
                        "raw": {"product_id": prod_id, "reward": r}
                    })

    # 7. 英雄初始/推荐装备插槽 (units.lineup)
    for hero_id, hero in heroes.items():
        hero_name = text_dict.get(f"Units/{hero_id}_ShortName", hero_id)
        # itemSlotsRelic
        slots_relic = hero.get("itemSlotsRelic", [])
        for s in slots_relic:
            for rid in relics:
                if rid == s or rid in str(s):
                    relics[rid]["sources"].append({
                        "type": "英雄专属插槽推荐",
                        "detail": f"【英雄推荐装备】英雄「{hero_name}」的神话装备插槽推荐",
                        "raw": {"hero_id": hero_id, "hero_name": hero_name}
                    })

    # 输出结果到 JSON 文件供进一步查验
    out_path = os.path.join(BASE_DIR, "output", "relics_analysis.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(relics, f, ensure_ascii=False, indent=2)

    print(f"分析完成，已保存至 {out_path}")

    # 打印概览
    for rid, r in sorted(relics.items()):
        print(f"\n==================================================")
        print(f"圣物: {r['name']} ({rid})")
        print(f"类型: {r['item_type']} | 品质: {r['rarity']} | 插槽: {r['item_slot']}")
        print(f"适用阵营: {', '.join(r['faction_names']) if r['faction_names'] else '全阵营/未指定'}")
        print(f"描述: {r['desc']}")
        print(f"获取方式数量: {len(r['sources'])}")
        for s in r["sources"]:
            print(f"  * [{s['type']}] {s['detail']}")

if __name__ == "__main__":
    analyze()
