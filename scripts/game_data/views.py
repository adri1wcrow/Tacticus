"""Organize domain records for consumers without calculating display stats."""

import re
from collections import defaultdict

VIEW_DEPENDENCIES = {
    "heroes": ["units", "equipment", "localization"],
    "relics": ["units", "equipment", "quests", "shop", "loot", "events", "localization"],
    "materials": ["equipment", "battles", "loot", "events", "localization"],
    "shops": ["shop", "loot", "localization"],
    "lre": ["events", "battles", "units", "loot", "localization"],
    "adventures": ["events", "battles", "units", "localization"],
    "hre": ["events", "units", "quests", "shop", "loot", "localization"],
}

CHANCE_REWARD = re.compile(r"([^%]+)%(\d+)/(\d+)")


def battle_rewards(loot):
    for channel, values in loot.items():
        for value in values if isinstance(values, list) else [values]:
            if not isinstance(value, str):
                continue
            chance = CHANCE_REWARD.fullmatch(value) if channel == "chanceOf" else None
            reward = {"rewardId": value.split(":", 1)[0], "channel": channel, "raw": value}
            if chance:
                reward["rewardId"], numerator, denominator = chance.groups()
                if 0 <= int(numerator) <= int(denominator) and int(denominator):
                    reward["chance"] = {"numerator": int(numerator), "denominator": int(denominator)}
            yield reward


def material_sources(domains):
    by_material = defaultdict(list)
    upgrades = domains["equipment"]["upgrades"]

    def add(loot, **source):
        for reward in battle_rewards(loot or {}):
            if reward["rewardId"] in upgrades:
                by_material[reward["rewardId"]].append({**source, **reward})

    for kind, campaigns in domains["battles"]["campaigns"].items():
        for campaign in campaigns:
            for battle in campaign["battles"]:
                add(
                    battle.get("loot"), campaignType=kind, campaignId=campaign["id"],
                    battleId=battle.get("battleId"), stamina=battle.get("staminaCost"),
                )
    for event in domains["events"]["idunLiveEventConfigs"]:
        if event["eventType"] != "campaignEvent":
            continue
        for campaign in event.get("campaigns", []):
            for field in ("standardBattles", "extremisBattles"):
                for battle in campaign.get(field, []):
                    add(
                        battle.get("loot"), eventId=event["eventName"],
                        campaignType=field, campaignId=campaign.get("eventCampaignId"),
                        battleId=battle.get("campaignBattleId"),
                    )
    return dict(by_material)


def build_views(domains):
    units = domains["units"]
    events = domains["events"]["idunLiveEventConfigs"]
    return {
        "heroes": [
            {
                "id": hero_id,
                "factionId": hero.get("FactionId"),
                "allianceId": hero.get("GrandAllianceId"),
                "traits": hero.get("traits") or [],
                "attackModes": sorted({
                    "ranged" if weapon.get("Range", 1) > 1 else "melee"
                    for weapon in hero.get("weapons") or []
                }),
            }
            for hero_id, hero in units["lineup"].items()
        ],
        "relics": [
            item_id for item_id, item in domains["equipment"]["items"].items()
            if item.get("isRelic")
        ],
        "materials": material_sources(domains),
        "shops": list(domains["shop"]["merchants"]),
        **{
            view: [
                {"index": index, "id": event["eventName"]}
                for index, event in enumerate(events) if event["eventType"] == event_type
            ]
            for view, event_type in (
                ("lre", "legendaryHeroEvent"),
                ("adventures", "linearHeroEvent"),
                ("hre", "heroReleaseEvent"),
            )
        },
    }
