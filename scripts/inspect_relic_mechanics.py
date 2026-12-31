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
        text_dict[term] = langs[0]

items = cfg.get("items", {})
heroes = cfg.get("units", {}).get("lineup", {})

# 打印前 3 个圣物的完整 JSON 结构
relic_items = {k: v for k, v in items.items() if v.get("isRelic")}
print("Sample Relic keys:", list(list(relic_items.values())[0].keys()))

for rid, r in list(relic_items.items())[:3]:
    print(f"\n--- {rid} ---")
    for k, v in r.items():
        if k != "levels":
            print(f"  {k}: {v}")
        else:
            print(f"  levels count: {len(v)}, lvl 0: {v[0]}, lvl max: {v[-1]}")
    desc_term = f"Items/{rid}_description"
    print(f"  Term desc: {text_dict.get(desc_term, 'NOT_FOUND')}")

# 看看所有圣物的 description 文本
print("\n--- All Relic descriptions ---")
for rid in sorted(relic_items.keys()):
    desc_term = f"Items/{rid}_description"
    val = text_dict.get(desc_term, "")
    # also check if there is an ability or extra fields
    r = relic_items[rid]
    print(f"[{rid}] name={r.get('name')}")
    print(f"  factions={r.get('allowedFactions')}, type={r.get('itemType')}, slot={r.get('itemSlot')}")
    print(f"  abilityId={r.get('abilityId')}, effect={r.get('effect')}, effectId={r.get('effectId')}")
    print(f"  desc={val[:100]}...")
