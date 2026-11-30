"""Frieda's single shared Friday item. The optional actor starts hidden."""
from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import command, event_page
from johto_authored_well import ART_NAME
from johto_national_park import _attrs, _floor
from johto_opening import add_event
from johto_route42_surf import _graph, _surface
from server.ruby_marshal import text

MID = 629
SOURCE = 108
ROLE = "JOHTO_ROUTE_32"
NAME = "JH_ROUTE32_FRIEDA"
CONFLICT = re.compile(r"FRIEDA|POISON[ _-]?BARB", re.I)


@dataclass(frozen=True)
class Review:
    actor: tuple[int, int]
    stand: tuple[int, int]
    transit: tuple[tuple[int, int], ...]
    sprite: str
    dry_tags: frozenset[int]
    no_other_frieda_gift: bool


def build(*, stage_rows: list[dict], route32, native_tilesets: list,
          available_sprites: frozenset[str], review: Review | None) -> dict:
    sealed = {"status": "SEALED_PENDING_FRIEDA_R32_INPUTS", "ready": False, "maps": {}, "files": {}}
    if review is None:
        return sealed
    rows = [r for r in stage_rows if r.get("symbol") == ROLE or r.get("source_id") == SOURCE
            or r.get("destination_id") == MID]
    if len(rows) != 1 or tuple(rows[0].get(k) for k in ("symbol", "source_id", "destination_id")) != (ROLE, SOURCE, MID):
        raise ValueError("Rota 32 deve preservar o MapID e a identidade nativa existentes")
    if (not isinstance(review, Review) or review.no_other_frieda_gift is not True
            or not isinstance(review.sprite, str) or ART_NAME.fullmatch(review.sprite) is None
            or review.sprite not in available_sprites or type(review.dry_tags) is not frozenset
            or not review.dry_tags or any(type(n) is not int or n < 0 for n in review.dry_tags)
            or review.dry_tags & {5, 6, 7, 8, 9, 12}
            or type(review.transit) is not tuple or len(review.transit) < 2):
        raise ValueError("Exige insumos existentes, sprite e fluxo de passagem revisados")
    for pt in (review.actor, review.stand, *review.transit):
        _floor(route32, native_tilesets, pt)
    if (len(set(review.transit)) != len(review.transit)
            or {review.actor, review.stand} & set(review.transit)
            or sum(abs(a - b) for a, b in zip(review.actor, review.stand)) != 1):
        raise ValueError("Frieda não pode ocupar as passagens revisadas ou o ponto de interação")
    occupied = set()
    for event in _attrs(route32)["@events"].values():
        a = event.attrs
        if CONFLICT.search(text(a["@name"])):
            raise ValueError("Já há um evento de Frieda ou do presente")
        occupied.add((a["@x"], a["@y"]))
        for page in a["@pages"]:
            for op in page.attrs["@list"]:
                if CONFLICT.search(repr(op.attrs.get("@parameters", ()))):
                    raise ValueError("Já há referência nativa ao presente de Frieda")
    if occupied & {review.actor, review.stand, *review.transit}:
        raise ValueError("Não edite eventos e pontos de passagem anteriores")
    surface = _surface(route32, native_tilesets, frozenset(), review.dry_tags)
    if any(surface.get(pt, ("unknown",))[0] != "dry" for pt in (review.actor, review.stand, *review.transit)):
        raise ValueError("O ponto da Frieda exige chão seco e acessível")
    walk = _graph(surface, review.transit[0], {"dry"}, occupied | {review.actor})
    if not {review.stand, *review.transit} <= walk:
        raise ValueError("A presença de Frieda não pode bloquear o trânsito existente")
    copy = deepcopy(route32)
    page = event_page(script="nil", sprite=review.sprite)
    page.attrs["@graphic"].attrs["@opacity"] = 0
    page.attrs["@through"] = True
    npc = add_event(copy, NAME, review.actor, page)
    eid = npc.attrs["@id"]
    binding = (MID, eid, *review.actor, *review.stand)
    arglist = ",".join(map(str, binding))
    page.attrs["@list"][0] = command(355, f"BlueJohtoRoute32Frieda.interact({arglist})".encode("ascii"))
    return {"status": "SOURCE_ONLY_ROUTE32_FRIEDA_NOT_INSTALLED", "ready": False,
            "maps": {MID: copy}, "files": {}, "runtime": ("JohtoPilot.rb", "JohtoRoute32Frieda.rb"),
            "pending_registration": {"method": "BlueJohtoRoute32Frieda.bind_visibility", "args": binding}}
