"""Resolve exported sprite names against normalized GameConfig IDs."""

import re
import shutil

PORTRAIT_ALIASES = {
    "astraPrimarisPsy": "astra_psyker",
    "custoVexilusPraetor": "custo_vexilus",
    "eldarMauganRa": "aelda_maugan",
    "ultraEliminatorSgt": "ultra_eliminator",
    "ultraInceptorSgt": "ultra_inceptor",
    "spaceBlackmane": "space_ragnar",
    "thousInfernalMaster": "thous_infernal",
}


def publish_sprites(source, destination, domains, export_source):
    files = {file.stem.lower(): file for file in source.glob("*.png") if file.is_file()}
    icons = {"heroes": {}, "abilities": {}, "materials": {}, "relics": {}}

    def add(category, key, *stems):
        for stem in stems:
            if file := files.get(stem.lower()):
                destination.mkdir(exist_ok=True)
                target = destination / file.name
                if not target.exists():
                    shutil.copyfile(file, target)
                icons[category][key] = file.name
                return

    def add_export(category, key, file):
        if not file.is_file():
            return
        destination.mkdir(exist_ok=True)
        shutil.copyfile(file, destination / file.name)
        icons[category][key] = file.name

    for hero_id in domains["units"]["lineup"]:
        name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", hero_id).lower()
        prefix, _, suffix = name.partition("_")
        prefix = {"eldar": "aelda", "orks": "orkss", "tau": "tauta"}.get(prefix, prefix)
        aliases = [PORTRAIT_ALIASES.get(hero_id, name), name, f"{prefix}_{suffix}",
                   f"{prefix}_{suffix.replace('_', '')}"]
        add("heroes", hero_id, *(f"ui_image_{style}_{alias}_01"
            for style in ("RoundPortrait", "portrait") for alias in aliases))

    for ability_id in domains["units"]["abilities"]:
        add("abilities", ability_id, f"ui_icon_ability_{ability_id}", f"ui_icon_ability2_{ability_id}")
        if ability_id not in icons["abilities"]:
            add_export("abilities", ability_id, export_source / "abilities" / f"{ability_id}.png")
    for upgrade_id in domains["equipment"]["upgrades"]:
        for size in (192, 96, 48):
            file = export_source / "upgrades" / f"{upgrade_id}-{size}.webp"
            if file.is_file():
                add_export("materials", upgrade_id, file)
                break
        else:
            add("materials", upgrade_id, f"ui_icon_upgrade_{upgrade_id}")
    for item_id, item in domains["equipment"]["items"].items():
        if item.get("isRelic"):
            item_type = item["itemType"].removeprefix("I_")
            add("relics", item_id, f"ui_icon_item_{item_id}")
            if item_id not in icons["relics"]:
                add_export("relics", item_id, export_source / "items" / f"{item_id}.png")
            if item_id not in icons["relics"]:
                add("relics", item_id, f"ui_icon_itemtype_{item_type}")
    return icons
