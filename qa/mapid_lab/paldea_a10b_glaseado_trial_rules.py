"""Detached Snow Slope Run scoring contract, not a native clock or a gate detector."""
from dataclasses import dataclass, replace
from enum import Enum

BUDGET_MS = 90_000
MISSED_GATE_MS = 5_000


class Context(Enum):
    GYM_STARTER = "glaseado:gym_start_on_slope"
    GYM_FINISH = "glaseado:gym_finish"
    GYM_RECEPTION = "glaseado:gym_reception"
    REPLAY = "glaseado:post_gym_replay"
    OTHER = "other"


class Result(Enum):
    WITHIN = "within"
    OVER = "over"
    EXACT_BOUNDARY_UNVERIFIED = "exact_boundary_unverified"


@dataclass(frozen=True)
class Score:
    result: Result
    elapsed_ms: int
    missed_gates: int
    adjusted_ms: int


def score(elapsed_ms: int, missed_gates: int) -> Score:
    """Given exact elapsed milliseconds and adjudicated omissions, do not round."""
    if type(elapsed_ms) is not int or elapsed_ms < 0 or type(missed_gates) is not int or missed_gates < 0:
        raise ValueError("nonnegative exact milliseconds and missed-gate count required")
    value = elapsed_ms + MISSED_GATE_MS*missed_gates
    result = (Result.WITHIN if value < BUDGET_MS else Result.OVER if value > BUDGET_MS
              else Result.EXACT_BOUNDARY_UNVERIFIED)
    return Score(result,elapsed_ms,missed_gates,value)


@dataclass(frozen=True)
class Trial:
    token: str
    track_gates: tuple[str, ...]
    result: Score | None = None


@dataclass(frozen=True)
class Report:
    token: str
    finish_crossed: bool
    elapsed_ms: int
    adjudicated_gates: tuple[tuple[str, bool], ...]


def start(at: Context, *, enrolled: bool, ride: str, token: str, gate_manifest: tuple[str, ...]) -> Trial | None:
    """Source-level admission guard; doesn't register, start the timer or mount."""
    if at is not Context.GYM_STARTER or enrolled is not True or ride not in ("KORAIDON","MIRAIDON"):
        return None
    if (type(token) is not str or not token.strip() or type(gate_manifest) is not tuple or not gate_manifest
            or not all(type(g) is str and g.strip() for g in gate_manifest)
            or len(set(gate_manifest)) != len(gate_manifest)):
        return None
    return Trial(token,gate_manifest)


def finish(trial: Trial, at: Context, report: Report) -> Trial:
    """Accept one complete ordered result from the same candidate, not a gameplay trigger."""
    if (at is not Context.GYM_FINISH or trial.result is not None or type(report) is not Report
            or type(report.token) is not str or report.token != trial.token or report.finish_crossed is not True
            or type(report.adjudicated_gates) is not tuple
            or not all(type(g) is tuple and len(g)==2 and type(g[0]) is str and type(g[1]) is bool
                       for g in report.adjudicated_gates)):
        return trial
    if tuple(g for g,_ in report.adjudicated_gates)!=trial.track_gates:
        return trial
    omissions = sum(1 for _,hit in report.adjudicated_gates if not hit)
    try:
        computed = score(report.elapsed_ms,omissions)
    except ValueError:
        return trial
    return replace(trial,result=computed)


def later_reception_ready(trial: Trial, at: Context) -> bool:
    """A separate observation, never a battle launch, unlock write or reward."""
    return at is Context.GYM_RECEPTION and trial.result is not None and trial.result.result is Result.WITHIN
