"""Export public equipment, upgrade and ability icons from TacticusDB."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import re
import subprocess
from pathlib import Path

BASE_URL = "https://tacticusdb.com"
ITEM_ALIASES = {"R_Block_DaemonfleshPlate": "R_Block_DaemonFleshPlate"}
DEFAULT_OUTPUT = Path(__file__).resolve().parents[1] / "output/tacticusdb-icons"


def download(path):
    return subprocess.check_output([
        "curl", "--fail", "--silent", "--show-error", "--location",
        "--connect-timeout", "10", "--max-time", "30", BASE_URL + path,
    ])


def is_image(data, extension):
    if extension == "png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    return data.startswith(b"RIFF") and data[8:12] == b"WEBP"


def export_abilities(output, limit):
    generated = DEFAULT_OUTPUT.parent / "generated"
    units = json.loads((generated / "domains/units.json").read_text())["lineup"]
    equipment = json.loads((generated / "domains/equipment.json").read_text())["items"]
    ids = {ability for unit in units.values()
           for field in ("activeAbilities", "passiveAbilities", "mythicAbilities")
           for ability in unit.get(field) or []}
    ids.update(item["abilityId"] for item in equipment.values() if item.get("isRelic") and item.get("abilityId"))
    destination = output / "abilities"
    destination.mkdir(parents=True, exist_ok=True)

    def fetch(ability):
        target = destination / f"{ability}.png"
        if target.exists() and is_image(target.read_bytes(), "png"):
            return "present"
        try:
            data = download(f"/images/abilities/{ability}.png")
            if not is_image(data, "png"):
                raise ValueError("response is not PNG")
            target.write_bytes(data)
            return "exported"
        except (ValueError, subprocess.CalledProcessError) as error:
            print(f"{ability}: {error}", flush=True)
            return "failed"

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(fetch, sorted(id for id in ids if re.fullmatch(r"[A-Za-z0-9_-]+", id))[:limit]))
    print(f"abilities: {results.count('exported')} exported, {results.count('present')} already present, {results.count('failed')} failed")
    return results.count("failed")


def export(category, output, size, limit, relics_only=False):
    if category == "abilities":
        return export_abilities(output, limit)
    entries = json.loads(download(f"/api/data/{category}"))
    if not isinstance(entries, dict) or not entries:
        raise ValueError(f"{category}: API did not return a catalog")
    ids = [key for key, entry in entries.items()
           if re.fullmatch(r"[A-Za-z0-9_-]+", key)
           and (not relics_only or entry.get("isRelic"))]
    destination = output / category
    destination.mkdir(parents=True, exist_ok=True)
    saved = skipped = failed = 0
    for asset_id in ids[:limit]:
        if category == "items":
            extension = "png"
            source_id = ITEM_ALIASES.get(asset_id, asset_id)
            path = f"/images/items/item_{source_id}.png"
        else:
            extension = "webp"
            path = f"/images/generated/upgrade/{asset_id}-{size}.webp"
        filename = f"{asset_id}.png" if category == "items" else f"{asset_id}-{size}.webp"
        target = destination / filename
        if target.exists() and is_image(target.read_bytes(), extension):
            skipped += 1
            continue
        try:
            data = download(path)
            if not is_image(data, extension):
                raise ValueError(f"response is not {extension}")
        except (subprocess.CalledProcessError, ValueError) as error:
            print(f"{asset_id}: {error}")
            failed += 1
            continue
        target.write_bytes(data)
        saved += 1
    print(f"{category}: {saved} exported, {skipped} already present, {failed} failed")
    return failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--category", choices=("items", "upgrades", "abilities"), action="append")
    parser.add_argument("--size", type=int, choices=(48, 96, 192), default=192,
                        help="upgrade icon size in pixels")
    parser.add_argument("--limit", type=int, help="export the first N entries per category")
    parser.add_argument("--relics-only", action="store_true", help="export only relic icons")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if args.relics_only and any(category != "items" for category in (args.category or [])):
        parser.error("--relics-only is only available for items")
    categories = args.category or (("items",) if args.relics_only else ("items", "upgrades"))
    try:
        failed = sum(export(category, args.output, args.size, args.limit, args.relics_only)
                     for category in dict.fromkeys(categories))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Export failed: {error}\n")
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
