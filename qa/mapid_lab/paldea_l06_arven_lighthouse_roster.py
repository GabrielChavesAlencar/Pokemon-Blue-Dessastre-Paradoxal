"""Detached source roster only, not an encounter, reward or progression."""
from enum import Enum


class Decision(Enum):
    UNVERIFIED = "unverified"
    VIOLET_LEVEL_ROSTER_CONFIRMED = "violet_level_roster_confirmed"
    SCARLET_SPECIES_ORDER_WITNESSED = "scarlet_species_order_witnessed"
    SCARLET_SPECIES_ORDER_UNVERIFIED = "scarlet_species_order_unverified"


BATTLE = "first_path_of_legends_arven_lighthouse_outside"
VIOLET_LEVELS = {"GREEDENT": 58, "CLOYSTER": 59, "SCOVILLAIN": 60, "TOEDSCRUEL": 61,
                 "GARGANACL": 62, "MABOSSTIFF": 63}
MIDDLE = frozenset(("CLOYSTER", "SCOVILLAIN", "TOEDSCRUEL", "GARGANACL"))
SCARLET_MIDDLES = (
    ("SCOVILLAIN", "TOEDSCRUEL", "GARGANACL", "CLOYSTER"),
    ("GARGANACL", "SCOVILLAIN", "TOEDSCRUEL", "CLOYSTER"),
)


def compare(*, edition, encounter, species, ace_tera, levels=None):
    if encounter != BATTLE or ace_tera != "DARK":
        return Decision.UNVERIFIED
    if (not isinstance(species, tuple) or len(species) != 6
            or not all(isinstance(mon, str) for mon in species)):
        return Decision.UNVERIFIED
    if species[0] != "GREEDENT" or species[-1] != "MABOSSTIFF" or frozenset(species[1:-1]) != MIDDLE:
        return Decision.UNVERIFIED
    if edition == "VIOLET" and levels == tuple(VIOLET_LEVELS[mon] for mon in species):
        return Decision.VIOLET_LEVEL_ROSTER_CONFIRMED
    if edition == "SCARLET" and levels is None:
        if species[1:-1] in SCARLET_MIDDLES:
            return Decision.SCARLET_SPECIES_ORDER_WITNESSED
        return Decision.SCARLET_SPECIES_ORDER_UNVERIFIED
    return Decision.UNVERIFIED
