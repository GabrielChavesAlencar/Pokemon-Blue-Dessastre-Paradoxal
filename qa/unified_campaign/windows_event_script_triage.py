"""Static RMXP page-script triage for evidence, never for approval or evaluation."""
from collections import Counter
from hashlib import sha256
import re

from qa.unified_campaign import windows_ruby_reference_scan as ruby

# Bounded evidence collection. No input snippets or gameplay/save data in JSON.
MAX_UNIQUE_BYTES = 25_000_000
MAX_SCRIPT_BYTES = 256_000
BATCH = 384
# Report additional matching lines conservatively, including comments/strings.
# A hit is a search lead only; an absent hit cannot clear indirect references.
CANDIDATE_DECIMAL = re.compile(rb"(?<![A-Za-z_0-9])(?:62[2-9]|6[3-9][0-9])(?![A-Za-z_0-9])")


class Triage:
    def __init__(self):
        self.sources = {}
        self.bytes = 0
        self.unread = Counter()

    def add(self, lines, where):
        if not lines or any(not isinstance(line, bytes) for line in lines):
            self.unread["invalid_script_args"] += 1
            return
        size = sum(map(len, lines)) + len(lines)
        if size > MAX_SCRIPT_BYTES:
            self.unread["script_too_large"] += 1
            return
        raw = b"\n".join(lines)
        key = sha256(raw).hexdigest()
        if key not in self.sources:
            if self.bytes + size > MAX_UNIQUE_BYTES or len(self.sources) >= 25_000:
                self.unread["deduplication_limit"] += 1
                return
            self.bytes += size
            self.sources[key] = [raw, 0, []]
        row = self.sources[key]
        row[1] += 1
        if len(row[2]) < 3:
            row[2].append(where)

    @staticmethod
    def plain(args):
        return args[0] if len(args) == 1 else None

    def page(self, commands, where):
        pending = []
        start = 0
        for i, command in enumerate(commands, 1):
            # Native reader already verifies each command's type and args.
            code, args = command.attrs["@code"], command.attrs["@parameters"]
            if code != 655 and pending:
                self.add(pending, f"{where}/command{start}")
                pending = []
            if code == 355:
                pending = [self.plain(args)]
                start = i
            elif code == 655:
                if pending:
                    pending.append(self.plain(args))
                else:
                    self.unread["orphan_continuation"] += 1
            elif code == 111 and args and args[0] == 12:
                self.add(args[1:] if len(args) == 2 else [None], f"{where}/command{i}")
        if pending:
            self.add(pending, f"{where}/command{start}")

    def report(self, lexer=ruby.lex):
        matched, dynamic, loose = {}, Counter(), {}
        order = sorted(self.sources.items())
        for offset in range(0, len(order), BATCH):
            batch = order[offset:offset + BATCH]
            results = lexer([row[0].decode("utf-8", "replace") for _, row in batch])
            for (digest, (raw, hits, where)), result in zip(batch, results, strict=True):
                subset = {int(i) for i in CANDIDATE_DECIMAL.findall(raw)}
                for i in sorted(subset):
                    row = loose.setdefault(i, {"event_scripts": 0, "examples": []})
                    row["event_scripts"] += hits
                    if len(row["examples"]) < 3:
                        row["examples"].append(where[0])
                literal = {}
                for _, method, target in result["literal_candidates"]:
                    literal.setdefault(target, set()).add(method)
                for target, methods in sorted(literal.items()):
                    row = matched.setdefault(target, {"event_scripts": 0, "examples": []})
                    row["event_scripts"] += hits
                    if len(row["examples"]) < 3:
                        row["examples"].append({"location": where[0], "methods": sorted(methods), "sha256": digest})
                for _, method in result["opacity"]:
                    dynamic[method] += hits
        return {
            "event_scripts": sum(row[1] for row in self.sources.values()),
            "unique_scripts": len(order), "recognized_literal_targets": matched,
            "loose_decimal_leads_622_699": loose, "recognized_runtime_expressions": dict(dynamic),
            "unread": dict(self.unread), "review_complete": False, "evaluation": False,
            "can_install": False, "allocations": [],
        }
