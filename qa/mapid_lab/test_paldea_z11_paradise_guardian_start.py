from dataclasses import replace
import unittest

from test_paldea_z10_first_ai_battle_boundaries import ready
from test_paldea_a13ap_zero_lab_pedestal import PedestalBoundaryTest
from test_paldea_a13aq_zero_lab_first_ai import FirstAIRosterTest
from test_paldea_a13ar_zero_lab_paradise_handoff import SCARLET_CAPTURE, VIOLET_CAPTURE
import paldea_a13ar_zero_lab_paradise_handoff as h
import paldea_z10_first_ai_battle_boundaries as first
import paldea_z11_paradise_guardian_start as z


class ParadiseGuardianStart(unittest.TestCase):
    def setUp(self):
        self.teams = FirstAIRosterTest()
        self.teams.setUp()

    def victory(self, edition, **changes):
        version, foe = first.VERSIONS[edition]
        data = dict(prior=ready(edition), edition=edition, site=first.pedestal.Site.STORY_PEDESTAL,
                    opponent=foe, notes=PedestalBoundaryTest.FIXTURES[version], result=first.WIN,
                    team=self.teams.s1 if edition == "SCARLET" else self.teams.v1)
        data.update(changes)
        return data

    def check(self, edition="VIOLET", **changes):
        data = dict(prior=self.victory(edition), edition=edition,
                    scene=h.Scene.BASE_STORY_MACHINE_CHAMBER, interlude=z.INTERLUDE,
                    notes=SCARLET_CAPTURE if edition == "SCARLET" else VIOLET_CAPTURE)
        data.update(changes)
        return z.compare(**data)

    def test_separate_encounter_requires_first_ai_victory_and_reunion(self):
        self.assertIs(self.check(notes=()), z.Decision.REUNION)
        for prior in (self.victory("VIOLET", result=first.START, team=()),
                      self.victory("VIOLET", result=(*first.START, "player_loses")),
                      self.victory("SCARLET")):
            self.assertIs(self.check(prior=prior), z.Decision.UNVERIFIED)
        self.assertIs(self.check(interlude=()), z.Decision.UNVERIFIED)

    def test_witnessed_checkpoints_for_both_editions(self):
        for edition, notes in (("SCARLET", SCARLET_CAPTURE), ("VIOLET", VIOLET_CAPTURE)):
            for length, stage in ((2, z.Decision.PROTOCOL_ANNOUNCED), (5, z.Decision.ORDINARY_PARTY_BLOCKED),
                                  (6, z.Decision.RIDE_SLOT_SELECTED), (7, z.Decision.GUARDIAN_CONFRONTATION_STARTED)):
                with self.subTest(edition=edition, length=length):
                    self.assertIs(self.check(edition, notes=notes[:length]), stage)

    def test_wrong_lock_id_does_not_get_credit(self):
        v = VIOLET_CAPTURE
        self.assertIs(self.check(notes=(*v[:2], SCARLET_CAPTURE[2], *v[3:])), z.Decision.UNVERIFIED)
        self.assertIs(self.check(notes=v[:2] + v[3:]), z.Decision.UNVERIFIED)

    def test_guardian_role_and_party_cannot_substitute_for_own_mount(self):
        v = VIOLET_CAPTURE
        bad = (replace(v[5], subject=v[3].subject), replace(v[5], subject=h.Role.PLAYER_ORDINARY_PARTY))
        for note in bad:
            self.assertIs(self.check(notes=(*v[:5], note, v[6])), z.Decision.UNVERIFIED)
        self.assertIs(self.check(notes=v[:5] + v[6:]), z.Decision.UNVERIFIED)

    def test_other_scene_postgame_and_cross_edition_refused(self):
        for scene in (h.Scene.UNDERDEPTHS, h.Scene.POSTGAME_CAPTURE):
            self.assertIs(self.check(scene=scene), z.Decision.UNVERIFIED)
        self.assertIs(self.check(notes=SCARLET_CAPTURE), z.Decision.UNVERIFIED)

    def test_no_attack_loss_protocol_win_or_game_completion_in_receipt(self):
        for extra in ("first_guardian_attack", "survival", "guardian_loses", "player_loses",
                      "the_way_home_completed", VIOLET_CAPTURE[-1]):
            self.assertIs(self.check(notes=(*VIOLET_CAPTURE, extra)), z.Decision.UNVERIFIED)
