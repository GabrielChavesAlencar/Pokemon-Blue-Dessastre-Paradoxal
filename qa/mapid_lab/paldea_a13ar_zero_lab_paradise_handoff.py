"""Compare recorded Paradise Protocol handoff markers without running the game."""
from dataclasses import dataclass
from enum import Enum

from paldea_a13ap_zero_lab_pedestal import Edition, Opponent


class Scene(Enum):
    BASE_STORY_MACHINE_CHAMBER = "base_story_machine_chamber"
    UNDERDEPTHS = "indigo_disk_underdepths"
    POSTGAME_CAPTURE = "postgame_guardian_capture"


class Beat(Enum):
    FIRST_AI_DEFEATED = "first_ai_roster_explicitly_defeated"
    PROTOCOL_NAMED = "separate_paradise_protection_protocol_announced"
    BALL_LOCK_ANNOUNCED = "non_professor_ball_ids_locked"
    GUARDIAN_SENT = "protocol_sends_rival_guardian"
    ORDINARY_BALL_BLOCKED = "ordinary_party_deployment_blocked"
    RIDE_SLOT_SELECTED = "player_selects_separate_ride_partner_slot"
    PARTNER_DEPLOYED = "selected_ride_partner_enters_battle_form"


class Lock(Enum):
    EXCEPT_SADA_ID = "all_non_sada_id_balls_locked"
    EXCEPT_TURO_ID = "all_non_turo_id_balls_locked"


class Role(Enum):
    PROTOCOL_GUARDIAN = "rival_guardian"
    PLAYER_RIDE_PARTNER = "player_ride_partner"
    PLAYER_ORDINARY_PARTY = "player_ordinary_party"


class Legend(Enum):
    KORAIDON = "koraidon"
    MIRAIDON = "miraidon"


@dataclass(frozen=True)
class LegendaryRole:
    species: Legend
    role: Role


@dataclass(frozen=True)
class Note:
    beat: Beat
    subject: Opponent | Lock | Role | LegendaryRole


@dataclass(frozen=True)
class Comparison:
    exact_prefix: int = 0
    deployed_partner_observed: bool = False


def _candidate(edition):
    if edition is Edition.SCARLET:
        professor, lock, species = Opponent.SADA, Lock.EXCEPT_SADA_ID, Legend.KORAIDON
    elif edition is Edition.VIOLET:
        professor, lock, species = Opponent.TURO, Lock.EXCEPT_TURO_ID, Legend.MIRAIDON
    else:
        return ()
    partner = LegendaryRole(species, Role.PLAYER_RIDE_PARTNER)
    return (
        Note(Beat.FIRST_AI_DEFEATED, professor),
        Note(Beat.PROTOCOL_NAMED, Opponent.PARADISE_PROTOCOL),
        Note(Beat.BALL_LOCK_ANNOUNCED, lock),
        Note(Beat.GUARDIAN_SENT, LegendaryRole(species, Role.PROTOCOL_GUARDIAN)),
        Note(Beat.ORDINARY_BALL_BLOCKED, Role.PLAYER_ORDINARY_PARTY),
        Note(Beat.RIDE_SLOT_SELECTED, partner),
        Note(Beat.PARTNER_DEPLOYED, partner),
    )


def _exact(actual, expected):
    if type(actual) is not Note or actual.beat is not expected.beat:
        return False
    if type(expected.subject) is LegendaryRole:
        return (type(actual.subject) is LegendaryRole and
                actual.subject.species is expected.subject.species and
                actual.subject.role is expected.subject.role)
    return actual.subject is expected.subject


def compare(edition, scene, notes):
    """Compare an authored trace, never mutate state or enable a second battle."""
    expected = _candidate(edition)
    if not expected or scene is not Scene.BASE_STORY_MACHINE_CHAMBER or type(notes) is not tuple:
        return Comparison()
    prefix = 0
    for actual, needed in zip(notes, expected):
        if not _exact(actual, needed):
            break
        prefix += 1
    return Comparison(prefix, prefix == len(notes) == len(expected))
