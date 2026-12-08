"""Compare first-battle observations; no runtime gates or campaign state."""
from enum import Enum, auto
import paldea_s14_clavell_first_academy_battle as prior_gate


class Decision(Enum):
    UNVERIFIED = auto()
    NIGHT_MEETING = auto()
    FIRST_ROSTER = auto()


MEETING = ("arrive_at_academy_schoolyard_after_dark", "penny_reveals_cassiopeia",
           "clive_joins_to_record")
BATTLE = (*MEETING, "player_battles_penny")
LEAD = ("UMBREON", 62)
ACE = ("SYLVEON", 63, "FAIRY")
OBSERVED_ORDERS = (
    ("VAPOREON", "JOLTEON", "FLAREON", "LEAFEON"),
    ("LEAFEON", "FLAREON", "VAPOREON", "JOLTEON"),
)


def compare(*, prior, edition, place, scene, opponent, recorder, trace, lead=None, middle=(), ace=None):
    if prior_gate.compare(**prior) is not prior_gate.Decision.RETRACTION:
        return Decision.UNVERIFIED
    if (edition, place, scene, opponent, recorder) != (
            "VIOLET", "ACADEMY_SCHOOLYARD", "AFTER_DARK", "PENNY", "CLIVE"):
        return Decision.UNVERIFIED
    if trace == MEETING and lead is None and middle == () and ace is None:
        return Decision.NIGHT_MEETING
    if trace == BATTLE and lead == LEAD and ace == ACE and middle in (
            tuple((species, 62) for species in order) for order in OBSERVED_ORDERS):
        return Decision.FIRST_ROSTER
    return Decision.UNVERIFIED
