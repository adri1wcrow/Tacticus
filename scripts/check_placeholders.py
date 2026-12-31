import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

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
factions = cfg.get("units", {}).get("factions", {})

def clean_html(s):
    if not s:
        return ""
    cleaned = re.sub(r"<[^>]+>", "", s)
    if "[i2p_One]" in cleaned and "[i2p_Plural]" in cleaned:
        cleaned = cleaned.split("[i2p_One]")[0].replace("[i2p_Plural]", "")
    return cleaned.strip()

def trans(k):
    if not k:
        return ""
    if k in text_dict:
        return clean_html(text_dict[k])
    for pfx in ["Abilities/", "Units/", "UnitDetails/", "Items/", "Traits/", "Quests/"]:
        if pfx + k in text_dict:
            return clean_html(text_dict[pfx + k])
    return k

for rid, r in sorted(items.items()):
    if not r.get("isRelic"):
        continue
    aid = r.get("abilityId")
    ab = abilities.get(aid, {})
    raw_desc = text_dict.get(f"Abilities/{aid}_Description", "")
    if not raw_desc:
        raw_desc = text_dict.get(f"Abilities/{aid}_CurrentLevelDescription", "")

    desc_cleaned = clean_html(raw_desc)
    constants = ab.get("constants", {})
    variables = ab.get("variables", {})

    desc_formatted = desc_cleaned
    for ck, cv in constants.items():
        desc_formatted = desc_formatted.replace(f"{{[{ck}]}}", str(cv))

    for vk, vv in variables.items():
        if isinstance(vv, list) and len(vv) > 0:
            val_str = f"{vv[0]}~{vv[-1]}" if vv[0] != vv[-1] else str(vv[0])
            desc_formatted = desc_formatted.replace(f"{{[{vk}]}}", val_str)

    # 检查是否有未替换的占位符
    remaining = re.findall(r"\{\[[^\]]+\]\}", desc_formatted)
    if remaining:
        print(f"Warning [{rid}] {aid} remaining placeholders: {remaining}")
        print(f"  constants: {constants}")
        print(f"  variables: {list(variables.keys())}")
        print(f"  desc: {desc_formatted}")
