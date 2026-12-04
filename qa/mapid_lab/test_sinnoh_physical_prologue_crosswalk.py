from copy import deepcopy
import struct
import unittest

from server.ruby_marshal import RubyData
import sinnoh_physical_prologue_crosswalk as audit


def table(values,dims,discriminator):
    return RubyData("Table",struct.pack("<5I",discriminator,*dims,len(values))+
                    struct.pack(f"<{len(values)}H",*values))


class SinnohPrologueCrosswalkTest(unittest.TestCase):
    def test_exact_distinct_installed_candidate_lineages(self):
        p = audit.audit_sources()
        m = p["map_crosswalk"]
        self.assertEqual(m["SINNOH_PLAYER_BEDROOM"]["id"],3000)
        self.assertEqual(m["SINNOH_PLAYER_HOUSE_1F"]["source"],"project_authored")
        self.assertEqual(m["SINNOH_LAKE_VERITY"]["donor"],196)
        self.assertEqual(m["SINNOH_VERITY_LAKEFRONT"]["donor"],195)
        self.assertFalse(p["approved_for_install"])
        self.assertEqual(p["native_events"],0)

    def test_wrong_ledger_owner_or_collision_denied(self):
        reg = audit.read(audit.LEDGER)
        for mutate in (lambda r:r["maps"]["sinnoh:shared:lake_verity"].update(owner="johto"),
                       lambda r:r["maps"].update({"other:collision":{"id":3005}})):
            r = deepcopy(reg)
            mutate(r)
            with self.assertRaisesRegex(ValueError,"exclusively reserved"):
                audit.audit_sources(registry=r)
        c = audit.read(audit.CANDIDATE)
        next(x for x in c["maps"] if x["mapid"]==3005)["reference_index"] = 3005
        with self.assertRaisesRegex(ValueError,"exclusively reserved"):
            audit.audit_sources(candidate=c)

    def test_fabricated_binding_or_shortcut_denied(self):
        base = audit.read(audit.PLAN)
        changes = [
            ((),{"native_events":1}),
            (("pending_new_only",),{"legacy_static_only":False}),
            (("candidate_only_anchors",),{"SN_BALL_PIPLUP":[3005,47,38]}),
            (("terrain_frontiers",),{"lakefront_to_route201":[3005,"E",0,3004,"W",4]}),
            (("map_crosswalk","SINNOH_PLAYER_BEDROOM"),{"size":[20,15]}),
        ]
        for path,update in changes:
            with self.subTest(path=path):
                p = deepcopy(base)
                cur = p
                for name in path:
                    cur = cur[name]
                cur.update(update)
                with self.assertRaises(ValueError):
                    audit.audit_sources(plan=p)

    def test_passage_probe_reports_direction_masks_and_occupancy_not_playability(self):
        room = {"@width":3,"@height":1,"@data":table([1,1,1]+[0]*6,(3,1,3),3)}
        palette = {"@passages":table([15,0],(2,1,1),1)}
        self.assertEqual(audit.walk_component(room,palette,(0,0),[(2,0)]),{(0,0),(1,0),(2,0)})
        with self.assertRaisesRegex(ValueError,"lacks conservative"):
            audit.walk_component(room,palette,(0,0),[(2,0)],forbidden={(1,0)})
        room["@data"] = table([1,1,1,0,2,0,0,0,0],(3,1,3),3)
        palette["@passages"] = table([15,0,1],(3,1,1),1)
        with self.assertRaisesRegex(ValueError,"lacks conservative"):
            audit.walk_component(room,palette,(0,0),[(2,0)])

    def test_drift_in_payload_does_not_create_approval(self):
        with self.assertRaisesRegex(ValueError,"payload drift"):
            audit.inspect_terrain_payload({"Data/MapInfos.rxdata":b"synthetic-not-a-native-map"},
                                          {"Data/MapInfos.rxdata":"0"*64})
