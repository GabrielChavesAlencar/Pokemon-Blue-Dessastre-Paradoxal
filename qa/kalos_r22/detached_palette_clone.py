"""Detached R22 tile-sheet extension; never mutate a game, registry or MapID."""
from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import re
import struct

from build_johto_elm_lab_v1 import decode_png, encode_png, table_values
from server.ruby_marshal import RubyData, RubyObject, text

NAME = "BLUE_KALOS_R22_OUTSIDE_QA"
KINDS = ("body", "crest")
TAGS = {"body": 8, "crest": 9}
FIELDS = ("@terrain_tags", "@passages", "@priorities")
PINS = {
    "png": "269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650",
    "@terrain_tags": "a4bccaa361437546042ada2f95e4ada614c50c60f024f558b5155dd3ba1727e9",
    "@passages": "fba350b07b115503e7a5854d01a91e465d8a64bea88e2a5a8863ca63db1da12c",
    "@priorities": "573b6c86b6e50f949799793fe35ce164d375be4758b53b42e508fa3e15c5f693",
}
ACCEPTED_GRAPHICS = frozenset({"Outside", "FRLG_Preview_Outside", "FRLG_Pilot_Outside"})
ORIGINAL_GROUPS = ("Sea", "Sea without shore", "Sea deep", "Sand shore", "Flowers1", "Water rock", "Fountain1")
DIGEST = re.compile(r"[0-9a-f]{64}\Z")
APPROVAL_SCORES = frozenset({"OWNER_AUTHORED_REVIEWED", "OWNER_PERMISSION_VERIFIED"})
AUTHORITY_REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/#-]{2,255}\Z")


@dataclass(frozen=True)
class DetachedPalette:
    tileset: RubyObject
    png: bytes
    metadata: dict


def need(value, message):
    if not value:
        raise ValueError(message)


def hash_(blob):
    need(type(blob) is bytes and 0 < len(blob) <= 32_000_000, "Expected bounded immutable asset bytes")
    return sha256(blob).hexdigest()


def table(attrs, field, expected_count):
    data = attrs.get(field)
    need(isinstance(data, RubyData) and data.name == "Table", f"Not native RMXP Table: {field}")
    need(hash_(data.data) == PINS[field], f"Donor table has changed: {field}")
    shape, entries = table_values(data.data, 1)
    need(shape == (expected_count, 1, 1), f"Table and atlas do not map the same slots: {field}")
    return list(entries)


def checked_tiles(chips, witness):
    """The caller authenticates this review upstream; hashes alone give no rights."""
    need(isinstance(chips, Mapping) and set(chips) == set(KINDS), "Body/crest art missing or out of scope")
    need(isinstance(witness, Mapping) and set(witness) == {
         "schema", "scope", "decision", "review_reference", "art_sha256"
    }, "Approved scoped art witness required; candidate remains sealed")
    need(type(witness["schema"]) is int and witness["schema"] == 1 and
         witness["scope"] == "DETACHED_KALOS_R22_STATIC_ATLAS_QA" and
         isinstance(witness["decision"], str) and witness["decision"] in APPROVAL_SCORES and
         isinstance(witness["review_reference"], str) and AUTHORITY_REF.fullmatch(witness["review_reference"]),
         "Art license/original authorship not reviewed for this detached scope")
    expected = witness["art_sha256"]
    need(isinstance(expected, Mapping) and set(expected) == set(KINDS), "Art witness does not cover exactly both chips")
    result = {}
    for kind in KINDS:
        asset = chips[kind]
        recorded = expected[kind]
        need(isinstance(recorded, str) and DIGEST.fullmatch(recorded)
             and type(asset) is bytes and len(asset) <= 131_072 and hash_(asset) == recorded,
             f"Art bytes not bound to reviewed {kind} witness")
        _, height, rows = decode_png(asset, expected_width=32, max_height=32)
        need(height == 32 and any(any(row[3::4]) for row in rows), f"Not a visible 32x32 tile: {kind}")
        result[kind] = rows
    need(expected["body"] != expected["crest"] and result["body"] != result["crest"],
         "Face and crest need distinct reviewed artwork")
    return result



