import unittest
from dataclasses import replace

from paldea_a13at_zero_lab_guardian_farewell import Evidence, Observed, SCENE, compare


SCARLET = (
    Observed("rival_defeated", "protocol_guardian", "koraidon"),
    Observed("postbattle_dialogue_resumed", "ai_sada", "own_voice"),
    Observed("goodbye", "ai_sada", "arven_and_group"),
    Observed("time_machine_departure_shown", "ai_sada", "ancient_past"),
)
VIOLET = (
    Observed("rival_defeated", "protocol_guardian", "miraidon"),
    Observed("postbattle_dialogue_resumed", "ai_turo", "own_voice"),
    Observed("goodbye", "ai_turo", "arven_and_group"),
    Observed("time_machine_departure_shown", "ai_turo", "future"),
)


class FarewellEvidenceTests(unittest.TestCase):
    def test_complete_per_edition(self):
        for edition, trace in (("scarlet", SCARLET), ("violet", VIOLET)):
            with self.subTest(edition=edition):
                self.assertIs(compare(SCENE, edition, trace), Evidence.DEPARTURE)

    def test_each_prefix_stops_at_last_observation(self):
        statuses = (
            Evidence.NONE, Evidence.GUARDIAN_WON, Evidence.AI_RESUMED,
            Evidence.FAREWELL,
        )
        for edition, trace in (("scarlet", SCARLET), ("violet", VIOLET)):
            for length, status in enumerate(statuses):
                with self.subTest(edition=edition, length=length):
                    self.assertIs(compare(SCENE, edition, trace[:length]), status)

    def test_partner_is_not_rival_nor_is_first_ai_win(self):
        for row in (
            replace(SCARLET[0], actor="player_partner"),
            Observed("first_ai_defeated", "ai_sada", "roaring_moon"),
            Observed("partner_survived", "player_partner", "koraidon"),
        ):
            with self.subTest(row=row):
                self.assertIs(compare(SCENE, "scarlet", (row,)), Evidence.OUT_OF_SCOPE)

    def test_no_edition_crossover(self):
        for trace in (
            VIOLET,
            (SCARLET[0], VIOLET[1]),
            SCARLET[:3] + (replace(SCARLET[3], detail="future"),),
            SCARLET[:3] + (replace(SCARLET[3], detail=""),),
        ):
            with self.subTest(trace=trace):
                self.assertIs(compare(SCENE, "scarlet", trace), Evidence.OUT_OF_SCOPE)

    def test_goodbye_is_not_departure_and_cannot_be_skipped(self):
        for trace in (SCARLET[:2] + SCARLET[3:], SCARLET[2:],
                      SCARLET[:3] + (SCARLET[2],), SCARLET + (SCARLET[-1],)):
            self.assertIs(compare(SCENE, "scarlet", trace), Evidence.OUT_OF_SCOPE)

    def test_other_scenes_and_runtime_outcomes_are_not_supported(self):
        for scene in ("dlc_underdepths", "postgame_capture", "first_ai_battle"):
            self.assertIs(compare(scene, "violet", VIOLET), Evidence.OUT_OF_SCOPE)
        for beat in ("machine_disabled", "save_written", "reward_granted", "portal_opened"):
            self.assertIs(compare(SCENE, "violet", VIOLET + (Observed(beat, "", ""),)),
                          Evidence.OUT_OF_SCOPE)
        self.assertIs(compare(SCENE, "unified", ()), Evidence.OUT_OF_SCOPE)
        self.assertIs(compare(SCENE, "violet", list(VIOLET)), Evidence.OUT_OF_SCOPE)


if __name__ == "__main__":
    unittest.main()
