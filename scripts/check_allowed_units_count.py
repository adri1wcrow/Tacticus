import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "resource", "TextAsset", "GameConfig.json")

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    cfg = json.load(f).get("clientGameConfig", {})

items = cfg.get("items", {})

no_allowed_units = []
for rid, r in sorted(items.items()):
    if r.get("isRelic"):
        units = r.get("allowedUnits", [])
        print(f"[{rid}]: {len(units)} allowed units")
        if not units:
            no_allowed_units.append(rid)

print(f"Relics with no allowedUnits: {no_allowed_units}")
