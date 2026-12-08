import unittest

import paldea_a14f_league_geeta_handoff as geeta
import paldea_a14g_geeta_first_recognition as qa
from test_paldea_a14f_league_geeta_handoff import HASSEL, HANDOFF as GEETA_HANDOFF

FIRST_GEETA = dict(first_hassel=HASSEL, handoff=GEETA_HANDOFF, roster=geeta.YUKISIRO_TRACE)


class FirstGeetaRecognition(unittest.TestCase):
    def check(self, post_battle=qa.APPOINTMENT, first_geeta=FIRST_GEETA):
        return qa.compare(first_geeta=first_geeta, post_battle=post_battle)

    def test_victory_rank_and_rival_appointment_are_distinct(self):
        for sequence, expected in ((qa.WON, qa.Decision.BATTLE_WON_ONLY),
                                   (qa.RECOGNIZED, qa.Decision.CHAMPION_RANK_RECOGNIZED),
                                   (qa.APPOINTMENT, qa.Decision.RIVAL_APPOINTMENT_ONLY)):
            self.assertIs(self.check(sequence), expected)

    def test_no_recognition_without_first_win_or_after_loss(self):
        for sequence in ((), qa.RECOGNIZED[1:], ("first_assessment_geeta_lost", *qa.APPOINTMENT[1:]),
                         qa.APPOINTMENT[::-1]):
            self.assertIs(self.check(sequence), qa.Decision.UNVERIFIED)

    def test_wrong_rooftop_or_rematch_not_qualified(self):
        rooftop = {**FIRST_GEETA, "handoff": geeta.ROOFTOP, "roster": ()}
        rematch = {**FIRST_GEETA, "handoff": (*geeta.ROOFTOP, "geeta_rematch")}
        for evidence in (rooftop, rematch):
            self.assertIs(self.check(first_geeta=evidence), qa.Decision.UNVERIFIED)

    def test_rival_meeting_outside_is_not_the_later_fight(self):
        for later in ("nemona_first_champion_battle", "nemona_defeated", "victory_road_complete"):
            self.assertIs(self.check((*qa.APPOINTMENT, later)), qa.Decision.UNVERIFIED)
        wrong_place = (*qa.APPOINTMENT[:2], "nemona_meets_player_in_elite_room", *qa.APPOINTMENT[3:])
        self.assertIs(self.check(wrong_place), qa.Decision.UNVERIFIED)

    def test_rank_does_not_make_player_top_champion(self):
        self.assertIs(self.check((*qa.WON, "player_replaces_geeta_as_top_champion")),
                      qa.Decision.UNVERIFIED)

    def test_no_duplicate_recognition_award_save_or_exact_exit(self):
        for extra in (qa.RECOGNIZED[-1], "inventory_prize", "mandatory_save", "exact_exit_position"):
            self.assertIs(self.check((*qa.APPOINTMENT, extra)), qa.Decision.UNVERIFIED)
