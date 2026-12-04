"""Read-only source contract for the existing Elm laboratory, no new synthesis."""
from __future__ import annotations

from hashlib import sha256
import json
import re


TOWN = "JOHTO_NEW_BARK_TOWN"
LAB = "JOHTO_NEW_BARK_ELM_LAB"
STARTERS = ("CHIKORITA", "CYNDAQUIL", "TOTODILE")
GOOD_HASH = re.compile(r"[0-9a-f]{64}")
LAB_PREVIEW_SHA = "5208c36d61c6d7c7473e906f1ea960cb183222774d1c213f44e452f652fca241"
REGEN_REVISION = "5e2618daf3cdaf729ef1b6666cb4ee3d01c15fdf"
DONOR_REVISION = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
AUTHOR_SHA = "0ec75515960c8ce8a5b415afb6698ceb3ad141448f0196f8659c3bcf6e436db2"


def check_source(warps, story):
    if (warps.get("region") != "JOHTO" or story.get("region") != "JOHTO"
            or warps.get("status") != "STATIC_WARP_COORDINATES_PROPOSED_NOT_ENGINE_VERIFIED"
            or story.get("status") != "STORY_EVENT_COORDINATES_STATIC_ONLY_NOT_GAMEPLAY_TESTED"):
        raise ValueError("Unexpected historical Johto building source")
    pair = [r for r in warps["warps"] if LAB in (r.get("source"), r.get("target"))]
    expected = (
        ("JH_TOWN_TO_ELM_LAB", TOWN, LAB, 5, 21, 10, 11, "JH_LAB_TO_TOWN"),
        ("JH_LAB_TO_TOWN", LAB, TOWN, 9, 12, 5, 22, "JH_TOWN_TO_ELM_LAB"),
    )
    fields = ("key", "source", "target", "x", "y", "arrival_x", "arrival_y", "reverse_key")
    if len(pair) != 2 or any(tuple(r.get(k) for k in fields) != values or
                             r.get("verified_in_engine") is not False
                             for r, values in zip(pair, expected)):
        raise ValueError("Original source door pair is not the reviewed Elm proposal")
    npcs = [r for r in story["npcs"] if r.get("symbol") == LAB]
    npc = npcs[0] if len(npcs) == 1 else {}
    if (tuple(npc.get(k) for k in ("key", "x", "y", "sprite", "handler", "trigger")) !=
            ("JH_NPC_ELM", 10, 4, "NPC_HGSS_Professor_Elm", "elm", "action")
            or npc.get("engine_verified") is not False):
        raise ValueError("Elm is not the exact proposed actor")
    balls = story["starter_balls"]
    if len(balls) != 3 or any(
            (b.get("key"), b.get("symbol"), b.get("handler"), b.get("species"), b.get("sprite"),
             b.get("x"), b.get("y"), b.get("static_tile_x"), b.get("static_tile_y"), b.get("static_tile_id"),
             b.get("interact_from_x"), b.get("interact_from_y")) !=
            ("JH_STARTER_" + mon, LAB, "choose_starter_from_ball", mon, "Object_Ball", col, 7, col, 6,
             5328 + i, col, 8) or b.get("engine_verified") is not False
            for i, (b, mon, col) in enumerate(zip(balls, STARTERS, (7, 10, 13)))):
        raise ValueError("A canonical physical starter ball source changed")
    return pair, npc, balls


def propose(warps, story, bindings, *, lab_bytes=None, approved_existing_role=None,
            regeneration_review_digest=None):
    """Reconcile only a previously reviewed role; never allocate or install.

    Input authority for an actual future mapped role depends on the MapID
    owner ledger and approved artifact manifest. This project ships neither the
    private Map676 bytes nor a high-ID owner binding for Elm.
    """
    doors, actor, balls = check_source(warps, story)
    if not isinstance(bindings, dict) or bindings.get(TOWN) != 1002 or any(
        type(n) is not int or not 1000 <= n < 2000 for n in bindings.values()
    ) or len(set(bindings.values())) != len(bindings):
        raise ValueError("Use the new verified Johto namespace, never alias legacy IDs")
    state = {
        "source_doors": len(doors), "source_actor": actor["key"], "source_balls": [b["species"] for b in balls],
        "existing_lab_mapid": bindings.get(LAB), "install": False, "events": 0,
        "status": "SEALED_MISSING_REVIEWED_ELM_ROOM",
    }
    if lab_bytes is None and approved_existing_role is None and regeneration_review_digest is None:
        return state
    if type(lab_bytes) is not bytes or not isinstance(approved_existing_role, dict):
        raise ValueError("Both authentic private bytes and independently authorized owner record are needed")
    exact = {"map_id", "role", "provenance", "room_sha256", "owner_ledger_sha256",
             "exterior_door_review_sha256", "asset_review_sha256"}
    mid = bindings.get(LAB)
    regenerated = approved_existing_role.get("provenance") == "BLUE_AUTHORED_ELM_PINNED_QA_REGENERATED"
    if regenerated:
        exact |= {"regenerator_revision", "decades_revision", "author_sha256"}
        pin = sha256(json.dumps(approved_existing_role, sort_keys=True, separators=(",", ":"),
                                ensure_ascii=True).encode("ascii")).hexdigest()
        if (type(regeneration_review_digest) is not str or pin != regeneration_review_digest
                or approved_existing_role.get("regenerator_revision") != REGEN_REVISION
                or approved_existing_role.get("decades_revision") != DONOR_REVISION
                or approved_existing_role.get("author_sha256") != AUTHOR_SHA):
            raise ValueError("QA regeneration still requires an independently pinned output and reviewed role")
    elif regeneration_review_digest is not None:
        raise ValueError("No regeneration receipt applies to legacy preview bytes")
    if (set(approved_existing_role) != exact or mid is None or type(mid) is not int
            or approved_existing_role["map_id"] != mid or approved_existing_role["role"] != LAB
            or not (regenerated or approved_existing_role["provenance"] == "BLUE_AUTHORED_ELM_OFFLINE_V1")
            or any(type(approved_existing_role[k]) is not str or not GOOD_HASH.fullmatch(approved_existing_role[k])
                   for k in exact if k.endswith("sha256"))
            or (not regenerated and approved_existing_role["room_sha256"] != LAB_PREVIEW_SHA)
            or sha256(lab_bytes).hexdigest() != approved_existing_role["room_sha256"]):
        raise ValueError("Do not bind a fabricated room, mixed source or unowned map")
    state["status"] = "ELM_REVIEWED_SOURCE_PROPOSAL_ONLY"
    return state
