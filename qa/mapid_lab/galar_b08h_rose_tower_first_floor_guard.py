"""B08h source-only story-mode Rose Tower 1F prerequisite trace.

The 1F still and gameplay show the pre-lift part of the story:
https://www.serebii.net/pokearth/maps/galar/37-1f.jpg
https://www.youtube.com/watch?v=wJFss6QmtEA
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-champion-cup/rose-tower/
https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Sword_and_Shield/Part_17#Rose_Tower
Verified prerequisite: guard on 1F, Elijah's single Durant battle, THEN
guard clears his position. This fixture models no geometry, lift unlock,
travel, actor creation, gauntlet, Battle Tower challenge or specific save
semantics. The first-floor screenshot is deliberately not traced as a plan.
"""
from dataclasses import dataclass, replace
import json
import unittest

from galar_b05e_ballonlea_stadium_shell import role_observation
import galar_b08f_wyndon_stadium_reception as stadium
import galar_b08g_rose_tower_courtyard as yard
from galar_postwick_pilot import check
from galar_route05 import read

LOCATION = "rose_tower_story_1f"
GUARD = "macro_cosmos_elijah"
EXACT = (("guard_seen_at_lift_front", "seen", ()),
         ("first_floor_single", "won", (("DURANT", 48),)),
         ("guard_steps_aside", "seen", ()))
YARD_SHA = "f2ddf8359d546785ad7f1dfc4d7fee54eae45155b08d8e7012871bf45a36eba2"


@dataclass(frozen=True)
class Observation:
    attempt: str
    phase: str
    subject: str
    point: str
    outcome: str
    opponent_roster: tuple
    changes_game: bool = False


def audit_observations(attempt, trace):
    check(type(attempt) is str and bool(attempt.strip()) and type(trace) is tuple and len(trace) == len(EXACT),
          "one complete uninterrupted 1F observation trace is required")
    for o, expected in zip(trace, EXACT):
        check(type(o) is Observation and o.attempt == attempt,
              "do not borrow a result from another QA attempt")
        check(o.phase == LOCATION and o.subject == GUARD,
              "only story 1F Elijah, not a lift wave, rental or postgame opponent")
        check(o.changes_game is False, "the verification may not touch a live runtime")
        check((o.point,o.outcome,o.opponent_roster) == expected, "Elijah's exact 1F guard prerequisite is incomplete")
    return {"marker":"MAPID_GALAR_B08H_ROSE_TOWER_1F_ELIJAH_PREREQUISITE_SOURCE_OK",
            "one_story_1f_single_won":True,"guard_clears_after_win":True,"synthetic_trace_only":True,
            "geometry_modeled":False,"lift_enabled":False,"lift_gauntlet_started":False,"agents_spawned":0,
            "postgame_started":False,"events":0,"transfers":0,"new_ids":0,"native":False,"installed":False}


def preserve_yard(proof):
    old = stadium.compile_reception(stadium.layout(),role_observation(),*stadium.prior())
    return yard.compile_yard(yard.layout(),proof,old)


def still_inert(e):
    check(e["map_sha256"]==YARD_SHA and e["closed_caps"]==2 and not e["tower_interior"] and
          not e["monorail_service"] and not e["arrival_facing_world_verified"] and
          e["transfers"]==e["events"]==0,"exact courtyard must remain sealed, with no train or interior")


def observation_case(attempt="qa-A"):
    return tuple(Observation(attempt,LOCATION,GUARD,*e) for e in EXACT)


class Contract(unittest.TestCase):
    def change(self,i,pattern,**kw):
        evidence=list(observation_case())
        evidence[i]=replace(evidence[i],**kw)
        with self.assertRaisesRegex(ValueError,pattern):
            audit_observations("qa-A",tuple(evidence))

    def test_one_accepted_story_prerequisite_is_never_an_unlock(self):
        t=observation_case()
        a=audit_observations("qa-A",t)
        self.assertEqual(a,audit_observations("qa-A",t))
        self.assertFalse(a["lift_enabled"] or a["lift_gauntlet_started"] or a["postgame_started"])
        self.assertEqual((a["events"],a["new_ids"],a["transfers"]),(0,0,0))

    def test_no_skip_direct_to_cleared_stance(self):
        a, b, c=observation_case()
        with self.assertRaisesRegex(ValueError,"complete uninterrupted"):
            audit_observations("qa-A",(a,c))
        with self.assertRaisesRegex(ValueError,"is incomplete"):
            audit_observations("qa-A",(a,c,b))

    def test_lost_or_aborted_single_does_not_count(self):
        for result in ("lost","aborted","forfeited"):
            with self.subTest(result=result):
                self.change(1,"is incomplete",outcome=result)

    def test_wrong_durant_roster_or_wrong_battle_format_rejected(self):
        self.change(1,"is incomplete",opponent_roster=(("DURANT",47),))
        self.change(1,"is incomplete",point="first_floor_double")

    def test_no_merging_previous_lift_wave_or_postgame_opponent(self):
        self.change(1,"from another",attempt="qa-earlier")
        self.change(1,"only story 1F",phase="lift_wave")
        self.change(1,"only story 1F",phase="battle_tower_postgame")
        self.change(1,"only story 1F",subject="macro_cosmos_jane")

    def test_no_live_lift_side_effect(self):
        self.change(2,"live runtime",changes_game=True)


if __name__=="__main__":
    yard.reservations(read("extended_registry.json"),read("galar_lab_candidate.json"))
    still_inert(preserve_yard(read("galar_route05_source_roles.json")))
    print(json.dumps(audit_observations("qa-A",observation_case()),sort_keys=True))
    unittest.main(verbosity=2)
