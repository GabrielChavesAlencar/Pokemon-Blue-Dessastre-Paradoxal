"""Composed story beats after Z10, stopping at player's legendary deployment."""
from enum import Enum, auto
import paldea_a13ar_zero_lab_paradise_handoff as handoff
import paldea_z10_first_ai_battle_boundaries as first


class Decision(Enum):
    UNVERIFIED = auto()
    REUNION = auto()
    PROTOCOL_ANNOUNCED = auto()
    ORDINARY_PARTY_BLOCKED = auto()
    RIDE_SLOT_SELECTED = auto()
    GUARDIAN_CONFRONTATION_STARTED = auto()


INTERLUDE = ("arven_nemona_and_penny_arrive_after_first_ai_victory",)
PREFIXES = {
    2: Decision.PROTOCOL_ANNOUNCED,
    5: Decision.ORDINARY_PARTY_BLOCKED,
    6: Decision.RIDE_SLOT_SELECTED,
}


def compare(*, prior, edition, scene, interlude, notes):
    version = first.VERSIONS.get(edition)
    if version is None or prior.get("edition") != edition:
        return Decision.UNVERIFIED
    if first.compare(**prior) is not first.Decision.FIRST_AI_VICTORY:
        return Decision.UNVERIFIED
    if interlude != INTERLUDE or scene is not handoff.Scene.BASE_STORY_MACHINE_CHAMBER:
        return Decision.UNVERIFIED
    if notes == ():
        return Decision.REUNION
    result = handoff.compare(version[0], scene, notes)
    if type(notes) is not tuple or len(notes) != result.exact_prefix:
        return Decision.UNVERIFIED
    if result.deployed_partner_observed:
        return Decision.GUARDIAN_CONFRONTATION_STARTED
    return PREFIXES.get(result.exact_prefix, Decision.UNVERIFIED)
