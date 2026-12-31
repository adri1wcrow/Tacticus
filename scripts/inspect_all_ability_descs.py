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
        # remove unity rich text tags
        cleaned = re.sub(r"<[^>]+>", "", langs[0]).strip()
        text_dict[term] = cleaned

items = cfg.get("items", {})
abilities = cfg.get("units", {}).get("abilities", {})
heroes = cfg.get("units", {}).get("lineup", {})

def clean_text(s):
    if not s:
        return ""
    cleaned = re.sub(r"<[^>]+>", "", s)
    if "[i2p_One]" in cleaned and "[i2p_Plural]" in cleaned:
        cleaned = cleaned.split("[i2p_One]")[0].replace("[i2p_Plural]", "")
    return cleaned.strip()

for rid, r in sorted(items.items()):
    if not r.get("isRelic"):
        continue
    aid = r.get("abilityId")
    ab = abilities.get(aid, {})
    ab_desc = text_dict.get(f"Abilities/{aid}_Description", "")
    variables = ab.get("variables", {})
    constants = ab.get("constants", {})

    print(f"\n[{rid}] aid={aid}")
    print(f"  constants: {constants}")
    print(f"  variables keys: {list(variables.keys())}")
    for vk, vv in variables.items():
        print(f"    {vk}: lvl1={vv[0]}, lvl_max={vv[-1]}")
    print(f"  raw desc: {ab_desc}")
