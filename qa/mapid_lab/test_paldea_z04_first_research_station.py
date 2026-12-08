import unittest
from test_paldea_z03_first_area_zero_descent import ready
import paldea_z03_first_area_zero_descent as descent
import paldea_z04_first_research_station as z


def arrived(**changes):
    data = dict(prior=ready(), trace=descent.ARRIVAL, flight=descent.GLIDE_PARTY,
                destination="AREA_ZERO_GROUND")
    data.update(changes)
    return data


class FirstResearchStation(unittest.TestCase):
    def check(self, trace, **changes):
        args = dict(prior=arrived(), trace=trace, station=1, encounter=z.PARTNER, locks_released=1)
        args.update(changes)
        return z.compare(**args)

    def test_only_after_ground_receipt(self):
        self.assertIs(self.check(z.LOCK), z.Decision.FIRST_LOCK)
        self.assertIs(self.check(z.LOCK, prior=arrived(trace=descent.GLIDE, destination=None)),
                      z.Decision.UNVERIFIED)

    def test_briefing_on_ground_before_walk_not_station_or_lock(self):
        self.assertIs(self.check(z.BRIEFING, station=None, encounter=None, locks_released=None),
                      z.Decision.BRIEFED)
        self.assertIs(self.check(z.BRIEFING), z.Decision.UNVERIFIED)
        self.assertIs(self.check(z.LOCK[1:]), z.Decision.UNVERIFIED)

    def test_walk_and_exterior_are_not_the_battle(self):
        self.assertIs(self.check(z.EXTERIOR, encounter=None, locks_released=None),
                      z.Decision.FIRST_EXTERIOR)
        self.assertIs(self.check(z.ENCOUNTER, locks_released=None), z.Decision.FIRST_ENCOUNTER)
        self.assertIs(self.check(z.EXTERIOR, locks_released=None), z.Decision.UNVERIFIED)

    def test_first_event_requires_the_correct_witnessed_species_level_and_ally(self):
        for pairing in (("PENNY", ("GLIMMORA", 62)), ("NEMONA", ("GLIMMORA", 61)),
                        ("NEMONA", ("GLIMMET", 62)), None):
            self.assertIs(self.check(z.LOCK, encounter=pairing), z.Decision.UNVERIFIED)

    def test_no_credit_before_victory_and_panel_or_for_another_station(self):
        for trace in (z.LOCK[:-1], z.LOCK[:5] + z.LOCK[6:], (*z.LOCK[:-3], *z.LOCK[-3:][::-1])):
            self.assertIs(self.check(trace), z.Decision.UNVERIFIED)
        for locks in (True, 0, 2, 4):
            self.assertIs(self.check(z.LOCK, locks_released=locks), z.Decision.UNVERIFIED)
        self.assertIs(self.check(z.LOCK, station=2), z.Decision.UNVERIFIED)

    def test_no_station_2_lab_access_or_repeated_panel(self):
        for extra in ("arrive_at_station_2", "zero_lab_door_open", "use_station_1_panel"):
            self.assertIs(self.check((*z.LOCK, extra)), z.Decision.UNVERIFIED)
