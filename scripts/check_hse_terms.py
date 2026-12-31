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

# Look at liveEvents[1546]
evt = cfg.get("liveEvents", {}).get("idunLiveEventConfigs", [])[1546]
print("Keys of liveEvents[1546]:", list(evt.keys()))
for k in evt:
    if k != "campaigns":
        print(f"  {k}: {evt[k]}")
    else:
        print(f"  campaigns count: {len(evt['campaigns'])}")
        for i, c in enumerate(evt['campaigns']):
            print(f"    Campaign {i} keys:", list(c.keys()))
            print(f"    Campaign {i} non-battle:", {k: c[k] for k in c if k != 'extremisBattles' and k != 'battles'})

# Search for hse terms in lang_data
hse_names = ["warp_surge", "for_the_dark_gods", "for_the_emperor", "space_wolves", "adeptus_mechanicus", "dark_angels"]
print("\nSearching terms matching HSE names:")
for t in lang_data.get("mSource", {}).get("mTerms", []):
    term = t.get("Term", "")
    for h in hse_names:
        if h in term.lower():
            langs = t.get("Languages", [])
            print(f"  {term} -> {langs[0] if langs else ''}")
            break
