"""Static triage of Ruby present in maps and common events, never evaluation."""
from collections import Counter
from hashlib import sha256

from qa.hisui_campaign import reference_triage as native
from qa.hisui_campaign.script_reference_triage import analyze

MAX_BLOCK = 256_000
MAX_BYTES = 25_000_000
MAX_UNIQUE = 25_000
BATCH = 128


def collect(*, listing, read, lexer):
    blocks, skipped = {}, Counter()
    unique_bytes = 0

    def add(lines, where):
        nonlocal unique_bytes
        if not lines or any(not isinstance(line, bytes) for line in lines):
            skipped["malformed_block"] += 1
            return
        if sum(len(line) + 1 for line in lines) > MAX_BLOCK:
            skipped["block_too_large"] += 1
            return
        raw = b"\n".join(lines)
        key = sha256(raw).hexdigest()
        if key not in blocks:
            if unique_bytes + len(raw) > MAX_BYTES or len(blocks) >= MAX_UNIQUE:
                skipped["corpus_limit"] += 1
                return
            try:
                source = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                skipped["block_encoding_unresolved"] += 1
                return
            blocks[key] = {"source": source, "location": where, "occurrences": 0}
            unique_bytes += len(raw)
        blocks[key]["occurrences"] += 1

    # Map inventory and event extraction share the exact same bytes.
    native_result = native.collect(listing=listing, read=read, event_scripts=add)
    ids = sorted(blocks)
    direct, hints = set(), set()
    batches = []
    for offset in range(0, len(ids), BATCH):
        rows = [blocks[k] for k in ids[offset:offset+BATCH]]
        summary = analyze([row["location"] for row in rows], [row["source"] for row in rows], lexer)
        direct.update(summary["literal_targets"])
        hints.update(summary["untyped_high_literals"])
        batches.append(summary)
    return {"schema": "hisui-inline-reference-triage-v1", "complete": False,
            "can_install": False, "activation": False, "native_triage": native_result,
            "reviewed_unique_blocks": len(ids), "seen_block_occurrences": sum(b["occurrences"] for b in blocks.values()),
            "skipped": dict(skipped), "literal_destinations": sorted(direct),
            "high_number_leads": sorted(hints), "lexical_batches": batches,
            "independent_review_required": ["computed_values", "archive_and_loose_scripts",
                                            "synthetic_save_reopen", "pending_pr_reservations"]}
