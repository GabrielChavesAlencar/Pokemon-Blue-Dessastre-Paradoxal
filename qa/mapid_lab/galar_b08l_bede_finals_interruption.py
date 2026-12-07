"""B08l Bede's unranked story interruption before the first Wyndon Finals round.

Game recordings:
https://www.youtube.com/watch?v=kV_F1d5UoUI&t=140s
https://www.youtube.com/watch?v=PNWyhs0sedE
Exact order, roster and repeat trip to the locker room:
https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Sword_and_Shield/Part_18#Wyndon_Stadium
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-champion-cup/wyndon-stadium-finals/
Hatterene's observed Gigantamax eligibility is a roster fact, not a requirement
to use a particular move or a forced turn in every replay. This fixture neither
activates the Cup nor models loss, healing, replays, arena, menus or transitions.
"""
from dataclasses import dataclass, replace
import json
import unittest

import galar_b08g_rose_tower_courtyard as yard
import galar_b08k_wyndon_finals_checkin as entry
from galar_postwick_pilot import check
from galar_route05 import read

PITCH="wyndon_stadium_story_pitch"
LOCKER="wyndon_stadium_locker_room"
BEDE_TEAM=(("MAWILE",51),("GARDEVOIR",51),("GALARIAN_RAPIDASH",52),("HATTERENE",53))
STEPS=(
    (LOCKER,"pitch_readiness_confirmed","player","seen","none",(),None),
    (PITCH,"opening_ceremony_observed","leon","seen","none",(),None),
    (PITCH,"interrupts_before_ranked_round_one","bede","seen","none",(),None),
    (PITCH,"special_story_battle","bede","won","single",BEDE_TEAM,"HATTERENE"),
    (LOCKER,"locker_return_observed","locker_room","seen","none",(),None),
)


@dataclass(frozen=True)
class Observation:
    attempt: str
    place: str
    event: str
    subject: str
    outcome: str
    battle_format: str
    roster: tuple
    configured_gmax_ace: str | None
    live_change: bool = False


def audit(attempt, prerequisite_inputs, segment):
    gate=entry.audit(attempt,*prerequisite_inputs)
    check(gate["locker_arrival_observed"] and gate["manual_desk_observation_required"] and
          not gate["registration_applied"] and not gate["cup_advanced"],
          "first prove check-in and separate locker arrival without progressing the game")
    check(type(segment) is tuple and len(segment)==len(STEPS),
          "require complete pre-round ceremony, interruption, win and locker-return evidence")
    for obs,want in zip(segment,STEPS):
        check(type(obs) is Observation and obs.attempt==attempt,"no borrowing an old Bede encounter or rehearsal")
        check(obs.live_change is False,"no actor, fight, award, registration or game-state mutation")
        check((obs.place,obs.event,obs.subject,obs.outcome,obs.battle_format,obs.roster,obs.configured_gmax_ace)==want,
              "bad interruption order, Bede solo roster, ace, result or locker return")
    return {"marker":"MAPID_GALAR_B08L_BEDE_PRE_FINALS_INTERRUPTION_SOURCE_OK",
            "observations":len(STEPS),"after_same_attempt_checkin":True,"interrupts_before_ranked_round_one":True,
            "first_ranked_opponent_not_certified":True,"special_solo_bede_win_observed":True,
            "bede_story_team_and_gmax_ace_verified":True,"locker_return_observed":True,
            "dynamax_performed":False,"loss_reset_verified":False,"registration_changed":False,"cup_advanced":False,
            "battles_started":0,"items":0,"events":0,"transfers":0,"native":False,"installed":False,
            "new_ids":0,"synthetic_trace_only":True}


def sample(attempt="qa-A"):
    return tuple(Observation(attempt,*x) for x in STEPS)


class Contract(unittest.TestCase):
    def setUp(self):
        self.entry=entry.fixtures()
        self.segment=sample()

    def run_case(self):
        return audit("qa-A",self.entry,self.segment)

    def bad(self,i,msg,**change):
        t=list(self.segment)
        t[i]=replace(t[i],**change)
        self.segment=tuple(t)
        with self.assertRaisesRegex(ValueError,msg):
            self.run_case()

    def test_exact_special_bede_story_match_before_round_one_never_advances(self):
        a=self.run_case()
        self.assertEqual(a,self.run_case())
        self.assertTrue(a["interrupts_before_ranked_round_one"] and a["first_ranked_opponent_not_certified"])
        self.assertFalse(a["dynamax_performed"] or a["loss_reset_verified"] or a["cup_advanced"])
        self.assertEqual((a["battles_started"],a["events"],a["transfers"],a["new_ids"]),(0,0,0,0))

    def test_requires_prior_check_in_not_generic_locker_presence(self):
        f,l,r,s=self.entry
        self.entry=f,l,r,s[:-1]
        with self.assertRaisesRegex(ValueError,"complete distinct hotel"):
            self.run_case()

    def test_reject_early_interruption_and_no_return(self):
        a,b,c,d,e=self.segment
        self.segment=a,c,b,d,e
        with self.assertRaisesRegex(ValueError,"bad interruption order"):
            self.run_case()
        self.segment=a,b,c,d
        with self.assertRaisesRegex(ValueError,"complete pre-round"):
            self.run_case()

    def test_old_bede_identity_or_wrong_scope_cannot_fill_the_gate(self):
        self.bad(3,"old Bede",attempt="qa-mine")
        self.segment=sample()
        self.bad(3,"bad interruption",place="ballonlea_gym")

    def test_exact_species_forms_and_gmax_ace(self):
        self.bad(3,"Bede solo roster",roster=BEDE_TEAM[:2]+(("RAPIDASH",52),)+BEDE_TEAM[3:])
        self.segment=sample()
        self.bad(3,"ace",configured_gmax_ace="GARDEVOIR")

    def test_no_ranked_round_or_standing_replacement(self):
        self.bad(2,"bad interruption",event="first_ranked_round_begins")
        self.segment=sample()
        self.bad(3,"Bede solo roster",battle_format="double")

    def test_no_losses_or_mutating_win_record(self):
        self.bad(3,"result",outcome="lost")
        self.segment=sample()
        self.bad(4,"game-state mutation",live_change=True)


if __name__=="__main__":
    yard.reservations(read("extended_registry.json"),read("galar_lab_candidate.json"))
    entry.verify_precincts()
    print(json.dumps(audit("qa-A",entry.fixtures(),sample()),sort_keys=True))
    unittest.main(verbosity=2)
