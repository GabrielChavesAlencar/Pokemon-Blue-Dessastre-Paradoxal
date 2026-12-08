"""Compare observed opening Guardian duel beats, never perform combat actions."""
from dataclasses import dataclass
from enum import Enum

from paldea_a13ap_zero_lab_pedestal import Edition
from paldea_a13ar_zero_lab_paradise_handoff import Legend, LegendaryRole, Role, compare as compare_handoff


class Beat(Enum):
    BOTH_BATTLERS_PRESENT = "ride_partner_faces_guardian"
    EARLY_TAUNT = "observed_rival_taunt"
    PENNY_SUPPORT = "penny_encourages_partner"
    RIVAL_STRONG_HIT = "observed_rival_heavy_hit"
    PARTNER_STILL_ACTIVE = "player_partner_holds_on"
    ARVEN_SUPPORT = "arven_encourages_after_survival"
    PLAYER_CHOOSES_RECOVERY = "optional_player_chosen_recovery"
    # This is a negative fixture marker, never an expected observation.
    AUTOMATIC_RECOVERY_CLAIM = "unsupported_automatic_recovery"


class Actor(Enum):
    PENNY = "penny"
    ARVEN = "arven"
    PLAYER = "player"


class Move(Enum):
    TAUNT = "taunt"
    GIGA_IMPACT = "giga_impact"
    HYPER_BEAM = "hyper_beam"


@dataclass(frozen=True)
class Note:
    beat: Beat
    actor: Actor | LegendaryRole
    target: LegendaryRole | None = None
    move: Move | None = None


@dataclass(frozen=True)
class Comparison:
    exact_prefix: int = 0
    survival_sequence_observed: bool = False
    chosen_recovery_observed: bool = False


def _candidate(edition):
    if edition is Edition.SCARLET:
        species, heavy_hit = Legend.KORAIDON, Move.GIGA_IMPACT
    elif edition is Edition.VIOLET:
        species, heavy_hit = Legend.MIRAIDON, Move.HYPER_BEAM
    else:
        return ()
    partner = LegendaryRole(species, Role.PLAYER_RIDE_PARTNER)
    rival = LegendaryRole(species, Role.PROTOCOL_GUARDIAN)
    return (
        Note(Beat.BOTH_BATTLERS_PRESENT, rival, partner),
        Note(Beat.EARLY_TAUNT, rival, partner, Move.TAUNT),
        Note(Beat.PENNY_SUPPORT, Actor.PENNY, partner),
        Note(Beat.RIVAL_STRONG_HIT, rival, partner, heavy_hit),
        Note(Beat.PARTNER_STILL_ACTIVE, partner),
        Note(Beat.ARVEN_SUPPORT, Actor.ARVEN, partner),
        Note(Beat.PLAYER_CHOOSES_RECOVERY, Actor.PLAYER, partner),
    )


def _identity(actual, expected):
    if type(expected) is LegendaryRole:
        return (type(actual) is LegendaryRole and
                actual.species is expected.species and actual.role is expected.role)
    return actual is expected


def compare(edition, scene, handoff_notes, battle_notes):
    """Match a bounded source trace; supports neither HP values nor action counts."""
    expected = _candidate(edition)
    if (not expected or type(battle_notes) is not tuple or
            not compare_handoff(edition, scene, handoff_notes).deployed_partner_observed):
        return Comparison()
    prefix = 0
    for actual, wanted in zip(battle_notes, expected):
        if (type(actual) is not Note or actual.beat is not wanted.beat or
                not _identity(actual.actor, wanted.actor) or
                not _identity(actual.target, wanted.target) or actual.move is not wanted.move):
            break
        prefix += 1
    exact_end = prefix == len(battle_notes)
    return Comparison(prefix, exact_end and prefix in (6, 7), exact_end and prefix == 7)
