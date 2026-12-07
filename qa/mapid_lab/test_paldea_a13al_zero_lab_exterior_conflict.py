"""Synthetic previews, not captured battle proof or C.I. native emulation."""
from dataclasses import replace
from itertools import permutations
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13aj_lower_shoreline as bank
import paldea_a13al_zero_lab_exterior_conflict as c
import test_paldea_a13ak_zero_lab_external_action as base

BANK_SHA="f9462db91f567820ec3b032984f61d251d9462ee15f4d8a8799e9197937f810e"


def review(ed,conflict,gate=None):
    return c.compare(base.base.opening(),ed,base.base.exact(ed),c.external.station.landing.expected_landing(ed),
                     base.prior(ed),c.external.expected(ed) if gate is None else gate,conflict)


class ForecourtConflict(unittest.TestCase):
    def test_edition_specific_order_and_round_roles(self):
        for ed in c.Edition:
            scene=c.scene_order(ed)
            rounds=c.expected_rounds(ed)
            end=c.handoff(ed)
            results=[(s,r) for s in permutations(scene) for r in permutations(rounds)
                     if review(ed,(*s,*r,end)).arven_handoff_observed]
            self.assertEqual(results,[(scene,rounds)])
            self.assertEqual([w.ally for w in rounds],[c.Person.NEMONA,c.Person.PENNY,c.Person.ARVEN])

    def test_requires_complete_prior_external_wait(self):
        ed=c.Edition.SCARLET
        obs=(*c.scene_order(ed),*c.expected_rounds(ed),c.handoff(ed))
        for bad in (False,(),c.external.expected(ed)[:-1]):
            self.assertEqual(review(ed,obs,bad),c.Comparison())
        self.assertEqual(c.compare(),c.Comparison())

    def test_other_and_own_partner_roles_are_not_interchangeable(self):
        a,b=tuple(c.Edition)
        scene=c.scene_order(a)
        rival=c.scene_order(b)[0].rival_species
        left=scene[0]
        fright=scene[2]
        for idx,f in ((0,replace(left,rival_species=rival)),
                      (0,replace(left,rival_species=None,player_partner_species=left.rival_species)),
                      (2,replace(fright,player_partner_species=None,rival_species=fright.player_partner_species)),
                      (3,replace(scene[3],party=c.GROUP-{c.Person.ARVEN}))):
            self.assertEqual(review(a,(*scene[:idx],f,*scene[idx+1:])),c.Comparison())

    def test_loss_or_unknown_never_certifies_a_win_or_handoff(self):
        ed=c.Edition.VIOLET
        scene=c.scene_order(ed)
        rounds=c.expected_rounds(ed)
        for i,w in enumerate(rounds):
            for nonwin in (c.Outcome.LOSS_REPORTED,c.Outcome.NOT_ESTABLISHED):
                wrong=replace(w,outcome=nonwin)
                result=review(ed,(*scene,*rounds[:i],wrong))
                self.assertEqual(result,c.Comparison(4,i,True,False))
                self.assertEqual(review(ed,(*scene,*rounds[:i],wrong,*rounds[i+1:],c.handoff(ed))),c.Comparison())

    def test_missing_ally_wrong_species_or_invalid_level_is_not_progress(self):
        a,b=tuple(c.Edition)
        scene=c.scene_order(a)
        rounds=c.expected_rounds(a)
        first=rounds[0]
        for bad in (replace(first,ally=None),replace(first,ally=c.Person.PENNY),
                    replace(first,ally_lead=c.Species.UMBREON),
                    replace(first,escaping_opponent=c.expected_rounds(b)[0].escaping_opponent),
                    replace(first,opponent_level=64.0),
                    replace(first,place=c.Place.STATION_FOUR)):
            self.assertEqual(review(a,(*scene,bad,*rounds[1:])),c.Comparison())

    def test_checked_wins_do_not_release_a_gate_without_handoff_observation(self):
        ed=c.Edition.VIOLET
        scene=c.scene_order(ed)
        rounds=c.expected_rounds(ed)
        self.assertEqual(review(ed,(*scene,*rounds)),c.Comparison(4,3,False,False))
        self.assertFalse(review(ed,(*scene,*rounds[:2],c.handoff(ed))).arven_handoff_observed)
        self.assertTrue(review(ed,(*scene,*rounds,c.handoff(ed))).arven_handoff_observed)
        for k in ("capture","battle_advance","gate_opened","player_entered_lab","allow_enter"):
            self.assertNotIn(k,c.Comparison.__dataclass_fields__)

    def test_previous_geometry_water_and_gates_still_sealed(self):
        b,r=bank.proof()
        self.assertEqual(bank.cabo.sha(b),BANK_SHA)
        self.assertEqual((r["blocked_water_tiles"],r["sealed_caps"],r["events"],r["connections"]),(561,2,0,0))
        for k in ("water_crossing","lab_gate_built","paired_seam","installed"):
            self.assertFalse(r[k])


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path)
    args=cli.parse_args()
    t=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ForecourtConflict))
    if not t.wasSuccessful() or t.testsRun!=7:
        raise SystemExit(1)
    p={"editions":2,"synthetic_scene_and_round_orders_checked":288,"matching_orders":2,
       "original_opponent_level":64,"ally_roles":[a.value for a,_ in c.ALLY_ORDER],
       "edition_opponents":{e.value:[x.value for x in c.OPPONENTS[e]] for e in c.Edition},
       "actual_battle_loss_recovery_known":False,"rival_captured":False,"native_battle_started":False,
       "native_entry_granted":False,"events_written":0,"ids_allocated":0,"actors_written":0,"save_writes":0,
       "A13aj_unchanged":BANK_SHA,"water_crossing_proven":False,"installed":False}
    if args.out:
        args.out.mkdir(parents=True,exist_ok=False)
        (args.out/"Paldea-A13al-conflito-externo-zero-lab-qa.json").write_text(json.dumps(p,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13AL_ZERO_LAB_EXTERIOR_CONFLICT_OK "+json.dumps(p,sort_keys=True))
