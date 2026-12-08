"""Primary observation fixtures by edition. No game runtime or synthetic damage."""
import unittest

from paldea_a13ap_zero_lab_pedestal import Edition
from paldea_a13ar_zero_lab_paradise_handoff import Legend, LegendaryRole, Role, Scene
from test_paldea_a13ar_zero_lab_paradise_handoff import SCARLET_CAPTURE, VIOLET_CAPTURE
from paldea_a13as_zero_lab_guardian_survival import Actor, Beat, Comparison, Move, Note, compare


def diary(species, heavy_hit):
    ally = LegendaryRole(species, Role.PLAYER_RIDE_PARTNER)
    guardian = LegendaryRole(species, Role.PROTOCOL_GUARDIAN)
    return (
        Note(Beat.BOTH_BATTLERS_PRESENT, guardian, ally),
        Note(Beat.EARLY_TAUNT, guardian, ally, Move.TAUNT),
        Note(Beat.PENNY_SUPPORT, Actor.PENNY, ally),
        Note(Beat.RIVAL_STRONG_HIT, guardian, ally, heavy_hit),
        Note(Beat.PARTNER_STILL_ACTIVE, ally),
        Note(Beat.ARVEN_SUPPORT, Actor.ARVEN, ally),
        Note(Beat.PLAYER_CHOOSES_RECOVERY, Actor.PLAYER, ally),
    )


S = diary(Legend.KORAIDON, Move.GIGA_IMPACT)
V = diary(Legend.MIRAIDON, Move.HYPER_BEAM)


class GuardianSurvivalTest(unittest.TestCase):
    def audit(self, edition, battle, *, handoff=None, scene=Scene.BASE_STORY_MACHINE_CHAMBER):
        if handoff is None:
            handoff = SCARLET_CAPTURE if edition is Edition.SCARLET else VIOLET_CAPTURE
        return compare(edition, scene, handoff, battle)

    def test_primary_capture_sequences(self):
        for edition, trace in ((Edition.SCARLET, S), (Edition.VIOLET, V)):
            self.assertEqual(self.audit(edition, trace), Comparison(7, True, True))

    def test_recovery_not_required_or_automatic(self):
        self.assertEqual(self.audit(Edition.SCARLET, S[:6]), Comparison(6, True, False))
        self.assertEqual(self.audit(Edition.VIOLET, V[:6]), Comparison(6, True, False))
        auto = Note(Beat.AUTOMATIC_RECOVERY_CLAIM, Actor.PLAYER, V[6].target)
        self.assertEqual(self.audit(Edition.VIOLET, V[:6] + (auto,)), Comparison(6, False, False))

    def test_edition_attack_and_actor_roles(self):
        self.assertEqual(self.audit(Edition.VIOLET, S), Comparison())
        cross = Note(Beat.RIVAL_STRONG_HIT, S[3].actor, S[3].target, Move.HYPER_BEAM)
        self.assertEqual(self.audit(Edition.SCARLET, S[:3] + (cross,) + S[4:]), Comparison(3))
        flipped = Note(Beat.RIVAL_STRONG_HIT, S[3].target, S[3].actor, Move.GIGA_IMPACT)
        self.assertEqual(self.audit(Edition.SCARLET, S[:3] + (flipped,) + S[4:]), Comparison(3))
        rival_survives = Note(Beat.PARTNER_STILL_ACTIVE, V[0].actor)
        self.assertEqual(self.audit(Edition.VIOLET, V[:4] + (rival_survives,) + V[5:]), Comparison(4))

    def test_requires_separate_named_protocol_and_successful_deployment(self):
        self.assertEqual(self.audit(Edition.SCARLET, S, handoff=SCARLET_CAPTURE[:-1]), Comparison())
        self.assertEqual(self.audit(Edition.VIOLET, V, handoff=SCARLET_CAPTURE), Comparison())
        for other in (Scene.POSTGAME_CAPTURE, Scene.UNDERDEPTHS):
            self.assertEqual(self.audit(Edition.SCARLET, S, scene=other), Comparison())

    def test_no_scripted_counts_and_no_premature_or_swapped_beat(self):
        for n in range(6):
            self.assertEqual(self.audit(Edition.VIOLET, V[:n]), Comparison(n))
        self.assertEqual(self.audit(Edition.VIOLET, V[:4] + V[5:6] + V[4:5]), Comparison(4))
        self.assertEqual(self.audit(Edition.VIOLET, V[:1] + V[2:]), Comparison(1))
        self.assertEqual(self.audit(Edition.VIOLET, list(V)), Comparison())

    def test_no_victory_or_beyond_boundary_claims(self):
        self.assertEqual(self.audit(Edition.SCARLET, S + S[-1:]), Comparison(7))
        self.assertEqual(self.audit(Edition.VIOLET, V + ("protocol won",)), Comparison(7))


if __name__ == "__main__":
    unittest.main(verbosity=2)
