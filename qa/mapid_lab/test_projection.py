import unittest

import projection as p
import registry as r


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.r = r.empty()
        self.rev, self.other = "a"*40, "b"*40
        for key in ("kanto:rock_tunnel", "johto:preview", "johto:gate", "paldea:home"):
            r.reserve(self.r, key, "fixture:reservation")
            r.transition(self.r, key, "occupied", "fixture:verified")
        self.a = [(p.Source("legacy_kanto", self.rev, 604), "kanto:rock_tunnel"),
                  (p.Source("legacy_johto", self.other, 604), "johto:preview"),
                  (p.Source("legacy_johto", self.other, 550), "johto:gate")]
        self.plan = p.Projection(self.r, self.a)

    def ref(self, role, value):
        return self.plan.reference({"profile":"legacy_johto", "revision":self.other, "role":role, "value":value})

    def test_real_collision_resolves_only_with_separate_provenance(self):
        self.assertEqual(self.plan.id_for(self.a[0][0], "script-constant"), 1)
        self.assertEqual(self.plan.id_for(self.a[1][0], "script-constant"), 1000)
        with self.assertRaisesRegex(r.RegistryError, "provenance|profile"):
            self.plan.id_for(p.Source("unknown", self.rev, 604), "script-constant")
        with self.assertRaisesRegex(r.RegistryError, "ambiguous"):
            p.Projection(self.r, self.a + [self.a[1]])

    def test_typed_records_keep_coordinates_and_flags(self):
        self.assertEqual(self.ref("event-transfer", [0,604,8,12,2,0]), [0,1000,8,12,2,0])
        self.assertEqual(self.ref("connection",[604,"E",2,550,"W",0]), [1000,"E",2,1001,"W",0])
        self.assertEqual(self.ref("encounter-map", "604_1"), "1000_1")
        for role in ("fly","dive","respawn","world-map","region-start"):
            self.assertEqual(self.ref(role,[604,8,9]),[1000,8,9])
        self.assertEqual(self.ref("dynamic-callback",[550,604]),[1001,1000])
        self.assertEqual(self.ref("mapinfo-parent",0),0)

    def test_fail_closed_on_unattested_targets_and_invalid_index(self):
        for role, value in (("event-transfer",[1,604,8,12,2,0]), ("dynamic-callback","$game_variables[2]"),
                            ("dynamic-callback",[604,177]), ("map-metadata",0), ("fly",[604,8,"9"])):
            with self.assertRaises(r.RegistryError):
                self.ref(role,value)
        rows = [(self.a[1][0],"Map604.rxdata",0), (self.a[2][0],"Map550.rxdata",604)]
        self.assertEqual(p.export_map_index(self.plan, rows), {
                         1000:{"file":"Map1000.rxdata","parent_id":0},
                         1001:{"file":"Map1001.rxdata","parent_id":1000}})
        with self.assertRaises(r.RegistryError):
            p.export_map_index(self.plan, rows[1:])
        with self.assertRaises(r.RegistryError):
            p.export_map_index(self.plan, rows + [rows[0]])

    def test_filename_contract_at_both_boundaries(self):
        for id_ in (1, 999, 1000, 9999, 10_000):
            self.assertEqual(p.parse_map_file(p.map_file(id_)), id_)
        for raw in ("Map000.rxdata", "Map01000.rxdata", "../Map1000.rxdata", "Map10001.rxdata"):
            with self.assertRaises(r.RegistryError):
                p.parse_map_file(raw)
