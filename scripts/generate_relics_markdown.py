import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST_PATH = os.path.join(BASE_DIR, "output", "relics_detailed_manifest.json")

with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
    relics = json.load(f)

type_labels = {
    "I_Crit": "暴击装备 (Crit)",
    "I_Booster_Crit": "暴击增幅器 (Crit Booster)",
    "I_Block": "格挡装备 (Block)",
    "I_Booster_Block": "格挡增幅器 (Block Booster)",
    "I_Defensive": "防御装备 (Defensive)"
}

md_lines = []
md_lines.append("# 《战锤40K：战术》（Tacticus）全圣物（Relic）图鉴与获取方式汇总表\n")
md_lines.append("> 数据来源：遍历底层游戏配置文件 `resource/TextAsset/GameConfig.json` 及中文语言包。\n")
md_lines.append("## 一、全圣物总览表 (共 32 件)\n")
md_lines.append("| 序号 | 圣物名称 | 英文/代码 ID | 装备类型 | 适用阵营/角色 | 满级属性 (Lv 11) | 核心获取渠道概览 |")
md_lines.append("| :---: | :--- | :--- | :--- | :--- | :--- | :--- |")

for idx, (rid, r) in enumerate(sorted(relics.items(), key=lambda x: (x[1]["item_type"], x[0]))):
    t_name = type_labels.get(r["item_type"], r["item_type"])
    f_str = ", ".join(r["faction_names"]) if r["faction_names"] else "全阵营通用"

    # stats
    stats_list = []
    for sk, sv in r.get("lvl11", {}).items():
        if "Chance" in sk:
            stats_list.append(f"{sv}% 概率")
        elif "Ratio" in sk or "Multiplier" in sk:
            stats_list.append(f"+{sv}% 倍率")
        elif "Damage" in sk or "Crit" in sk or "Block" in sk or "Armor" in sk or "Health" in sk:
            stats_list.append(f"{sk}: {sv}")
        else:
            stats_list.append(f"{sk}: {sv}")
    stats_str = "<br>".join(stats_list) if stats_list else "特技加成"

    src_summaries = []
    for s in r["sources"]:
        src_summaries.append(f"• **{s['channel']}**: {s['source_name']} ({s['cost']})")
    src_str = "<br>".join(src_summaries) if src_summaries else "暂无记录"

    md_lines.append(f"| {idx+1} | **{r['name']}** | `{rid}` | {t_name} | {f_str} | {stats_str} | {src_str} |")

md_lines.append("\n---\n")
md_lines.append("## 二、按获取系统深度分类与解析\n")

# 分类解析
channels = [
    ("神话晋升任务 (Mythic Quests)", ["神话晋升任务"]),
    ("专属限时战役·极限难度首通 (Campaign Events - Extremis)", ["限时战役·极限关卡首通"]),
    ("主界面限时活动里程碑 (Home Screen Events, HSE)", ["主界面限时活动 (HSE)"]),
    ("远征商店 (Crusade Shop)", ["远征商店 (Crusade Shop)"]),
    ("流浪商人 / 老兵商店 (Rogue Trader / Elder Shop)", ["流浪商人 (老兵商店)"]),
    ("限定活动商店与直购礼包 (Event Shop & Real Money)", ["限时庆典商店", "直购/赛季日历礼包"]),
]

for ch_title, ch_keys in channels:
    md_lines.append(f"### {ch_title}\n")
    matched = []
    for rid, r in relics.items():
        for s in r["sources"]:
            if s["channel"] in ch_keys:
                matched.append((r, s))
    if not matched:
        md_lines.append("*(暂无对应条目)*\n")
        continue

    md_lines.append("| 圣物名称 | 圣物 ID | 获取来源与位置 | 消耗/达成条件 | 附注说明 |")
    md_lines.append("| :--- | :--- | :--- | :--- | :--- |")
    for r, s in matched:
        md_lines.append(f"| **{r['name']}** | `{r['id']}` | {s['source_name']} | {s['cost']} | {s['note']} |")
    md_lines.append("\n")

out_md = os.path.join(BASE_DIR, "output", "relics_sources.md")
with open(out_md, "w", encoding="utf-8") as f:
    f.write("\n".join(md_lines))

print(f"Exported Markdown to {out_md}")
