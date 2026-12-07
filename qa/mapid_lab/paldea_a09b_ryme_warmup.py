"""A09b detached Montenevera warm-up protocol; no battle engine or event adapter."""
from dataclasses import dataclass
from enum import Enum


class Context(Enum):
    STAGE_HOST = "montenevera:stage_host"
    WARMUP_REPORT = "montenevera:stage_warmup_result"
    GYM_RECEPTION = "montenevera:gym_reception"
    OTHER = "other"


class Outcome(Enum):
    WON = "won"
    LOST = "lost"
    INTERRUPTED = "interrupted"


class Phase(Enum):
    READY = "ready"
    ACTIVE = "active"
    ABORTED = "aborted"
    PASSED = "passed"


@dataclass(frozen=True)
class Round:
    opponent: str
    opponents: frozenset[str]
    level: int = 40
    format: str = "double"


# A set keeps the verified pairs without inventing a lead order.
ROUNDS = (
    Round("tas", frozenset(("SHUPPET", "GREAVARD"))),
    Round("lani", frozenset(("HAUNTER", "MISDREAVUS"))),
    Round("mc_sledge", frozenset(("SABLEYE", "DRIFBLIM"))),
)


@dataclass(frozen=True)
class State:
    phase: Phase = Phase.READY
    attempt: int = 0
    wins: int = 0

    def __post_init__(self):
        if type(self.attempt) is not int or type(self.wins) is not int:
            raise TypeError("attempt and wins must be integers")
        allowed = {
            Phase.READY: self.attempt == 0 and self.wins == 0,
            Phase.ACTIVE: self.attempt > 0 and 0 <= self.wins < len(ROUNDS),
            Phase.ABORTED: self.attempt > 0 and self.wins == 0,
            Phase.PASSED: self.attempt > 0 and self.wins == len(ROUNDS),
        }
        if type(self.phase) is not Phase or not allowed.get(self.phase, False):
            raise ValueError("impossible Montenevera state")


@dataclass(frozen=True)
class Report:
    attempt: int
    round_number: int
    opponent: str
    format: str
    outcome: Outcome


@dataclass(frozen=True)
class Transition:
    state: State
    heal_between_rounds: bool = False


def start(state: State, at: Context, *, enrolled: bool) -> State:
    """Proposed admission gate; no registration, NPC, party or persistence action."""
    if enrolled is not True or at is not Context.STAGE_HOST or state.phase not in (Phase.READY, Phase.ABORTED):
        return state
    return State(Phase.ACTIVE, state.attempt+1, 0)


def accept(state: State, at: Context, report: Report) -> Transition:
    """Accept only the active attempt's current doubles round; produce no side effects."""
    if state.phase is not Phase.ACTIVE or at is not Context.WARMUP_REPORT or type(report) is not Report:
        return Transition(state)
    upcoming = ROUNDS[state.wins]
    if (type(report.attempt) is not int or report.attempt != state.attempt
            or type(report.round_number) is not int or report.round_number != state.wins+1
            or report.opponent != upcoming.opponent or report.format != upcoming.format
            or type(report.outcome) is not Outcome):
        return Transition(state)
    if report.outcome is not Outcome.WON:
        return Transition(State(Phase.ABORTED, state.attempt, 0))
    count = state.wins+1
    if count == len(ROUNDS):
        return Transition(State(Phase.PASSED, state.attempt, count))
    return Transition(State(Phase.ACTIVE, state.attempt, count), heal_between_rounds=True)


def leader_request_ready(state: State, at: Context) -> bool:
    """Only an eligibility observation at later reception, not a battle request."""
    return state.phase is Phase.PASSED and at is Context.GYM_RECEPTION
