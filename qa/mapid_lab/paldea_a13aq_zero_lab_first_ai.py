"""First AI roster evidence only. No map, battle execution, or switch prediction."""
from dataclasses import dataclass
from enum import Enum

from paldea_a13ap_zero_lab_pedestal import Edition, Opponent, Site


class Species(Enum):
    SLITHER_WING = "Slither Wing"
    BRUTE_BONNET = "Brute Bonnet"
    SANDY_SHOCKS = "Sandy Shocks"
    SCREAM_TAIL = "Scream Tail"
    FLUTTER_MANE = "Flutter Mane"
    ROARING_MOON = "Roaring Moon"
    IRON_MOTH = "Iron Moth"
    IRON_JUGULIS = "Iron Jugulis"
    IRON_HANDS = "Iron Hands"
    IRON_THORNS = "Iron Thorns"
    IRON_BUNDLE = "Iron Bundle"
    IRON_VALIANT = "Iron Valiant"


@dataclass(frozen=True)
class Member:
    species: Species
    level: int


@dataclass(frozen=True)
class Audit:
    roster_matches: bool = False
    endpoints_match: bool = False
    observed_trace: str | None = None


S = Species
SCARLET_ROSTER = frozenset((
    Member(S.SLITHER_WING, 66), Member(S.BRUTE_BONNET, 66),
    Member(S.SANDY_SHOCKS, 66), Member(S.SCREAM_TAIL, 66),
    Member(S.FLUTTER_MANE, 66), Member(S.ROARING_MOON, 67),
))
VIOLET_ROSTER = frozenset((
    Member(S.IRON_MOTH, 66), Member(S.IRON_JUGULIS, 66),
    Member(S.IRON_HANDS, 66), Member(S.IRON_THORNS, 66),
    Member(S.IRON_BUNDLE, 66), Member(S.IRON_VALIANT, 67),
))


def compare(edition, site, opponent, trace):
    """Audit first appearances, not possession, internal slot order, or runtime position."""
    if site is not Site.STORY_PEDESTAL or type(trace) is not tuple or len(trace) != 6:
        return Audit()
    if edition is Edition.SCARLET and opponent is Opponent.SADA:
        roster = SCARLET_ROSTER
        endpoints = (S.SLITHER_WING, S.ROARING_MOON)
        observed = {
            (S.SLITHER_WING, S.BRUTE_BONNET, S.SANDY_SHOCKS, S.SCREAM_TAIL,
             S.FLUTTER_MANE, S.ROARING_MOON): "scarlet_yukisiro_204_205",
            (S.SLITHER_WING, S.BRUTE_BONNET, S.SCREAM_TAIL, S.FLUTTER_MANE,
             S.SANDY_SHOCKS, S.ROARING_MOON): "scarlet_unovia_log_p94",
        }
    elif edition is Edition.VIOLET and opponent is Opponent.TURO:
        roster = VIOLET_ROSTER
        endpoints = (S.IRON_MOTH, S.IRON_VALIANT)
        observed = {
            (S.IRON_MOTH, S.IRON_THORNS, S.IRON_JUGULIS, S.IRON_BUNDLE,
             S.IRON_HANDS, S.IRON_VALIANT): "violet_blackjack_part22",
            (S.IRON_MOTH, S.IRON_JUGULIS, S.IRON_HANDS, S.IRON_THORNS,
             S.IRON_BUNDLE, S.IRON_VALIANT): "violet_detectivetogekiss_retry",
        }
    else:
        return Audit()
    if any(type(row) is not Member or type(row.species) is not Species or
           type(row.level) is not int for row in trace):
        return Audit()
    if frozenset(trace) != roster:
        return Audit()
    species = tuple(row.species for row in trace)
    return Audit(True, (species[0], species[-1]) == endpoints, observed.get(species))
