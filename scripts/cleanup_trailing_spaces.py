import os

files_to_check = [
    "tacticus-lib/relic.html",
    "tacticus-lib/json/relics_manifest.js",
    "scripts/update_relics_full_data.py",
    "scripts/cleanup_trailing_spaces.py",
    "scripts/inspect_ability_variables.py",
    "scripts/inspect_all_ability_descs.py",
    "scripts/inspect_relic_mechanics.py",
    "scripts/inspect_abilities.py",
    "scripts/check_placeholders.py",
    "scripts/check_allowed_units_count.py",
    "scripts/test_relic_effects_and_heroes.py"
]

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

for rel_path in files_to_check:
    full_path = os.path.join(base_dir, rel_path)
    if not os.path.exists(full_path):
        continue
    with open(full_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    modified = False
    cleaned_lines = []
    for line in lines:
        stripped = line.rstrip("\r\n")
        rstripped = stripped.rstrip(" \t")
        if stripped != rstripped:
            modified = True
        cleaned_lines.append(rstripped + "\n")

    if modified:
        print(f"Cleaned trailing spaces in {rel_path}")
        with open(full_path, "w", encoding="utf-8") as f:
            f.writelines(cleaned_lines)
    else:
        print(f"Clean: {rel_path}")
