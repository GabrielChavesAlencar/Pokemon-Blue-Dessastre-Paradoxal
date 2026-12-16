"""Static triage of Ruby present in maps and common events, never evaluation."""
from collections import Counter
from hashlib import sha256

from qa.hisui_campaign import reference_triage as native
from qa.hisui_campaign.script_reference_triage import analyze

MAX_BLOCK = 256_000
MAX_BYTES = 25_000_000
MAX_UNIQUE = 25_000
MAX_LOCATIONS = 150_000
BATCH = 128


def collect(*, listing, read, lexer):
    blocks, skipped = {}, Counter()
    unique_bytes = 0
    location_count = 0

    def add(lines, where):
        nonlocal unique_bytes, location_count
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
            blocks[key] = {"source": source, "location": where, "places": [], "occurrences": 0, "omitted": 0}
            unique_bytes += len(raw)
        record = blocks[key]
        record["occurrences"] += 1
        if location_count < MAX_LOCATIONS:
            record["places"].append(where)
            location_count += 1
        else:
            record["omitted"] += 1
            skipped["occurrence_location_limit"] += 1

    # Map inventory and event extraction share the exact same bytes.
    native_result = native.collect(listing=listing, read=read, event_scripts=add)
    ids = sorted(blocks)
    direct, hints = set(), set()
    batches, indexed_contexts = [], {}
    for offset in range(0, len(ids), BATCH):
        keys = ids[offset:offset+BATCH]
        rows = [blocks[key] for key in keys]
        by_first_location = {blocks[key]["location"]: key for key in keys}
        if len(by_first_location) != len(rows):
            raise ValueError("ambiguous unique inline script location")

        def remember(where, result):
            literal = result["literal_candidates"]
            hints_at = result["high_literals"]
            uncertain = result["opacity"]
            if not (literal or hints_at or uncertain):
                return
            key = by_first_location[where]
            row = blocks[key]
            indexed_contexts[key] = {"occurrences": row["occurrences"],
                                     "locations": row["places"],
                                     "omitted_locations": row["omitted"],
                                     "literal_candidates": literal,
                                     "high_literals": hints_at, "opacity": uncertain}

        summary = analyze([row["location"] for row in rows], [row["source"] for row in rows],
                          lexer, on_row=remember)
        direct.update(summary["literal_targets"])
        hints.update(summary["untyped_high_literals"])
        batches.append(summary)
    return {"schema": "hisui-inline-reference-triage-v1", "complete": False,
            "can_install": False, "activation": False, "native_triage": native_result,
            "reviewed_unique_blocks": len(ids), "seen_block_occurrences": sum(b["occurrences"] for b in blocks.values()),
            "skipped": dict(skipped), "literal_destinations": sorted(direct),
            "high_number_leads": sorted(hints), "lexical_batches": batches,
            "relevant_occurrences_by_sha256": indexed_contexts,
            "independent_review_required": ["computed_values", "archive_and_loose_scripts",
                                            "synthetic_save_reopen", "pending_pr_reservations"]}
