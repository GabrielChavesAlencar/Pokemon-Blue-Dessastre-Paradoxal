"""QA-only model for unified BW. This file is never loaded by Game.exe."""
from dataclasses import dataclass, replace

UNOVA = "UNOVA"
# Reference owner exists, but actual placement/event/return are deliberately unresolved.
REFERENCE_MAP = 4040
SYMBOLIC_ANCHOR = "UNOVA_NS_CASTLE::CLIMAX_ANCHOR_UNMOUNTED"
CLIMAX_STAGE = "UNOVA_CH11_NS_CASTLE"
POSTGAME_STAGE = "UNOVA_CH12_POSTGAME"
SPECIES = ("RESHIRAM", "ZEKROM")
ELITE = frozenset(("SHAUNTAL", "GRIMSLEY", "CAITLIN", "MARSHAL"))
RUNTIME_ENABLED = False
NATIVE_EVENT_ID = None
NATIVE_COORDINATES = None


@dataclass(frozen=True)
class Visit:
    adventure: str
    region: str
    chapter: str
    map_ref: int
    anchor: str


@dataclass(frozen=True)
class LeagueReceipt:
    adventure: str
    region: str
    pokemon_league_receipt: str
    elite_in_same_run: tuple
    champion: str
    victory: bool
    credits_before_rematch: bool


@dataclass(frozen=True)
class Slot:
    instance: str
    species: str
    container: str


@dataclass(frozen=True)
class Attempt:
    token: str
    visit: Visit
    species: str
    instance: str
    owned_before: tuple


@dataclass(frozen=True)
class State:
    adventure: str
    choice: str | None = None
    caught: tuple = ()
    active: Attempt | None = None
    seen_tokens: tuple = ()


def synthetic_key(value, prefix):
    return type(value) is str and value.startswith(prefix) and len(value) > len(prefix)


def validate_visit(state, visit):
    return (
        synthetic_key(state.adventure, "fixture:") and visit.adventure == state.adventure
        and visit.region == UNOVA and type(visit.map_ref) is int
        and visit.map_ref == REFERENCE_MAP and visit.anchor == SYMBOLIC_ANCHOR
    )


def qualifies(state, league):
    if not isinstance(league, LeagueReceipt):
        return False
    return (
        league.adventure == state.adventure and league.region == UNOVA
        and synthetic_key(league.pokemon_league_receipt, "league-fixture:")
        and type(league.elite_in_same_run) is tuple and len(league.elite_in_same_run) == 4
        and all(type(member) is str for member in league.elite_in_same_run)
        and frozenset(league.elite_in_same_run) == ELITE and league.champion == "ALDER"
        and league.victory is True and league.credits_before_rematch is True
    )


def choose(state, visit, candidate):
    if not validate_visit(state, visit) or visit.chapter != CLIMAX_STAGE or candidate not in SPECIES or state.active:
        return state, "denied"
    if state.choice is not None:
        return state, "choice_already_recorded"
    return replace(state, choice=candidate), "simulated_choice"


def eligible(state, visit, league=None):
    if not validate_visit(state, visit) or state.choice not in SPECIES:
        return None
    if visit.chapter == CLIMAX_STAGE and state.caught == ():
        return state.choice
    if visit.chapter == POSTGAME_STAGE and state.caught == (state.choice,) and qualifies(state, league):
        return next(s for s in SPECIES if s != state.choice)
    return None


def census(rows):
    if type(rows) is not tuple:
        return None
    result = {}
    for row in rows:
        if (not isinstance(row, Slot) or not synthetic_key(row.instance, "pokemon-fixture:")
                or type(row.species) is not str or not row.species
                or row.container not in ("party", "box") or row.instance in result):
            return None
        result[row.instance] = (row.species, row.container)
    return result


def begin(state, visit, token, instance, owned, league=None):
    target = eligible(state, visit, league)
    before = census(owned)
    if (not target or state.active or not synthetic_key(token, "attempt-fixture:") or token in state.seen_tokens
            or not synthetic_key(instance, "pokemon-fixture:") or before is None or instance in before):
        return state, "denied"
    return replace(state, active=Attempt(token, visit, target, instance, owned),
                   seen_tokens=state.seen_tokens + (token,)), "simulated_attempt"


def finish(state, visit, token, outcome, owned_after, league=None):
    attempt = state.active
    if not attempt or token != attempt.token:
        return state, "denied"
    stopped = replace(state, active=None)
    if visit != attempt.visit or eligible(state, visit, league) != attempt.species:
        return stopped, "stale_retry"
    if type(outcome) is not int or outcome != 4:  # Stock raw capture candidate; not proof of storage.
        return stopped, "retry"
    before, after = census(attempt.owned_before), census(owned_after)
    if before is None or after is None or set(after) - set(before) != {attempt.instance} or not set(before) <= set(after):
        return stopped, "capture_unproven_retry"
    if any(before[key][0] != after[key][0] for key in before) or after[attempt.instance][0] != attempt.species:
        return stopped, "capture_unproven_retry"
    return replace(stopped, caught=state.caught + (attempt.species,)), "qa_candidate_needs_native_proof"


def report():
    return {
        "reference_map_only": REFERENCE_MAP,
        "authoritative_same_location": None,
        "native_event": NATIVE_EVENT_ID,
        "coordinates": NATIVE_COORDINATES,
        "pair": list(SPECIES),
        "requires_local_postgame_alder": True,
        "runtime_enabled": RUNTIME_ENABLED,
        "install_allowed": False,
        "native_added": 0,
    }


if __name__ == "__main__":
    import json
    print("UNOVA_UN09_UN10_PAIR_QA_ONLY", json.dumps(report(), sort_keys=True))
