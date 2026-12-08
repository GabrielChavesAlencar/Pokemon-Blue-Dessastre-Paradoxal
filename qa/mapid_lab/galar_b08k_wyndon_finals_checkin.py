"""B08k observational contract: post-Oleana hotel evening versus Finals desk.

First-hand gameplay captures before and after the episode boundary:
https://www.youtube.com/watch?v=mF0TQeVN8wo
https://www.youtube.com/watch?v=kV_F1d5UoUI
https://www.youtube.com/watch?v=PNWyhs0sedE
Corroborating source summaries:
https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Sword_and_Shield/Part_17
https://www.thonky.com/pokemon-sword-shield/champion-cup-finals
Hotel evening/staff greeting are not the actual check-in. Hop at the
stairs, approach/staff interaction at the stadium desk, and locker room
arrival are separate observations. Original English event 1670 opens at the
next story evening (B08ae source-text audit), not the device clock. Evidence
does not authorize an
automatic route, real-time wait, assumed escort choice, save policy,
challenge result, or activation of the Finals. All data below is synthetic.
"""
from dataclasses import dataclass, replace
import json
import unittest

from galar_b05e_ballonlea_stadium_shell import role_observation
import galar_b08f_wyndon_stadium_reception as stadium
import galar_b08g_rose_tower_courtyard as yard
import galar_b08h_rose_tower_first_floor_guard as first
import galar_b08i_rose_tower_lift_order as lift
import galar_b08j_oleana_rooftop_order as roof
from galar_postwick_pilot import check
from galar_route05 import read

EXPECTED = (
    ("rondelands_story_hotel","next_story_evening","hotel"),
    ("rondelands_story_hotel","league_staff_greeting_with_hop","league_staff"),
    ("wyndon_stadium_forecourt","hop_at_stairs_seen","hop"),
    ("wyndon_stadium_public_desk","finals_checkin_observed","stadium_reception"),
    ("wyndon_stadium_locker_room","arrival_observed","locker_room"),
)
GEOMETRY = ("9830d0a079071f47aac92e5ec62c7f4463ea65c58142207bd703c4c3e7db76fc",
            "337a1f2052a3c4fc9d73de397a8af9dfa0660f77dcc89555f68b800d48c990a0")


@dataclass(frozen=True)
class Observation:
    attempt: str
    place: str
    event: str
    participant: str
    state_change: bool = False


def audit(attempt, first_floor, ascent, rooftop, sequence):
    previous=roof.audit_rooftop(attempt,first_floor,ascent,rooftop)
    check(previous["subsequent_hotel_return_observed"] and
          previous["post_win_leon_rose_meeting_observed"] and not previous["cup_advanced"],
          "must have the exact post-Oleana return evidence before checking the Finals desk")
    check(type(sequence) is tuple and len(sequence)==len(EXPECTED),
          "a complete distinct hotel, stadium and desk trace is required")
    for obs, wanted in zip(sequence,EXPECTED):
        check(type(obs) is Observation and obs.attempt==attempt, "another attempt cannot provide stadium registration")
        check(obs.state_change is False, "no automatic escort, door, enrollment, move or state change")
        check((obs.place,obs.event,obs.participant)==wanted,
              "wrong location, actor, order or later gate; hotel is not stadium check-in")
    return {"marker":"MAPID_GALAR_B08K_WYNDON_RETURN_AND_FINALS_DESK_SOURCE_OK",
            "observations":len(EXPECTED),"post_oleana_same_attempt":True,"story_evening_is_narrative_only":True,
            "separate_hotel_and_stadium_stages":True,"manual_desk_observation_required":True,
            "locker_arrival_observed":True,"automatic_route_verified":False,"escort_choice_verified":False,
            "registration_applied":False,"locker_opened":False,"cup_advanced":False,"battles_started":0,
            "events":0,"new_ids":0,"transfers":0,"native":False,"installed":False,"synthetic_trace_only":True}


def fixtures(attempt="qa-A"):
    return first.observation_case(attempt),lift.synthetic(attempt),roof.expected_roof(attempt),\
        tuple(Observation(attempt,*e) for e in EXPECTED)


def verify_precincts():
    e,h=stadium.prior()
    s=stadium.compile_reception(stadium.layout(),role_observation(),e,h)
    check((h["map_sha256"],s["map_sha256"])==GEOMETRY and h["capped_stances"]==3 and s["closed"]==4 and
          not s["registration_service"] and not s["locker_room"] and h["transfers"]==s["transfers"]==0,
          "both exact hotel and reception geometry candidates stay sealed")


class Contract(unittest.TestCase):
    def setUp(self):
        self.first,self.asc,self.top,self.seq=fixtures()

    def run_case(self):
        return audit("qa-A",self.first,self.asc,self.top,self.seq)

    def wrong(self,i,msg,**change):
        seq=list(self.seq)
        seq[i]=replace(seq[i],**change)
        self.seq=tuple(seq)
        with self.assertRaisesRegex(ValueError,msg):
            self.run_case()

    def test_corroborated_observations_do_not_activate_registration(self):
        a=self.run_case()
        self.assertEqual(a,self.run_case())
        self.assertFalse(a["registration_applied"] or a["locker_opened"] or a["automatic_route_verified"] or a["cup_advanced"])
        self.assertEqual((a["new_ids"],a["transfers"],a["battles_started"]),(0,0,0))

    def test_no_registration_before_oleana_win_and_return(self):
        self.top=self.top[:-1]
        with self.assertRaisesRegex(ValueError,"full win-path"):
            self.run_case()

    def test_staff_at_hotel_is_not_the_finals_desk(self):
        self.wrong(3,"hotel is not stadium check-in",place="rondelands_story_hotel",participant="league_staff")

    def test_not_a_realtime_or_generic_day_transition(self):
        for event in ("next_story_morning","device_clock_next_day","elapsed_24_hours"):
            with self.subTest(event=event):
                self.wrong(0,"wrong location",event=event)
        self.seq=fixtures()[-1]
        self.assertTrue(self.run_case()["story_evening_is_narrative_only"])
        self.assertNotIn("morning_is_story_relative",self.run_case())

    def test_preregistration_locker_shortcut_fails(self):
        a=list(self.seq)
        a[3],a[4]=a[4],a[3]
        self.seq=tuple(a)
        with self.assertRaisesRegex(ValueError,"wrong location"):
            self.run_case()

    def test_no_automatic_escort_or_battle(self):
        self.wrong(1,"state change",state_change=True)
        self.seq=fixtures()[-1]
        self.wrong(4,"later gate",event="bede_fight_won")

    def test_no_using_semifinal_checkin_or_stale_receipt(self):
        self.wrong(3,"another attempt",attempt="qa-semifinal")
        self.seq=fixtures()[-1]
        self.wrong(3,"wrong location",event="semifinal_checkin_observed")


if __name__=="__main__":
    yard.reservations(read("extended_registry.json"),read("galar_lab_candidate.json"))
    verify_precincts()
    print(json.dumps(audit("qa-A",*fixtures()),sort_keys=True))
    unittest.main(verbosity=2)
