import json
import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "resource", "TextAsset", "GameConfig.json")

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    cfg = json.load(f).get("clientGameConfig", {})

abilities = cfg.get("units", {}).get("abilities", {})
items = cfg.get("items", {})

relic_items = {k: v for k, v in items.items() if v.get("isRelic")}

for rid, r in list(relic_items.items())[:5]:
    aid = r.get("abilityId")
    ab = abilities.get(aid, {})
    print(f"--- {aid} ---")
    print(f"  keys: {list(ab.keys())}")
    print(f"  variables: {ab.get('variables')}")
