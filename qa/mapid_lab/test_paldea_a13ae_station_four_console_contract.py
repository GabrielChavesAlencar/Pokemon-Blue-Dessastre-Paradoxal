"""A13ae example input tuples are QA fixtures, not gameplay witnesses."""
from dataclasses import replace
from itertools import permutations
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13ad_station_four_interior as room
import paldea_a13ae_station_four_console_contract as c
import test_paldea_a13n_zero_gate_expedition as base

GEOMETRY="fdf6f15dea8edbb17fb50811eb1f48b27e2bb067e1edd0d127882e4997319c12"


def fixture(ed):
    return (*c.PRIOR,c.FOURTH,c.recovered_voice(ed))


def compare(ed,obs,departure=None,arrival=None,opening=None):
    return c.compare(base.opening() if opening is None else opening,ed,
                     base.exact(ed) if departure is None else departure,
                     c.landing.expected_landing(ed) if arrival is None else arrival,obs)


class StationFourContract(unittest.TestCase):
    def test_four_distinct_confirmations_then_recovered_voice_in_each_edition(self):
        for ed in c.Edition:
            f=fixture(ed)
            checked=[x for x in permutations(f) if compare(ed,x).matches_source_order]
            self.assertEqual(checked,[f])
            r=compare(ed,f)
            self.assertEqual(r.distinct_station_observations,4)
            self.assertTrue(r.recovered_voice_observed)
            self.assertFalse(r.separate_lab_exterior_observed)

    def test_default_closed_and_exact_landing_required(self):
        self.assertEqual(c.compare(),c.Comparison())
        ed=c.Edition.SCARLET
        f=fixture(ed)
        self.assertEqual(compare(ed,f,departure=()),c.Comparison())
        self.assertEqual(compare(ed,f,arrival=()),c.Comparison())
        self.assertEqual(compare(ed,f,opening=base.z.Ledger()),c.Comparison())
        self.assertEqual(compare(ed,tuple(f[3:])),c.Comparison())

    def test_decline_or_absence_does_not_advance_fourth_lock(self):
        ed=c.Edition.SCARLET
        f=fixture(ed)
        for seq in (c.PRIOR,(*c.PRIOR,c.DECLINE),(*c.PRIOR,c.DECLINE,c.REST)):
            r=compare(ed,seq)
            self.assertEqual(r.distinct_station_observations,3)
            self.assertFalse(r.matches_source_order)
        self.assertTrue(compare(ed,(*c.PRIOR,c.DECLINE,c.DECLINE,*f[3:])).matches_source_order)
        self.assertFalse(compare(ed,(*f,c.FOURTH)).matches_source_order)

    def test_optional_rest_has_no_effect_on_lock_count_or_lab_approach(self):
        ed=c.Edition.VIOLET
        f=fixture(ed)
        for seq in ((*c.PRIOR,c.REST,*f[3:]),(*f,c.REST),(*f[:4],c.REST,f[4])):
            self.assertEqual(compare(ed,seq),replace(compare(ed,f),optional_rest_observed=True))
        early=compare(ed,(*c.PRIOR,c.REST))
        self.assertEqual((early.distinct_station_observations,early.separate_lab_exterior_observed),(3,False))
        self.assertFalse(compare(ed,(c.REST,*f)).matches_source_order)

    def test_wrong_console_and_opposite_voice_are_refused(self):
        a,b=tuple(c.Edition)
        f=fixture(a)
        for wrong in (replace(c.FOURTH,place=c.Place.STATION_THREE),replace(c.FOURTH,target=c.Target.CENTRAL_PANEL),
                      replace(c.FOURTH,target=c.Target.LAB_EXTERIOR_PANEL),replace(c.FOURTH,signal="confirmed_disabled_seen")):
            self.assertEqual(compare(a,(*f[:3],wrong,f[-1])),c.Comparison())
        self.assertEqual(compare(a,(*f[:4],c.recovered_voice(b))),c.Comparison())

    def test_separate_exterior_cannot_replace_a_lock_or_advance_at_station(self):
        ed=c.Edition.SCARLET
        f=fixture(ed)
        self.assertFalse(compare(ed,(*f[:4],c.LAB,f[-1])).matches_source_order)
        self.assertFalse(compare(ed,(*f,replace(c.LAB,place=c.Place.STATION_FOUR))).matches_source_order)
        self.assertTrue(compare(ed,(*f,c.LAB)).separate_lab_exterior_observed)
        self.assertFalse(compare(ed,(*f,c.LAB,c.REST)).matches_source_order)

    def test_source_contract_writes_nothing_and_does_not_open_station(self):
        _,r=room.build()
        self.assertEqual(r["geometry_sha256"],GEOMETRY)
        self.assertEqual(r["steps_from_inside_shutter"]["rear_console_front"],17)
        self.assertEqual((r["events"],r["connections"]),(0,0))
        self.assertFalse(r["console_operational"])
        self.assertFalse(r["rest_operational"])
        self.assertFalse(r["paired_shutter"])
        self.assertIsNone(r["interior_id"])


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path)
    a=cli.parse_args()
    t=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(StationFourContract))
    if not t.wasSuccessful() or t.testsRun!=7:
        raise SystemExit(1)
    proof={"editions":2,"synthetic_five_observation_permutations":240,"matching_orders":2,
           "A13ad_unchanged":GEOMETRY,"A13ad_console_approach_steps":17,"distinct_station_confirmations":4,
           "rest_optional_and_not_a_lock":True,"zero_lab_exterior_separate":True,"glitch_first_timing_asserted":False,
           "bed_coordinate":None,"runtime_gate_opened":False,"healing_applied":False,"ability_gained":False,
           "ids_allocated":0,"actors_created":0,"events_written":0,"save_writes":0,"permit_state":None,
           "installed":False,"fixtures_are_not_gameplay_evidence":True}
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/"Paldea-A13ae-estacao-4-console-source-receipt.json").write_text(
            json.dumps(proof,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13AE_STATION_FOUR_CONSOLE_SOURCE_OK "+json.dumps(proof,sort_keys=True))
