"""J02 source-backed triage of the 18 legacy Johto preview additions.

Source-only eligibility hints; never allocates MapIDs, deletes historical
rooms, installs services, or claims redistribution was authorized.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from johto_visual import AZALEA_EXISTING_SERVICES, CHERRYGROVE_BUSINESSES, CHERRYGROVE_HOUSES, NEW_MAPS, REGIONAL_INTERIORS

REVIEWED = {
    "scripts/regions/JohtoAzalea.rb": "67cc90fafe1e24ae046ed9f04ccd0aa69f85d34a",
    "data/regions/johto-source.json": "f100dd5a0ee16249380b39fb788632d2a8607e1d",
    "scripts/regions/johto_visual.py": "27ec8ee727e6f46e6b80ec775a33bf875a254b83",
    "scripts/regions/JohtoViolet.rb": "94bdea2d0f0ed3200a5f5d357908bac3a2637d27",
    "scripts/regions/JohtoPilot.rb": "4b71f50acd19693e70d9851952eab9c17f7f1497",
}
PILOT = "scripts/regions/JohtoPilot.rb"
AZALEA = "scripts/regions/JohtoAzalea.rb"
VIOLET = "scripts/regions/JohtoViolet.rb"
DONOR = "data/regions/johto-source.json"
CONTRACT = set(range(682, 700))


def _blob_sha(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def _method(text, name):
    re_def = r"^  def self\." + re.escape(name) + r"[ \t]*\r?\n(.*?)^  end[ \t]*\r?$"
    found = re.findall(re_def, text, re.S | re.M)
    if len(found) != 1:
        raise ValueError("Handler reviewed for a single definition: " + name)
    return found[0].strip()


def only_dialogue(text, name):
    body = _method(text, name)
    # Treat interpolation or any call other than the literal message/guard
    # as new behavior that requires a fresh review.
    return "#{" not in body and bool(re.fullmatch(
        r'(?:return unless progress\s+)?pbMessage\(_INTL\("[^"\r\n]*"\)\)', body))


def catalog(source, visual, businesses, houses, regional, overrides):
    if (type(source) is not dict or set(source) != set(REVIEWED) or any(
            type(raw) is not bytes or _blob_sha(raw) != REVIEWED[path] for path, raw in source.items())):
        raise ValueError("Uma fonte J02 mudou; reveja as funções antes de classificar")
    txt = {path: raw.decode("utf-8") for path, raw in source.items()}
    author = json.loads(txt[DONOR])["source"]
    if (author.get("distribution_approved") is not False
            or "Sem interiores, eventos, NPCs ou músicas Johto" not in author.get("content_scope", "")):
        raise ValueError("Escopo ou direitos da fonte histórica precisam de nova revisão")
    if not all(only_dialogue(txt[PILOT], name) for name in ("neighbor", "cherrygrove_resident", "regional_resident")):
        raise ValueError("Um residente deixou de ser somente diálogo")
    if ("pbPokemonMart" not in _method(txt[PILOT], "cherrygrove_mart")
            or "BlueJohtoPilot.heal" not in _method(txt[VIOLET], "center_clerk")
            or "pbPokemonMart" not in _method(txt[AZALEA], "mart")
            or "BlueJohtoPilot.heal" not in _method(txt[AZALEA], "center_clerk")
            or any(name not in _method(txt[AZALEA], "kurt") for name in ("PREVIOUS_BADGE", "claim_kurt_ball"))):
        raise ValueError("Função de serviço/progressão não corresponde à fonte revisada")
    if set(businesses) != {684, 685} or set(overrides) != {696, 697, 698}:
        raise ValueError("Catálogo de serviços de prévia mudou")

    generic = {683, *houses}
    generic |= {mid for mid, (_, _, _, kind) in regional.items() if mid in CONTRACT and kind == "house"
                and mid not in overrides}
    typ = {mid: ("dialogue_only_no_new_map", "resident dialogue only in the pinned preview handlers") for mid in generic}
    typ[682] = ("named_story_review_no_new_map", "SILVER_HOUSE label, but current neighbor handler is dialogue only")
    for mid, (kind, proof) in {
            684: ("essential_service_candidate", "Cherrygrove healing"),
            685: ("essential_service_candidate", "Cherrygrove Poké Mart"),
            695: ("essential_service_candidate", "Violet Poké Mart"),
            696: ("mission_and_item_candidate", "Kurt badge/state gate and one-time Fast Ball path"),
            697: ("essential_service_candidate", "Azalea registered-item shop"),
            698: ("essential_service_candidate", "Azalea region-scoped healing")}.items():
        if mid in typ:
            raise ValueError("Função do interior aparece em duas classificações")
        typ[mid] = (kind, proof)
    if set(typ) != CONTRACT or not CONTRACT <= visual.keys():
        raise ValueError("Nem todos os 18 interiores declarados têm classificação")
    rows = []
    for mid in sorted(typ):
        kind, why = typ[mid]
        title, parent = visual[mid]
        if mid in overrides:
            title = overrides[mid][1]
        rows.append({"legacy_map_id": mid, "legacy_parent_id": parent, "label": title,
                     "candidate_status": kind, "source_evidence": why,
                     "approved_to_allocate_or_mount": False})
    return {"status": "JOHTO_J02_INTERIOR_SOURCE_CANDIDATES_ONLY", "reviewed_legacy_interiors": len(rows),
            "generic_no_new_map": len(generic), "interiors": rows, "distribution_approved": False,
            "historical_ids_unchanged": True, "can_install": False,
            "remaining": ["map/asset credits and permissions by exact bytes", "verified entry, return, and ownership",
                          "isolated native compile for an essential pilot interior", "remaining J02 regional catalogue"]}


def main():
    sources = {path: (ROOT / path).read_bytes() for path in REVIEWED}
    result = catalog(sources, NEW_MAPS, CHERRYGROVE_BUSINESSES, CHERRYGROVE_HOUSES,
                     REGIONAL_INTERIORS, AZALEA_EXISTING_SERVICES)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
