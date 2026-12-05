"""Static reference acceptance only. These are not game progress or scene tests."""
from copy import deepcopy
import unittest

import paldea_a05a_school_prerequisites as a


class AcademySequence(unittest.TestCase):
    def setUp(self):
        self.plan=a.read(a.HERE/a.REFERENCE)
        self.catalog=a.read(a.HERE/"paldea_lab_candidate.json")
        self.engine=a.read(a.ROOT/"site/public/data/regions.json")

    def test_no_rooms_map_bindings_or_production_pal_dea(self):
        a.validate_sources(self.plan,self.catalog,self.engine)
        rules=(a.ROOT/"scripts/battle_polish/RegionalRespawn.rb").read_text(encoding="utf8")
        names=next(row.split("%w[",1)[1].split("]",1)[0].split()
                   for row in rules.splitlines() if row.strip().startswith("REGIONS = %w["))
        self.assertNotIn("PALDEA",names)
        self.assertFalse(self.plan["writes_game_state"] or self.plan["contents_installed"])
        self.assertEqual(sum(r["reserved_map_id"] is None for r in self.plan["rooms"].values()),6)

    def test_both_staff_cafe_orders(self):
        for middle in a.BRIEFING_ORDERS:
            with self.subTest(order=middle):
                self.assertTrue(a.complete_order(a.EARLY+middle+a.LATE,self.plan["graph"]))

    def test_missing_stair_orb_office_call_or_front_return_does_not_complete(self):
        path=a.EARLY+a.BRIEFINGS+a.LATE
        for skipped in ("first_grunt_resolved","tera_orb_once","second_grunt_resolved",
                        "starfall_call_early","director_video","dorm_rest",
                        "academy_front_return","starfall_call_late"):
            with self.subTest(skipped=skipped):
                self.assertFalse(a.complete_order((x for x in path if x!=skipped),self.plan["graph"]))
        self.assertFalse(a.complete_order(("entrance_greeting","clavell_yard_announcement"),self.plan["graph"]))
        self.assertFalse(a.complete_order(a.EARLY+a.BRIEFINGS+a.LATE+("ride_intro",),self.plan["graph"]))

    def test_door_gym_and_wrong_actor_cannot_replace_the_school_scene(self):
        def decoy(edit,error):
            spec=deepcopy(self.plan)
            edit(spec)
            with self.assertRaisesRegex(ValueError,error):
                a.validate_sources(spec,self.catalog,self.engine)
        decoy(lambda plan:plan["rooms"]["cafeteria"].update(reserved_map_id=8999),"gained a map ID")
        decoy(lambda plan:plan["roles"]["clavell"].update(candidate="unknown.png"),"unreviewed actor")
        decoy(lambda plan:plan["graph"]["victory_briefing"].update(at="entrance_hall"),"wrong school room")
        decoy(lambda plan:plan["graph"]["director_video"].update(after=["victory_briefing"]),"prerequisite was removed")
        decoy(lambda plan:plan["graph"]["starfall_call_early"].update(roles=["penny"]),"scene owner changed")
        decoy(lambda plan:plan["portals"].update(east_8014_active=True),"external gate")
        decoy(lambda plan:plan["variants"]["scarlet"].update(professor="turo"),"chosen variant")


if __name__=="__main__":
    unittest.main()
