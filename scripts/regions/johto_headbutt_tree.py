"""J20 optional local Headbutt using a reviewed decorative R29 tree.

Essentials v21.1 ea7b5d56d2436591160983c4e641a2ceee2d875a:
004_Overworld_FieldMoves.rb defines pbHeadbutt(event), and the native
EncounterType registry defines HeadbuttLow/High. No rates or species
are sourced from this module, and the existing tree is never moved.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import command
from johto_national_park import _attrs, _floor
from johto_olivine_approach import ENCOUNTER, HEADER
from johto_route42_surf import _surface
from server.ruby_marshal import text

ROLE = "JOHTO_ROUTE_29"
SOURCE_ID = 104
PREFIX = "JH_J20_TREE_"
METHODS = frozenset(("HeadbuttLow", "HeadbuttHigh"))


@dataclass(frozen=True)
class Review:
    prior_approved_id: int
    event_id: int
    existing_name: str
    sprite: str
    tree_xy: tuple[int, int]
    stand_xy: tuple[int, int]
    dry_tags: frozenset[int]


def _native_tables(pbs, mid):
    if len({name.casefold() for name in pbs}) != len(pbs):
        raise ValueError("PBS efetivo ambíguo")
    count = 0
    rows = {}
    for name, payload in pbs.items():
        if not ENCOUNTER.fullmatch(name):
            continue
        selected = False
        current = None
        for raw in payload.decode("utf-8-sig").splitlines():
            line = raw.partition("#")[0].strip()
            if not line:
                continue
            if line.startswith("["):
                match = HEADER.fullmatch(line)
                selected = bool(match and int(match[1]) == mid)
                if selected:
                    count += 1
                current = None
            elif selected:
                cells = [field.strip() for field in line.split(",")]
                if not cells[0].isdigit():
                    current = cells[0]
                    if current in METHODS:
                        if current in rows or len(cells) > 2 or (len(cells) == 2 and cells[1] != "0"):
                            raise ValueError("Cada método Headbutt existente deve ter tabela única e frequência de chão zero")
                        rows[current] = 0
                elif current in METHODS:
                    if not (3 <= len(cells) <= 4 and int(cells[0]) > 0 and cells[1]
                            and all(n.isdecimal() and 1 <= int(n) <= 100 for n in cells[2:])
                            and (len(cells) == 3 or int(cells[2]) <= int(cells[3]))):
                        raise ValueError("O método nativo contém uma linha de encontro inválida")
                    rows[current] += 1
    return count == 1 and set(rows) == METHODS and all(rows.values())


def build(*, stage_rows: list[dict], route29, native_tilesets: list, effective_pbs: dict[str, bytes],
          approved_tree_sprites: frozenset[str], review: Review | None) -> dict:
    sealed = {"status": "SEALED_PENDING_NATIVE_HEADBUTT_TREE_BINDING", "maps": {}, "files": {}, "ready": False}
    if review is None:
        return sealed
    if (not isinstance(review, Review) or type(review.prior_approved_id) is not int
            or not 1 <= review.prior_approved_id <= 999 or 609 <= review.prior_approved_id <= 621
            or type(review.event_id) is not int or review.event_id <= 0
            or not isinstance(review.existing_name, str) or not review.existing_name.strip()
            or "headbutttree" in review.existing_name.lower() or review.existing_name.startswith(PREFIX)
            or not isinstance(review.sprite, str) or not review.sprite or review.sprite not in approved_tree_sprites
            or not review.dry_tags or review.dry_tags & {5, 6, 7, 8, 9, 12}
            or any(type(tag) is not int or tag < 0 for tag in review.dry_tags)):
        raise ValueError("Use apenas árvore decorativa e identidade de Rota 29 já autorizadas")
    mid = review.prior_approved_id
    rows = [row for row in stage_rows if row.get("symbol") == ROLE
            or row.get("source_id") == SOURCE_ID or row.get("destination_id") == mid]
    if len(rows) != 1 or tuple(rows[0].get(key) for key in ("symbol", "source_id", "destination_id")) != (
            ROLE, SOURCE_ID, mid):
        raise ValueError("Vincule somente o mapa físico de Rota 29 identificado pela fonte existente")
    if not _native_tables(effective_pbs, mid):
        return {**sealed, "status": "SEALED_PENDING_EXISTING_HEADBUTT_TABLES"}
    data = _attrs(route29)
    events = data["@events"]
    tree = events.get(review.event_id)
    if tree is None:
        raise ValueError("Árvore anterior não encontrada")
    a = tree.attrs
    _floor(route29, native_tilesets, review.stand_xy)
    x, y = review.tree_xy
    width, height = data["@width"], data["@height"]
    if (a["@id"] != review.event_id or text(a["@name"]) != review.existing_name or (a["@x"], a["@y"]) != (x, y)
            or not (0 < x < width - 1 and 0 < y < height - 1)
            or abs(review.stand_xy[0] - x) + abs(review.stand_xy[1] - y) != 1 or len(a["@pages"]) != 1
            or any((item.attrs["@x"], item.attrs["@y"]) in (review.tree_xy, review.stand_xy)
                   for key, item in events.items() if key != review.event_id)):
        raise ValueError("A árvore deve estar intacta, sem eventos no lugar da interação")
    page = a["@pages"][0].attrs
    cond = page["@condition"].attrs
    if (text(page["@graphic"].attrs["@character_name"]) != review.sprite or page.get("@trigger") != 0
            or page.get("@move_type") != 0 or page.get("@through") is not False
            or any(cond.get(key) for key in ("@self_switch_valid", "@switch1_valid", "@switch2_valid", "@variable_valid"))
            or [command_.attrs.get("@code") for command_ in page["@list"]] != [0]):
        raise ValueError("Não substituir um comportamento existente ou adicionar interação de menu")
    terrain = _surface(route29, native_tilesets, frozenset(), review.dry_tags)
    if terrain.get(review.stand_xy, ("unknown",))[0] != "dry":
        raise ValueError("A árvore precisa ser alcançada de um lugar seco efetivo")
    out = deepcopy(route29)
    original = _attrs(out)["@events"][review.event_id].attrs
    original["@name"] = (PREFIX + str(review.event_id)).encode("ascii")
    old_page = original["@pages"][0].attrs
    sx, sy = review.stand_xy
    code = f"BlueJohtoHeadbutt.action({mid},{review.event_id},{x},{y},{sx},{sy})"
    old_page["@list"] = [command(355, code.encode("ascii")), *old_page["@list"]]
    return {"status": "SOURCE_ONLY_JOHTO_HEADBUTT_NOT_INSTALLED", "ready": False, "files": {},
            "maps": {mid: out}, "runtime": ("JohtoPilot.rb", "JohtoHeadbutt.rb"),
            "native_encounter_tables_unchanged": True, "no_menu_or_new_save_fields": True}
