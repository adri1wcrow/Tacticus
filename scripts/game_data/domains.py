"""Extract shared datasets from explicit paths under clientGameConfig."""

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
    return datasets
