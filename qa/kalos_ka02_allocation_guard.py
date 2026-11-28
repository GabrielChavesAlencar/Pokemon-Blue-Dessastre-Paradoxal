"""KA02 preflight only: no file writes, ID reservation or runtime acceptance."""
from __future__ import annotations

import re

FLOOR = 1
CEILING = 999  # The documented project tooling limit; not an engine claim.
ADMIN_GUARDS = frozenset({3, *range(276, 280), *range(442, 1000)})
SURFACES = ("maps", "mapinfos", "published", "active_claims", "static_targets", "dynamic_targets")


def ids(values):
    if not isinstance(values, (list, tuple, set, frozenset)) or any(
            type(value) is not int or not FLOOR <= value <= CEILING for value in values):
        raise ValueError("Unexpected ID in proposed proof")
    if len(set(values)) != len(values):
        raise ValueError("Duplicate ID in proposed proof")
    return set(values)


def review_proposal(*, symbols, proposal, receipts, expected_revisions):
    """Validate rehearsed claims; exact real evidence must be supplied externally."""
    destinations = ids(list(proposal.values()))
    if not symbols or set(proposal) != set(symbols) or len(set(symbols)) != len(symbols):
        raise ValueError("Every required Kalos map symbol must have one unique destination")
    if set(expected_revisions) != {"WINDOWS", "ANDROID"} or set(receipts) != set(expected_revisions):
        raise ValueError("Both deployment receipts are required")
    blocks = set(ADMIN_GUARDS)
    for channel, revision in expected_revisions.items():
        row = receipts[channel]
        if not re.fullmatch(r"[0-9a-f]{40}", revision) or row.get("revision") != revision:
            raise ValueError(f"{channel}: stale or invalid functional revision")
        if row.get("claims_review_complete") is not True or row.get("target_review_complete") is not True:
            raise ValueError(f"{channel}: claims or target proof is incomplete")
        parts = {surface: ids(row[surface]) for surface in SURFACES}
        if parts["maps"] != parts["mapinfos"] or not parts["published"] <= parts["maps"]:
            raise ValueError(f"{channel}: map files and index/ownership disagree")
        for values in parts.values():
            blocks.update(values)
    clashes = sorted(destinations & blocks)
    if clashes:
        raise ValueError(f"Refused conflicting proposal: {clashes}")
    return {"decision": "PROPOSAL_ONLY", "reserved": False, "native_approved": False}


if __name__ == "__main__":
    raise SystemExit("Import this read-only guard in a checked audit. No automatic reservations.")
