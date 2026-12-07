"""A12b source protocol for Alfornada's first ESP test; no timing or battle engine."""
from dataclasses import dataclass
from enum import Enum


class Phase(Enum):
    UNREGISTERED = 0
    REGISTERED = 1
    FIRST_ESP = 2
    EMILY = 3
    SECOND_ESP = 4
    RAFAEL = 5
    PASSED_AT_OBSERVATORY = 6
    REPORTED_AT_GYM = 7


class Context(Enum):
    REGISTRATION = "alfornada:registration"
    DENDRA = "alfornada:observatory_dendra"
    ESP_GYM = "alfornada:gym_esp_result"
    GYM_TRAINER = "alfornada:gym_trainer_result"
    RECEPTION = "alfornada:later_reception"
    REPLAY_STANDARD = "alfornada:post_tulip_standard"
    REPLAY_KNOCKOUT = "alfornada:post_tulip_knockout"


class Outcome(Enum):
    PASSED = "passed"
    WIN = "win"
    LOSS = "loss"
    UNVERIFIED = "unverified"


class Trainer(Enum):
    EMILY = "emily"
    RAFAEL = "rafael"


@dataclass(frozen=True)
class Session:
    number: int
    round_count: int


SESSIONS=(Session(1,10),Session(2,15))
ROSTERS={
    Trainer.EMILY:frozenset(("GOTHORITA","KIRLIA")),
    Trainer.RAFAEL:frozenset(("GRUMPIG","INDEEDEE","MEDICHAM")),
}
ORIGINAL_TRAINERS_LEVEL=43


@dataclass(frozen=True)
class State:
    phase: Phase = Phase.UNREGISTERED
    attempt: int = 0
    waiting_battle_retry: bool = False

    def __post_init__(self):
        if type(self.phase) is not Phase or type(self.attempt) is not int or type(self.waiting_battle_retry) is not bool:
            raise TypeError("invalid ESP state fields")
        active=self.phase.value>=Phase.FIRST_ESP.value
        retry_phase=self.phase in (Phase.EMILY,Phase.RAFAEL)
        if (active and self.attempt<1 or not active and self.attempt!=0
                or self.waiting_battle_retry and not retry_phase):
            raise ValueError("inconsistent ESP attempt or trainer checkpoint")


@dataclass(frozen=True)
class SessionReceipt:
    attempt: int
    session_number: int
    concluded_rounds: int
    outcome: Outcome


@dataclass(frozen=True)
class TrainerReceipt:
    attempt: int
    opponent: Trainer
    outcome: Outcome


def register(state: State, at: Context) -> State:
    if at is Context.REGISTRATION and state.phase is Phase.UNREGISTERED:
        return State(Phase.REGISTERED)
    return state


def accept_dendra(state: State, at: Context, *, ready: bool) -> State:
    """The original battle retry resumes at battle; no rewind guessed for failed ESP."""
    if at is not Context.DENDRA or ready is not True:
        return state
    if state.phase is Phase.REGISTERED:
        return State(Phase.FIRST_ESP,1)
    if state.waiting_battle_retry:
        return State(state.phase,state.attempt+1)
    return state


def record_session(state: State, at: Context, receipt: SessionReceipt) -> State:
    if (at is not Context.ESP_GYM or state.phase not in (Phase.FIRST_ESP,Phase.SECOND_ESP)
            or type(receipt) is not SessionReceipt or receipt.outcome is not Outcome.PASSED
            or type(receipt.attempt) is not int or receipt.attempt!=state.attempt
            or type(receipt.session_number) is not int or type(receipt.concluded_rounds) is not int):
        return state
    first=state.phase is Phase.FIRST_ESP
    needed=SESSIONS[0] if first else SESSIONS[1]
    if (receipt.session_number,receipt.concluded_rounds)!=(needed.number,needed.round_count):
        return state
    return State(Phase.EMILY if first else Phase.RAFAEL,state.attempt)


def record_trainer(state: State, at: Context, receipt: TrainerReceipt) -> State:
    if (at is not Context.GYM_TRAINER or state.phase not in (Phase.EMILY,Phase.RAFAEL)
            or state.waiting_battle_retry or type(receipt) is not TrainerReceipt
            or type(receipt.attempt) is not int or receipt.attempt!=state.attempt):
        return state
    first=state.phase is Phase.EMILY
    if receipt.opponent is not (Trainer.EMILY if first else Trainer.RAFAEL):
        return state
    if receipt.outcome is Outcome.LOSS:
        return State(state.phase,state.attempt,True)
    if receipt.outcome is Outcome.WIN:
        return State(Phase.SECOND_ESP if first else Phase.PASSED_AT_OBSERVATORY,state.attempt)
    return state


def report_success(state: State, at: Context) -> State:
    if at is Context.RECEPTION and state.phase is Phase.PASSED_AT_OBSERVATORY:
        return State(Phase.REPORTED_AT_GYM,state.attempt)
    return state


def later_gym_handoff_ready(state: State, at: Context) -> bool:
    return at is Context.RECEPTION and state.phase is Phase.REPORTED_AT_GYM
