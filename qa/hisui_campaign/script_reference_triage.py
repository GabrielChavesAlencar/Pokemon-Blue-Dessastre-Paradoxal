"""Partial static script inventory for the reviewed disposable Hisui base.

The caller supplies a trusted lexer (the sibling Ripper script); no Ruby or
shell is launched here. Game code is never loaded or evaluated.
"""
from __future__ import annotations

from collections import Counter
from hashlib import sha256

from qa.unified_campaign.windows_ruby_reference_scan import (
    MAX_INPUT, MAX_SECTION, inflate, members,
)
from server.ruby_marshal import loads

ARCHIVES = ("Data/Scripts.rxdata", "Data/PluginScripts.rxdata")
LOOSE_ROOTS = {"data", "pbs", "plugins", "scripts"}
CALLS = {"pbWarpToMap", "pbTransferPlayer", "pbTeleportToMap", "player_new_map_id", "map_id"}


def collect(*, listing, read, lexer):
    if not isinstance(listing, (list, tuple)) or not all(isinstance(p, str) for p in listing):
        raise ValueError("invalid reviewed listing")
    if len(set(p.casefold() for p in listing)) != len(listing):
        raise ValueError("ambiguous Windows listing")
    loose = sorted(p for p in listing if p.partition("/")[0].casefold() in LOOSE_ROOTS and
                   p.casefold().endswith(".rb"))
    for p in loose:
        if "\\" in p or ":" in p or any(bit in ("", ".", "..") for bit in p.split("/")):
            raise ValueError("invalid loose script path")

    locations, scripts, files = [], [], {}
    total = 0

    def add(location, source):
        nonlocal total
        total += len(source.encode("utf-8"))
        if len(locations) >= 2500 or total > MAX_INPUT:
            raise ValueError("Hisui script corpus exceeds review limit")
        locations.append(location)
        scripts.append(source)

    notes = []
    for path in (*ARCHIVES, *loose):
        if path not in listing:
            notes.append(path)
            continue
        blob = read(path)
        limit = MAX_INPUT if path in ARCHIVES else MAX_SECTION
        if not isinstance(blob, bytes) or not 0 < len(blob) <= limit:
            raise ValueError(f"invalid script evidence: {path}")
        files[path] = sha256(blob).hexdigest()
        if path in ARCHIVES:
            for where, compressed in members(loads(blob), plugins=path == ARCHIVES[1]):
                add(f"{path}/{where}", inflate(compressed, where))
        else:
            add(path, blob.decode("utf-8-sig"))

    result = analyze(locations, scripts, lexer)
    return {"schema": "hisui-script-reference-triage-v1", "complete": False,
            "can_install": False, "activation": False, "inputs_sha256": files,
            "missing_archives": notes, **result,
            "independent_review_required": ["computed_destinations", "inline_event_commands",
                                            "deployment_and_synthetic_reopen", "pending_pr_reservations"]}


def analyze(locations, scripts, lexer, *, on_row=None):
    if len(locations) != len(scripts) or len(scripts) > 2500:
        raise ValueError("invalid lexical batch")
    output = lexer(scripts)
    if not isinstance(output, list) or len(output) != len(locations):
        raise ValueError("incomplete lexical script report")
    direct, hints, unresolved = {}, {}, Counter()
    dynamic_samples = {}

    def positive(n, first=1, last=None):
        return type(n) is int and n >= first and (last is None or n <= last)

    def mark(agg, mid, at):
        data = agg.setdefault(mid, {"hits": 0, "samples": []})
        data["hits"] += 1
        if len(data["samples"]) < 5:
            data["samples"].append(at)

    for where, row in zip(locations, output, strict=True):
        if not isinstance(row, dict) or any(not isinstance(row.get(k), list)
                 for k in ("literal_candidates", "high_literals", "opacity")):
            raise ValueError("invalid lexical row")
        for line, family, target in row["literal_candidates"]:
            if not positive(line) or family not in CALLS or not positive(target, 1, 9999):
                raise ValueError("invalid lexical target")
            mark(direct, target, f"{where}:{line}:{family}")
        for line, target in row["high_literals"]:
            if not positive(line) or not positive(target, 9000, 9999):
                raise ValueError("invalid high literal")
            mark(hints, target, f"{where}:{line}")
        for line, family in row["opacity"]:
            if not positive(line) or family not in CALLS:
                raise ValueError("invalid opacity row")
            unresolved[family] += 1
            samples = dynamic_samples.setdefault(family, [])
            if len(samples) < 5:
                samples.append(f"{where}:{line}")

    return {"literal_targets": direct, "untyped_high_literals": hints,
            "unresolved": dict(unresolved), "dynamic_samples": dynamic_samples}
