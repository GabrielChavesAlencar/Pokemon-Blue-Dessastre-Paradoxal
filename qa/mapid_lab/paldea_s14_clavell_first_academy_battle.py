"""Observe Director Clavell's first duel separately from the real Cassiopeia."""
from enum import Enum
import paldea_s13_fifth_base_night_invitation as call


class Decision(Enum):
    UNVERIFIED = "unverified"
    DOOR_ENCOUNTER = "door_encounter"
    FIRST_ROSTER = "first_roster"
    RETRACTION = "retraction"


INTRO = ("clive_at_academy_door", "reveals_clive_is_director_clavell",
         "clavell_claims_to_be_cassiopeia")
BATTLE = (*INTRO, "director_clavell_battle")
WIN = (*BATTLE, "player_defeats_clavell", "clavell_retracts_cassiopeia_claim",
       "asks_player_to_face_real_cassiopeia")
LEAD = ("ORANGURU", 60)
COMMON_RESERVES = (("ABOMASNOW", 60), ("POLTEAGEIST", 60))
# Inventory, not a deployment order or tactical permutation list.
OPTIONS = {
    "SPRIGATITO": ((("AMOONGUSS", 60), ("GYARADOS", 60)), ("SKELEDIRGE", 61, "FIRE")),
    "FUECOCO": ((("HOUNDOOM", 60), ("AMOONGUSS", 60)), ("QUAQUAVAL", 61, "WATER")),
    "QUAXLY": ((("GYARADOS", 60), ("HOUNDOOM", 60)), ("MEOWSCARADA", 61, "GRASS")),
}


def compare(*, prior, place, opponent, trace, starter=None, lead=None, reserves=(), ace=None):
    if (call.compare(**prior) is not call.Decision.NIGHT_INVITATION
            or place != "ACADEMY_FRONT_DOOR" or opponent != "DIRECTOR_CLAVELL"):
        return Decision.UNVERIFIED
    if trace == INTRO and starter is None and lead is None and reserves == () and ace is None:
        return Decision.DOOR_ENCOUNTER
    if starter not in OPTIONS or lead != LEAD:
        return Decision.UNVERIFIED
    seasonal, expected_ace = OPTIONS[starter]
    if (type(reserves) is not tuple or len(reserves) != 4
            or frozenset(reserves) != frozenset((*COMMON_RESERVES, *seasonal))
            or ace != expected_ace):
        return Decision.UNVERIFIED
    if trace == BATTLE:
        return Decision.FIRST_ROSTER
    if trace == WIN:
        return Decision.RETRACTION
    return Decision.UNVERIFIED
