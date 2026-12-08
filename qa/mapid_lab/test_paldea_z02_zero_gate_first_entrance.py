import unittest
import paldea_z01_zero_gate_invitation as gate
import paldea_z02_zero_gate_first_entrance as z


def invitation(kind="starfall", edition="VIOLET"):
    if kind == "starfall":
        before, closing, trace, target = (gate.LEGENDS, gate.VICTORY), gate.STARFALL, gate.STARFALL_PHONE, "ZERO_GATE"
    elif kind == "road":
        before, closing, trace, target = (gate.LEGENDS, gate.STARFALL), gate.VICTORY, gate.VICTORY_PHONE, "ZERO_GATE"
    elif kind == "lighthouse":
        before, closing, trace, target = (gate.VICTORY, gate.STARFALL), gate.LEGENDS, gate.LIGHTHOUSE, "ZERO_GATE"
    else:
        before, closing, trace, target = (), gate.LEGENDS, gate.PARTIAL, None
    return dict(edition=edition, finished_before=frozenset(before), closing=closing,
                trace=trace, destination=target)


class ZeroGateFirstEntrance(unittest.TestCase):
    def check(self, trace, **changes):
        args = dict(invitation=invitation(), place="ZERO_GATE", trace=trace)
        args.update(changes)
        return z.compare(**args)

    def test_z01_invitation_is_not_an_arrival_receipt(self):
        self.assertIs(self.check((), invitation=invitation()), z.Decision.UNVERIFIED)
        self.assertIs(self.check(z.EXTERIOR, invitation=invitation("partial")),
                      z.Decision.UNVERIFIED)

    def test_exterior_title_and_lobby_are_distinct(self):
        for trace, result in ((z.EXTERIOR, z.Decision.EXTERIOR), (z.TITLE, z.Decision.TITLE_SHOWN)):
            self.assertIs(self.check(trace), result)
            self.assertIs(self.check(trace, lobby_party=z.PARTY), z.Decision.UNVERIFIED)
        self.assertIs(self.check(z.LOBBY, lobby_party=z.PARTY), z.Decision.FIRST_LOBBY)

    def test_witnessed_violet_invitation_channels_are_compatible(self):
        for kind in ("starfall", "road", "lighthouse"):
            self.assertIs(self.check(z.LOBBY, invitation=invitation(kind), lobby_party=z.PARTY),
                          z.Decision.FIRST_LOBBY)
        self.assertIs(self.check(z.LOBBY, invitation=invitation("lighthouse", "SCARLET"),
                                 lobby_party=z.PARTY), z.Decision.UNVERIFIED)

    def test_missing_exterior_or_title_or_wrong_location_stays_unverified(self):
        for trace in (z.LOBBY[1:], z.LOBBY[:3] + z.LOBBY[4:], (*z.EXTERIOR, *z.LOBBY[4:])):
            self.assertIs(self.check(trace, lobby_party=z.PARTY), z.Decision.UNVERIFIED)
        self.assertIs(self.check(z.LOBBY, place="ZERO_LAB", lobby_party=z.PARTY),
                      z.Decision.UNVERIFIED)

    def test_lobby_reveal_order_and_four_present_not_chronological_arrivals(self):
        self.assertIs(self.check(z.LOBBY, lobby_party=z.PARTY - {"PENNY"}), z.Decision.UNVERIFIED)
        self.assertIs(self.check(z.LOBBY, lobby_party=(z.PARTY - {"ARVEN"}) | {"CLAVELL"}),
                      z.Decision.UNVERIFIED)
        self.assertIs(self.check(z.LOBBY[:5] + (z.LOBBY[6], z.LOBBY[5], z.LOBBY[7]),
                                 lobby_party=z.PARTY), z.Decision.UNVERIFIED)

    def test_no_descent_exploration_or_repeat(self):
        for extra in ("professor_calls", "enter_elevator", "area_zero_entered",
                      "research_station_1_entered", z.LOBBY[4]):
            self.assertIs(self.check((*z.LOBBY, extra), lobby_party=z.PARTY), z.Decision.UNVERIFIED)
