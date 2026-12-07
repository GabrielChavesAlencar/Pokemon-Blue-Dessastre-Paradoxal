"""Original-edition Asado Titan receipts. No live battle, actor, travel or inventory."""
from dataclasses import dataclass, replace
from enum import Enum, IntEnum


class Edition(Enum):
    SCARLET="scarlet"
    VIOLET="violet"


class Titan(Enum):
    GREAT_TUSK="GREAT_TUSK"
    IRON_TREADS="IRON_TREADS"


class Mount(Enum):
    KORAIDON="KORAIDON"
    MIRAIDON="MIRAIDON"


class Phase(IntEnum):
    DESERT=0
    TITAN_RETREATED=1
    RELOCATED_TITAN=2
    SECOND_BATTLE_RESOLVED=3
    SOUR_HERB_SCENE=4
    GLIDE_SCENE_OBSERVED=5


class Context(Enum):
    ASADO_FIRST="asado:first_solo_scene"
    ASADO_FOLLOW="asado:second_location_scene"
    ASADO_SECOND="asado:second_team_scene"
    LAIR_HERB="asado:lair_herb_scene"
    LAIR_MEAL="asado:lair_post_meal_scene"
    REMATCH="asado:stationary_rematch"
    OTHER_TITAN="not_asado"


class Evidence(Enum):
    RETREAT_WITNESSED="retreat_witnessed"
    RELOCATION_WITNESSED="relocation_witnessed"
    SECOND_TEAM_VICTORY="second_team_victory"
    SOUR_HERBA_MYSTICA="sour_herba_mystica"
    GLIDE_RECOGNIZED="glide_recognized"
    DEFEAT="player_defeat"
    BATTLE_UNVERIFIED="battle_unverified"
    WRONG_HERB="another_herb"
    MEAL_ONLY="meal_without_glide_observation"


PAIR={
    Edition.SCARLET:(Titan.GREAT_TUSK,Mount.KORAIDON),
    Edition.VIOLET:(Titan.IRON_TREADS,Mount.MIRAIDON),
}
ORDER=(
    (Context.ASADO_FIRST,Evidence.RETREAT_WITNESSED),
    (Context.ASADO_FOLLOW,Evidence.RELOCATION_WITNESSED),
    (Context.ASADO_SECOND,Evidence.SECOND_TEAM_VICTORY),
    (Context.LAIR_HERB,Evidence.SOUR_HERBA_MYSTICA),
    (Context.LAIR_MEAL,Evidence.GLIDE_RECOGNIZED),
)


@dataclass(frozen=True)
class State:
    edition: Edition
    phase: Phase=Phase.DESERT

    def __post_init__(self):
        if type(self.edition) is not Edition or type(self.phase) is not Phase:
            raise TypeError("invalid original-edition Titan state")


@dataclass(frozen=True)
class Receipt:
    context: Context
    evidence: Evidence
    titan: Titan | None=None
    mount: Mount | None=None


def apply(state,receipt):
    """Advance one observed stage or preserve the state; no retry semantics guessed."""
    if (type(receipt) is not Receipt or state.phase is Phase.GLIDE_SCENE_OBSERVED
            or (receipt.context,receipt.evidence)!=ORDER[state.phase]):
        return state
    expected_titan,expected_mount=PAIR[state.edition]
    if state.phase.value<3 and (receipt.titan is not expected_titan or receipt.mount is not None):
        return state
    if state.phase is Phase.SECOND_BATTLE_RESOLVED and (receipt.titan is not None or receipt.mount is not None):
        return state
    if state.phase is Phase.SOUR_HERB_SCENE and (receipt.titan is not None or receipt.mount is not expected_mount):
        return state
    return replace(state,phase=Phase(state.phase+1))


def vanilla_provenance_complete(state):
    """Only source evidence: this predicate cannot grant Glide or mark an encounter."""
    return state.phase is Phase.GLIDE_SCENE_OBSERVED
