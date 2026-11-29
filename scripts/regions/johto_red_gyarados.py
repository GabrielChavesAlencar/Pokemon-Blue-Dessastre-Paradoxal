"""Original Lake of Rage event, native battle, Red Scale and Lance only."""
from __future__ import annotations

import re
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME
from johto_mahogany_corridor import IDS, LAKE, R43
from johto_national_park import _attrs, _floor
from johto_opening import add_event
from johto_route42_surf import DIRECTIONS, Shore, _graph, _shore, _surface
from server.ruby_marshal import text

PREFIX = "JH_J14_RED_LAKE_"
ITEM = "REDSCALE"
ITEM_PBS = "PBS/items_johto_red_lake_scale.txt"
FAMILY = re.compile(r"PBS/items(?:_[^/]+)?\.txt", re.I)
SECTION = re.compile(r"^\s*\[([^\]]+)\]\s*$")
INERT = frozenset(("", "0", "none"))


def _scale_pbs(effective, known_items, bag_pockets):
    if len({name.casefold() for name in effective}) != len(effective):
        raise ValueError("Nome duplicado no PBS efetivo")
    definitions = []
    for path, blob in effective.items():
        if path.casefold() == ITEM_PBS.casefold():
            raise ValueError("O PBS autoral da escama já existe")
        if not FAMILY.fullmatch(path):
            continue
        active = None
        for row in blob.decode("utf-8-sig").splitlines():
            line = row.partition("#")[0].strip()
            match = SECTION.fullmatch(line)
            if match:
                token = match[1].strip()
                active = None
                if token.casefold() == ITEM.casefold():
                    if token != ITEM:
                        raise ValueError("O símbolo nativo deve ser REDSCALE")
                    active = {}
                    definitions.append(active)
                continue
            if active is not None and line:
                name, sep, value = line.partition("=")
                key = name.strip().casefold()
                if not sep or key in active:
                    raise ValueError("Cadastro REDSCALE existente é ambíguo")
                active[key] = value.strip().casefold()
    if len(definitions) > 1:
        raise ValueError("Não duplique REDSCALE")
    if definitions:
        pbs = definitions[0]
        flags = {prop.strip() for prop in pbs.get("flags", "").split(",")}
        if (ITEM not in known_items or pbs.get("pocket") != "keyitems"
                or pbs.get("price") != "0" or "keyitem" not in flags or "move" in pbs
                or pbs.get("fielduse", "") not in INERT or pbs.get("battleuse", "") not in INERT
                or pbs.get("sellprice", "0") != "0"):
            raise ValueError("A Red Scale existente precisa ser item nativo de missão, não um golpe")
        return {}
    if ITEM in known_items or "KeyItems" not in bag_pockets:
        raise ValueError("O catálogo não prova que o cadastro autoral de REDSCALE é único")
    body = ("[REDSCALE]\nName = Escama Vermelha\nNamePlural = Escamas Vermelhas\n"
            "Pocket = KeyItems\nPrice = 0\nFlags = KeyItem\n"
            "Description = Escama do Gyarados vermelho do Lago da Fúria.\n")
    return {ITEM_PBS: body.encode("utf-8")}


def _cache_page(script, sprite=""):
    page = event_page(script=script, sprite=sprite, touch=not bool(sprite))
    page.attrs["@trigger"] = 0
    page.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
    return page


def _empty_page():
    page = event_page(script="nil", touch=True)
    page.attrs["@trigger"] = 0
    return page


