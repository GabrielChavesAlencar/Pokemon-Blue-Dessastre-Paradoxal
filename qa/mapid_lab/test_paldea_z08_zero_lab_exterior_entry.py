import unittest
from test_paldea_z07_fourth_research_station import first_three
import paldea_z07_fourth_research_station as fourth
import paldea_z08_zero_lab_exterior_entry as z


def all_panels(edition, **changes):
    data = dict(prior=first_three(edition), edition=edition, trace=fourth.PANEL,
                caller=fourth.PROFESSOR[edition], released=(1, 2, 3, 4))
    data.update(changes)
    return data


class ZeroLabExteriorEntry(unittest.TestCase):
    def check(self, edition="VIOLET", **changes):
        mount, foes = z.VARIANTS[edition]
        data = dict(prior=all_panels(edition), edition=edition, trace=z.ENTER,
                    mounts=(("PLAYER_MOUNT", mount), ("OTHER_INDIVIDUAL", mount)),
                    encounters=tuple((partner, foe, 64) for partner, foe in zip(z.PARTNERS, foes)))
        data.update(changes)
        return z.compare(**data)

    def test_fourth_panel_is_not_the_arrival_or_door(self):
        self.assertIs(self.check(trace=(), mounts=None, encounters=()), z.Decision.UNVERIFIED)
        for trace, decision in ((z.ARRIVAL, z.Decision.EXTERIOR_REACHED), (z.OPEN, z.Decision.DOOR_OPEN)):
            self.assertIs(self.check(trace=trace, mounts=None, encounters=()), decision)
        self.assertIs(self.check(prior=all_panels("VIOLET", trace=fourth.CALL, released=None)),
                      z.Decision.UNVERIFIED)

    def test_observed_three_wins_by_edition_before_entry(self):
        for edition in ("SCARLET", "VIOLET"):
            self.assertIs(self.check(edition, trace=z.WAVE), z.Decision.EXTERIOR_CLEARED)
            self.assertIs(self.check(edition), z.Decision.PLAYER_ENTRY)

    def test_other_legendary_entering_is_not_player_entering_or_a_battle(self):
        self.assertIs(self.check(trace=z.WAVE[:len(z.OPEN)+1]), z.Decision.UNVERIFIED)
        self.assertIs(self.check(mounts=(("PLAYER_MOUNT", "MIRAIDON"), ("PLAYER_MOUNT", "MIRAIDON"))),
                      z.Decision.UNVERIFIED)
        self.assertIs(self.check(trace=(*z.OPEN, "player_battles_other_miraidon", *z.ENTER[len(z.OPEN):])),
                      z.Decision.UNVERIFIED)

    def test_species_partners_order_and_levels_are_edition_specific(self):
        for encounters in ((("NEMONA", "IRON_TREADS", 62), ("PENNY", "IRON_HANDS", 64), ("ARVEN", "IRON_JUGULIS", 64)),
                           (("ARVEN", "IRON_TREADS", 64), ("PENNY", "IRON_HANDS", 64), ("NEMONA", "IRON_JUGULIS", 64)),
                           (("NEMONA", "GREAT_TUSK", 64), ("PENNY", "BRUTE_BONNET", 64), ("ARVEN", "FLUTTER_MANE", 64))):
            self.assertIs(self.check(encounters=encounters), z.Decision.UNVERIFIED)

    def test_skipped_opening_or_win_cannot_credit_entry(self):
        for trace in ((*z.ARRIVAL, *z.ENTER[len(z.OPEN):]),
                      (*z.OPEN, *z.ENTER[len(z.WAVE):]),
                      tuple("lose_with_penny" if event == "win_with_penny" else event for event in z.ENTER)):
            self.assertIs(self.check(trace=trace), z.Decision.UNVERIFIED)

    def test_no_interiors_or_repeat_entry(self):
        for extra in ("professor_reveals_identity", "use_zero_lab_elevator", "ai_battle", z.ENTER[-1]):
            self.assertIs(self.check(trace=(*z.ENTER, extra)), z.Decision.UNVERIFIED)
