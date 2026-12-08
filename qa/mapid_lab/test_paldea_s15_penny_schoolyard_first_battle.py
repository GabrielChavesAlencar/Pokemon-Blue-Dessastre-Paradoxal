import unittest
import paldea_s14_clavell_first_academy_battle as clavell
from test_paldea_s14_clavell_first_academy_battle import fifth
import paldea_s15_penny_schoolyard_first_battle as p


def entrance(**changes):
    candidate = dict(prior=fifth(), place="ACADEMY_FRONT_DOOR", opponent="DIRECTOR_CLAVELL",
                     trace=clavell.WIN, starter="FUECOCO", lead=("ORANGURU", 60),
                     reserves=(("ABOMASNOW", 60), ("POLTEAGEIST", 60), ("HOUNDOOM", 60),
                               ("AMOONGUSS", 60)), ace=("QUAQUAVAL", 61, "WATER"))
    candidate.update(changes)
    return candidate


class PennyNightBattle(unittest.TestCase):
    def compare(self, **changes):
        data = dict(prior=entrance(), edition="VIOLET", place="ACADEMY_SCHOOLYARD",
                    scene="AFTER_DARK", opponent="PENNY", recorder="CLIVE", trace=p.BATTLE,
                    lead=p.LEAD, middle=(("VAPOREON", 62), ("JOLTEON", 62),
                                        ("FLAREON", 62), ("LEAFEON", 62)), ace=p.ACE)
        data.update(changes)
        return p.compare(**data)

    def test_requires_exact_clavell_victory_and_retraction(self):
        for trace in (clavell.BATTLE, (*clavell.BATTLE, "player_defeats_clavell")):
            self.assertIs(self.compare(prior=entrance(trace=trace)), p.Decision.UNVERIFIED)

    def test_patio_night_and_distinct_roles(self):
        self.assertIs(self.compare(trace=p.MEETING, lead=None, middle=(), ace=None),
                      p.Decision.NIGHT_MEETING)
        for changes in (dict(scene="DAY"), dict(place="ACADEMY_FRONT_DOOR"),
                        dict(place="ACADEMY_ACE_TOURNAMENT"), dict(opponent="DIRECTOR_CLAVELL"),
                        dict(recorder="PENNY"), dict(recorder=None), dict(edition="SCARLET")):
            self.assertIs(self.compare(**changes), p.Decision.UNVERIFIED)

    def test_penny_revealed_before_clive_records_and_battle(self):
        for trace in ((p.MEETING[0], p.MEETING[2], p.MEETING[1], p.BATTLE[-1]),
                      (*p.MEETING[:2], p.BATTLE[-1]), (*p.MEETING, p.MEETING[-1], p.BATTLE[-1]),
                      p.MEETING):
            self.assertIs(self.compare(trace=trace), p.Decision.UNVERIFIED)

    def test_two_violet_observations_show_non_fixed_middle_order(self):
        self.assertIs(self.compare(), p.Decision.FIRST_ROSTER)
        self.assertIs(self.compare(middle=(("LEAFEON", 62), ("FLAREON", 62),
                                          ("VAPOREON", 62), ("JOLTEON", 62))),
                      p.Decision.FIRST_ROSTER)

    def test_bad_lead_level_tera_and_unseen_lineup(self):
        for changes in (dict(lead=("ESPEON", 62)), dict(ace=("SYLVEON", 62, "FAIRY")),
                        dict(ace=("SYLVEON", 63, "NORMAL")),
                        dict(middle=(("VAPOREON", 63), ("JOLTEON", 62), ("FLAREON", 62), ("LEAFEON", 62))),
                        dict(middle=(("VAPOREON", 62), ("JOLTEON", 62), ("FLAREON", 62), ("GLACEON", 62)))):
            self.assertIs(self.compare(**changes), p.Decision.UNVERIFIED)

    def test_other_orders_unverified_and_no_result_or_later_event(self):
        self.assertIs(self.compare(middle=(("JOLTEON", 62), ("FLAREON", 62),
                                          ("VAPOREON", 62), ("LEAFEON", 62))),
                      p.Decision.UNVERIFIED)
        for event in ("player_defeats_penny", "penny_flashback", "starfall_street_cleared", "area_zero_open"):
            self.assertIs(self.compare(trace=(*p.BATTLE, event)), p.Decision.UNVERIFIED)
