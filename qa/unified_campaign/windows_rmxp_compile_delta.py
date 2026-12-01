"""Compare full-compiler A/B staging outputs, not an install/merge authorization."""
from __future__ import annotations

from collections.abc import Mapping
import re
from server.ruby_marshal import loads
from qa.unified_campaign import preflight
from qa.unified_campaign import johto_windows_mixed_trial as mixed

SUPPORT = ("Data/CommonEvents.rxdata", "Data/System.rxdata", mixed.INFOS, mixed.TILES)
DIGEST = re.compile("[a-f0-9]{64}")


def _read(root, rel):
    return mixed.READ(root, rel, limit=64_000_000)


def snapshot(root):
    _, paths, _ = preflight.checked_inventory(root)
    return {mid: preflight.digest(path) for mid, path in paths.items()}


def capture(root):
    return snapshot(root), {rel:_read(root,rel) for rel in SUPPORT}


def compare(baseline_after, mixed_after, original_hashes, inserted_hashes):
    return compare_snapshots(capture(baseline_after),capture(mixed_after),original_hashes,inserted_hashes)


def compare_snapshots(baseline_after, mixed_after, original_hashes, inserted_hashes):
    """Compare with baseline post-compile, not with source that compiler can rewrite.

    Both targets must have been independently compiled, starting from the same
    checked native map hashes and source recipe. Use disposable hosted QA only.
    This cannot prove changed Johto events safe or approve a release.
    """
    if (not all(isinstance(m, Mapping) and m and all(type(k) is int and
            0 < k <= 999 and isinstance(v, str) and DIGEST.fullmatch(v)
            for k, v in m.items()) for m in (original_hashes, inserted_hashes)) or
            original_hashes.keys() & inserted_hashes.keys()):
        raise ValueError("Original e inserido precisam de inventários distintos e completos.")
    originals, inserted = set(original_hashes), set(inserted_hashes)
    (a, support_a), (b, support_b) = baseline_after, mixed_after
    if set(a)!=originals or set(b)!=originals|inserted:
        raise ValueError("Compilador removeu ou adicionou mapas fora do plano.")
    output = {
        "baseline_native_rewrites": sum(a[k]!=original_hashes[k] for k in originals),
        "mixed_extra_native_differences": sorted(k for k in originals if a[k]!=b[k]),
        "mixed_johto_rewritten": sorted(k for k in inserted if inserted_hashes[k]!=b[k]),
        "common_events_match": support_a[SUPPORT[0]]==support_b[SUPPORT[0]],
        "system_match": support_a[SUPPORT[1]]==support_b[SUPPORT[1]],
    }
    left, right = [loads(support[mixed.INFOS]) for support in (support_a,support_b)]
    if not (isinstance(left,dict) and set(left)==originals and isinstance(right,dict)
            and set(right)==originals|inserted):
        raise ValueError("MapInfos compilado não equivale ao conjunto planejado.")
    output["native_mapinfo_entries_equal"] = all(left[k]==right[k] for k in originals)
    left, right = [loads(support[mixed.TILES]) for support in (support_a,support_b)]
    if not (isinstance(left,list) and left and isinstance(right,list) and len(right)>len(left)):
        raise ValueError("Tilesets não retêm o prefixo nativo e a camada nova.")
    output["native_tileset_prefix_equal"] = left==right[:len(left)]
    output["extra_tileset_count"] = len(right)-len(left)
    output["no_extra_native_migration_impact"] = (
        not output["mixed_extra_native_differences"] and all(output[k] for k in
            ("common_events_match","system_match","native_mapinfo_entries_equal","native_tileset_prefix_equal"))
    )
    output.update(can_install=False, safe_to_merge=False, allocations=[])
    return output
