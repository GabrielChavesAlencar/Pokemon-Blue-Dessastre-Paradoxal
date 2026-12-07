"""B08i inert acceptance trace of the real Rose Tower lift sequence only.

Primary capture with marked waves (2:57, 5:25, 7:30):
https://www.youtube.com/watch?v=mF0TQeVN8wo
Second primary capture:
https://www.youtube.com/watch?v=z5ykm5WqNFg
Teams/levels and Hop's intermissions:
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-champion-cup/rose-tower/
https://www.serebii.net/pokearth/galar/rosetower.shtml
This checks precisely the two known between-battle heals, not asserted as
an exhaustive healing schedule. No guessed floor numbers, coordinates,
party mutation, actor creation, building, lift motion, action, game save,
Oleana battle, or postgame Battle Tower. Acceptance is only for test data.
"""
from dataclasses import dataclass, replace
import json
import unittest

import galar_b08g_rose_tower_courtyard as yard
import galar_b08h_rose_tower_first_floor_guard as first
from galar_postwick_pilot import check
from galar_route05 import read

PAIRS = (
    (("jane","CUFANT",48),("mateo","BRONZONG",48)),
    (("kevin","KLANG",48),("carla","MAWILE",48)),
    (("adalyn","STEELIX",49),("justin","GALARIAN_STUNFISK",49)),
)
REQUIRED = (("multi_won","hop",PAIRS[0]), ("intermission_heal_seen","hop",()),
            ("multi_won","hop",PAIRS[1]), ("intermission_heal_seen","hop",()),
            ("multi_won","hop",PAIRS[2]), ("top_arrival_seen",None,()))


@dataclass(frozen=True)
class LiftObservation:
    attempt: str
    place: str
    event: str
    partner_or_observed_healer: str | None
    opponents: tuple
    live_mutation: bool = False


def audit(attempt, first_floor, trace):
    first_report=first.audit_observations(attempt,first_floor)
    check(not first_report["lift_enabled"] and not first_report["lift_gauntlet_started"],
          "the first-floor control cannot activate a lift here")
    check(type(trace) is tuple and len(trace)==len(REQUIRED),
          "three lift battles, two intervening heals and the observed top arrival are required")
    observed_lift="rose_story_lift"
    for i,(o,want) in enumerate(zip(trace,REQUIRED)):
        check(type(o) is LiftObservation and o.attempt==attempt, "foreign attempt is not valid evidence")
        check(o.live_mutation is False,"source audit cannot change the live game")
        check(o.place==("rose_story_top" if i==len(REQUIRED)-1 else observed_lift),
              "wrong scene: lift sequence is distinct from 1F, rooftop battle and postgame")
        check((o.event,o.partner_or_observed_healer,o.opponents)==want,
              "wrong order, Multi ally, intermission, result, or exact paired roster")
    return {"marker":"MAPID_GALAR_B08I_ROSE_TOWER_LIFT_ORDER_SOURCE_OK",
            "first_floor_required_in_same_attempt":True,"ordered_multi_bouts":len(PAIRS),
            "inter_bout_heals_observed":2,"hop_required":True,"species_forms_and_levels_checked":True,
            "hop_starter_branch_not_assumed":True,"top_arrival_observed":True,
            "lift_motion":False,"fights_created":0,"heals_applied":0,"top_battle_started":False,
            "postgame_started":False,"geometry_modeled":False,"new_ids":0,"events":0,"transfers":0,
            "installed":False,"native":False,"synthetic_trace_only":True}


def synthetic(attempt="qa-A"):
    return tuple(LiftObservation(attempt,"rose_story_top" if i==len(REQUIRED)-1 else "rose_story_lift",*e)
                 for i,e in enumerate(REQUIRED))


class Contract(unittest.TestCase):
    def setUp(self):
        self.first=first.observation_case()
        self.trace=synthetic()

    def bad(self,i,expected,**kw):
        t=list(self.trace)
        t[i]=replace(t[i],**kw)
        with self.assertRaisesRegex(ValueError,expected):
            audit("qa-A",self.first,tuple(t))

    def test_reproducible_strict_trace_never_drives_game(self):
        a=audit("qa-A",self.first,self.trace)
        self.assertEqual(a,audit("qa-A",self.first,self.trace))
        self.assertEqual((a["ordered_multi_bouts"],a["inter_bout_heals_observed"]),(3,2))
        self.assertEqual((a["fights_created"],a["heals_applied"],a["transfers"],a["new_ids"]),(0,0,0,0))
        self.assertFalse(a["lift_motion"] or a["top_battle_started"] or a["postgame_started"])

    def test_missing_or_stale_elijah_proof_cannot_be_substituted(self):
        with self.assertRaisesRegex(ValueError,"complete uninterrupted"):
            audit("qa-A",self.first[:1],self.trace)
        with self.assertRaisesRegex(ValueError,"another QA attempt"):
            audit("qa-A",first.observation_case("qa-old"),self.trace)

    def test_no_ordinary_double_without_hop_or_lost_wave(self):
        self.bad(0,"Multi ally",partner_or_observed_healer="player_only")
        self.bad(0,"Multi ally",event="double_won")
        self.bad(2,"Multi ally",event="multi_lost")

    def test_no_synthetic_wave_shuffle_or_repeat(self):
        self.bad(2,"wrong order",opponents=PAIRS[0])
        self.bad(0,"wrong order",opponents=PAIRS[2])

    def test_verified_forms_and_levels_exact(self):
        self.bad(4,"exact paired roster",opponents=(("adalyn","STEELIX",49),("justin","STUNFISK",49)))
        self.bad(0,"exact paired roster",opponents=(("jane","CUFANT",49),("mateo","BRONZONG",48)))

    def test_requires_each_real_intermission_not_extra_guesses(self):
        self.bad(1,"intermission",event="lift_motion")
        self.bad(3,"intermission",partner_or_observed_healer="mart_clerk")
        with self.assertRaisesRegex(ValueError,"two intervening heals"):
            audit("qa-A",self.first,self.trace[:2]+self.trace[3:])

    def test_no_rooftop_battle_or_postgame_cross_contamination(self):
        self.bad(4,"wrong scene",place="battle_tower_postgame")
        self.bad(5,"wrong scene",place="rose_story_lift")
        self.bad(5,"wrong order",event="oleana_win")

    def test_stale_or_live_mutating_receipt_rejected(self):
        self.bad(4,"foreign attempt",attempt="qa-old")
        self.bad(1,"live game",live_mutation=True)


if __name__=="__main__":
    yard.reservations(read("extended_registry.json"),read("galar_lab_candidate.json"))
    first.still_inert(first.preserve_yard(read("galar_route05_source_roles.json")))
    print(json.dumps(audit("qa-A",first.observation_case(),synthetic()),sort_keys=True))
    unittest.main(verbosity=2)