def build(*, corridor: dict, lake, lake_row: dict, native_tilesets: list,
          native_shore: Shore, from_route43: tuple[int, int], fish_at: tuple[int, int],
          lance_at: tuple[int, int], reviewed_water_tags: frozenset[int], reviewed_dry_tags: frozenset[int],
          effective_pbs: dict[str, bytes], known_items: frozenset[str], bag_pockets: frozenset[str],
          registered_species: frozenset[str], red_gyarados_sprite: str, lance_sprite: str,
          approved_character_names: frozenset[str], approved_shiny_species: frozenset[str]) -> dict:
    """Read actual earlier surf geometry and attach a single scripted native foe."""
    source, mid = IDS[LAKE]
    if (lake_row.get("symbol"), lake_row.get("source_id"), lake_row.get("destination_id")) != (LAKE, source, mid):
        raise ValueError("O Gyarados vermelho precisa ficar no Lago da Fúria já identificado")
    if (corridor.get("ready") is not False or corridor.get("uses_native_route_and_lake_surf") is not True
            or corridor.get("no_story_or_battles") is not True
            or corridor["logical_ids"].get(LAKE) != mid or corridor["logical_ids"].get(R43) != IDS[R43][1]):
        raise ValueError("Preserve a chegada/saída seca e Surf real do corredor J14")
    if ("GYARADOS" not in registered_species or "GYARADOS" not in approved_shiny_species
            or any(not isinstance(name, str) or ART_NAME.fullmatch(name) is None or name not in approved_character_names
                   for name in (red_gyarados_sprite, lance_sprite))):
        raise ValueError("O encontro exige espécie e artes nativas autorizadas, incluindo a real variante shiny")
    if (not isinstance(native_shore, Shore) or not reviewed_water_tags or not reviewed_dry_tags or 0 in reviewed_water_tags
            or reviewed_water_tags & reviewed_dry_tags
            or any(type(tag) is not int or tag < 0 for tag in reviewed_water_tags | reviewed_dry_tags)):
        raise ValueError("Exija classificação real de água livre e terra seca")
    for point in (fish_at, lance_at, from_route43):
        if not isinstance(point, tuple) or len(point) != 2 or any(type(n) is not int for n in point):
            raise ValueError("Cada ator e chegada precisa de ponto inteiro revisado")
    river_anchor = corridor["reviewed_lake_water_anchor"]
    if len({fish_at, lance_at, from_route43, native_shore.land, native_shore.water, river_anchor}) != 6:
        raise ValueError("Nenhum ator pode bloquear entrada, embarque ou posição central")
    room = _attrs(lake)
    used = set()
    for event in room["@events"].values():
        props = event.attrs
        name = text(props["@name"]).upper()
        if name.startswith(PREFIX) or "GYARADOS" in name or "LANCE" in name:
            raise ValueError("O lago já tem uma ocorrência compatível ou ambígua; preserve sem duplicar")
        for page in props["@pages"]:
            for op in page.attrs["@list"]:
                if op.attrs.get("@code") in (355, 655) and op.attrs.get("@parameters"):
                    command = text(op.attrs["@parameters"][0]).upper()
                    if "GYARADOS" in command or "LANCE_MEETING" in command or "RED_SCALE" in command:
                        raise ValueError("Já há uma lógica anterior no lago que exige reconciliação")
        used.add((props["@x"], props["@y"]))
    if {fish_at, lance_at, from_route43} & used or from_route43[1] != room["@height"] - 1:
        raise ValueError("Os atores não podem deslocar eventos nem a entrada nativa sul")
    for point in (lance_at, from_route43):
        _floor(lake, native_tilesets, point)
    surface = _surface(lake, native_tilesets, reviewed_water_tags, reviewed_dry_tags)
    _shore(surface, native_shore, used | {fish_at, lance_at})
    if any(surface.get(point, ("unknown",))[0] != "dry" for point in (lance_at, from_route43)):
        raise ValueError("Lance e a saída esperam no caminho seco original")
    if surface.get(fish_at, ("unknown",))[0] != "water":
        raise ValueError("O único Gyarados deve estar na água Surf nativa")
    traversable = _graph(surface, native_shore.water, {"water"}, used | {fish_at})
    if river_anchor not in traversable or not any((fish_at[0]+dx, fish_at[1]+dy) in traversable
                                                   for dx, dy, _, _ in DIRECTIONS):
        raise ValueError("Alcance o encontro a nado sem bloquear a água livre existente")
    walk = _graph(surface, from_route43, {"dry"}, used | {lance_at})
    if native_shore.land not in walk or not any((lance_at[0]+dx, lance_at[1]+dy) in walk
                                                for dx, dy, _, _ in DIRECTIONS):
        raise ValueError("Lance precisa ser alcançável sem fechar o retorno a Mahogany")
    files = _scale_pbs(effective_pbs, known_items, bag_pockets)
    output = deepcopy(lake)
    fish = add_event(output, PREFIX + "GYARADOS", fish_at, _empty_page())
    lance = add_event(output, PREFIX + "LANCE", lance_at, _empty_page())
    fish_id, lance_id = fish.attrs["@id"], lance.attrs["@id"]
    fish.attrs["@pages"] = [
        event_page(script=f"BlueJohtoRedGyarados.encounter({mid},{fish_id})", sprite=red_gyarados_sprite),
        _cache_page("nil")]
    lance.attrs["@pages"].append(
        _cache_page(f"BlueJohtoRedGyarados.speak({mid},{lance_id})", lance_sprite))
    return {"maps": {mid: output}, "files": files, "logical_ids": {LAKE: mid},
            "runtime": ("RegionalPolicy.rb", "JohtoRedGyarados.rb"),
            "pending_registration": {"method": "BlueJohtoRedGyarados.register", "map": mid,
                                     "fish_event": fish_id, "lance_event": lance_id},
            "no_hq_or_field_unlock": True, "ready": False}
