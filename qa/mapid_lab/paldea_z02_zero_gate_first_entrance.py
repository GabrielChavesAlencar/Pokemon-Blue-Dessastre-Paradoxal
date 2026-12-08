"""Source-only Violet doorway observations; not base-game activation logic."""
from enum import Enum, auto
import paldea_z01_zero_gate_invitation as gate


class Decision(Enum):
    UNVERIFIED = auto()
    EXTERIOR = auto()
    TITLE_SHOWN = auto()
    FIRST_LOBBY = auto()


EXTERIOR = ("reach_zero_gate_exterior", "arven_meets_player_outside")
TITLE = (*EXTERIOR, "both_approach_zero_gate_entrance", "the_way_home_title_shown")
LOBBY = (*TITLE, "enter_dim_zero_gate_lobby", "nemona_is_revealed",
         "penny_is_revealed", "lobby_lights_restore_with_penny")
PARTY = frozenset(("PLAYER", "ARVEN", "NEMONA", "PENNY"))


def compare(*, invitation, place, trace, lobby_party=None):
    if invitation.get("edition") != "VIOLET" or place != "ZERO_GATE":
        return Decision.UNVERIFIED
    if gate.compare(**invitation) not in (gate.Decision.PHONE_INVITATION,
                                           gate.Decision.LIGHTHOUSE_INVITATION):
        return Decision.UNVERIFIED
    if trace == EXTERIOR and lobby_party is None:
        return Decision.EXTERIOR
    if trace == TITLE and lobby_party is None:
        return Decision.TITLE_SHOWN
    if trace == LOBBY and type(lobby_party) is frozenset and lobby_party == PARTY:
        return Decision.FIRST_LOBBY
    return Decision.UNVERIFIED
