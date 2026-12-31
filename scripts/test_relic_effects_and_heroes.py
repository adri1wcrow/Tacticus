import json
import os
import re

import sys

# 设置控制台输出编码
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
    ab_name = trans(f"{aid}_Name")
    raw_desc = text_dict.get(f"Abilities/{aid}_Description", "")
    if not raw_desc:
        raw_desc = text_dict.get(f"Abilities/{aid}_CurrentLevelDescription", "")

    desc_cleaned = clean_html(raw_desc)

    # 变量与常量
    constants = ab.get("constants", {})
    variables = ab.get("variables", {})

    # 替换变量为区间：如 "145~215"
    desc_formatted = desc_cleaned
    for ck, cv in constants.items():
        desc_formatted = desc_formatted.replace(f"{{[{ck}]}}", str(cv))

    for vk, vv in variables.items():
        if isinstance(vv, list) and len(vv) > 0:
            val_str = f"{vv[0]}~{vv[-1]}" if vv[0] != vv[-1] else str(vv[0])
            desc_formatted = desc_formatted.replace(f"{{[{vk}]}}", val_str)

    # 英雄信息
    allowed_units = r.get("allowedUnits", [])
    hero_list = []
    for hid in allowed_units:
        h_data = heroes.get(hid, {})
        h_name = trans(f"{hid}_ShortName")
        h_title = trans(f"{hid}_Title")
        fac_id = h_data.get("FactionId", "")
        fac_name = trans(f"Faction_{fac_id}")
        hero_list.append(f"{h_name}（{h_title} / {fac_name}）")

    print(f"\n==================================================")
    print(f"圣物: {trans(f'Items/{rid}_name')} ({rid})")
    print(f"特殊技能: 【{ab_name}】")
    print(f"特殊效果: {desc_formatted}")
    print(f"适配英雄 ({len(allowed_units)} 位):")
    for h in hero_list:
        print(f"  • {h}")
    if not hero_list:
        print("  • (全阵营/无英雄限定)")
