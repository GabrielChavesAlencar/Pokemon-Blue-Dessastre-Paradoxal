"""Optional Kiyo in the approved B1F only, on top of reviewed stairs."""
from __future__ import annotations

import csv
import re
from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import command, event_page
from johto_authored_well import ART_NAME
from johto_mahogany_corridor import B1, B2, IDS, MORTAR, PREFIX
from johto_national_park import _attrs, _floor
from johto_opening import add_event
from johto_route42_surf import _graph, _surface
from johto_whirl_island_guard import _exact_transfer
from server.ruby_marshal import text

ACTOR = "JH_MORTAR_KIYO"
PBS = "PBS/trainers_johto_mortar_kiyo.txt"
FAMILY = re.compile(r"PBS/trainers(?:_[^/]+)?\.txt", re.I)
HEADER = re.compile(r"^\[([^\]]+)\]$")
CONFLICT = re.compile(r"KIYO|TYROGUE", re.I)


@dataclass(frozen=True)
class Stair:
    trigger: tuple[int, int]
    arrival: tuple[int, int, int]


@dataclass(frozen=True)
class Review:
    actor: tuple[int, int]
    stand: tuple[int, int]
    sprite: str
    dry_tags: frozenset[int]
    upper_down: Stair
    basement_up: Stair
    basement_deeper: Stair
    deeper_return: Stair
    no_previous_kiyo_or_gift: bool


def _validate_warp(room, name, target, stair):
    if (not isinstance(stair, Stair) or type(stair.arrival) is not tuple or len(stair.arrival) != 3
            or any(type(v) is not int for v in stair.arrival) or stair.arrival[2] not in (2, 4, 6, 8)):
        raise ValueError("A escada exige o limiar e o pouso nativo revisados")
    if _exact_transfer(room, name, (target, *stair.arrival)) != stair.trigger:
        raise ValueError("Não substituir um degrau já montado")


def _trainer_pbs(effective):
    if len({p.casefold() for p in effective}) != len(effective):
        raise ValueError("PBS efetivo ambíguo")
    for path, content in effective.items():
        if path.casefold() == PBS.casefold():
            raise ValueError("Já existe catálogo local de Kiyo")
        if not FAMILY.fullmatch(path):
            continue
        for line in content.decode("utf-8-sig").splitlines():
            match = HEADER.fullmatch(line.partition("#")[0].strip())
            if not match:
                continue
            parts = next(csv.reader([match[1]], skipinitialspace=True))
            if len(parts) >= 2 and parts[0].strip().upper() == "BLACKBELT" and parts[1].strip().casefold() == "johto kiyo":
                raise ValueError("Chave nativa de Kiyo em conflito")
    return ("# Optional Mount Mortar B1F. Both source versions share this team.\n"
            "[BLACKBELT,Johto Kiyo]\n"
            "LoseText = Treinar com você valeu a viagem!\n"
            "Pokemon = HITMONLEE,34\n"
            "Pokemon = HITMONCHAN,34\n").encode("utf-8")


