import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "resource", "TextAsset", "GameConfig.json")

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    cfg = json.load(f).get("clientGameConfig", {})

items = cfg.get("items", {})

relic_ids = set([k for k, v in items.items() if v.get("isRelic")])

# 检查是否有物品的 nextInSeries 指向圣物
next_in_series_map = {}
for k, v in items.items():
    nis = v.get("nextInSeries")
    if nis in relic_ids:
        next_in_series_map[nis] = (k, v.get("rarity"), v.get("name"))

print("指向圣物的 nextInSeries:")
for r, prev in next_in_series_map.items():
    print(f"  圣物 {r} <- 来源装备 {prev[0]} (品质: {prev[1]})")

# 检查锻造 upgrades / forge 等相关配置
print("\n检查是否有其他指向圣物的配置...")
