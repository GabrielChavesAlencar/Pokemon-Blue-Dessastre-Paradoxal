"""Challenge the abstract boundary with fixtures; never launch native gameplay."""
from dataclasses import replace
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13af_station_four_door_boundary as door
import test_paldea_a13n_zero_gate_expedition as base


def example(ed):
    return door.SourceEvidence(base.opening(),ed,base.exact(ed),door.console.landing.expected_landing(ed),
                               door.console.PRIOR)


class StationFourDoor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.outer,cls.inner,cls.shift=door.faces()
        cls.ed=door.console.Edition.VIOLET
        cls.e=example(cls.ed)

    def step(self,i=0,face=None):
        f=self.outer if face is None else face
        return door.Step(f.side,f.safe[i],f.toward_face,f.sealed[i])

    def test_both_editions_four_lanes_roundtrip(self):
        for ed in door.console.Edition:
            e=example(ed)
            for i in range(4):
                first=door.abstract_cross(e,self.step(i))
                self.assertEqual(first,door.Landing(door.Side.INSIDE,self.inner.safe[i],door.Heading.NORTH))
                out=door.abstract_cross(e,replace(self.step(i,self.inner),start=first.stand))
                self.assertEqual(out,door.Landing(door.Side.OUTSIDE,self.outer.safe[i],door.Heading.SOUTH))

    def test_landing_not_touching_any_hypothetical_trigger(self):
        for lane in range(4):
            step=self.step(lane)
            self.assertIsNone(door.abstract_cross(self.e,replace(step,start=step.contact)))
            inside=door.abstract_cross(self.e,step)
            self.assertNotIn(inside.stand,self.inner.sealed)
            self.assertIsNone(door.abstract_cross(self.e,door.Step(inside.side,inside.stand,inside.heading,self.inner.sealed[lane])))

    def test_wrong_heading_and_remote_contact_refused(self):
        ex=self.step(0)
        inside=self.step(0,self.inner)
        for move in (replace(ex,heading=door.Heading.SOUTH),replace(ex,heading=door.Heading.EAST),
                     replace(inside,heading=door.Heading.NORTH),replace(ex,contact=self.outer.sealed[1]),
                     replace(ex,contact=self.outer.safe[0]),replace(ex,start=(33,15)),replace(ex,start=(33,14.0))):
            self.assertIsNone(door.abstract_cross(self.e,move))

    def test_reject_false_prerequisite_and_wrong_source_history(self):
        wrongs=(None,True,replace(self.e,opening=base.z.Ledger()),replace(self.e,departure=()),
                replace(self.e,arrival=()),replace(self.e,first_three_station_observations=()),
                replace(self.e,first_three_station_observations=(door.console.PRIOR[0],)*3),
                replace(self.e,first_three_station_observations=tuple(reversed(door.console.PRIOR))),
                replace(self.e,first_three_station_observations=(*door.console.PRIOR[:2],door.console.FOURTH)),
                replace(self.e,edition=door.console.Edition.SCARLET))
        for item in wrongs:
            self.assertIsNone(door.abstract_cross(item,self.step()))
            self.assertIsNone(door.abstract_cross(item,self.step(0,self.inner)))

    def test_exact_pinned_room_geometry_and_disconnect(self):
        p=door.receipt()
        self.assertEqual(p["verified_lane_count"],4)
        self.assertEqual(self.shift,(17,-13))
        self.assertEqual(p["outside_reference_only"],8055)
        self.assertIsNone(p["interior_map_id"])
        self.assertFalse(p["original_coordinates_proven"])

    def test_reject_pose_onto_blocked_or_changed_source(self):
        b,r=door.room.build()
        args=dict(side=door.Side.INSIDE,sha=door.INTERIOR_SHA,slot=door.room.indoor.SLOT,
                  palette=door.room.clean.receipt(),shutter=door.room.SHUTTER,row=25,heading=door.Heading.SOUTH)
        with self.assertRaisesRegex(ValueError,"wrong exterior or interior preimage"):
            door.read_face(b+b"x",r,**args)
        with self.assertRaisesRegex(ValueError,"unbounded door coordinate"):
            door.read_face(b,r,**(args|{"heading":door.Heading.NORTH}))

    def test_console_is_separate_no_runtime_side_effect(self):
        self.assertIsNotNone(door.abstract_cross(self.e,self.step()))
        self.assertTrue(door.receipt()["fourth_console_not_entry_prerequisite"])
        rr=door.receipt()
        self.assertEqual((rr["triggers"],rr["maps_written"],rr["registered_ids"],rr["actors"]),(0,0,0,0))
        self.assertTrue(all(rr[k] is False for k in ("installed","native_tested","emits_runtime_transition","rest_or_healing_changed")))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path)
    a=cli.parse_args()
    t=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(StationFourDoor))
    if not t.wasSuccessful() or t.testsRun!=7:
        raise SystemExit(1)
    rr=door.receipt()|{"roundtrip_fixture_lanes_by_edition":8,"fixtures_are_not_gameplay_evidence":True}
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/"Paldea-A13af-limiar-estacao-4-qa.json").write_text(json.dumps(rr,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13AF_STATION_FOUR_DOOR_BOUNDARY_OK "+json.dumps(rr,sort_keys=True))