def build(*, corridor: dict, stage_rows: list[dict], tilesets: list, effective_pbs: dict[str, bytes],
          approved_art: frozenset[str], native_types: frozenset[str], native_species: frozenset[str],
          review: Review | None) -> dict:
    sealed = {"status": "SEALED_PENDING_MORTAR_KIYO_DEPTH", "ready": False, "maps": {}, "files": {}}
    if review is None:
        return sealed
    if (corridor.get("ready") is not False or corridor.get("uses_native_route_and_lake_surf") is not True
            or corridor.get("no_story_or_battles") is not True or "BLACKBELT" not in native_types
            or not {"HITMONLEE", "HITMONCHAN", "TYROGUE"} <= native_species
            or "Graphics/Trainers/BLACKBELT.png" not in approved_art):
        raise ValueError("Exige o corredor completo em fonte, espécie e classe nativas com arte aprovada")
    roles = {MORTAR, B1, B2}
    parents = {role: IDS[role][1] for role in roles}
    rows = [r for r in stage_rows if r.get("symbol") in roles or r.get("destination_id") in parents.values()
            or r.get("source_id") in {IDS[role][0] for role in roles}]
    if (len(rows) != 3 or {r.get("symbol"): (r.get("source_id"), r.get("destination_id")) for r in rows}
            != {role: IDS[role] for role in roles}
            or any(corridor["logical_ids"].get(role) != mid for role, mid in parents.items())):
        raise ValueError("Preserve as três identidades comprovadas sem atribuir MapID")
    if (not isinstance(review, Review) or review.no_previous_kiyo_or_gift is not True
            or type(review.sprite) is not str or ART_NAME.fullmatch(review.sprite) is None
            or f"Graphics/Characters/{review.sprite}.png" not in approved_art
            or type(review.dry_tags) is not frozenset or not review.dry_tags
            or any(type(v) is not int or v < 0 for v in review.dry_tags)
            or review.dry_tags & {5, 6, 7, 8, 9, 12}):
        raise ValueError("Kiyo exige região, sprite, ausência de entrega duplicada e solo revisados")
    maps = corridor["maps"]
    upper_id, mid, deeper_id = (parents[key] for key in (MORTAR, B1, B2))
    upper, room, deeper = (maps[n] for n in (upper_id, mid, deeper_id))
    for source, target, stair in ((upper, mid, review.upper_down), (room, upper_id, review.basement_up),
                                  (room, deeper_id, review.basement_deeper), (deeper, mid, review.deeper_return)):
        _validate_warp(source, PREFIX + f"STAIRS_{target}", target, stair)
    entrance_a, entrance_b = review.upper_down.arrival[:2], review.deeper_return.arrival[:2]
    return_a, return_b = review.basement_up.trigger, review.basement_deeper.trigger
    relevant = (entrance_a, entrance_b, return_a, return_b, review.actor, review.stand)
    for pt in relevant:
        _floor(room, tilesets, pt)
    if len(set(relevant)) != len(relevant) or sum(abs(a-b) for a, b in zip(review.actor, review.stand)) != 1:
        raise ValueError("Kiyo não pode ocupar escada, pouso ou via de recuo")
    occupied = set()
    for event in _attrs(room)["@events"].values():
        if CONFLICT.search(text(event.attrs["@name"])):
            raise ValueError("O porão já tem Kiyo ou Tyrogue")
        occupied.add((event.attrs["@x"], event.attrs["@y"]))
        for pg in event.attrs["@pages"]:
            for op in pg.attrs["@list"]:
                if CONFLICT.search(repr(op.attrs.get("@parameters", ()))):
                    raise ValueError("Há chamada existente a Kiyo ou Tyrogue nesta sala")
    if occupied & {entrance_a, entrance_b, review.actor, review.stand}:
        raise ValueError("Não sobrepor eventos anteriores")
    terrain = _surface(room, tilesets, frozenset(), review.dry_tags)
    if any(terrain.get(pt, ("unknown",))[0] != "dry" for pt in relevant):
        raise ValueError("Exige caminho existente de terra; não inventar Surf/Waterfall")
    obstacles = occupied | {review.actor}
    if (review.stand not in _graph(terrain, entrance_a, {"dry"}, obstacles)
            or return_a not in _graph(terrain, review.stand, {"dry"}, obstacles - {return_a})
            or return_b not in _graph(terrain, entrance_a, {"dry"}, obstacles - {return_b})
            or return_a not in _graph(terrain, entrance_b, {"dry"}, obstacles - {return_a})):
        raise ValueError("O ator deve manter a travessia anterior e a volta sem iniciar batalha")
    payload = _trainer_pbs(effective_pbs)
    copy = deepcopy(room)
    page = event_page(script="nil", sprite=review.sprite)
    npc = add_event(copy, ACTOR, review.actor, page)
    args = ",".join(map(str, (npc.attrs["@id"], *review.actor, *review.stand)))
    page.attrs["@list"][0] = command(355, f"BlueJohtoMortarKiyo.interact({args})".encode("ascii"))
    return {"status": "SOURCE_ONLY_MORTAR_KIYO_NOT_INSTALLED", "ready": False,
            "maps": {mid: copy}, "files": {PBS: payload}, "runtime": ("JohtoPilot.rb", "JohtoMortarKiyo.rb")}
