import unittest
import paldea_s13_fifth_base_night_invitation as call
import paldea_s14_clavell_first_academy_battle as c


def fifth(**changes):
    data = dict(edition="VIOLET", boss_wins=("SEGIN", "SCHEDAR", "NAVI", "RUCHBAH", "CAPH"),
                fifth_base="CAPH", trace=call.INVITE, reward=call.REWARD,
                supplies=call.SUPPLY, appointment=call.APPOINTMENT)
    data.update(changes)
    return data


class ClavellAtAcademy(unittest.TestCase):
    def compare(self, **changes):
        data = dict(prior=fifth(), place="ACADEMY_FRONT_DOOR", opponent="DIRECTOR_CLAVELL",
                    trace=c.BATTLE, starter="FUECOCO", lead=("ORANGURU", 60),
                    reserves=(("ABOMASNOW", 60), ("POLTEAGEIST", 60), ("HOUNDOOM", 60),
                              ("AMOONGUSS", 60)), ace=("QUAQUAVAL", 61, "WATER"))
        data.update(changes)
        return c.compare(**data)

    def test_invitation_required_and_clive_reveal_not_a_fight(self):
        self.assertIs(self.compare(prior=fifth(trace=call.CALL)), c.Decision.UNVERIFIED)
        self.assertIs(self.compare(trace=c.INTRO, starter=None, lead=None, reserves=(), ace=None),
                      c.Decision.DOOR_ENCOUNTER)

    def test_starter_selects_two_reserves_and_level_61_tera_ace(self):
        for starter, extras, ace in (
                ("SPRIGATITO", ("AMOONGUSS", "GYARADOS"), ("SKELEDIRGE", 61, "FIRE")),
                ("FUECOCO", ("HOUNDOOM", "AMOONGUSS"), ("QUAQUAVAL", 61, "WATER")),
                ("QUAXLY", ("GYARADOS", "HOUNDOOM"), ("MEOWSCARADA", 61, "GRASS"))):
            with self.subTest(starter=starter):
                reserves = tuple((name, 60) for name in ("ABOMASNOW", "POLTEAGEIST", *extras))
                self.assertIs(self.compare(starter=starter, reserves=reserves, ace=ace),
                              c.Decision.FIRST_ROSTER)
                self.assertIs(self.compare(starter=starter, reserves=reserves[::-1], ace=ace),
                              c.Decision.FIRST_ROSTER)

    def test_wrong_roster_ace_level_tera_and_reused_variant_refused(self):
        for changes in (dict(starter="QUAXLY"), dict(lead=("ORANGURU", 65)),
                        dict(ace=("QUAQUAVAL", 66, "WATER")), dict(ace=("QUAQUAVAL", 61, "FIGHTING")),
                        dict(reserves=(("AMOONGUSS", 60),)*4)):
            self.assertIs(self.compare(**changes), c.Decision.UNVERIFIED)

    def test_not_the_true_cassiopeia_in_schoolyard_or_tournament(self):
        for changes in (dict(place="ACADEMY_SCHOOLYARD"), dict(place="ACADEMY_ACE_TOURNAMENT"),
                        dict(opponent="PENNY"), dict(opponent="CASSIOPEIA")):
            self.assertIs(self.compare(**changes), c.Decision.UNVERIFIED)

    def test_retraction_follows_player_victory_not_the_claim_or_loss(self):
        self.assertIs(self.compare(trace=c.WIN), c.Decision.RETRACTION)
        for trace in ((*c.BATTLE, *c.WIN[-2:]), (*c.BATTLE, "player_loses", *c.WIN[-2:]),
                      (*c.BATTLE, "clavell_really_is_cassiopeia")):
            self.assertIs(self.compare(trace=trace), c.Decision.UNVERIFIED)

    def test_no_next_fight_area_zero_or_completion(self):
        for event in ("penny_battle_begins", "starfall_street_cleared", "area_zero_open"):
            self.assertIs(self.compare(trace=(*c.WIN, event)), c.Decision.UNVERIFIED)
