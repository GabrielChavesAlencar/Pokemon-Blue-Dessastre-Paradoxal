"""Source-only Goldenrod–Route 35–National Park corridor on existing Johto maps."""
from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import dataclass

from build_johto_elm_lab_v1 import table_values
from build_johto_events import command, event_page
from johto_authored_well import ART_NAME, _warp
from johto_opening import add_event
from server.ruby_marshal import RubyObject, text

GOLDENROD = "JOHTO_GOLDENROD_CITY"
ROUTE35 = "JOHTO_ROUTE_35"
PARK = "JOHTO_NATIONAL_PARK"
PINNED = {GOLDENROD: (83, 604), ROUTE35: (114, 635), PARK: (115, 636)}
EDGES = ((GOLDENROD, ROUTE35), (ROUTE35, PARK))
ENCOUNTERS = "PBS/encounters_johto_national_park.txt"
TRAINERS = "PBS/trainers_johto_national_park.txt"
TYPES = "PBS/trainer_types_johto_national_park.txt"
TRAINER = "BLUE_JOHTO_PARK_BUGCATCHER"
FAMILY = re.compile(r"PBS/(trainer_types|trainers|encounters)(?:_[^/]+)?\.txt", re.I)
HEADER = re.compile(r"^\s*\[([^\]]+)\]\s*(?:#.*)?$")
EVENT_PREFIX = "JH_J10_"
# Species in the tracked Route 35 habitat reference; Park bug mix and all
# encounter weights/levels are original Blue settings, not HGSS copies.
LAND = {
    ROUTE35: (("Land", ((47, "NIDORANfE", 11, 13), (47, "NIDORANmA", 11, 13), (6, "YANMA", 12, 14))),),
    PARK: (
        ("Land", ((35, "CATERPIE", 10, 12), (35, "WEEDLE", 10, 12),
                  (15, "METAPOD", 11, 13), (15, "KAKUNA", 11, 13))),
        ("LandNight", ((50, "VENONAT", 11, 13), (25, "METAPOD", 10, 12), (25, "KAKUNA", 10, 12))),
    ),
}


@dataclass(frozen=True)
class Endpoint:
    trigger: tuple[int, int]
    landing: tuple[int, int]
    facing: int


@dataclass(frozen=True)
class QuickClawReview:
    actor: tuple[int, int]
    approach: tuple[int, int]
    sprite: str
    dry_tags: frozenset[int]
    no_equivalent_gift: bool


def _pbs(native: dict[str, bytes], overlay: dict[str, bytes], species: frozenset[str]) -> dict:
    ours = {p.casefold() for p in (ENCOUNTERS, TRAINERS, TYPES)}
    wild_ids = {str(PINNED[ROUTE35][1]), str(PINNED[PARK][1])}
    for group in (native, overlay):
        for name, blob in group.items():
            family = FAMILY.fullmatch(name)
            if not family:
                continue
            if name.casefold() in ours:
                raise ValueError("Arquivo PBS deste corredor já existe: " + name)
            for line in blob.decode("utf-8-sig").splitlines():
                m = HEADER.fullmatch(line)
                if not m:
                    continue
                key = m[1].split(",", 1)[0].strip()
                if (key.upper() == TRAINER or (family[1].lower() == "encounters"
                        and key.isdecimal() and str(int(key)) in wild_ids)):
                    raise ValueError("Conteúdo anterior é preservado; entrada PBS em conflito: " + name)
    needed = {mon for group in LAND.values() for _, rows in group for _, mon, _, _ in rows}
    needed.update(("LEDYBA", "BUTTERFREE"))
    if not needed <= species:
        raise ValueError("Espécies do corredor não cadastradas: " + ", ".join(sorted(needed - species)))
    lines = ["# Rota 35 e Parque Nacional: encontros autorais Blue."]
    for key, methods in LAND.items():
        lines.append(f"[{PINNED[key][1]}]")
        for method, rows in methods:
            if sum(weight for weight, _, _, _ in rows) != 100:
                raise ValueError("Pesos de encontros precisam somar 100")
            lines.append(f"{method},21")
            lines += [f"    {weight},{mon},{lo},{hi}" for weight, mon, lo, hi in rows]
    type_data = (f"[{TRAINER}]\nName = Caçador de Insetos\nGender = Male\n"
                 "BaseMoney = 20\nSkillLevel = 22\n")
    team_data = (f"[{TRAINER},Rui]\nLoseText = Vou observar os insetos mais de perto!\n"
                 "Pokemon = LEDYBA,12\nPokemon = BUTTERFREE,14\n")
    return {ENCOUNTERS: ("\n".join(lines) + "\n").encode("utf-8"),
            TYPES: type_data.encode("utf-8"), TRAINERS: team_data.encode("utf-8")}


