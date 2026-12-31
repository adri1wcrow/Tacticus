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

# Check live events
live_events = cfg.get("liveEvents", {}).get("idunLiveEventConfigs", [])
for idx, evt in enumerate(live_events):
    camps = evt.get("campaigns", [])
    if camps:
        print(f"LiveEvent[{idx}]: id={evt.get('id')}, name={evt.get('name')}, type={evt.get('type')}, campaigns_count={len(camps)}")
        for c_idx, c in enumerate(camps):
            c_name = c.get("name", "")
            ext = c.get("extremisBattles", [])
            print(f"  Campaign {c_idx}: name={c_name}, extremis_count={len(ext)}")
            # check goldMedal rewards
            for b_idx, b in enumerate(ext):
                gm = b.get("loot", {}).get("goldMedal")
                if gm and gm.startswith("R_"):
                    print(f"    Battle {b.get('battleIndex', b_idx+1)}: goldMedal = {gm}")

# Check HSE tieredProgressRewards keys
print("\n--- HSE tieredProgressRewards keys ---")
for k in cfg.get("loot", {}).get("tieredProgressRewards", {}):
    if any(k.startswith(p) for p in ["hse_", "faction_boost"]):
        # find in text_dict
        name_zh = text_dict.get(f"UI/{k}", text_dict.get(k, text_dict.get(f"SeasonalEvents/{k}", "")))
        print(f"{k} -> {name_zh}")
