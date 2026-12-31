"""Read exported GameConfig and index localization terms."""

import json
from datetime import date
from pathlib import Path


def require(value, expected, path):
    if not isinstance(value, expected):
        raise ValueError(f"{path}: expected {expected.__name__}, got {type(value).__name__}")
    return value


def read_json(path):
    with Path(path).open(encoding="utf-8-sig") as source:
        return require(json.load(source), dict, str(path))


def read_config(path):
    source = read_json(path)
    config = require(source.get("clientGameConfig"), dict, "clientGameConfig")
    metadata = {key: source[key] for key in source if key in (
        "clientGameConfigVersion", "fullConfig", "fullConfigHash",
    )}
    return config, metadata


def read_language(path):
    source = require(read_json(path).get("mSource"), dict, f"{path}: mSource")
    languages = require(source.get("mLanguages"), list, f"{path}: mLanguages")
    rows = require(source.get("mTerms"), list, f"{path}: mTerms")
    catalogs = {language["Code"]: {} for language in languages}
    for row in rows:
        for language, text in zip(languages, row["Languages"]):
            if text:
                catalogs[language["Code"]][row["Term"]] = text
    return catalogs


def resolve(config, path, expected):
    value = config
    for key in path.split("."):
        value = require(value, dict, path).get(key)
    return require(value, expected, path)

def read_schedule(path):
    schedule = read_json(path)
    for event_id, raw in schedule.items():
        record = require(raw, dict, event_id)
        start, end = (
            date.fromisoformat(require(record.get(key), str, f"{event_id}.{key}"))
            for key in ("start", "end")
        )
        if end < start:
            raise ValueError(f"{event_id}: end date precedes start date")
    return schedule