def _attrs(room):
    if not isinstance(room, RubyObject) or room.name != "RPG::Map":
        raise ValueError("O corredor requer mapas nativos RPG::Map já revisados")
    return room.attrs


def _floor(room, tilesets, point) -> None:
    props = _attrs(room)
    if not isinstance(point, tuple) or len(point) != 2 or not all(type(v) is int for v in point):
        raise ValueError("Forneça uma coordenada revisada como par de inteiros")
    x, y = point
    width, height = props["@width"], props["@height"]
    if not (0 <= x < width and 0 <= y < height):
        raise ValueError("Ponto revisado fora do mapa")
    tid = props["@tileset_id"]
    if type(tid) is not int or not 0 < tid < len(tilesets):
        raise ValueError("Tileset do ponto revisado inválido")
    tile = tilesets[tid]
    if not isinstance(tile, RubyObject) or tile.name != "RPG::Tileset":
        raise ValueError("Tileset do ponto revisado inválido")
    shape, cells = table_values(props["@data"].data, 3)
    if shape != (width, height, 3):
        raise ValueError("Dimensões do piso não correspondem ao mapa")
    _, passable = table_values(tile.attrs["@passages"].data, 1)
    _, priorities = table_values(tile.attrs["@priorities"].data, 1)
    stack = [cells[x + width * (y + height * z)] for z in range(3)]
    if (not stack[0] or stack[0] >= len(priorities) or priorities[stack[0]] != 0
            or any(n >= len(passable) or passable[n] & 15 for n in stack if n)):
        raise ValueError("Use apenas piso confirmado, sem bloqueio direcional no destino")


def _triggers(room) -> set:
    touched = set()
    for event in _attrs(room)["@events"].values():
        if text(event.attrs.get("@name")).startswith(EVENT_PREFIX):
            raise ValueError("O corredor já está montado neste mapa")
        touched.add((event.attrs["@x"], event.attrs["@y"]))
    return touched


