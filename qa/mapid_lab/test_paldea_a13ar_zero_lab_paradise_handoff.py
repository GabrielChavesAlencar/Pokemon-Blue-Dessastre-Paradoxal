"""Separate source-derived Scarlet and Violet traces; no battle logic is loaded."""
import unittest

from paldea_a13ap_zero_lab_pedestal import Edition, Opponent
from paldea_a13ar_zero_lab_paradise_handoff import (
    Beat, Comparison, Legend, LegendaryRole, Lock, Note, Role, Scene, compare,
)


SCARLET_CAPTURE = (
    Note(Beat.FIRST_AI_DEFEATED, Opponent.SADA),
    Note(Beat.PROTOCOL_NAMED, Opponent.PARADISE_PROTOCOL),
    Note(Beat.BALL_LOCK_ANNOUNCED, Lock.EXCEPT_SADA_ID),
    Note(Beat.GUARDIAN_SENT, LegendaryRole(Legend.KORAIDON, Role.PROTOCOL_GUARDIAN)),
    Note(Beat.ORDINARY_BALL_BLOCKED, Role.PLAYER_ORDINARY_PARTY),
    Note(Beat.RIDE_SLOT_SELECTED, LegendaryRole(Legend.KORAIDON, Role.PLAYER_RIDE_PARTNER)),
    Note(Beat.PARTNER_DEPLOYED, LegendaryRole(Legend.KORAIDON, Role.PLAYER_RIDE_PARTNER)),
)
VIOLET_CAPTURE = (
    Note(Beat.FIRST_AI_DEFEATED, Opponent.TURO),
    Note(Beat.PROTOCOL_NAMED, Opponent.PARADISE_PROTOCOL),
    Note(Beat.BALL_LOCK_ANNOUNCED, Lock.EXCEPT_TURO_ID),
    Note(Beat.GUARDIAN_SENT, LegendaryRole(Legend.MIRAIDON, Role.PROTOCOL_GUARDIAN)),
    Note(Beat.ORDINARY_BALL_BLOCKED, Role.PLAYER_ORDINARY_PARTY),
    Note(Beat.RIDE_SLOT_SELECTED, LegendaryRole(Legend.MIRAIDON, Role.PLAYER_RIDE_PARTNER)),
    Note(Beat.PARTNER_DEPLOYED, LegendaryRole(Legend.MIRAIDON, Role.PLAYER_RIDE_PARTNER)),
)


class ParadiseHandoffTest(unittest.TestCase):
    def audit(self, edition, notes, scene=Scene.BASE_STORY_MACHINE_CHAMBER):
        return compare(edition, scene, notes)

    def test_both_edition_captures(self):
        self.assertEqual(self.audit(Edition.SCARLET, SCARLET_CAPTURE), Comparison(7, True))
        self.assertEqual(self.audit(Edition.VIOLET, VIOLET_CAPTURE), Comparison(7, True))

    def test_first_ai_victory_required_before_protocol(self):
        for edition, trace in ((Edition.SCARLET, SCARLET_CAPTURE), (Edition.VIOLET, VIOLET_CAPTURE)):
            self.assertEqual(self.audit(edition, trace[1:]), Comparison())
            self.assertEqual(self.audit(edition, trace[1:2] + trace[:1] + trace[2:]), Comparison())
            self.assertEqual(self.audit(edition, (Note(Beat.FIRST_AI_DEFEATED,
                                                       Opponent.PARADISE_PROTOCOL),) + trace[1:]), Comparison())

    def test_protocol_has_name_and_correct_professor_id_exception(self):
        v = VIOLET_CAPTURE
        self.assertEqual(self.audit(Edition.VIOLET,
                                    v[:1] + (Note(Beat.PROTOCOL_NAMED, Opponent.TURO),) + v[2:]),
                         Comparison(1, False))
        self.assertEqual(self.audit(Edition.VIOLET, v[:2] + SCARLET_CAPTURE[2:3] + v[3:]),
                         Comparison(2, False))
        self.assertEqual(self.audit(Edition.VIOLET, SCARLET_CAPTURE), Comparison())

    def test_guardian_and_partner_are_distinct_despite_same_species(self):
        for edition, trace, own, rival in (
            (Edition.SCARLET, SCARLET_CAPTURE, Legend.KORAIDON, Legend.MIRAIDON),
            (Edition.VIOLET, VIOLET_CAPTURE, Legend.MIRAIDON, Legend.KORAIDON),
        ):
            player = LegendaryRole(own, Role.PLAYER_RIDE_PARTNER)
            guardian = LegendaryRole(own, Role.PROTOCOL_GUARDIAN)
            for i, bad in ((3, Note(Beat.GUARDIAN_SENT, player)),
                           (5, Note(Beat.RIDE_SLOT_SELECTED, guardian)),
                           (5, Note(Beat.RIDE_SLOT_SELECTED, LegendaryRole(rival, Role.PLAYER_RIDE_PARTNER))),
                           (6, Note(Beat.PARTNER_DEPLOYED, guardian))):
                self.assertEqual(self.audit(edition, trace[:i] + (bad,) + trace[i+1:]),
                                 Comparison(i, False))

    def test_blackout_and_explicit_ride_selection_cannot_be_skipped(self):
        s = SCARLET_CAPTURE
        self.assertEqual(self.audit(Edition.SCARLET, s[:4] + s[5:]), Comparison(4, False))
        self.assertEqual(self.audit(Edition.SCARLET, s[:5] + s[6:]), Comparison(5, False))
        self.assertEqual(self.audit(Edition.SCARLET,
                                    s[:6] + (Note(Beat.PARTNER_DEPLOYED, Role.PLAYER_ORDINARY_PARTY),)),
                         Comparison(6, False))

    def test_partial_replay_later_capture_and_dlc_do_not_confirm(self):
        v = VIOLET_CAPTURE
        for n in range(7):
            self.assertEqual(self.audit(Edition.VIOLET, v[:n]), Comparison(n, False))
        for later in (Scene.UNDERDEPTHS, Scene.POSTGAME_CAPTURE, Scene.BASE_STORY_MACHINE_CHAMBER.value):
            self.assertEqual(self.audit(Edition.VIOLET, v, later), Comparison())
        self.assertEqual(self.audit(Edition.VIOLET, v + v[-1:]), Comparison(7, False))
        self.assertEqual(self.audit(Edition.VIOLET, list(v)), Comparison())


if __name__ == "__main__":
    unittest.main(verbosity=2)
