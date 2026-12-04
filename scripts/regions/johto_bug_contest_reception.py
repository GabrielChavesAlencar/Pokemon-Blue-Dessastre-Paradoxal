"""Optional source-only notice at the reviewed R35 National Park gate desk.

HGSS gatehouse: pret/pokeheartgold@1bb969ba758933a0bc319bbf4017ea0a2ffda588,
src/data/map_headers.h and scr_seq_0242_R35R0201.s, which distinguishes
the desk's start and end actions. No registration or exit is added here.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import command
from johto_authored_well import ART_NAME
from johto_national_park import PINNED, ROUTE35, _attrs, _floor
from johto_route42_surf import DIRECTIONS, _graph, _surface
from johto_whirl_island_guard import _event, _exact_transfer
from server.ruby_marshal import text


GATEHOUSE = "JOHTO_ROUTE_35_NATIONAL_PARK_GATEHOUSE"


@dataclass(frozen=True)
class PriorDoor:
    name: str
    event_id: int
    trigger: tuple[int, int]
    arrival: tuple[int, int, int]


@dataclass(frozen=True)
class Review:
    # This is an existing approved gatehouse binding, never a proposed ID.
    gatehouse_id: int
    inbound: PriorDoor
    outbound: PriorDoor
    actor_name: str
    actor_id: int
    actor_xy: tuple[int, int]
    reading_xy: tuple[int, int]
    actor_sprite: str
    dry_tags: frozenset[int]


def _door(room, proof, target):
    if (not isinstance(proof, PriorDoor) or not isinstance(proof.name, str) or not proof.name
            or type(proof.event_id) is not int or proof.event_id <= 0 or len(proof.arrival) != 3
            or any(type(n) is not int for n in proof.arrival) or proof.arrival[-1] not in (2, 4, 6, 8)):
        raise ValueError("Exige porta anterior certificada, chegada e direção reais")
    _event(room, proof.name, proof.event_id)
    if _exact_transfer(room, proof.name, (target, *proof.arrival)) != proof.trigger:
        raise ValueError("Não altere as entradas ou saídas nativas anteriores")


def reception_command(mid: int, actor_id: int, actor_name: str, xy, reading):
    # Convert only the already reviewed event name to inert ASCII; never
    # interpolate a donor-controlled Ruby string into the event callback.
    encoded_actor = actor_name.encode("utf-8").hex()
    if not 2 <= len(encoded_actor) <= 510:
        raise ValueError("Nome autoral do balcão fora do limite de identidade")
    x, y = xy
    sx, sy = reading
    return f'BlueJohtoBugContestReception.ask({mid},{actor_id},{x},{y},{sx},{sy},"{encoded_actor}")'


def build(*, stage_rows: list[dict], reviewed_native_roles: dict[str, int],
          route35, gatehouse, native_tilesets: list, approved_actor_sprites: frozenset[str],
          review: Review | None) -> dict:
    sealed = {"status": "SEALED_PENDING_CONTEST_RECEPTION_PROOF", "ready": False, "maps": {}, "files": {}}
    if review is None:
        return sealed
    source, route_id = PINNED[ROUTE35]
    if (not isinstance(review, Review) or type(review.gatehouse_id) is not int
            or not 1 <= review.gatehouse_id <= 999 or review.gatehouse_id == route_id
            or 609 <= review.gatehouse_id <= 621
            or reviewed_native_roles != {ROUTE35: route_id, GATEHOUSE: review.gatehouse_id}
            or type(review.actor_id) is not int or review.actor_id <= 0
            or not isinstance(review.actor_name, str) or not review.actor_name.strip()
            or not isinstance(review.actor_sprite, str) or not ART_NAME.fullmatch(review.actor_sprite)
            or review.actor_sprite not in approved_actor_sprites
            or not review.dry_tags or review.dry_tags & {5, 6, 7, 8, 9, 12}
            or any(type(n) is not int or n < 0 for n in review.dry_tags)):
        raise ValueError("Somente a recepção existente e a arte nativa já aprovadas")
    mid = review.gatehouse_id
    rows = [r for r in stage_rows if r.get("symbol") in (ROUTE35, GATEHOUSE)
            or r.get("destination_id") in (route_id, mid)]
    if (len(rows) != 2 or {r.get("symbol"): r.get("destination_id") for r in rows} != reviewed_native_roles
            or any(r.get("symbol") == ROUTE35 and r.get("source_id") != source for r in rows)):
        raise ValueError("O estágio não comprova a identidade da rota e da guarita existente")
    _door(route35, review.inbound, mid)
    _door(gatehouse, review.outbound, route_id)
    _floor(route35, native_tilesets, review.outbound.arrival[:2])
    incoming = review.inbound.arrival[:2]
    _floor(gatehouse, native_tilesets, incoming)
    _floor(gatehouse, native_tilesets, review.reading_xy)
    _floor(gatehouse, native_tilesets, review.actor_xy)
    x, y = review.actor_xy
    sx, sy = review.reading_xy
    out_at = review.outbound.trigger
    if (abs(x - sx) + abs(y - sy) != 1 or len({incoming, out_at, review.actor_xy, review.reading_xy}) != 4):
        raise ValueError("O balcão não ocupa chegadas, desembarque ou o retorno anterior")
    actor = _event(gatehouse, review.actor_name, review.actor_id).attrs
    all_events = _attrs(gatehouse)["@events"]
    occupied = set()
    for event in all_events.values():
        props = event.attrs
        point = props["@x"], props["@y"]
        if point in occupied:
            raise ValueError("Não duplique o balcão ou substitua um segundo evento existente")
        occupied.add(point)
    if (actor["@x"], actor["@y"]) != (x, y) or len(actor["@pages"]) != 1:
        raise ValueError("Não mover pessoa nem mexer nas páginas existentes")
    page = actor["@pages"][0].attrs
    cond = page["@condition"].attrs
    if (page.get("@trigger") != 0 or page.get("@move_type") != 0 or page.get("@through") is not False
            or text(page["@graphic"].attrs["@character_name"]) != review.actor_sprite
            or any(cond.get(key) for key in ("@switch1_valid", "@switch2_valid", "@variable_valid", "@self_switch_valid"))
            or [c.attrs.get("@code") for c in page["@list"]] != [0]):
        raise ValueError("Só um ator decorativo e parado pode receber esta interação de leitura")
    surface = _surface(gatehouse, native_tilesets, frozenset(), review.dry_tags)
    if (incoming in occupied or review.reading_xy in occupied or
            any(surface.get(p, ("unknown",))[0] != "dry" for p in (incoming, review.reading_xy, out_at))):
        raise ValueError("Use piso seco de chegada, leitura e retorno")
    walk = _graph(surface, incoming, {"dry"}, occupied)
    ox, oy = out_at
    if review.reading_xy not in walk or not any(
            (ox - dx, oy - dy) in walk and not surface[(ox - dx, oy - dy)][1] & out
            and not surface[out_at][1] & back for dx, dy, out, back in DIRECTIONS):
        raise ValueError("O visitante precisa alcançar o balcão e a mesma saída a pé")
    copy = deepcopy(gatehouse)
    target = _event(copy, review.actor_name, review.actor_id).attrs
    cmd = reception_command(mid, review.actor_id, review.actor_name, review.actor_xy, review.reading_xy)
    target["@pages"][0].attrs["@list"].insert(0, command(355, cmd.encode("ascii")))
    return {"status": "SOURCE_ONLY_BUG_CONTEST_RECEPTION_NOT_INSTALLED", "ready": False,
            "maps": {mid: copy}, "files": {}, "runtime": ("JohtoPilot.rb", "JohtoBugContestReception.rb"),
            "local_information_only_no_registration": True}
