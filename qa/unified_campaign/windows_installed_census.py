"""Census of the disposable Windows install prepared by the Blue-Story recipe."""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from qa.unified_campaign import preflight, windows_reference_scan
from qa.unified_campaign.windows_event_script_triage import Triage


def inventory(game):
    indexed, physical, index_hash = preflight.checked_inventory(game)
    return {
        "indexed": sorted(indexed), "physical": sorted(physical), "index_sha256": index_hash,
        "map_sha256": {i: preflight.digest(path) for i, path in sorted(physical.items())},
    }


def summarize(before, after, owners, references, revision):
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Revisão instalada ausente ou inválida.")
    if before["indexed"] != before["physical"] or after["indexed"] != after["physical"]:
        raise ValueError("MapInfos e arquivos físicos divergem; não há censo aceito.")
    if (owners["inventory"]["index_sha256"] != after["index_sha256"]
            or references["index_sha256"] != after["index_sha256"]):
        raise ValueError("Inventário mudou durante o censo.")
    original, installed = set(before["indexed"]), set(after["indexed"])
    removed = sorted(original - installed)
    if removed:
        raise ValueError(f"IDs originais não encontrados no resultado: {removed}.")
    matches = [
        row["id"] for row in owners["maps"]
        if row["ownership"] == "receipt_hash_match" and row["receipt_hash_matched"] == ["Kanto"]
    ]
    # Rows are checked with the persisted install receipt and actual map bytes.
    if not matches or "Kanto" in owners["receipt_errors"]:
        raise ValueError("Recibo Kanto não pôde comprovar posse de mapas nesta montagem.")
    return {
        "schema": 1,
        "status": "WINDOWS_INSTALLED_MAP_CENSUS_NOT_ALLOCATION_APPROVAL",
        "revision": revision,
        "indexed": after["indexed"],
        "physical": after["physical"],
        "index_sha256": after["index_sha256"],
        "base_map_count": len(original),
        "added_map_ids": sorted(installed - original),
        "original_maps_changed": [
            i for i in sorted(original) if before["map_sha256"][i] != after["map_sha256"][i]
        ],
        "kanto_owned_ids": matches,
        "contract_overlap": owners["declared_overlap"],
        "overlap_occupancy": [row for row in owners["maps"] if row["id"] in owners["declared_overlap"]],
        "receipt_evidence": owners["receipt_evidence"],
        "missing_reference_targets": references["missing_targets"],
        "reference_counts": references["reference_counts"],
        "reference_triage": references["unresolved_refs"],
        "reference_review_complete": False,
        "can_install": False,
        "safe_to_merge": False,
        "allocations": [],
        "native_playability_certified": False,
        "published": False,
    }


def main():
    if os.name != "nt" or os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
        raise ValueError("Este fluxo só pode montar um jogo descartável em runner Windows hospedado.")
    project = Path(__file__).resolve().parents[2]
    temp = preflight.checked_path(Path(os.environ["RUNNER_TEMP"]), kind="directory")
    game = project / "game"
    baseline = temp / "blue-original-map-inventory.json"
    revision = os.environ["BLUE_CENSUS_REVISION"]
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Revisão inválida.")
    if sys.argv[1:] == ["--baseline"]:
        with baseline.open("x", encoding="utf-8") as target:
            json.dump(inventory(game), target)
    elif sys.argv[1:] == ["--installed"]:
        before = preflight.strict_json(baseline)
        before["map_sha256"] = {int(k): v for k, v in before["map_sha256"].items()}
        owners = preflight.scan(game)
        triage = Triage()
        refs = windows_reference_scan.collect(game, inspect_commands=triage.page)
        report = summarize(before, inventory(game), owners, refs, revision)
        report["event_script_triage"] = triage.report()
        with (temp / "blue-installed-map-census.json").open("x", encoding="utf-8") as target:
            json.dump(report, target, indent=2)
        print(f"Censo: {len(report['indexed'])} IDs em disco; {len(report['kanto_owned_ids'])} com recibo Kanto; nenhuma alocação.")
    else:
        raise ValueError("Use --baseline ou --installed.")


if __name__ == "__main__":
    main()
