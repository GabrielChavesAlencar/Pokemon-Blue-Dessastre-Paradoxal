"""B08j inert Oleana rooftop win-path acceptance.

Game recording shows Oleana starting at 9:30 and later hotel return at 24:50:
https://www.youtube.com/watch?v=mF0TQeVN8wo
Rose/Leon scene after victory and exact enemy roster corroborated by:
https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-champion-cup/rose-tower/
https://www.serebii.net/pokearth/galar/rosetower.shtml
https://www.serebii.net/swordshield/macrocosmos.shtml
Loss, blackout, escape and reload behavior are unobserved in these sources.
An unsuccessful observation cannot certify completion; this is not a runtime
respawn policy. No Cup advancement, dialogue strings, actor, battle, asset,
state write, transfer, HP mutation, geometry or new IDs are implemented.
"""
from dataclasses import dataclass, replace
import json
import unittest

import galar_b08g_rose_tower_courtyard as yard
import galar_b08h_rose_tower_first_floor_guard as first
import galar_b08i_rose_tower_lift_order as lift
from galar_postwick_pilot import check
from galar_route05 import read

ROSTER=(("FROSLASS",50),("TSAREENA",50),("SALAZZLE",50),("MILOTIC",51),("GARBODOR",52))
ROOF="rose_tower_story_rooftop"
HOTEL="rondelands_story_hotel"
ORDER=(
    (ROOF,"oleana_confrontation","oleana","seen",None,()),
    (ROOF,"single_battle","oleana","won",None,ROSTER),
    (ROOF,"rose_leon_meeting_observed","rose_and_leon","seen",None,()),
    (HOTEL,"hotel_return_observed","hotel","seen",None,()),
)


@dataclass(frozen=True)
class Moment:
    attempt: str
    place: str
    action: str
    subject: str
    outcome: str
    active_partner: str | None
    opponent_roster: tuple
    mutates_runtime: bool = False


def audit_rooftop(attempt, first_floor, ascent, roof):
    up=lift.audit(attempt,first_floor,ascent)
    check(up["top_arrival_observed"] and not up["top_battle_started"] and not up["lift_motion"],
          "observed roof arrival from an inert accepted ascent is required")
    check(type(roof) is tuple and len(roof)==len(ORDER),
          "full win-path observations are required; loss/retry route remains unverified")
    for obs,expected in zip(roof,ORDER):
        check(type(obs) is Moment and obs.attempt==attempt,"rooftop evidence from another attempt is invalid")
        check(obs.mutates_runtime is False,"cannot perform a live battle, dialogue, transfer, or save")
        check((obs.place,obs.action,obs.subject,obs.outcome,obs.active_partner,obs.opponent_roster)==expected,
              "invalid rooftop order, solo fight, exact roster, win, meeting or return observation")
    return {"marker":"MAPID_GALAR_B08J_OLEANA_ROOFTOP_WIN_PATH_SOURCE_OK",
            "observations":len(ORDER),"requires_same_attempt_lift":True,
            "oleana_story_single_win_observed":True,"post_win_leon_rose_meeting_observed":True,
            "subsequent_hotel_return_observed":True,"loss_exit_verified":False,"retry_policy_verified":False,
            "return_performed":False,"cup_advanced":False,"battles_started":0,"geometry":False,
            "new_ids":0,"events":0,"items":0,"transfers":0,"native":False,"installed":False,"synthetic_trace_only":True}


def expected_roof(attempt="qa-A"):
    return tuple(Moment(attempt,*x) for x in ORDER)


class Contract(unittest.TestCase):
    def setUp(self):
        self.first=first.observation_case()
        self.lift=lift.synthetic()
        self.roof=expected_roof()

    def call(self):
        return audit_rooftop("qa-A",self.first,self.lift,self.roof)

    def changed(self,idx,pattern,**change):
        slots=list(self.roof)
        slots[idx]=replace(slots[idx],**change)
        with self.assertRaisesRegex(ValueError,pattern):
            audit_rooftop("qa-A",self.first,self.lift,tuple(slots))

    def test_exact_win_path_inert_no_loss_policy(self):
        a=self.call()
        self.assertEqual(a,self.call())
        self.assertTrue(a["subsequent_hotel_return_observed"])
        self.assertFalse(a["loss_exit_verified"] or a["retry_policy_verified"] or a["return_performed"] or a["cup_advanced"])
        self.assertEqual((a["battles_started"],a["items"],a["transfers"],a["new_ids"]),(0,0,0,0))

    def test_no_roof_clear_without_verified_ascent(self):
        self.lift=self.lift[:-1]
        with self.assertRaisesRegex(ValueError,"observed top arrival"):
            self.call()

    def test_no_stale_rooftop_or_lift_receipt(self):
        self.changed(1,"another attempt",attempt="qa-earlier")
        self.lift=lift.synthetic("qa-earlier")
        with self.assertRaisesRegex(ValueError,"foreign attempt"):
            self.call()

    def test_no_skip_meeting_or_early_return(self):
        self.roof=(self.roof[0],self.roof[1],self.roof[3],self.roof[2])
        with self.assertRaisesRegex(ValueError,"invalid rooftop order"):
            self.call()
        self.roof=expected_roof()[:2]+expected_roof()[3:]
        with self.assertRaisesRegex(ValueError,"full win-path"):
            self.call()

    def test_loss_abort_blackout_do_not_validate_postwin_even_if_next_events_present(self):
        for result in ("lost","aborted","blackout"):
            with self.subTest(result=result):
                self.changed(1,"invalid rooftop order",outcome=result)

    def test_hop_is_not_a_lift_partner_in_the_rooftop_single(self):
        self.changed(1,"solo fight",active_partner="hop")
        self.changed(1,"exact roster",opponent_roster=ROSTER[:-1]+(("GARBODOR",51),))

    def test_do_not_claim_ordinary_postgame_retry_or_cup_transfer(self):
        self.changed(1,"invalid rooftop order",place="battle_tower_postgame")
        self.changed(3,"invalid rooftop order",place="wyndon_stadium")
        self.changed(3,"live battle",mutates_runtime=True)


if __name__=="__main__":
    yard.reservations(read("extended_registry.json"),read("galar_lab_candidate.json"))
    first.still_inert(first.preserve_yard(read("galar_route05_source_roles.json")))
    print(json.dumps(audit_rooftop("qa-A",first.observation_case(),lift.synthetic(),expected_roof()),sort_keys=True))
    unittest.main(verbosity=2)
