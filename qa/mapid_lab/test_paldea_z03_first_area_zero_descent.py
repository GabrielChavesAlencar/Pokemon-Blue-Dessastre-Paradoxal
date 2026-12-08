import unittest
from test_paldea_z02_zero_gate_first_entrance import invitation
import paldea_z02_zero_gate_first_entrance as lobby
import paldea_z03_first_area_zero_descent as z


def ready(**changes):
    data = dict(invitation=invitation(), place="ZERO_GATE", trace=lobby.LOBBY,
                lobby_party=lobby.PARTY)
    data.update(changes)
    return data


class FirstAreaZeroDescent(unittest.TestCase):
    def compare(self, trace, **changes):
        data = dict(prior=ready(), trace=trace, flight=z.GLIDE_PARTY,
                    destination="AREA_ZERO_GROUND")
        data.update(changes)
        return z.compare(**data)

    def test_exact_completed_z02_lobby_required_not_exterior_or_title(self):
        self.assertIs(self.compare(z.ARRIVAL), z.Decision.FIRST_GROUND_ARRIVAL)
        for trace in (lobby.EXTERIOR, lobby.TITLE):
            self.assertIs(self.compare(z.ARRIVAL, prior=ready(trace=trace, lobby_party=None)),
                          z.Decision.UNVERIFIED)

    def test_turo_then_elevator_then_open_does_not_credit_landing(self):
        self.assertIs(self.compare(z.LOWER, flight=None, destination=None), z.Decision.LOWER_GATE)
        self.assertIs(self.compare(z.LOWER), z.Decision.UNVERIFIED)
        for trace in (z.LOWER[1:], (z.LOWER[0], z.LOWER[2], z.LOWER[1])):
            self.assertIs(self.compare(trace, flight=None, destination=None), z.Decision.UNVERIFIED)

    def test_four_riders_and_violet_mount(self):
        self.assertIs(self.compare(z.GLIDE, destination=None), z.Decision.GROUP_GLIDE)
        for flight in (("KORAIDON", lobby.PARTY), ("MIRAIDON", lobby.PARTY - {"PENNY"}),
                       ("MIRAIDON", lobby.PARTY | {"TURO"}), ("MIRAIDON", set(lobby.PARTY))):
            self.assertIs(self.compare(z.ARRIVAL, flight=flight), z.Decision.UNVERIFIED)

    def test_glide_has_no_ground_receipt_and_ball_return_is_after_landing(self):
        self.assertIs(self.compare(z.GLIDE), z.Decision.UNVERIFIED)
        self.assertIs(self.compare(z.ARRIVAL[:-1]), z.Decision.UNVERIFIED)
        self.assertIs(self.compare((*z.GLIDE, *z.ARRIVAL[-2:][::-1])), z.Decision.UNVERIFIED)
        self.assertIs(self.compare(z.ARRIVAL, destination="ZERO_LAB"), z.Decision.UNVERIFIED)

    def test_no_scarlet_parity_from_violet_fixture(self):
        sel = ready(invitation=invitation("lighthouse", "SCARLET"))
        self.assertIs(self.compare(z.ARRIVAL, prior=sel), z.Decision.UNVERIFIED)

    def test_crater_ground_only_no_exploration_controls_or_repeat(self):
        for extra in ("research_stations_briefing", "player_walks_to_station_1", "player_controls_mount",
                      "station_1_unlocked", z.ARRIVAL[-1]):
            self.assertIs(self.compare((*z.ARRIVAL, extra)), z.Decision.UNVERIFIED)
