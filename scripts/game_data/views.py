"""Organize domain records for consumers without calculating display stats."""

import re
from collections import defaultdict

VIEW_DEPENDENCIES = {
    "heroes": ["units", "equipment", "localization"],
    "relics": ["units", "equipment", "quests", "shop", "loot", "events", "localization"],
    "materials": ["equipment", "battles", "loot", "events", "localization"],
    "shops": ["shop", "loot", "localization"],
    "lre": ["events", "units", "localization"],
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


def index_crusade_relic_seasons(shop, items):
    merchant = shop["merchants"].get("crusadeShop")
    if not merchant:
        return
    seasons = []
    for slot in merchant.get("products") or []:
        for product in slot if isinstance(slot, list) else [slot]:
            reward_id = (product.get("reward") or "").split(":", 1)[0]
            lock = (product.get("conditions") or {}).get("lockId") or ""
            match = re.fullmatch(r"lock_crusade_shop_slot[0-9]+_relic_season([0-9]+)", lock)
            if match and items.get(reward_id, {}).get("isRelic"):
                season = int(match[1])
                product["relicSeason"] = season
                seasons.append(season)
    if seasons:
        merchant["latestRelicSeason"] = max(seasons)


def relic_sources(domains):
    sources = {
        item_id: [] for item_id, item in domains["equipment"]["items"].items()
        if item.get("isRelic")
    }

    def add(reward, **reference):
        if isinstance(reward, str):
            item_id = reward.split(":", 1)[0]
            if item_id in sources and reference not in sources[item_id]:
                sources[item_id].append(reference)

    for shop_id, shop in domains["shop"]["merchants"].items():
        for slot in shop.get("products") or []:
            for product in slot if isinstance(slot, list) else [slot]:
                season = product.get("relicSeason")
                if season is not None and season != shop.get("latestRelicSeason"):
                    continue
                add(product.get("reward"), kind="shop", id=shop_id,
                    **({"season": season} if season is not None else {}))
    for group in domains["quests"]["groups"].values():
        for quest in group.get("quests") or []:
            for reward in quest.get("rewards") or []:
                add(reward, kind="quest", id=quest["name"], locaKey=quest.get("locaKey"),
                    chainPosition=quest.get("positionInSuccessorQuests"),
                    chainLength=quest.get("totalLengthOfSuccessorQuestChain"))
    for table_id, tiers in domains["loot"]["tieredProgressRewards"].items():
        for tier in tiers:
            add(tier.get("chestRewardId"), kind="milestone", id=table_id, score=tier.get("scoreNeeded"))
    for event in domains["events"]["idunLiveEventConfigs"]:
        for campaign in event.get("campaigns") or []:
            for field in ("standardBattles", "extremisBattles"):
                for battle in campaign.get(field) or []:
                    for channel, reward in (battle.get("loot") or {}).items():
                        add(reward, kind="campaign", id=campaign.get("eventCampaignId"),
                            locaKey=campaign.get("subtitleLocaKey"),
                            battleId=battle.get("campaignBattleId"), difficulty=field, channel=channel)
    return sources


def material_sources(domains):
    by_material = defaultdict(list)
    upgrades = domains["equipment"]["upgrades"]
    tables = domains["loot"]["dropTables"]
    table_materials = {}

    def materials_in_table(table_id):
        if table_id not in table_materials:
            found, visited, pending = set(), set(), [table_id]
            while pending:
                current = pending.pop()
                if current in visited:
                    continue
                visited.add(current)
                for entry in tables[current].get("rewards") or []:
                    reward_id = entry.get("reward")
                    if reward_id in upgrades:
                        found.add(reward_id)
                    elif reward_id in tables:
                        pending.append(reward_id)
            table_materials[table_id] = sorted(found)
        return table_materials[table_id]

    def add(loot, **source):
        for reward in battle_rewards(loot or {}):
            if reward["rewardId"] in upgrades:
                by_material[reward["rewardId"]].append({**source, **reward})
            elif reward["rewardId"] in tables:
                table_id = reward["rewardId"]
                for material_id in materials_in_table(table_id):
                    by_material[material_id].append({
                        **source, "rewardId": material_id, "channel": "dropTable",
                        "battleRewardChannel": reward["channel"], "dropTableId": table_id,
                    })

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


def wave_enemies(army):
    groups = {}
    for token in army:
        if not token:
            continue
        unit_id, _, level = token.partition(":")
        key = (unit_id, int(level) if level.isdecimal() else None)
        groups[key] = groups.get(key, 0) + 1
    return [
        {"unitId": unit_id, "level": level, "count": count}
        for (unit_id, level), count in groups.items()
    ]


def lre_routes(event, battle_sets):
    routes = []
    for lane in event.get("lanes") or []:
        battles = battle_sets.get(lane["battleSetId"], [])
        objectives = {}
        for battle in battles:
            for objective in battle.get("objectives") or []:
                key = (objective["objectiveType"], objective.get("objectiveTarget"))
                scores = objectives.setdefault(key, set())
                if objective.get("score") is not None:
                    scores.add(objective["score"])

        stages = [
            {
                "number": battle.get("battleNr", index),
                "power": battle.get("power"),
                "waves": [
                    {
                        "round": wave.get("round"),
                        "enemies": wave_enemies(wave.get("army") or []),
                    }
                    for wave in battle.get("waves") or []
                ],
            }
            for index, battle in enumerate(battles, start=1)
        ]
        routes.append({
            "disallowedFactions": list(dict.fromkeys(
                faction for battle in battles for faction in battle.get("disallowedFactions") or []
            )),
            "allowedFactions": list(dict.fromkeys(
                faction for battle in battles for faction in battle.get("allowedFactions") or []
            )),
            "objectives": [
                {"objectiveType": kind, "objectiveTarget": target, "scores": sorted(scores)}
                for (kind, target), scores in objectives.items()
            ],
            "stages": stages,
        })
    return routes


def adventure_trait_restrictions(event, units, battle_sets):
    lineup = units["lineup"]
    restrictions = []
    for tier in event.get("tiers") or []:
        battles = tier.get("battles")
        if battles is None:
            battles = battle_sets.get(tier.get("battleSetId"), [])
        tier_restrictions = []
        for battle in battles:
            allowed = [set(scope["allowedFactions"]) for scope in (event, tier, battle)
                       if scope.get("allowedFactions") is not None]
            blocked_factions = {faction for scope in (event, tier, battle)
                                for faction in scope.get("disallowedFactions") or []}
            candidates = [
                (hero_id, traits) for hero_id, hero in lineup.items()
                if (faction := hero.get("FactionId")) not in blocked_factions
                and all(faction in factions for factions in allowed)
                and "MachineOfWar" not in (traits := hero.get("traits") or [])
            ]
            objectives = battle.get("objectives") or battle.get("Objectives") or []
            blocked = {}
            for objective in objectives:
                if (objective.get("objectiveType") or objective.get("ObjectiveType")) == "NotTrait":
                    trait = objective.get("objectiveTarget") or objective.get("ObjectiveTarget")
                    if trait:
                        blocked[trait] = [hero_id for hero_id, traits in candidates if trait in traits]
            tier_restrictions.append(blocked)
        restrictions.append(tier_restrictions)
    return restrictions


def hero_shard_sources(domains):
    """Index named offers in permanent shops, excluding random pools and seasonal offers."""
    sources = defaultdict(list)
    merchants = domains["shop"]["merchants"]
    for shop_id in ("guild", "guildWars", "crusadeShop", "elderShop"):
        for slot in merchants.get(shop_id, {}).get("products") or []:
            entries = slot if isinstance(slot, list) else [slot]
            for entry in entries:
                if shop_id == "elderShop" and not (entry.get("conditions") or {}).get(
                    "lockId", ""
                ).startswith("lock_elder_shop_leg_featured_"):
                    continue
                match = re.fullmatch(r"(shards|mythicShards)_(.+):(\d+)", entry.get("reward") or "")
                if not match:
                    continue
                kind, hero_id, amount = match.groups()
                source = {"shop": shop_id, "kind": kind, "amount": int(amount),
                          "rotation": len(entries) > 1}
                if source not in sources[hero_id]:
                    sources[hero_id].append(source)
    for event in domains["events"]["idunLiveEventConfigs"]:
        if event["eventType"] == "legendaryHeroEvent":
            hero_id = (event.get("unlockableHero") or {}).get("heroId") or event.get("trackingFeaturedHero")
            if hero_id:
                sources[hero_id].append({"event": event["eventName"]})
    return sources


def hre_quest_names(event, groups):
    ordinal = re.fullmatch(r"hero_release_event_([0-9]+)", event["eventName"])
    if not ordinal:
        return {}
    result = {}
    for ref in event.get("questGroups") or []:
        group = ref if isinstance(ref, str) else ref["groupName"]
        if not group.startswith("hre_"):
            continue
        names = [quest["name"] for quest in groups.get(group, {}).get("quests") or []]
        result[group] = [name for name in names if name.startswith(f"hre{ordinal[1]}_")
                         or not re.match(r"hre[0-9]+_", name)]
    return result


def build_views(domains, schedule=None):
    units = domains["units"]
    events = domains["events"]["idunLiveEventConfigs"]
    schedule = schedule or {}
    shard_sources = hero_shard_sources(domains)
    relics_by_hero = defaultdict(list)
    for item_id, item in domains["equipment"]["items"].items():
        if item.get("isRelic") and item.get("abilityId"):
            for hero_id in item.get("allowedUnits") or []:
                relics_by_hero[hero_id].append(item_id)
    return {
        "heroes": [
            {
                "id": hero_id,
                "factionId": hero.get("FactionId"),
                "allianceId": hero.get("GrandAllianceId"),
                "traits": [trait for trait in hero.get("traits") or [] if trait != "Hero"],
                "relicIds": relics_by_hero[hero_id],
                "shardSources": shard_sources[hero_id],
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
                {
                    "index": index, "id": event["eventName"], "schedule": schedule.get(event["eventName"]),
                    **({"routes": lre_routes(event, domains["battles"]["battleSets"])} if view == "lre" else {}),
                    **({"questNames": hre_quest_names(event, domains["quests"]["groups"])} if view == "hre" else {}),
                    **({"traitRestrictions": adventure_trait_restrictions(event, units, domains["battles"]["battleSets"])}
                       if view == "adventures" else {}),
                }
                for index, event in enumerate(events) if event["eventType"] == event_type
            ]
            for view, event_type in (
                ("lre", "legendaryHeroEvent"),
                ("adventures", "linearHeroEvent"),
                ("hre", "heroReleaseEvent"),
            )
        },
    }
