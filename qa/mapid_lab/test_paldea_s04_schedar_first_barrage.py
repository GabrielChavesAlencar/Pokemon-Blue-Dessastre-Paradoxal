import unittest

import paldea_s04_schedar_first_barrage as stage


class SchedarFirstBarrage(unittest.TestCase):
    def compare(self, **changes):
        data = dict(edition="VIOLET", squad="SCHEDAR", trace=stage.START,
                    guard_lineup=(("HOUNDOUR", 25),), slots=(1, 2, 3),
                    rules=(30, 600), mode="LETS_GO_AUTO_BATTLE",
                    result=stage.Proof(30, True, True))
        data.update(changes)
        return stage.compare(**data)

    def test_guard_and_gate_briefing_are_not_barrage(self):
        for trace, expected in ((stage.GUARD, stage.Decision.GUARD_WIN_WITNESSED),
                                (stage.BRIEFING, stage.Decision.GATE_BRIEFING_WITNESSED)):
            self.assertIs(self.compare(trace=trace, slots=(), rules=None, mode=None,
                                       result=None), expected)
        self.assertIs(self.compare(trace=stage.BRIEFING), stage.Decision.UNVERIFIED)

    def test_barrage_start_and_witnessed_clear_differ(self):
        self.assertIs(self.compare(result=None), stage.Decision.BARRAGE_STARTED)
        self.assertIs(self.compare(), stage.Decision.BARRAGE_CLEAR_WITNESSED)

    def test_no_other_guard_base_or_edition_claim(self):
        for changes in (dict(squad="SEGIN"), dict(edition="SCARLET"),
                        dict(guard_lineup=(("MURKROW", 19),)),
                        dict(guard_lineup=(("HOUNDOUR", 26),)),
                        dict(guard_lineup=(("HOUNDOUR", 25), ("CHARCADET", 25)))):
            with self.subTest(changes=changes):
                self.assertIs(self.compare(**changes), stage.Decision.UNVERIFIED)

    def test_no_skipping_victory_post_guard_scene_or_gate_acceptance(self):
        for index in (1, 2, 3, 4):
            with self.subTest(index=index):
                self.assertIs(self.compare(trace=stage.START[:index]+stage.START[index+1:]),
                              stage.Decision.UNVERIFIED)

    def test_rules_require_three_leading_slots_auto_battle_and_30_in_10(self):
        for changes in (dict(slots=(1, 2)), dict(slots=(2, 3, 4)),
                        dict(rules=(50, 600)), dict(rules=(30, 601)),
                        dict(mode="TRAINER_BATTLE")):
            with self.subTest(changes=changes):
                self.assertIs(self.compare(**changes), stage.Decision.UNVERIFIED)

    def test_29_or_no_proof_of_time_or_completion_cannot_claim_clear(self):
        for result in (stage.Proof(29, True, True), stage.Proof(31, True, True),
                       stage.Proof(30, False, True), stage.Proof(30, True, False),
                       stage.Proof(30, 1, True)):
            with self.subTest(result=result):
                self.assertIs(self.compare(result=result), stage.Decision.UNVERIFIED)


if __name__ == "__main__":
    unittest.main()
