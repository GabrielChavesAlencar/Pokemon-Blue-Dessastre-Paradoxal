import unittest
from dataclasses import replace

import paldea_a13at_zero_lab_guardian_farewell as ending
import paldea_z13_zero_lab_machine_shutdown as machine
import paldea_z14_the_way_home_ending as z
import test_paldea_z13_zero_lab_machine_shutdown as fixtures


class TheWayHomeEnding(unittest.TestCase):
    def setUp(self):
        self.machine = fixtures.MachineShutdown()
        self.machine.setUp()

    def stopped(self, edition):
        return dict(prior=self.machine.victory(edition), edition=edition, scene=ending.SCENE,
                    dialogue=ending.expected(edition.lower())[1:],
                    explanation=machine.REBOOT_LINK, aftermath=machine.MACHINE_STOP)

    def check(self, edition="VIOLET", **changes):
        args = dict(prior=self.stopped(edition), edition=edition)
        args.update(changes)
        return z.compare(**args)

    def test_departure_without_confirmed_shutdown_and_wrong_edition_refused(self):
        self.assertIs(self.check(prior=dict(self.stopped("VIOLET"), aftermath=()),
                                 observations=(z.RETURN,)), z.Decision.UNVERIFIED)
        self.assertIs(self.check(prior=self.stopped("SCARLET")), z.Decision.UNVERIFIED)

    def test_machine_outcome_return_and_detour_are_distinct(self):
        for version in z.CREDITS_BY_EDITION:
            with self.subTest(version=version):
                self.assertIs(self.check(version), z.Decision.ZERO_LAB_CLOSED_ONLY)
                self.assertIs(self.check(version, observations=(z.RETURN,)), z.Decision.RETURN_SCENE)
                self.assertIs(self.check(version, observations=(z.RETURN, z.DETOUR)),
                              z.Decision.DETOUR_SHOWN)

    def test_violet_close_card_is_not_the_first_card_or_other_arc(self):
        prefix = (z.RETURN, z.DETOUR)
        self.assertIs(self.check(observations=(*prefix, z.CLEAR)), z.Decision.CHAPTER_CLEAR_CARD_SHOWN)
        for fake in (replace(z.CLEAR, detail="opening"), replace(z.CLEAR, actor="victory_road")):
            self.assertIs(self.check(observations=(*prefix, fake)), z.Decision.UNVERIFIED)
        self.assertIs(self.check("SCARLET", observations=(*prefix, z.CLEAR)), z.Decision.UNVERIFIED)

    def test_credits_order_per_recorded_edition(self):
        for version, trace in z.CREDITS_BY_EDITION.items():
            with self.subTest(version=version):
                self.assertIs(self.check(version, observations=trace), z.Decision.CREDITS_SHOWN)
                self.assertIs(self.check(version, observations=(z.CREDITS,)), z.Decision.UNVERIFIED)
                self.assertIs(self.check(version, observations=trace[:-1] + (trace[-1], trace[-1])),
                              z.Decision.UNVERIFIED)
        self.assertIs(self.check(observations=z.CREDITS_BY_EDITION["SCARLET"]), z.Decision.UNVERIFIED)

    def test_return_scene_does_not_prove_door_or_first_player_control(self):
        for fake in ("first_controlled_tile", "manual_exit", "automatic_warp"):
            self.assertIs(self.check(observations=(replace(z.RETURN, detail=fake),)), z.Decision.UNVERIFIED)

    def test_credits_do_not_infer_save_postgame_or_dlc(self):
        trace = z.CREDITS_BY_EDITION["VIOLET"]
        for event in ("auto_save", "dorm_control", "rematch_unlocked", "second_guardian_caught",
                      "dlc_epilogue_complete"):
            self.assertIs(self.check(observations=(*trace, z.Observation(event, "player", "observed"))),
                          z.Decision.UNVERIFIED)
