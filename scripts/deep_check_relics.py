import json
import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "resource", "TextAsset", "GameConfig.json")
LANG_PATH = os.path.join(BASE_DIR, "resource", "MonoBehaviour", "I2Languages_zh-CN.json")

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    cfg = json.load(f).get("clientGameConfig", {})
with open(LANG_PATH, "r", encoding="utf-8") as f:
    lang_data = json.load(f)

text_dict = {}
for t in lang_data.get("mSource", {}).get("mTerms", []):
    term = t.get("Term", "")
    langs = t.get("Languages", [])
    if langs and langs[0]:
        c = re.sub(r"<[^>]+>", "", langs[0]).strip()
        text_dict[term] = c

heroes = cfg.get("units", {}).get("lineup", {})
quests_pool = cfg.get("quests", {}).get("groups", {}).get("hero", {}).get("quests", [])
items = cfg.get("items", {})

# 1. 匹配神话任务与圣物
print("--- 神话任务关联圣物 ---")
for q_idx, q in enumerate(quests_pool):
    q_id = q.get("id", "")
    rewards = q.get("rewards", [])
    relic_rewards = [r for r in rewards if isinstance(r, str) and (r.startswith("R_") or "R_" in r)]
    if relic_rewards:
        # 寻找对应的英雄
        matched_hero = None
        for h_id, h in heroes.items():
            if q_id.startswith(f"mythic_{h_id}_"):
                matched_hero = (h_id, text_dict.get(f"Units/{h_id}_ShortName", h_id))
                break
        print(f"Quest Index: {q_idx}, ID: {q_id}, Hero: {matched_hero}, Rewards: {relic_rewards}")

# 2. 检查英雄身上的 itemSlots 和 itemSlotsRelic
print("\n--- 检查 hero itemSlots / itemSlotsRelic 字段结构 ---")
for h_id, h in list(heroes.items())[:3]:
    print(f"Hero {h_id}: itemSlots={h.get('itemSlots')}, itemSlotsRelic={h.get('itemSlotsRelic')}")

# 3. 检查是否有普通关卡/其他战役掉落圣物
print("\n--- 检查常规战役 battles.campaigns 是否有 R_ 掉落 ---")
campaigns = cfg.get("battles", {}).get("campaigns", {})
found_in_campaigns = []
def search_loot(curr, path):
    if isinstance(curr, dict):
        for k, v in curr.items():
            search_loot(v, f"{path}.{k}")
    elif isinstance(curr, list):
        for i, v in enumerate(curr):
            search_loot(v, f"{path}[{i}]")
    elif isinstance(curr, str):
        if curr.startswith("R_"):
            found_in_campaigns.append((path, curr))

search_loot(campaigns, "battles.campaigns")
print(f"在常规战役 battles.campaigns 中找到圣物引用数: {len(found_in_campaigns)}")
for p, v in found_in_campaigns:
    print(f"  {p} -> {v}")

# 4. 检查 loot.chests 和 loot.dropTables 是否有 R_
print("\n--- 检查 loot.chests 和 loot.dropTables ---")
found_in_loot = []
search_loot(cfg.get("loot", {}).get("chests", {}), "loot.chests")
search_loot(cfg.get("loot", {}).get("dropTables", {}), "loot.dropTables")
print(f"在宝箱/掉落表中找到圣物引用数: {len(found_in_loot)}")
for p, v in found_in_loot:
    print(f"  {p} -> {v}")