def _role5_material(base, donor_png):
    """Verify the actual approved template without supplying waterfall art."""
    need(isinstance(base, RubyObject) and base.name == "RPG::Tileset", "Invalid native Role 5 object")
    attrs = base.attrs
    base_name = text(attrs.get("@tileset_name"))
    need(base_name in ACCEPTED_GRAPHICS and hash_(donor_png) == PINS["png"],
         "Expected verified Kanto Role 5 Outside art, not a substitute palette")
    groups = attrs.get("@autotile_names")
    prefix = base_name.removesuffix("Outside")
    need(groups == [(prefix + name).encode("ascii") for name in ORIGINAL_GROUPS],
         "Original Role 5 autotile groups do not match the source")
    width, height, donor_rows = decode_png(donor_png, expected_width=256)
    need(height % 32 == 0, "Outside art must align to native 32px rows")
    first = 384 + 8 * (height // 32)
    need(first + 8 <= 65536, "Native tile numbers would overflow")
    baseline = {field: table(attrs, field, first) for field in FIELDS}
    need(not any(tag in (8, 9) for tag in baseline["@terrain_tags"]),
         "Role 5 unexpectedly contains waterfall tags")
    return width, height, donor_rows, first, baseline


def inspect_role5(base, donor_png):
    """Evidence of space for detached append only; creates no art/tileset."""
    width, height, _, first, baseline = _role5_material(base, donor_png)
    return {"status": "DONOR_BOUND_DETACHED_NO_ASSET_APPROVAL",
            "donor_size_px": [width, height], "existing_slots": first,
            "would_append_slots": [first, first + 1],
            "waterfall_tag_counts": {tag: baseline["@terrain_tags"].count(tag) for tag in (8, 9)},
            "registered_tileset_id": None, "native_gameplay_verified": False}


def build_detached_palette(base, donor_png, *, chips, verified_art_witness=None):
    """Make unregistered clone bytes; callers do not get authority to mount.

    No registry/index input is accepted, and nothing is written/imported.
    The old PNG pixels, seven autotile references and old table entries stay
    intact. The caller owns validating rights beyond this detached audit.
    """
    reviewed = checked_tiles(chips, verified_art_witness)
    width, height, donor_rows, first, baseline = _role5_material(base, donor_png)
    # All positions remain untranslated. Only the last new complete RMXP
    # row changes: 2 designated tiles and 6 explicitly blocked padding cells.
    band = [reviewed["body"][y] + reviewed["crest"][y] + bytes(6 * 32 * 4) for y in range(32)]
    art = encode_png(width, donor_rows + band)
    rw, rh, pixels = decode_png(art, expected_width=width, max_height=20_032)
    need(rw == width and rh == height + 32 and pixels[:height] == donor_rows, "Original Kanto art would change")

    cloned = deepcopy(base)
    copy = cloned.attrs
    copy.update({"@id": None, "@tileset_name": NAME.encode("ascii"), "@name": NAME.encode("ascii")})
    new = {
        "@terrain_tags": [TAGS[k] for k in KINDS] + [0] * 6,
        "@passages": [15] * 8,
        "@priorities": [0] * 8,
    }
    for field in FIELDS:
        words = baseline[field] + new[field]
        n = len(words)
        raw = struct.pack("<5I", 1, n, 1, 1, n) + struct.pack(f"<{n}H", *words)
        copy[field] = RubyData("Table", raw)
    return DetachedPalette(cloned, art, {
        "status": "DETACHED_R22_PALETTE_CANDIDATE_NOT_INSTALLABLE",
        "artwork_review_reference": verified_art_witness["review_reference"],
        "scope": "R22", "body_tile": first, "crest_tile": first + 1,
        "padding_tiles": list(range(first + 2, first + 8)),
        "original_art_sha256": PINS["png"], "candidate_art_sha256": hash_(art),
        "registered_tileset_id": None, "map_ids_allocated": [],
        "map_linked": False, "installed": False, "native_gameplay_verified": False,
    })
