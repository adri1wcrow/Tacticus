import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "resource", "TextAsset", "GameConfig.json")

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    cfg = json.load(f).get("clientGameConfig", {})

quests_pool = cfg.get("quests", {}).get("groups", {}).get("hero", {}).get("quests", [])
indices = [409, 454, 644, 659, 829, 839, 854]

for idx in indices:
    q = quests_pool[idx]
    print(f"--- Index {idx} ---")
    for k, v in q.items():
        print(f"  {k}: {v}")
