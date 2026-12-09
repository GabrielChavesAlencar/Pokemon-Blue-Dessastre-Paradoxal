"""Pair three bounded receipts from the inactive hosted Kanto route draft."""
from dataclasses import dataclass
from math import ceil
from pathlib import Path
import argparse
import json
import re
from statistics import median

REF = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"[0-9a-f]{64}")
NONCE = re.compile(r"[0-9a-f]{32}")
LABELS = ("before", "candidate", "after")
HOOKS = ("setup", "autoplay", "autoplayAsCue", "apply_map", "kanto_integrated", "auto_deposit")
EDGE_COUNT = 16
DIRECTIONS = {(348, 352): 2, (352, 348): 8}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def numbers(raw, size=None, *, limit=60_000_000):
    parts = raw.split(",")
    need(size is None or len(parts) == size, "wrong numeric field size")
    need(all(re.fullmatch(r"(?:0|[1-9][0-9]{0,8})", part) for part in parts),
         "invalid unsigned decimal")
    result = tuple(map(int, parts))
    need(all(value <= limit for value in result), "oversized numeric sample")
    return result


@dataclass(frozen=True)
class Edge:
    index: int
    phase: str
    start: tuple
    source: tuple
    dest: tuple
    direction: int
    resident: int
    audio: tuple
    gaps: tuple
    hooks: tuple

    @property
    def witnesses(self):
        return self.phase, self.start, self.source, self.dest, self.direction, self.resident, self.audio

    @property
    def group(self):
        return f"{self.source[0]}->{self.dest[0]}:{self.phase}:resident{self.resident}"


@dataclass(frozen=True)
class Receipt:
    label: str
    revision: str
    geometry: str
    nonce: str
    config: tuple
    edges: tuple


def load_receipt(data, *, label, revision, geometry, nonce, expected_music=None):
    need(len(data) <= 512_000 and data.endswith(b"\n"), "invalid native receipt size/terminator")
    lines = data.decode("utf-8", errors="strict").splitlines()
    need(len(lines) == EDGE_COUNT + 1 and all(line for line in lines), "wrong native sample count")
    head = lines[0].split("\t")
    need(label in LABELS and REF.fullmatch(revision) and DIGEST.fullmatch(geometry)
         and NONCE.fullmatch(nonce) and head[:5] == ["KANTO_ROUTE_EDGE_V1", label, revision, geometry, nonce]
         and len(head) == 6, "stale or mismatched native proof identity")
    config = numbers(head[5], 4, limit=20_000)
    need(all(config), "invalid display/sound settings")
    edges = []
    for i, line in enumerate(lines[1:]):
        row = line.split("\t")
        need(len(row) == 12 + 2 * len(HOOKS) and row[0] == "E", "invalid edge record shape")
        index, phase, start, source, dest, direction, resident, title, volume, pitch, gaps = row[1:12]
        need(index == str(i) and phase == ("approach" if i == 0 else "warm"),
             "missing, repeated or reordered edge")
        start, source, dest = (numbers(value, 3, limit=10_000) for value in (start, source, dest))
        d, mounted, vol, pt = (numbers(value, 1, limit=200)[0] for value in (direction, resident, volume, pitch))
        directed = (348, 352) if i % 2 == 0 else (352, 348)
        need((source[0], dest[0]) == directed and d == DIRECTIONS[directed] and mounted in (0, 1),
             "geometry outside the known reciprocal native edge")
        need(start[0] == source[0] and (start != source if i == 0 else start == source == edges[-1].dest),
             "warp/reposition in the timed pair")
        witness=(title,vol,pt)
        no_cue=("__NO_MAP_CUE__",0,100)
        if expected_music is not None:
            need(witness==tuple(expected_music[str(dest[0])]),"BGM witness does not match sealed route")
        need((witness==no_cue and expected_music is not None) or
             (title!="__NO_MAP_CUE__" and title and title.strip()==title and
              len(title.encode("utf-8"))<=200 and all(ord(char)>=32 for char in title) and
              1<=vol<=100 and 50<=pt<=150),"invalid BGM witness")
        deltas = numbers(gaps)
        need(72 <= len(deltas) <= 900 and all(deltas), "missing/non-monotonic frame gaps")
        flat = [numbers(value, 1)[0] for value in row[12:]]
        hooks = tuple(zip(flat[::2], flat[1::2]))
        need(all(c <= 500 and (c > 0 or usec == 0) for c, usec in hooks), "invalid hook duration")
        edges.append(Edge(i, phase, start, source, dest, d, mounted, (title, vol, pt), deltas, hooks))
    return Receipt(label, revision, geometry, nonce, config, tuple(edges))


