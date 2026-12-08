"""Bounded corroboration of ordinal LP in original first-person records."""
from dataclasses import dataclass


TRACE = ("cassiopeia_phone_credits_lp", "new_tm_recipes_reported",
         "penny_supply_materials_delivered")

# Provenance, edition, complete sequence of clears at this point, LP.
# This is not a lookup table for awarding LP in the game.
WITNESSED = frozenset({
    ("AI_05", "VIOLET", ("SEGIN",), 5000),
    ("AI_06", "VIOLET", ("SEGIN", "SCHEDAR"), 6000),
    ("HOSHI_DACHI_04", "VIOLET", ("SCHEDAR",), 5000),
    ("HOSHI_DACHI_04", "SCARLET", ("SEGIN", "SCHEDAR"), 6000),
})


@dataclass(frozen=True)
class Receipt:
    source: str
    edition: str
    clears: tuple
    lp: int
    trace: tuple


def witnessed(r):
    return (isinstance(r, Receipt) and type(r.lp) is int and type(r.clears) is tuple
            and (r.source, r.edition, r.clears, r.lp) in WITNESSED and r.trace == TRACE)


def same_base_different_positions(first, second):
    """Only an observed same-edition contrast; not a causal engine formula."""
    return (witnessed(first) and witnessed(second)
            and first.edition == second.edition and first.clears[-1] == second.clears[-1]
            and len(first.clears) == 1 and len(second.clears) == 2
            and first.lp != second.lp)


def distinct_bases_same_first_position(left, right):
    return (witnessed(left) and witnessed(right) and left.edition == right.edition
            and len(left.clears) == len(right.clears) == 1 and left.clears != right.clears
            and left.lp == right.lp)
