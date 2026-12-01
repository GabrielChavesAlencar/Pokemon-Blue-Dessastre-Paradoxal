"""Precheck a proposed Windows Blue-Story composition, with no writes or release.

This checks a disposable target census, not the end user's installation. A
passing result is permission to continue reviewing the staging plan, not
permission to use those numbers or set a game readiness marker.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import re

from qa.unified_campaign.johto_mapping import RemapBlocked, RemapPlan, map_id

WIN_STAGING_SCHEMA = "blue-windows-isolated-map-census-v1"
REGIONAL_PROTECTION = {
    "legacy_reference": {3},
    "kanto_celadon": set(range(276,280)),
    "kanto_rock_tunnel_lavender": set(range(604,622)),
    "sinnoh": set(range(442,596)),
    "hoenn": set(range(700,1000)),
}
STATICALLY_PROTECTED = frozenset().union(*REGIONAL_PROTECTION.values())
SHA256 = re.compile(r"[a-f0-9]{64}\Z")


def ids(seq, field):
    if not isinstance(seq,(list,tuple,set,frozenset)):
        raise RemapBlocked("invalid_target_census",field)
    if any(not map_id(num) for num in seq) or len(set(seq))!=len(seq):
        raise RemapBlocked("invalid_target_census",field)
    return frozenset(seq)


@dataclass(frozen=True)
class WindowsCensus:
    indexed: frozenset
    physical: frozenset
    referenced: frozenset
    additional_reservations: frozenset
    legacy_johto: bool
    index_sha256: str

    @classmethod
    def parse(cls, report):
        if not isinstance(report,Mapping) or report.get("schema")!=WIN_STAGING_SCHEMA:
            raise RemapBlocked("invalid_census_schema","windows")
        if (report.get("profile")!="disposable_combined_windows" or
            type(report.get("legacy_johto")) is not bool or
            not isinstance(report.get("index_sha256"),str) or
            not SHA256.fullmatch(report["index_sha256"])):
            raise RemapBlocked("invalid_census_scope","windows")
        indexed=ids(report.get("indexed"),"indexed")
        physical=ids(report.get("physical"),"physical")
        if not indexed or indexed!=physical:
            raise RemapBlocked("orphaned_target_maps","windows")
        if report.get("reference_review_complete") is not True or report.get("unresolved_refs")!=[]:
            raise RemapBlocked("unresolved_target_references","windows")
        return cls(indexed,physical,ids(report.get("referenced"),"referenced"),
                   ids(report.get("additional_reservations"),"additional_reservations"),
                   report["legacy_johto"],report["index_sha256"])


def check_johto_placement(report, proposed, *, expected_source_ids, allowed_external=()):
    """Check a reviewed proposal without finding, reserving or changing IDs."""
    census=WindowsCensus.parse(report)
    if census.legacy_johto:
        raise RemapBlocked("legacy_johto_requires_separate_migration","windows")
    plan=RemapPlan(proposed,allowed_external=allowed_external)
    sources=ids(expected_source_ids,"donor_source_ids")
    if sources != plan.old_to_target.keys():
        raise RemapBlocked("proposal_does_not_cover_donor","windows")
    if not plan.allowed_external <= census.indexed:
        raise RemapBlocked("external_endpoint_not_installed","windows")
    for source,target in plan.old_to_target.items():
        if target in census.indexed:
            raise RemapBlocked("target_occupied",str(target))
        if target in STATICALLY_PROTECTED or target in census.additional_reservations:
            raise RemapBlocked("target_reserved",str(target))
        if target in census.referenced:
            raise RemapBlocked("target_already_referenced",str(target))
    return {"status":"WINDOWS_STAGING_PROPOSAL_ONLY","target_index_sha256":census.index_sha256,
            "mapping_count":len(plan.old_to_target),"allocations":[],"writes":0,
            "can_install":False,"safe_to_merge":False,"native_gameplay_verified":False}
