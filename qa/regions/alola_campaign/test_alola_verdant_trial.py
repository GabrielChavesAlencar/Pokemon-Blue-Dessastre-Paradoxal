import unittest

from alola_verdant_trial import Attempt, CONTRACT, TRACE, VerdantTrial
from al00_baseline import LAB, check
import json


class VerdantTrialTest(unittest.TestCase):
    def test_read_only_reference(self):
        read = lambda name: json.loads((LAB / name).read_text(encoding="utf-8"))
        registry = read("extended_registry.json")
        check(read("alola_lab_candidate.json"), registry)
        self.assertEqual(registry["maps"]["alola:usum:verdant_cavern"]["id"], 6032)
        self.assertEqual(CONTRACT["reference_id"], 6032)
        self.assertEqual(CONTRACT["patch_scope"], "reference_only")
        self.assertIs(CONTRACT["candidate_only"], True)
        self.assertIs(CONTRACT["staged"], False)
        self.assertIs(CONTRACT["active"], False)

    def test_wrong_edition(self):
        with self.assertRaises(ValueError):
            VerdantTrial("SUN")

    def test_owned_sequence_loss_retry_and_one_reward_in_both_editions(self):
        variants = {
            "ULTRA_SUN": (("YUNGOOS", 0, 11), ("GUMSHOOS", 0, 11),
                          ("GUMSHOOS", 0, 12), ("YUNGOOS", 0, 10)),
            "ULTRA_MOON": (("RATTATA", 1, 11), ("RATICATE", 1, 11),
                           ("RATICATE", 1, 12), ("RATTATA", 1, 10)),
        }
        self.assertEqual(TRACE, ("den_first", "den_second", "team_skull",
                                 "den_final", "totem"))
        for edition, (base, final, totem, ally) in variants.items():
            trial = VerdantTrial(edition)
            bag = []

            def grant(item, qty):
                bag.extend([item] * qty)
                self.assertFalse(trial.claim(event="ilima_reward", grant=grant))
                return True

            self.assertFalse(trial.resolve(None, result="win", opponent=base))
            for i, (event, expected) in enumerate(zip(
                    TRACE, (base, base, ("DROWZEE", 0, 11), final, totem))):
                with self.subTest(edition=edition, step=event):
                    self.assertEqual(trial.next_event, event)
                    self.assertIsNone(trial.begin(local_story=False, event=event))
                    self.assertIsNone(trial.begin(local_story=True,
                                                  event=TRACE[(i + 1) % len(TRACE)]))
                    self.assertFalse(trial.claim(event="ilima_reward", grant=grant))
                    for failed_result in ("loss", "escape"):
                        attempt = trial.begin(local_story=True, event=event)
                        self.assertEqual(attempt.opponent, expected)
                        self.assertEqual(attempt.ally, ally if event == "totem" else None)
                        forged = Attempt(event, attempt.opponent, attempt.ally)
                        self.assertFalse(trial.resolve(forged, result="win", opponent=expected))
                        self.assertFalse(trial.resolve(attempt, result="win",
                                                       opponent=("RATTATA", 0, 1)))
                        self.assertIsNone(trial.begin(local_story=True, event=event))
                        self.assertTrue(trial.resolve(attempt, result=failed_result,
                                                      opponent=expected))
                        self.assertEqual(trial.next_event, event)
                        self.assertFalse(trial.resolve(attempt, result="win", opponent=expected))
                    attempt = trial.begin(local_story=True, event=event)
                    self.assertTrue(trial.resolve(attempt, result="win", opponent=expected))
                    self.assertFalse(trial.resolve(attempt, result="win", opponent=expected))
                    self.assertEqual(bag, [])
            self.assertIsNone(trial.next_event)
            self.assertIsNone(trial.begin(local_story=True, event=None))
            self.assertFalse(trial.claim(event="route_exit", grant=grant))
            self.assertFalse(trial.claim(event="ilima_reward", grant=lambda *_: False))
            self.assertTrue(trial.claim(event="ilima_reward", grant=grant))
            self.assertFalse(trial.claim(event="ilima_reward", grant=grant))
            self.assertEqual(bag, ["NORMALIUMZ"])
