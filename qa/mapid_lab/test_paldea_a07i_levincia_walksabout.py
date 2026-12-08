import unittest

from paldea_a07i_levincia_walksabout import Evidence, Observation, SCENE, compare


# Independent expected transcription; no import of the production template.
OBSERVED = (
    Observation("gym_test_registration", "levincia_reception"),
    Observation("live_stream_started", "iono_outside_gym"),
    Observation("clavell_confirmed", "street_parasol"),
    Observation("fan_battle_won", "after_first_find"),
    Observation("clavell_confirmed", "pokemon_center_counter"),
    Observation("fan_battle_won", "after_second_find"),
    Observation("clavell_confirmed", "boat_next_to_court"),
    Observation("gym_test_pass_shown", "walksabout"),
    Observation("gym_test_pass_reported", "levincia_reception"),
)
MISCLICK = Observation("wrong_target_selected", "first_feed_other_person")


class WalksaboutTests(unittest.TestCase):
    def test_three_finds_are_not_the_pass_screen_or_its_report(self):
        for n in range(8):
            with self.subTest(n=n):
                self.assertIs(compare(SCENE, OBSERVED[:n]), Evidence.INCOMPLETE)
        self.assertIs(compare(SCENE, OBSERVED[:8]), Evidence.PASSED)
        self.assertIs(compare(SCENE, OBSERVED), Evidence.REPORTED)

    def test_fans_are_between_correct_finds(self):
        for omitted_battle in (3, 5):
            trace = OBSERVED[:omitted_battle] + OBSERVED[omitted_battle + 1:]
            self.assertIs(compare(SCENE, trace), Evidence.OUT_OF_SCOPE)
        swapped = OBSERVED[:3] + (OBSERVED[5],) + OBSERVED[4:5] + (OBSERVED[3],) + OBSERVED[6:]
        self.assertIs(compare(SCENE, swapped), Evidence.OUT_OF_SCOPE)

    def test_first_wrong_target_gives_no_find_and_does_not_poison_later_success(self):
        miss = OBSERVED[:2] + (MISCLICK,)
        self.assertIs(compare(SCENE, miss), Evidence.FIRST_FEED_MISS)
        self.assertIs(compare(SCENE, miss + OBSERVED[3:]), Evidence.OUT_OF_SCOPE)
        self.assertIs(compare(SCENE, miss + OBSERVED[2:]), Evidence.REPORTED)

    def test_duplicate_find_or_report_cannot_add_progress(self):
        self.assertIs(compare(SCENE, OBSERVED[:5] + (OBSERVED[4],) + OBSERVED[5:]),
                      Evidence.OUT_OF_SCOPE)
        self.assertIs(compare(SCENE, OBSERVED + (OBSERVED[-1],)), Evidence.OUT_OF_SCOPE)
        for _ in range(2):
            self.assertIs(compare(SCENE, OBSERVED), Evidence.REPORTED)

    def test_wrong_actor_feed_and_reception_refused(self):
        for index, wrong in (
            (2, Observation("clavell_confirmed", "boat_next_to_court")),
            (4, Observation("other_person_confirmed", "pokemon_center_counter")),
            (8, Observation("gym_test_pass_reported", "iono_outside_gym")),
        ):
            self.assertIs(compare(SCENE, OBSERVED[:index] + (wrong,) + OBSERVED[index + 1:]),
                          Evidence.OUT_OF_SCOPE)

    def test_out_of_scope_claims_never_make_progress(self):
        for scene in ("artazon_sunflora", "postgame_iono_rematch", "dlc"):
            self.assertIs(compare(scene, OBSERVED), Evidence.OUT_OF_SCOPE)
        for beat in ("iono_battle_started", "badge_granted", "map_connected", "save_written"):
            self.assertIs(compare(SCENE, OBSERVED + (Observation(beat, ""),)),
                          Evidence.OUT_OF_SCOPE)
        self.assertIs(compare(SCENE, list(OBSERVED)), Evidence.OUT_OF_SCOPE)


if __name__ == "__main__":
    unittest.main()
