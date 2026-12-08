from dataclasses import replace
import unittest

from test_paldea_z09_zero_lab_ai_preparation import entered
from test_paldea_a13ap_zero_lab_pedestal import PedestalBoundaryTest
from test_paldea_a13aq_zero_lab_first_ai import FirstAIRosterTest
import paldea_a13ap_zero_lab_pedestal as pedestal
import paldea_z09_zero_lab_ai_preparation as prep
import paldea_z10_first_ai_battle_boundaries as z


def ready(edition, **changes):
    ai, other, book, era = prep.VARIANTS[edition]
    data = dict(prior=entered(edition), edition=edition, trace=prep.PREPARATION,
                identity=(ai, ("OTHER_INDIVIDUAL", other), "ORIGINAL_PROFESSOR"),
                era=era, preparation=(book, "TIME_MACHINE_PEDESTAL", "NOT_PLACED"))
    data.update(changes)
    return data


class FirstAIBoundaries(unittest.TestCase):
    def setUp(self):
        self.teams = FirstAIRosterTest()
        self.teams.setUp()

    def check(self, edition="VIOLET", **changes):
        edition_enum, opponent = z.VERSIONS[edition]
        data = dict(prior=ready(edition), edition=edition, site=pedestal.Site.STORY_PEDESTAL,
                    opponent=opponent, notes=PedestalBoundaryTest.FIXTURES[edition_enum],
                    result=z.WIN, team=self.teams.v1 if edition == "VIOLET" else self.teams.s1)
        data.update(changes)
        return z.compare(**data)

    def test_book_placement_is_after_preparation_and_before_first_battle(self):
        notes = PedestalBoundaryTest.FIXTURES[pedestal.Edition.VIOLET]
        self.assertIs(self.check(notes=notes[:2], result=(), team=()), z.Decision.BOOK_INSERTED)
        self.assertIs(self.check(notes=notes[:2], result=z.START, team=()), z.Decision.UNVERIFIED)
        self.assertIs(self.check(prior=ready("VIOLET", trace=prep.LOWEST, preparation=None)),
                      z.Decision.UNVERIFIED)

    def test_beginning_is_distinct_from_victory_or_active_protocol(self):
        self.assertIs(self.check(result=z.START, team=()), z.Decision.FIRST_AI_STARTED)
        self.assertIs(self.check(result=z.START), z.Decision.UNVERIFIED)
        self.assertIs(self.check(result=z.WIN, team=()), z.Decision.UNVERIFIED)
        self.assertIs(self.check(opponent=pedestal.Opponent.PARADISE_PROTOCOL), z.Decision.UNVERIFIED)

    def test_verified_roster_in_both_documented_orders_per_edition(self):
        for edition, teams in (("VIOLET", (self.teams.v1, self.teams.v2)),
                               ("SCARLET", (self.teams.s1, self.teams.s2))):
            for team in teams:
                self.assertIs(self.check(edition, team=team), z.Decision.FIRST_AI_VICTORY)

    def test_wrong_team_or_unknown_order_not_authenticated_here(self):
        team = self.teams.v1
        for wrong in (self.teams.s1, team[:-1], team[:-1] + (replace(team[-1], level=66),),
                      team[:1] + team[2:3] + team[1:2] + team[3:]):
            self.assertIs(self.check(team=wrong), z.Decision.UNVERIFIED)

    def test_wrong_book_site_and_denied_confirmation(self):
        notes = PedestalBoundaryTest.FIXTURES[pedestal.Edition.VIOLET]
        self.assertIs(self.check(notes=PedestalBoundaryTest.FIXTURES[pedestal.Edition.SCARLET]),
                      z.Decision.UNVERIFIED)
        self.assertIs(self.check(site=pedestal.Site.UNDERDEPTHS), z.Decision.UNVERIFIED)
        self.assertIs(self.check(notes=notes[:1] + (replace(notes[1], affirmative=False),) + notes[2:]),
                      z.Decision.UNVERIFIED)

    def test_no_result_for_loss_protocol_or_final_game_state(self):
        self.assertIs(self.check(result=(*z.START, "player_loses")), z.Decision.UNVERIFIED)
        for extra in ("paradise_protection_activates", "guardian_battle", "time_machine_stops_permanently",
                      "the_way_home_completed", z.WIN[-1]):
            self.assertIs(self.check(result=(*z.WIN, extra)), z.Decision.UNVERIFIED)
