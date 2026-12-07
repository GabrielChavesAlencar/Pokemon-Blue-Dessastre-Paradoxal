"""Paldea A08c: detached Medali menu resolver. No game or save adapters."""
from dataclasses import dataclass
from enum import Enum


class Phase(Enum):
    NOT_ENROLLED = "not_enrolled"
    TEST_OPEN = "test_open"
    TEST_PASSED = "test_passed"


class Mode(Enum):
    DINING = "ordinary_dining"
    SECRET_ORDER = "medali_gym_secret_order"
    TERA_SERVICE = "tera_service"
    FOLLOWUP = "gym_counter_followup"


class OrderResult(Enum):
    INACTIVE = "inactive"
    OUTSIDE_SECRET_ORDER = "outside_secret_order"
    CANCELLED = "cancelled"
    INVALID = "invalid"
    INCORRECT = "incorrect"
    PASSED = "passed"
    ALREADY_PASSED = "already_passed"


@dataclass(frozen=True)
class Decision:
    phase: Phase
    result: OrderResult

    @property
    def layout(self):
        return "stage" if self.phase is Phase.TEST_PASSED else "dining"


@dataclass(frozen=True)
class Clue:
    direction: str
    evidence: str
    answer: str


# Game prompts are represented by stable semantic tokens, not ordinal UI indexes.
OPTIONS = (
    ("grilled_rice_balls", "grilled_fish", "steak", "omelet", "fried_eggs"),
    ("small", "medium", "large"),
    ("ember", "flamethrower", "extra_crispy_fire_blast"),
    ("cheese_powder", "lemon", "nothing"),
)
SIGNATURE = ("grilled_rice_balls", "medium", "extra_crispy_fire_blast", "lemon")
CLUES = (
    Clue("adara", "unusual_ice_cream_stand_menu_item", SIGNATURE[0]),
    Clue("santiago", "blue_squawkabilly_call", SIGNATURE[1]),
    Clue("gisela", "writing_at_grated_door_below_steps", SIGNATURE[2]),
    Clue("registration_hint", "dining_office_worker_seasoning_tip", SIGNATURE[3]),
)


def submit(phase: Phase, mode: Mode, choices: tuple[str, ...] | None) -> Decision:
    """Validate a complete candidate; never enroll, bind a worker, or start a battle."""
    if not isinstance(phase, Phase) or not isinstance(mode, Mode):
        raise TypeError("unknown Medali phase or mode")
    if mode is not Mode.SECRET_ORDER:
        return Decision(phase, OrderResult.OUTSIDE_SECRET_ORDER)
    if phase is Phase.NOT_ENROLLED:
        return Decision(phase, OrderResult.INACTIVE)
    if phase is Phase.TEST_PASSED:
        return Decision(phase, OrderResult.ALREADY_PASSED)
    if choices is None:
        return Decision(phase, OrderResult.CANCELLED)
    if type(choices) is not tuple or len(choices) != len(OPTIONS) or not all(
            type(choice) is str and choice in allowed for choice, allowed in zip(choices, OPTIONS)):
        return Decision(phase, OrderResult.INVALID)
    if choices != SIGNATURE:
        return Decision(phase, OrderResult.INCORRECT)
    return Decision(Phase.TEST_PASSED, OrderResult.PASSED)


def followup_ready(phase: Phase, mode: Mode) -> bool:
    """Observation for a subsequent counter interaction, not an actor/battle call."""
    return phase is Phase.TEST_PASSED and mode is Mode.FOLLOWUP
