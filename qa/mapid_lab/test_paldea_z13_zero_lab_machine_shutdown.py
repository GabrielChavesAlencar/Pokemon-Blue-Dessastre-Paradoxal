import unittest

import paldea_a13at_zero_lab_guardian_farewell as ending
import paldea_z12_paradise_guardian_victory as duel
import paldea_z13_zero_lab_machine_shutdown as z
import test_paldea_z12_paradise_guardian_victory as fixtures


class MachineShutdown(unittest.TestCase):
    def setUp(self):
        self.guardian = fixtures.GuardianVictory()
        self.guardian.setUp()

    def victory(self, edition):
        return dict(prior=self.guardian.deployed(edition), edition=edition,
                    finish=duel.WITNESSED_SEGMENTS[edition],
                    result=ending.expected(edition.lower())[:1])

    def check(self, edition="VIOLET", **changes):
        args = dict(prior=self.victory(edition), edition=edition, scene=ending.SCENE)
        args.update(changes)
        return z.compare(**args)

    def test_first_ai_result_or_guardian_attack_does_not_start_after_battle(self):
        for result in ((), ("first_ai_victory",)):
            prior = dict(self.victory("VIOLET"), result=result)
            self.assertIs(self.check(prior=prior), z.Decision.UNVERIFIED)
        self.assertIs(self.check(prior=self.victory("SCARLET")), z.Decision.UNVERIFIED)

    def test_dialogue_and_reboot_link_are_separate_from_guardian_victory(self):
        self.assertIs(self.check(), z.Decision.GUARDIAN_VICTORY_ONLY)
        first = ending.expected("violet")[1:2]
        self.assertIs(self.check(dialogue=first), z.Decision.AI_RESUMED)
        self.assertIs(self.check(dialogue=first, explanation=z.REBOOT_LINK),
                      z.Decision.REBOOT_LINK_EXPLAINED)

    def test_correct_farewell_departure_and_shutdown_in_both_editions(self):
        for edition in ("SCARLET", "VIOLET"):
            with self.subTest(edition=edition):
                trace = ending.expected(edition.lower())[1:]
                self.assertIs(self.check(edition, dialogue=trace[:-1], explanation=z.REBOOT_LINK),
                              z.Decision.AI_FAREWELL)
                self.assertIs(self.check(edition, dialogue=trace, explanation=z.REBOOT_LINK),
                              z.Decision.AI_DEPARTURE)
                self.assertIs(self.check(edition, dialogue=trace, explanation=z.REBOOT_LINK,
                                         aftermath=z.MACHINE_STOP), z.Decision.MACHINE_SHUTDOWN_OBSERVED)

    def test_wrong_ai_or_destination_is_not_transferable_between_editions(self):
        v, s = ending.expected("violet"), ending.expected("scarlet")
        wrong_time = ending.Observed(v[-1].beat, v[-1].actor, s[-1].detail)
        for bad in (s[1:], (*v[1:3], wrong_time)):
            self.assertIs(self.check(dialogue=bad, explanation=z.REBOOT_LINK,
                                     aftermath=z.MACHINE_STOP), z.Decision.UNVERIFIED)

    def test_missing_link_premature_shutdown_and_false_initial_darkness(self):
        v = ending.expected("violet")[1:]
        for dialogue, explanation, aftermath in (
            (v, (), z.MACHINE_STOP), (v[:-1], z.REBOOT_LINK, z.MACHINE_STOP),
            (v, z.REBOOT_LINK, ("temporary_darkness_after_first_ai_battle",)),
            (v, z.REBOOT_LINK, z.MACHINE_STOP * 2)):
            self.assertIs(self.check(dialogue=dialogue, explanation=explanation, aftermath=aftermath),
                          z.Decision.UNVERIFIED)

    def test_return_credits_card_and_save_outside_this_stage(self):
        v = ending.expected("violet")[1:]
        for step in ("group_exits", "credits", "the_way_home_clear_card", "game_saved",
                     "other_legendary_catchable"):
            self.assertIs(self.check(dialogue=v, explanation=z.REBOOT_LINK,
                                     aftermath=(*z.MACHINE_STOP, step)), z.Decision.UNVERIFIED)