def p95(values):
    return sorted(values)[ceil(0.95 * len(values)) - 1]


def stats(us):
    return {"p50_ms": round(median(us) / 1000, 3), "p95_ms": round(p95(us) / 1000, 3),
            "max_ms": round(max(us) / 1000, 3), "samples": len(us)}


def hook_totals(edges):
    # Hooks are nested; do not sum duration across labels.
    return {name: {"calls": sum(edge.hooks[i][0] for edge in edges),
                   "inclusive_ms": round(sum(edge.hooks[i][1] for edge in edges) / 1000, 3)}
            for i, name in enumerate(HOOKS)}


def compare(before, candidate, after):
    need(tuple(x.label for x in (before, candidate, after)) == LABELS
         and before.revision == after.revision != candidate.revision
         and len({before.nonce, candidate.nonce, after.nonce}) == 3,
         "expected independently launched before/candidate/after")
    need(before.geometry == candidate.geometry == after.geometry
         and before.config == candidate.config == after.config, "geometry or settings drift")
    groups = {}
    pair_rows = []
    for a0, b, a1 in zip(before.edges, candidate.edges, after.edges, strict=True):
        need(a0.witnesses == b.witnesses == a1.witnesses, "edge, tile, prewarm or BGM mismatch")
        groups.setdefault(b.group, []).append((a0, b, a1))
        base_max = median([max(a0.gaps), max(a1.gaps)])
        pair_rows.append({"edge": b.index, "group": b.group,
                          "baseline_bracket_max_ms": round(base_max / 1000, 3),
                          "candidate_max_ms": round(max(b.gaps) / 1000, 3),
                          "candidate_minus_bracket_ms": round((max(b.gaps) - base_max) / 1000, 3)})
    output = {}
    for name, pairs in groups.items():
        sections = {}
        for i, label in enumerate(LABELS):
            edges = [pair[i] for pair in pairs]
            frames = [gap for edge in edges for gap in edge.gaps]
            sections[label] = {"frames": stats(frames), "crossing_max": stats([max(edge.gaps) for edge in edges]),
                               "hooks": hook_totals(edges)}
        output[name] = sections
    return {"benchmark": "hosted_disposable_native_seam", "baseline": before.revision,
            "candidate": candidate.revision, "geometry": before.geometry, "settings": before.config,
            "p95_method": "nearest-rank", "paired_round_trips": EDGE_COUNT // 2,
            "groups": output, "pairs": pair_rows,
            "audio_mode": "no_map_cue" if all(e.audio[0]=="__NO_MAP_CUE__" for e in candidate.edges) else "native_cue",
            "guarantees": "no absolute frame-time requirement; native host observations only"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline", required=True)
    p.add_argument("--candidate", required=True)
    p.add_argument("--geometry", required=True)
    p.add_argument("--nonces", nargs=3, required=True)
    p.add_argument("receipts", nargs=3, type=Path)
    args = p.parse_args()
    revisions = (args.baseline, args.candidate, args.baseline)
    payloads = []
    for label, revision, nonce, file in zip(LABELS, revisions, args.nonces, args.receipts, strict=True):
        need(not file.is_symlink() and file.is_file() and file.stat().st_size <= 512_000,
             "missing or unsafe native receipt")
        payloads.append(load_receipt(file.read_bytes(), label=label, revision=revision,
                                     geometry=args.geometry, nonce=nonce))
    print(json.dumps(compare(*payloads), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
