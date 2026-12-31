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
abilities = cfg.get("units", {}).get("abilities", {})
heroes = cfg.get("units", {}).get("lineup", {})

relic_items = {k: v for k, v in items.items() if v.get("isRelic")}

for rid, r in sorted(relic_items.items()):
    aid = r.get("abilityId")
    allowed_units = r.get("allowedUnits", [])
    allowed_factions = r.get("allowedFactions", [])

    # 查找技能描述
    # 尝试多种 Term
    ab_name = text_dict.get(f"Abilities/{aid}_Name", text_dict.get(f"Abilities/{aid}_name", aid))
    ab_desc = text_dict.get(f"Abilities/{aid}_Description", text_dict.get(f"Abilities/{aid}_CurrentLevelDescription", ""))
    if not ab_desc:
        # 搜索所有包含 aid 的 term
        found_terms = [t for t in text_dict if aid in t]
    else:
        found_terms = []

    print(f"\n==========================================")
    print(f"[{rid}] {r.get('name')}")
    print(f"  abilityId: {aid}")
    print(f"  Ability Name: {ab_name}")
    print(f"  Ability Desc: {ab_desc}")
    if found_terms:
        print(f"  Related terms for {aid}: {found_terms}")
        for ft in found_terms:
            print(f"    {ft} -> {text_dict[ft]}")
    print(f"  allowedUnits ({len(allowed_units)}): {allowed_units}")
    print(f"  allowedFactions: {allowed_factions}")
