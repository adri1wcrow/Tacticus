import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "resource", "TextAsset", "GameConfig.json")

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    cfg = json.load(f).get("clientGameConfig", {})

items = cfg.get("items", {})
relic_ids = set([k for k, v in items.items() if v.get("isRelic")])
merchants = cfg.get("shop", {}).get("merchants", {})

for m_id, m_cfg in merchants.items():
    found = []
    prods = m_cfg.get("products", [])
    for row_idx, row in enumerate(prods):
        if isinstance(row, list):
            for col_idx, item in enumerate(row):
                if isinstance(item, dict):
                    rew = item.get("reward", "")
                    if rew in relic_ids:
                        found.append((row_idx, col_idx, rew, item.get("cost")))
        elif isinstance(row, dict):
            rew = row.get("reward", "")
            if rew in relic_ids:
                found.append((row_idx, 0, rew, row.get("cost")))
    if found:
        print(f"Merchant: {m_id} (found {len(found)} relic references)")
        for r_idx, c_idx, rew, cost in found:
            print(f"  Row {r_idx}, Col {c_idx}: {rew} -> Cost: {cost}")
