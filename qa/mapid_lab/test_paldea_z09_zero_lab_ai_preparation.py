import unittest
from test_paldea_z08_zero_lab_exterior_entry import all_panels
import paldea_z08_zero_lab_exterior_entry as exterior
import paldea_z09_zero_lab_ai_preparation as z


def entered(edition, **changes):
    mount, foes = exterior.VARIANTS[edition]
    data = dict(prior=all_panels(edition), edition=edition, trace=exterior.ENTER,
                mounts=(("PLAYER_MOUNT", mount), ("OTHER_INDIVIDUAL", mount)),
                encounters=tuple((partner, foe, 64) for partner, foe in zip(exterior.PARTNERS, foes)))
    data.update(changes)
    return data


class ZeroLabPreparation(unittest.TestCase):
    def check(self, edition="VIOLET", **changes):
        ai, other, book, era = z.VARIANTS[edition]
        data = dict(prior=entered(edition), edition=edition, trace=z.PREPARATION,
                    identity=(ai, ("OTHER_INDIVIDUAL", other), "ORIGINAL_PROFESSOR"),
                    era=era, preparation=(book, "TIME_MACHINE_PEDESTAL", "NOT_PLACED"))
        data.update(changes)
        return z.compare(**data)

    def test_recall_and_disclosure_follow_player_entry(self):
        self.assertIs(self.check(trace=z.DISCLOSURE, era=None, preparation=None),
                      z.Decision.AI_DISCLOSURE)
        self.assertIs(self.check(prior=entered("VIOLET", trace=exterior.WAVE)), z.Decision.UNVERIFIED)
        self.assertIs(self.check(trace=z.DISCLOSURE[1:], era=None, preparation=None),
                      z.Decision.UNVERIFIED)

    def test_do_not_confuse_original_professor_copy_or_players_mount(self):
        for wrong in (("TURO", ("OTHER_INDIVIDUAL", "MIRAIDON"), "ORIGINAL_PROFESSOR"),
                      ("AI_TURO", ("PLAYER_MOUNT", "MIRAIDON"), "ORIGINAL_PROFESSOR"),
                      ("AI_SADA", ("OTHER_INDIVIDUAL", "MIRAIDON"), "ORIGINAL_PROFESSOR")):
            self.assertIs(self.check(identity=wrong), z.Decision.UNVERIFIED)

    def test_elevator_dialogue_arrival_does_not_place_book(self):
        self.assertIs(self.check(trace=z.LOWEST, preparation=None), z.Decision.LOWEST_CHAMBER)
        self.assertIs(self.check(trace=z.LOWEST), z.Decision.UNVERIFIED)
        self.assertIs(self.check(trace=(*z.DISCLOSURE, *z.PREPARATION[len(z.DISCLOSURE)+1:])),
                      z.Decision.UNVERIFIED)

    def test_each_edition_keeps_its_own_era_professor_mount_and_book(self):
        for edition in ("SCARLET", "VIOLET"):
            self.assertIs(self.check(edition), z.Decision.PREPARATION_ONLY)
        self.assertIs(self.check(era="ANCIENT"), z.Decision.UNVERIFIED)
        self.assertIs(self.check(prior=entered("SCARLET")), z.Decision.UNVERIFIED)
        self.assertIs(self.check(preparation=("SCARLET_BOOK", "TIME_MACHINE_PEDESTAL", "NOT_PLACED")),
                      z.Decision.UNVERIFIED)

    def test_preparation_includes_warning_and_is_not_completed_interaction(self):
        self.assertIs(self.check(trace=(*z.PREPARATION[:-2], z.PREPARATION[-1])),
                      z.Decision.UNVERIFIED)
        self.assertIs(self.check(preparation=("VIOLET_BOOK", "TIME_MACHINE_PEDESTAL", "PLACED")),
                      z.Decision.UNVERIFIED)
        self.assertIs(self.check(preparation=("VIOLET_BOOK", "STATION_PANEL", "NOT_PLACED")),
                      z.Decision.UNVERIFIED)

    def test_no_combat_activation_finale_or_duplicate(self):
        for extra in ("book_placed", "ai_override_begins", "battle_begins", "time_machine_stops",
                      "the_way_home_completed", z.PREPARATION[-1]):
            self.assertIs(self.check(trace=(*z.PREPARATION, extra)), z.Decision.UNVERIFIED)
