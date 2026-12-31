"""Build shared GameConfig datasets and publish consumer indexes."""

import argparse
import contextlib
import fcntl
import json
import shutil
import tempfile
from pathlib import Path

from game_data.domains import extract_domains
from game_data.source import read_config, read_language, read_schedule
from game_data.sprites import publish_sprites
from game_data.views import VIEW_DEPENDENCIES, build_views, index_crusade_relic_seasons, relic_sources

ROOT = Path(__file__).resolve().parent.parent


def write_json(path, value):
    with path.open("w", encoding="utf-8") as target:
        json.dump(value, target, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        target.write("\n")


def build_snapshot(path, domains, views, metadata, sprite_source, export_source):
    for folder, datasets in (("domains", domains), ("views", views)):
        destination = path / folder
        destination.mkdir()
        for name, dataset in datasets.items():
            write_json(destination / f"{name}.json", dataset)
    write_json(path / "index.json", {
        "schemaVersion": 1,
        "icons": publish_sprites(sprite_source, path / "sprites", domains, export_source),
        "source": metadata,
        "domains": {name: f"domains/{name}.json" for name in domains},
        "views": {
            name: {"path": f"views/{name}.json", "domains": VIEW_DEPENDENCIES[name]}
            for name in views
        },
    })


def publish(stages):
    previous = []
    installed = []
    try:
        for stage, target in stages:
            backup = stage.parent / "previous"
            if target.exists():
                target.rename(backup)
                previous.append((backup, target))
            stage.rename(target)
            installed.append((target, stage))
    except OSError:
        for target, stage in reversed(installed):
            target.rename(stage)
        for backup, target in reversed(previous):
            backup.rename(target)
        raise


def refresh(config_path, languages, output, web_data, schedule_path=None, sprite_source=ROOT / "resource/Sprite"):
    config, metadata = read_config(config_path)
    catalogs = {}
    for path in languages:
        for code, catalog in read_language(path).items():
            if code in catalogs:
                raise ValueError(f"{path}: duplicate locale {code}")
            catalogs[code] = catalog
    metadata.update(configFile=config_path.name, languageFiles=[path.name for path in languages])
    domains = extract_domains(config, catalogs)
    index_crusade_relic_seasons(domains["shop"], domains["equipment"]["items"])
    domains["equipment"]["relicSources"] = relic_sources(domains)
    schedule = read_schedule(schedule_path) if schedule_path else {}
    if schedule_path:
        metadata["scheduleFile"] = schedule_path.name
    views = build_views(domains, schedule)

    with contextlib.ExitStack() as stack:
        parents = sorted({output.resolve(), web_data.resolve()})
        for parent in parents:
            parent.mkdir(parents=True, exist_ok=True)
            lock = stack.enter_context((parent / ".refresh.lock").open("a"))
            fcntl.flock(lock, fcntl.LOCK_EX)
        stages = []
        for parent in parents:
            work = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix=".refresh-", dir=parent)))
            stage = work / "generated"
            stage.mkdir()
            stages.append((stage, parent / "generated"))
        build_snapshot(stages[0][0], domains, views, metadata, sprite_source, output / "tacticusdb-icons")
        for stage, _ in stages[1:]:
            shutil.copytree(stages[0][0], stage, dirs_exist_ok=True)
        publish(stages)
    return views


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "resource/TextAsset/GameConfig.json")
    parser.add_argument("--language", type=Path, action="append", dest="languages")
    parser.add_argument("--output", type=Path, default=ROOT / "output")
    parser.add_argument("--web-data", type=Path, default=ROOT / "consumers/web/data")
    parser.add_argument("--sprites", type=Path, default=ROOT / "resource/Sprite")
    parser.add_argument("--schedule", type=Path, help="optional event date ranges keyed by eventName")
    args = parser.parse_args()
    languages = args.languages or [
        ROOT / f"resource/MonoBehaviour/I2Languages_{code}.json" for code in ("zh-CN", "en")
    ]
    try:
        views = refresh(args.config, languages, args.output, args.web_data, args.schedule, args.sprites)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Refresh failed: {error}\n")
    print("Published " + ", ".join(f"{name} ({len(rows)})" for name, rows in views.items()))


if __name__ == "__main__":
    main()
