"""Detached Johto J22 campaign/portal proof audit; no writes or network access."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECEIPTS = "data/regions/johto-j22-portal-receipts.json"
# This snapshot has only non-promoting proofs. A native campaign phase requires
# its own reviewed receipt and policy change, not edits to counters or scope tags.
NON_PROMOTING = {
    "mapid_lab_terrain": "native_terrain_lab",
    "mapid_lab_npc_travel": "native_travel_lab",
    "campaign_authored_encounters": "authored_source_only",
}
PHASES = tuple(range(4, 17))


def load(root, name):
    return json.loads((root / name).read_text(encoding="utf-8"))


def project(ledger, tracker, public_preview, public_registry):
    if (ledger.get("schema"), ledger.get("region"), ledger.get("scope")) != (
        1, "JOHTO", "detached_campaign_status"
    ):
        raise ValueError("wrong status ledger owner or scope")
    coverage = {}
    for row in ledger["receipts"]:
        name = row["id"]
        if (name in coverage or NON_PROMOTING.get(name) != row["kind"]
                or row["accepted_campaign_phase_ids"] != []):
            raise ValueError("scope mismatch: non-campaign evidence may not promote a phase")
        coverage[name] = row["kind"]
    if coverage != NON_PROMOTING:
        raise ValueError("incomplete reviewed receipt classes")
    scoped = ledger["existing_portal_scope"]
    if (scoped.get("source") != "site/public/data/johto-pilot.json"
            or scoped.get("stage") != "authored_pilot_catalog"
            or scoped.get("campaign_playable") is not False
            or scoped.get("public_release") is not False):
        raise ValueError("pilot scope cannot certify the campaign or release")
    if tracker.get("region") != "JOHTO":
        raise ValueError("wrong Johto tracker")
    phases = tracker["phases"]
    if tuple(p["id"] for p in phases) != tuple(range(1, 17)):
        raise ValueError("unexpected Johto phase inventory")
    for phase in phases:
        flag = False if phase["id"] in PHASES else None
        if phase["gameplay_playable"] is not flag or phase["gameplay_tested"] is not flag:
            raise ValueError("phase promotion without an accepted gameplay receipt")
    for key in ("playable_gameplay_phases", "tested_gameplay_phases"):
        row = tracker["progress"][key]
        if type(row["verified"]) is not int or row["verified"] != 0 or row["total"] != len(PHASES):
            raise ValueError("campaign counter disagrees with accepted gameplay receipts")
    if (public_preview.get("region") != "JOHTO"
            or public_preview.get("status") != "preview_only_not_playable"
            or any(type(public_preview.get(name)) is not int or public_preview[name] != 0
                   for name in ("maps_installed", "trainers_compiled", "teams_verified",
                                "encounters_verified", "audio_files_installed"))
            or public_registry["regions"]["JOHTO"]["status"] != "planned"):
        raise ValueError("historical public catalog claims promotion")
    return {"campaign_playable": 0, "campaign_tested": 0, "campaign_total": len(PHASES),
            "separate_evidence": coverage, "public_release": False}


def audit(root=ROOT):
    return project(load(root, RECEIPTS), load(root, "data/regions/johto-progress.json"),
                   load(root, "site/public/data/johto-preview.json"),
                   load(root, "site/public/data/regions.json"))


if __name__ == "__main__":
    print("JOHTO_J22_NO_CAMPAIGN_PROMOTION " + json.dumps(audit(), sort_keys=True))
