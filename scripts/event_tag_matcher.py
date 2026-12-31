"""
Module for matching Home Screen Events (HSE) with Campaign Events (CE)
and Machines of War (MoW) Incursions based on tags.
"""

import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "data", "event_tags_matrix.json")


class EventTagMatcher:
    """Matches HSE with CE and MoW based on target tags and scoring support."""

    def __init__(self, data_path=None):
        self.data_path = data_path or DATA_PATH
        with open(self.data_path, "r", encoding="utf-8") as f:
            self.data = json.load(f)

        self.hse_map = {h["id"]: h for h in self.data["home_screen_events"]}
        self.ce_list = self.data["campaign_events"]
        self.mow_list = self.data["machines_of_war_incursions"]

    def match(self, hse_id):
        """
        Given an HSE id, returns matching CEs and MoWs.
        Filters strictly by whether the mode is supported for scoring.
        """
        hse = self.hse_map.get(hse_id)
        if not hse:
            return None

        target_tags = set(hse.get("target_tags", []))
        supports_ce = hse.get("supports_ce", False)
        supports_mow = hse.get("supports_mow", False)

        matched_ces = []
        if supports_ce:
            for ce in self.ce_list:
                enemy_tags = set(ce.get("enemy_tags", []))
                drop_tags = set(ce.get("drop_tags", []))
                overlap = (target_tags & enemy_tags) | (target_tags & drop_tags)
                if overlap:
                    matched_ces.append({
                        "id": ce["id"],
                        "name_cn": ce["name_cn"],
                        "name_en": ce["name_en"],
                        "matched_tags": list(overlap),
                        "enemy_tags": ce.get("enemy_tags", []),
                        "player_units": ce.get("player_units", []),
                    })

        matched_mows = []
        if supports_mow:
            for mow in self.mow_list:
                enemy_tags = set(mow.get("enemy_tags", []))
                overlap = target_tags & enemy_tags
                if overlap:
                    matched_mows.append({
                        "unit_id": mow["unit_id"],
                        "name_cn": mow["name_cn"],
                        "name_en": mow["name_en"],
                        "matched_tags": list(overlap),
                        "enemy_tags": mow.get("enemy_tags", []),
                        "player_allowed_alliances": mow.get("player_allowed_alliances", []),
                    })

        return {
            "hse_id": hse_id,
            "hse_name_cn": hse.get("name_cn"),
            "target_tags": list(target_tags),
            "supports_ce": supports_ce,
            "supports_mow": supports_mow,
            "recommended_ce": matched_ces,
            "recommended_mow": matched_mows,
        }

    def match_all(self):
        """Run match for all HSEs."""
        results = {}
        for hse_id in self.hse_map.keys():
            results[hse_id] = self.match(hse_id)
        return results


if __name__ == "__main__":
    matcher = EventTagMatcher()
    for hid in ["machine_hunt", "training_rush", "kill_tyranids", "warp_surge", "squig_smash", "arsenal_of_war"]:
        res = matcher.match(hid)
        print("=" * 60)
        print(f"HSE: {res['hse_name_cn']} [{res['hse_id']}] (Tags: {res['target_tags']})")
        print(f"  Supports CE: {res['supports_ce']}, Supports MoW: {res['supports_mow']}")
        print(f"  Recommended CE: {[c['id'] + ':' + c['name_cn'] + '(' + ','.join(c['matched_tags']) + ')' for c in res['recommended_ce']]}")
        print(f"  Recommended MoW: {[m['unit_id'] + ':' + m['name_cn'] + '(' + ','.join(m['matched_tags']) + ')' for m in res['recommended_mow']]}")
