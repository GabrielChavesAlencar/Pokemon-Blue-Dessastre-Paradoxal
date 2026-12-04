"""Decision matrix for a capture-required *fictional fixture* only.

Never imported by the game, never chooses X/Y, never generates native battle,
storage, story or route receipts. Even the strongest fixture only says which
native evidence to collect; it cannot be accepted in a release.
"""


def disposition(evidence):
    capacity = tuple(evidence.get(k) for k in ("party_free", "box_free"))
    if any(type(x) is not int or x < 0 for x in capacity):
        return "blocked_storage_unknown"
    if sum(capacity) == 0:
        return "blocked_no_storage"
    if evidence.get("same_attempt") is not True:
        return "retry_wrong_context"
    # Essentials raw wild outcome: current authored R07 uses 1=defeated,
    # 3=fled, 4=caught. Never treat a wrapper's True as an engine outcome.
    result = evidence.get("result")
    if type(result) is not int:
        return "retry_unresolved"
    other_outcomes = {1: "retry_ko_if_capture_required", 2: "retry_loss",
                      3: "retry_fled", 5: "retry_draw"}
    if result != 4:
        return other_outcomes.get(result, "retry_unresolved")
    if evidence.get("capacity_rechecked_before_capture") is not True:
        return "retry_storage_changed"
    if evidence.get("exact_encounter_instance") is not True:
        return "retry_capture_unverified"
    proof = tuple(evidence.get(k) for k in ("owned_delta", "storage_destinations"))
    if any(type(x) is not int or x != 1 for x in proof):
        return "retry_capture_unverified"
    # This is test vocabulary, not an eligibility or native proof API.
    return "qa_candidate_needs_native_proof"