def build(*, stage_rows: list[dict], maps: dict[int, RubyObject], tilesets: list,
          endpoints: dict[tuple[str, str], tuple[Endpoint, Endpoint]], trainer_at: tuple[int, int],
          dig_at: tuple[int, int], trainer_sprite: str, item_sprite: str,
          installed_character_names: frozenset[str], registered_species: frozenset[str],
          native_pbs: dict[str, bytes], overlay_pbs: dict[str, bytes],
          quick_claw: QuickClawReview | None = None) -> dict:
    """Stage actual reciprocal warps/NPC/item/PBS, with no installation.

    All positions describe externally reviewed points on the exact existing
    inputs. The landing and trigger must differ; neither can reuse an
    existing event. There is deliberately no connection through Route 36.
    Quick Claw is opt-in only for a reviewed NPC and safe Park approach;
    omitting it leaves all original output unchanged.
    """
    potential: dict[str, tuple[int, int]] = {}
    for row in stage_rows:
        key = row.get("symbol")
        if key in PINNED:
            if key in potential:
                raise ValueError("Identidade repetida no corredor: " + key)
            potential[key] = (row.get("source_id"), row.get("destination_id"))
    if potential != PINNED or set(endpoints) != set(EDGES):
        raise ValueError("O corredor precisa das três identidades e duas ligações fixadas")
    mids = {key: pair[1] for key, pair in PINNED.items()}
    if not set(mids.values()) <= set(maps):
        raise ValueError("Forneça todos os mapas nativos das três identidades")
    rooms = {key: deepcopy(maps[mid]) for key, mid in mids.items()}
    used = {key: _triggers(room) for key, room in rooms.items()}

    def reserve(key, at):
        _floor(rooms[key], tilesets, at)
        if at in used[key]:
            raise ValueError(f"Um ponto {at} de {key} já pertence a um evento/reserva")
        used[key].add(at)

    for src, dst in EDGES:
        front, back = endpoints[(src, dst)]
        for key, ep in ((src, front), (dst, back)):
            if not isinstance(ep, Endpoint) or ep.facing not in (2, 4, 6, 8):
                raise ValueError("Extremo de rota inválido")
            reserve(key, ep.trigger)
            reserve(key, ep.landing)
        dx, dy = back.landing
        add_event(rooms[src], f"JH_J10_{mids[src]}_TO_{mids[dst]}", front.trigger, event_page(
            script=f"BlueJohtoNationalPark.forward({mids[src]},{mids[dst]},{dx},{dy},{back.facing})",
            touch=True))
        add_event(rooms[dst], f"JH_J10_{mids[dst]}_TO_{mids[src]}", back.trigger, _warp(
            mids[src], front.landing, front.facing))
    for sprite in (trainer_sprite, item_sprite):
        if not isinstance(sprite, str) or ART_NAME.fullmatch(sprite) is None or sprite not in installed_character_names:
            raise ValueError("O treinador e o item requerem sprites nativos revisados")
    reserve(PARK, trainer_at)
    reserve(PARK, dig_at)
    add_event(rooms[PARK], "JH_J10_PARK_TRAINER", trainer_at, event_page(
        script=f"BlueJohtoNationalPark.trainer({mids[PARK]})", sprite=trainer_sprite))
    page = event_page(script="nil", sprite=item_sprite)
    item_event = add_event(rooms[PARK], "JH_J10_PARK_DIG", dig_at, page)
    eid = item_event.attrs["@id"]
    page.attrs["@list"][0] = command(355, f"BlueJohtoNationalPark.dig({mids[PARK]},{eid})".encode("ascii"))
    empty = event_page(script="nil", touch=True)
    empty.attrs["@trigger"] = 0
    hidden = empty.attrs["@condition"].attrs
    hidden["@self_switch_valid"], hidden["@self_switch_ch"] = True, b"A"
    item_event.attrs["@pages"].append(empty)
    if quick_claw is not None:
        if (not isinstance(quick_claw, QuickClawReview)
                or quick_claw.no_equivalent_gift is not True
                or not isinstance(quick_claw.sprite, str)
                or ART_NAME.fullmatch(quick_claw.sprite) is None
                or quick_claw.sprite not in installed_character_names
                or not isinstance(quick_claw.dry_tags, frozenset) or not quick_claw.dry_tags
                or quick_claw.dry_tags & {5, 6, 7, 8, 9, 12}
                or any(type(tag) is not int or tag < 0 for tag in quick_claw.dry_tags)):
            raise ValueError("Quick Claw precisa de sprite, piso seco e ausência de entrega anterior revisados")
        room = rooms[PARK]
        for event in _attrs(room)["@events"].values():
            for existing_page in event.attrs["@pages"]:
                for cmd in existing_page.attrs["@list"]:
                    params = repr(cmd.attrs.get("@parameters", ())).upper()
                    if re.search(r"QUICK[ _-]?CLAW", params):
                        raise ValueError("Já há referência local a Quick Claw; preserve o evento existente")
        # Reuse the reviewed native terrain graph only in this opt-in path.
        # Imported lazily because the geometry helpers import _attrs/_floor.
        from johto_route42_surf import _graph, _surface

        actor, approach = quick_claw.actor, quick_claw.approach
        reserve(PARK, actor)
        reserve(PARK, approach)
        if sum(abs(a - b) for a, b in zip(actor, approach)) != 1:
            raise ValueError("O ponto de interação deve ser adjacente ao NPC")
        park_end = endpoints[(ROUTE35, PARK)][1]
        start, exit_at = park_end.landing, park_end.trigger
        terrain = _surface(room, tilesets, frozenset(), quick_claw.dry_tags)
        required = (actor, approach, start, exit_at)
        if any(terrain.get(point, ("unknown",))[0] != "dry" for point in required):
            raise ValueError("A entrega não deve usar água, salto ou terreno desconhecido")
        blockers = frozenset((event.attrs["@x"], event.attrs["@y"])
                             for event in _attrs(room)["@events"].values()) - {exit_at}
        access = _graph(terrain, start, {"dry"}, blockers | {actor, exit_at})
        back = _graph(terrain, approach, {"dry"}, blockers | {actor})
        if approach not in access or exit_at not in back:
            raise ValueError("A posição do NPC deve manter a interação e a volta nativa à Rota 35")
        gift_page = event_page(script="nil", sprite=quick_claw.sprite)
        npc = add_event(room, "JH_J10_PARK_QUICK_CLAW", actor, gift_page)
        npc_id = npc.attrs["@id"]
        gift_page.attrs["@list"][0] = command(
            355, f"BlueJohtoNationalPark.quick_claw({mids[PARK]},{npc_id},{actor[0]},{actor[1]})".encode("ascii"))
    return {
        "maps": {mids[key]: room for key, room in rooms.items()},
        "logical_ids": mids,
        "files": _pbs(native_pbs, overlay_pbs, registered_species),
        "required_trainer_keys": ((TRAINER, "Rui", 0),),
        "required_front_sprites": (f"Graphics/Trainers/{TRAINER}.png",),
        "runtime": ("JohtoGoldenrod.rb", "JohtoNationalPark.rb"),
    }
