from copy import deepcopy
import json
import unittest

import source_inventory as a


class TestSourceInventory(unittest.TestCase):
    def test_approved_read_only_sources(self):
        r = a.inspect_snapshot()
        self.assertEqual((r["owned_reservations"], r["authored_terrain"], r["opening_doors"]), (78, 7, 12))
        self.assertEqual(r["castle_reference_id"], 4040)
        self.assertFalse(r["can_install"])
        self.assertEqual(r["native_campaign_acceptance_added"], 0)

    def mutate_json(self, name, changes, marker):
        value = json.loads((a.ROOT / name).read_bytes())
        changes(value)
        def read(key):
            return json.dumps(value).encode() if key == name else (a.ROOT / key).read_bytes()
        with self.assertRaisesRegex(ValueError, marker):
            a.inspect_snapshot(read)

    def test_does_not_promote_castle(self):
        self.mutate_json(a.CANDIDATE, lambda x: x["maps"][40].update(source="authored_opening"), "source pin")

    def test_does_not_accept_legacy_synthetic_champion_substitution(self):
        self.mutate_json(a.POSTGAME, lambda x: x["league_rematch"].update(champion_key="CHAMPION_OTHER_REGION"),
                         "source pin")

    def test_registry_rejects_cross_owner_alias(self):
        def change(x):
            other = next(v for v in x["maps"].values() if v["owner"] != "unova")
            other["id"] = 4002
        self.mutate_json(a.REGISTRY, change, "colliding")

    def test_registry_refuses_castle_state_promotion(self):
        self.mutate_json(a.REGISTRY, lambda x: x["maps"]["unova:bw:ns_castle"].update(state="active"),
                         "owner or state")

    def test_repeated_id_cannot_hide_in_json(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON"):
            a.source_json(b'{"maps": {}, "maps": {"later": 1}}')
