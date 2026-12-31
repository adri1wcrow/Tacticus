import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON_PATH = os.path.join(BASE_DIR, "output", "relics_detailed_manifest.json")
JS_PATH = os.path.join(BASE_DIR, "tacticus-lib", "json", "relics_manifest.js")

with open(JSON_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

with open(JS_PATH, "w", encoding="utf-8") as f:
    f.write("window.RELICS_MANIFEST = ")
    json.dump(data, f, ensure_ascii=False, indent=2)
    f.write(";\n")

print(f"Generated {JS_PATH}")
