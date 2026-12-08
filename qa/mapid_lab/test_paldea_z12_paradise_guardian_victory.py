import unittest

import paldea_a13as_zero_lab_guardian_survival as survival
import paldea_a13at_zero_lab_guardian_farewell as ending
import paldea_z11_paradise_guardian_start as start
import paldea_z12_paradise_guardian_victory as z
import test_paldea_z11_paradise_guardian_start as fixtures


class GuardianVictory(unittest.TestCase):
    def setUp(self):
        self.guardian = fixtures.ParadiseGuardianStart()
        self.guardian.setUp()

    def deployed(self, edition):
        return dict(prior=self.guardian.victory(edition), edition=edition,
                    scene=fixtures.h.Scene.BASE_STORY_MACHINE_CHAMBER, interlude=start.INTERLUDE,
                    notes=fixtures.SCARLET_CAPTURE if edition == "SCARLET" else fixtures.VIOLET_CAPTURE)

    def check(self, edition="SCARLET", **changes):
        args = dict(prior=self.deployed(edition), edition=edition)
        args.update(changes)
        return z.compare(**args)

    def test_ride_slot_alone_and_cross_edition_refused(self):
        prior = self.deployed("SCARLET")
        prior["notes"] = prior["notes"][:-1]
        self.assertIs(self.check(prior=prior), z.Decision.UNVERIFIED)
        self.assertIs(self.check(prior=self.deployed("VIOLET")), z.Decision.UNVERIFIED)

    def test_early_survival_does_not_count_as_victory(self):
        for version in z.WITNESSED_SEGMENTS:
            with self.subTest(version=version):
                early = survival._candidate(start.first.VERSIONS[version][0])[:6]
                self.assertIs(self.check(version), z.Decision.DUEL_STARTED)
                self.assertIs(self.check(version, early=early), z.Decision.EARLY_SURVIVAL_OBSERVED)
                self.assertIs(self.check(version, early=early[:-1]), z.Decision.UNVERIFIED)

    def test_separate_witnessed_choices_and_terastallized_attack(self):
        for version, other in (("SCARLET", "VIOLET"), ("VIOLET", "SCARLET")):
            with self.subTest(version=version):
                finish = z.WITNESSED_SEGMENTS[version]
                self.assertIs(self.check(version, finish=finish), z.Decision.WITNESSED_TERA_ATTACK)
                self.assertIs(self.check(version, finish=z.WITNESSED_SEGMENTS[other]), z.Decision.UNVERIFIED)
                self.assertIs(self.check(version, finish=finish[:-1]), z.Decision.UNVERIFIED)

    def test_direct_rival_defeat_not_just_attacking(self):
        for version in z.WITNESSED_SEGMENTS:
            with self.subTest(version=version):
                result = ending.expected(version.lower())[:1]
                finish = z.WITNESSED_SEGMENTS[version]
                self.assertIs(self.check(version, finish=finish, result=result), z.Decision.GUARDIAN_VICTORY)
                self.assertIs(self.check(version, result=result), z.Decision.UNVERIFIED)

    def test_no_credit_for_loss_role_confusion_or_wrong_species(self):
        rival_fell = ending.expected("scarlet")[0]
        invalid = (ending.Observed("partner_defeated", "player_ride_partner", "koraidon"),
                   ending.Observed("rival_defeated", "player_ride_partner", "koraidon"),
                   ending.expected("violet")[0])
        for attempt in invalid:
            self.assertIs(self.check(finish=z.WITNESSED_SEGMENTS["SCARLET"], result=(attempt,)),
                          z.Decision.UNVERIFIED)
        self.assertIs(self.check(finish=z.WITNESSED_SEGMENTS["SCARLET"], result=[rival_fell]),
                      z.Decision.UNVERIFIED)

    def test_duplicate_and_later_story_events_outside_z12(self):
        actual = ending.expected("scarlet")
        for result in (actual[:2], actual[:3], actual, actual[:1] * 2,
                       (*actual[:1], "machine_shutdown"), (*actual[:1], "credits")):
            self.assertIs(self.check(finish=z.WITNESSED_SEGMENTS["SCARLET"], result=result),
                          z.Decision.UNVERIFIED)
