"""Extract shared datasets from explicit paths under clientGameConfig."""

from collections import defaultdict

from .source import resolve

# Keep source field names, IDs, ordering and nulls in these shared modules.
DOMAIN_PATHS = {
    "units": ("lineup factions npc summons abilities damageProfiles "
              "heroProgressionSteps heroProgressionStepsMoW heroProgressionStepsPerUnit "
              "xpLevels upgradeSlots abilityPowerCurve"),
    "equipment": "items upgrades resourceCrafting.recipes",
    "battles": "battles.campaigns battles.battleSets",
    "loot": "loot.dropTables loot.dropTableRewardViews loot.chests loot.tieredProgressRewards",
    "quests": "quests.groups",
    "shop": ("shop.merchants shop.products shop.realMoneyProducts shop.segments "
             "shop.shopSectionConfigs shop.offers filters"),
    "events": "liveEvents.idunLiveEventConfigs",
}

ARRAYS = {
    "units.heroProgressionSteps", "units.heroProgressionStepsMoW", "units.xpLevels",
    "shop.segments", "shop.shopSectionConfigs", "shop.offers", "resourceCrafting.recipes",
    "liveEvents.idunLiveEventConfigs",
}


def materials_by_faction(lineup, upgrades):
    materials = defaultdict(set)
    for hero in lineup.values():
        faction = hero.get("FactionId")
        if not faction:
            continue
        used = materials[faction]
        pending = [item_id for rank in hero.get("upgrades") or [] for item_id in rank or []]
        while pending:
            item_id = pending.pop()
            if item_id in used or item_id not in upgrades:
                continue
            used.add(item_id)
            pending.extend(ingredient["id"] for ingredient in upgrades[item_id].get("crafting") or [])
    return {faction: sorted(item_ids) for faction, item_ids in materials.items()}


def extract_domains(config, catalogs):
    datasets = {"localization": catalogs}
    for domain, fields in DOMAIN_PATHS.items():
        paths = fields.split()
        if domain == "units":
            paths = [f"units.{field}" for field in paths]
        datasets[domain] = {
            path.rsplit(".", 1)[-1]: resolve(config, path, list if path in ARRAYS else dict)
            for path in paths
        }
    datasets["units"]["unitEffectVariables"] = config.get("globalValues", {}).get("unitEffectVariables", {})
    equipment = datasets["equipment"]
    equipment["materialsByFaction"] = materials_by_faction(datasets["units"]["lineup"], equipment["upgrades"])
    return datasets
