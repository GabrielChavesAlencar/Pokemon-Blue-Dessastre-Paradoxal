from dataclasses import replace
import unittest

import paldea_a14a_league_assessment as qa


BADGES = frozenset(("CORTONDO", "ARTAZON", "CASCARRAFA", "LEVINCIA", "MEDALI",
                    "MONTENEVERA", "ALFORNADA", "GLASEADO"))
VIOLET = tuple(qa.Response(topic, value) for topic, value in zip(
    ("transport", "academy", "visit_purpose", "champion_goal", "difficult_gym",
     "gym_leader", "gym_type", "starter_category", "champion_goal_again", "likes_pokemon"),
    ("RIDE", "UVA", "BECOME_CHAMPION", "FIND_TREASURE", "MONTENEVERA",
     "RYME", "GHOST", "GRASS_CAT", "FIND_TREASURE", "YES"),
))
MOCK = tuple(qa.Response(topic, value) for topic, value in zip(
    ("transport", "starter_type", "champion_motivation", "school_popularity", "league_comment"),
    ("WALK", "WATER", "TEST_SKILLS", "STUDYING", "TOUGH_INTERVIEW"),
))
START = ("league_representative", "seat_with_rika", "rika_checks_gym_badges")
END = ("rika_passes_interview", "rika_points_to_next_room_for_elite_test")
REFUSAL = ("rika_closes_mock_interview", "league_representative_declines_admission")


class Assessment(unittest.TestCase):
    def test_formal_violet_trace_and_scarlet_edition_fixture(self):
        self.assertIs(qa.compare("VIOLET", BADGES, "SPRIGATITO", START, VIOLET, END),
                      qa.Decision.READY_FOR_ELITE_TEST)
        scarlet = list(VIOLET)
        for i, answer in {1: "NARANJA", 4: "CASCARRAFA", 5: "KOFU",
                          6: "WATER", 7: "FIRE_CROC"}.items():
            scarlet[i] = replace(scarlet[i], value=answer)
        self.assertIs(qa.compare("SCARLET", BADGES, "FUECOCO", START, tuple(scarlet), END),
                      qa.Decision.READY_FOR_ELITE_TEST)

    def test_mock_at_six_can_be_observed_but_never_enters_elite_test(self):
        six = BADGES - {"ALFORNADA", "GLASEADO"}
        self.assertIs(qa.compare("VIOLET", six, "QUAXLY", START, MOCK, REFUSAL),
                      qa.Decision.OBSERVED_MOCK_REFUSAL)
        for count in (5, 7, 8):
            badges = frozenset(sorted(BADGES)[:count])
            self.assertIs(qa.compare("VIOLET", badges, "QUAXLY", START, MOCK, REFUSAL),
                          qa.Decision.UNVERIFIED)
        self.assertIs(qa.compare("VIOLET", six, "SPRIGATITO", START, VIOLET, END),
                      qa.Decision.UNVERIFIED)

    def test_reject_wrong_relation_or_answer_without_inventing_failure_sequence(self):
        for index, wrong in ((1, "NARANJA"), (2, "CATCH_POKEMON"), (5, "KOFU"),
                             (6, "WATER"), (7, "FIRE_CROC"), (8, "GET_STRONGER"), (9, "NO")):
            trace = list(VIOLET)
            trace[index] = replace(trace[index], value=wrong)
            self.assertIs(qa.compare("VIOLET", BADGES, "SPRIGATITO", START, tuple(trace), END),
                          qa.Decision.UNVERIFIED)

    def test_no_champion_or_mock_formal_answer_shortcut(self):
        for trace in (VIOLET[:-1], VIOLET[::-1], (*VIOLET, VIOLET[-1]), MOCK):
            self.assertIs(qa.compare("VIOLET", BADGES, "SPRIGATITO", START, trace, END),
                          qa.Decision.UNVERIFIED)

    def test_cannot_turn_spurious_badge_or_duplicate_into_complete_set(self):
        for badges in ((tuple(sorted(BADGES))[:-1] + ("ALFORNADA",)),
                       (BADGES - {"ALFORNADA"}) | {"OTHER"},
                       (BADGES - {"ALFORNADA"})):
            self.assertIs(qa.compare("VIOLET", badges, "SPRIGATITO", START, VIOLET, END),
                          qa.Decision.UNVERIFIED)

    def test_interview_pass_is_not_the_first_fight(self):
        for start, end in ((START[1:], END), (START, END[:1]),
                           (START, (*END, "rika_battle_starts")), (START, REFUSAL)):
            self.assertIs(qa.compare("VIOLET", BADGES, "SPRIGATITO", start, VIOLET, end),
                          qa.Decision.UNVERIFIED)


if __name__ == "__main__":
    unittest.main(verbosity=2)
