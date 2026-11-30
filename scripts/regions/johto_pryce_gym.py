"""Original native-ice Pryce Gym and a future-only Lance HM binding."""
from __future__ import annotations

import re
import struct
from copy import deepcopy

from build_johto_elm_lab_v1 import table_values
from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED, _material, _warp
from johto_cianwood_pharmacy import _access
from johto_ecruteak_approach import _named_commands
from johto_ecruteak_composition import META_HEADER, META_PATTERN
from johto_jasmine_residence import _map_event
from johto_mahogany_corridor import IDS, MAHOGANY
from johto_opening import add_event
from johto_rocket_hq import B3, PREFIX as HQ
from server.ruby_marshal import RubyData, RubyObject

SYMBOL = "JOHTO_MAHOGANY_GYM"
PREFIX = "JH_J14_PRYCE_GYM_"
LABEL = "Ginásio de Mahogany"
LEADER = "BLUE_JOHTO_LEADER_PRYCE_AUTH"
TM = "TMJOHTOICYWIND"
HM = "HMWHIRLPOOL"
META = "PBS/map_metadata_johto_pryce_gym.txt"
TYPE = "PBS/trainer_types_johto_pryce_gym.txt"
TRAINER = "PBS/trainers_johto_pryce_gym.txt"
TM_FILE = "PBS/items_johto_pryce_icy_wind.txt"
HM_FILE = "PBS/items_johto_lance_whirlpool.txt"
FAMILY = re.compile(r"PBS/(trainer_types|trainers|items)(?:_[^/]+)?\.txt", re.I)
HEADER = re.compile(r"^\s*\[([^\]]+)\]\s*$")
SYMBOLIC_TM = re.compile(r"TM[A-Z0-9_]{1,35}")
TEAMS = ((("SEEL", 30), ("DEWGONG", 32), ("PILOSWINE", 35)),
         (("DEWGONG", 34), ("SNEASEL", 34), ("CLOYSTER", 35), ("PILOSWINE", 37)))
LAYOUT = (
    "#################", "#.......P.......#", "#...............#", "########G########",
    "#....C..........#", "#######...#######", "#######...#######", "#L~~~~~...~~~~~R#",
    "#######...#######", "#######...#######", "#...H...........#", "#.......I.......#",
    "#.......X.......#", "#################",
)


def _point(mark):
    result = [(x, y) for y, row in enumerate(LAYOUT) for x, ch in enumerate(row) if ch == mark]
    if len(result) != 1:
        raise ValueError("Marco autoral duplicado ou ausente: " + mark)
    return result[0]


def _room(template, tileset, floor, wall, ice, active_ice_tags):
    _material(template, tileset, floor, wall)
    _, passages = table_values(tileset.attrs["@passages"].data, 1)
    _, priority = table_values(tileset.attrs["@priorities"].data, 1)
    _, tags = table_values(tileset.attrs["@terrain_tags"].data, 1)
    if (type(ice) is not int or not 384 <= ice < min(len(passages), len(priority), len(tags), 32768)
            or not all(type(tag) is int and tag > 0 for tag in active_ice_tags)
            or tags[ice] not in active_ice_tags or tags[floor] in active_ice_tags
            or ice in (floor, wall) or priority[ice] != 0 or passages[ice] & 15):
        raise ValueError("As pistas exigem terrain tag de gelo nativo em piso realmente deslizante")
    w, h = len(LAYOUT[0]), len(LAYOUT)
    if any(len(row) != w for row in LAYOUT):
        raise ValueError("Planta de gelo autoral inconsistente")
    cells = [wall if ch == "#" else ice if ch == "~" else floor for row in LAYOUT for ch in row]
    cells += [0] * (2 * w * h)
    table = struct.pack("<5I", 3, w, h, 3, len(cells)) + struct.pack(f"<{len(cells)}H", *cells)
    room = deepcopy(template)
    room.attrs.update({"@width": w, "@height": h, "@data": RubyData("Table", table),
                       "@events": {}, "@encounter_list": [], "@encounter_step": 30,
                       "@autoplay_bgm": False, "@autoplay_bgs": False})
    for key in ("@bgm", "@bgs"):
        audio = room.attrs.get(key)
        if isinstance(audio, RubyObject) and audio.name == "RPG::AudioFile":
            audio.attrs["@name"] = b""
    return room


def _item_patch(effective, selected, *, mode, move, fallback, path, registry, moves, pockets):
    if move not in moves or not isinstance(selected, str):
        raise ValueError("Selecione TM/HM somente do catálogo real de golpes")
    if mode == "TM" and not SYMBOLIC_TM.fullmatch(selected) or mode == "HM" and selected not in {"HM06", HM}:
        raise ValueError("Símbolo de máquina não autorizado")
    sections = []
    for name, data in effective.items():
        if name.casefold() == path.casefold():
            raise ValueError("A máquina autoral já possui PBS")
        family = FAMILY.fullmatch(name)
        if not family or family[1].casefold() != "items":
            continue
        active = None
        for row in data.decode("utf-8-sig").splitlines():
            line = row.partition("#")[0].strip()
            match = HEADER.fullmatch(line)
            if match:
                key = match[1].strip()
                active = None
                if key.casefold() == selected.casefold():
                    if key != selected:
                        raise ValueError("Símbolo da máquina já possui outra grafia")
                    active = {}
                    sections.append(active)
                continue
            if active is not None and line:
                key, sep, value = line.partition("=")
                key = key.strip().casefold()
                if not sep or key in active:
                    raise ValueError("Definição da máquina ambígua")
                active[key] = value.strip().casefold()
    if len(sections) > 1:
        raise ValueError("Não substitua uma máquina já duplicada")
    if sections:
        entry = sections[0]
        if entry.get("fielduse") != mode.casefold() or entry.get("move") != move.casefold() or registry.get(selected) != move:
            raise ValueError("A máquina existente não ensina o golpe nativo correto")
        return {}
    if selected != fallback or selected in registry or "Machines" not in pockets:
        raise ValueError("Nenhum fallback pode substituir HM06 nem outro item ocupado")
    label = "TM Icy Wind" if mode == "TM" else "HM Whirlpool"
    return {path: (f"[{selected}]\nName = {label}\nNamePlural = {label}\n"
                   f"Pocket = Machines\nPrice = 0\nFieldUse = {mode}\nMove = {move}\n"
                   "Description = Máquina técnica registrada no catálogo de Johto.\n").encode("utf-8")}


def _gym_pbs(effective, mid, species):
    if not {mon for team in TEAMS for mon, _ in team} <= species:
        raise ValueError("As equipes autorais de Pryce precisam constar do catálogo nativo")
    own = {path.casefold() for path in (META, TYPE, TRAINER)}
    for name, data in effective.items():
        if name.casefold() in own:
            raise ValueError("O ginásio já tem arquivo PBS")
        match = FAMILY.fullmatch(name)
        if match and match[1].casefold() != "items":
            for line in data.decode("utf-8-sig").splitlines():
                match = HEADER.fullmatch(line.partition("#")[0].strip())
                if match and match[1].split(",", 1)[0].strip().casefold() == LEADER.casefold():
                    raise ValueError("A identidade do treinador já foi cadastrada")
        if META_PATTERN.fullmatch(name):
            for line in data.decode("utf-8-sig").splitlines():
                match = META_HEADER.fullmatch(line)
                if match and int(match[1]) == mid:
                    raise ValueError("O slot do ginásio já tem metadado")
    types = (f"[{LEADER}]\nName = Líder de Ginásio\nGender = Male\nBaseMoney = 72\nSkillLevel = 66\n")
    rows = []
    for index, team in enumerate(TEAMS):
        mode = f",{index}" if index else ""
        rows.extend((f"[{LEADER},Pryce{mode}]", "LoseText = Seu treino venceu o frio."))
        rows.extend(f"Pokemon = {mon},{level}" for mon, level in team)
        rows.append("")
    meta = f"[{mid:03d}]\nName = {LABEL}\nSnapEdges = true\nBicycle = false\n"
    return {TYPE: types.encode("utf-8"), TRAINER: ("\n".join(rows) + "\n").encode("utf-8"), META: meta.encode("utf-8")}


def build(*, hq_overlay: dict, city_endpoint, native_tilesets: list, keep_clear: tuple,
          dry_tags: frozenset[int], reserved_binding: dict[str, int], occupied_ids: frozenset[int],
          template, tileset, floor: int, wall: int, ice: int, active_ice_tags: frozenset[int],
          sprites: dict[str, str], approved_sprites: frozenset[str], approved_front_types: frozenset[str],
          effective_pbs: dict[str, bytes], registered_species: frozenset[str], registered_moves: frozenset[str],
          registered_tm_moves: dict[str, str], bag_pockets: frozenset[str], reward_tm: str) -> dict:
    city_id = IDS[MAHOGANY][1]
    if (hq_overlay.get("ready") is not False or hq_overlay.get("no_hm_presentation") is not True
            or hq_overlay["logical_ids"].get(MAHOGANY) != city_id or city_id not in hq_overlay["maps"]):
        raise ValueError("Preserve a fachada e os retornos já montados da base de Mahogany")
    if set(reserved_binding) != {SYMBOL}:
        raise ValueError("Reserve apenas o símbolo oficial do Ginásio de Mahogany")
    mid = reserved_binding[SYMBOL]
    if (type(mid) is not int or not 1 <= mid <= 999 or mid in occupied_ids or mid in PROTECTED
            or mid in hq_overlay["maps"]):
        raise ValueError("Use um slot oficial desocupado; preserve todos os outros IDs")
    city = hq_overlay["maps"][city_id]
    old_door = _named_commands(city, HQ + "FACADE", 201)
    if len(old_door) != 1 or old_door[0][:2] != [0, hq_overlay["logical_ids"]["JOHTO_MAHOGANY_ROCKET_SHOP"]]:
        raise ValueError("A nova porta não deve alterar a fachada Rocket")
    if set(sprites) != {"pryce", "guide", "gate", "valve", "console"} or any(
            not isinstance(sprite, str) or not ART_NAME.fullmatch(sprite) or sprite not in approved_sprites
            for sprite in sprites.values()):
        raise ValueError("Forneça arte nativa aprovada para todos os eventos do ginásio")
    if LEADER not in approved_front_types or len({name.casefold() for name in effective_pbs}) != len(effective_pbs):
        raise ValueError("Confira retrato de Pryce e nomes PBS únicos")
    _access(city, native_tilesets, city_endpoint, keep_clear, dry_tags)
    files = _gym_pbs(effective_pbs, mid, registered_species)
    files.update(_item_patch(effective_pbs, reward_tm, mode="TM", move="ICYWIND", fallback=TM,
                             path=TM_FILE, registry=registered_tm_moves, moves=registered_moves, pockets=bag_pockets))
    room = _room(template, tileset, floor, wall, ice, active_ice_tags)
    outside = deepcopy(city)
    x, y = _point("I")
    add_event(outside, PREFIX + "ENTER", city_endpoint.trigger, event_page(
        script=f"BlueJohtoPryce.enter({city_id},{mid},{x},{y})", touch=True))
    add_event(room, PREFIX + "EXIT", _point("X"), _warp(city_id, city_endpoint.landing, city_endpoint.facing))
    gate = add_event(room, PREFIX + "GATE", _point("G"),
                     event_page(script=f"BlueJohtoPryce.guide({mid})", sprite=sprites["gate"]))
    gate_id = gate.attrs["@id"]
    open_page = event_page(script="nil", touch=True)
    open_page.attrs["@trigger"] = 0
    open_page.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
    gate.attrs["@pages"].append(open_page)
    for marker, name, method, sprite, arg in (
            ("H", "GUIDE", "guide", "guide", ""),
            ("L", "WEST", "valve", "valve", ",:west"),
            ("R", "EAST", "valve", "valve", ",:east"),
            ("C", "CONSOLE", "open_gate", "console", ""),
            ("P", "PRYCE", "battle", "pryce", f",:{reward_tm}")):
        add_event(room, PREFIX + name, _point(marker), event_page(
            script=f"BlueJohtoPryce.{method}({mid}{arg})", sprite=sprites[sprite]))
    return {"maps": {city_id: outside, mid: room}, "files": files, "logical_ids": {SYMBOL: mid, MAHOGANY: city_id},
            "labels": {mid: LABEL}, "room_parent_ids": {mid: city_id}, "ready": False,
            "runtime": ("JohtoRocketHQ.rb", "JohtoPryce.rb"), "required_trainer": LEADER,
            "pending_registration": {"method": "BlueJohtoPryce.register", "map": mid,
                                     "gate": gate_id, "landing": [x, y]}}


def prepare_lance_hm(*, hq_overlay: dict, pryce_overlay: dict, effective_pbs: dict[str, bytes],
                     reward_hm: str, registered_hm_moves: dict[str, str], registered_moves: frozenset[str],
                     bag_pockets: frozenset[str]) -> dict:
    """Publish the future item/action seam, never a physical Whirlpool effect."""
    if (hq_overlay.get("ready") is not False or hq_overlay.get("no_hm_presentation") is not True
            or pryce_overlay.get("ready") is not False or SYMBOL not in pryce_overlay["logical_ids"]):
        raise ValueError("A recompensa só deve ser encaixada nos planos anteriores autorizados")
    mid = hq_overlay["logical_ids"][B3]
    room = deepcopy(hq_overlay["maps"][mid])
    actor = _map_event(room, HQ + "BANK")
    event_id = actor.attrs["@id"]
    if (event_id != hq_overlay["pending_registration"]["native_events"]["bank"]
            or len(actor.attrs["@pages"]) != 1):
        raise ValueError("Não substitua o evento do banco de Lance")
    native_script = actor.attrs["@pages"][0].attrs["@list"]
    if len(native_script) != 2 or native_script[0].attrs.get("@code") != 355 or native_script[0].attrs.get("@parameters") != [
            f"BlueJohtoRocketHQ.lance_bank({mid})".encode("ascii")]:
        raise ValueError("Preserve a intervenção original de Lance no HQ")
    if len({name.casefold() for name in effective_pbs}) != len(effective_pbs):
        raise ValueError("PBS de recompensa ambíguo")
    files = _item_patch(effective_pbs, reward_hm, mode="HM", move="WHIRLPOOL", fallback=HM,
                        path=HM_FILE, registry=registered_hm_moves, moves=registered_moves, pockets=bag_pockets)
    native_script[0].attrs["@parameters"] = [f"BlueJohtoPryce.lance_reward({mid},{event_id},:{reward_hm})".encode("ascii")]
    return {"maps": {mid: room}, "files": files, "runtime": ("JohtoPryce.rb",),
            "requires_future_whirlpool_handler": True, "ready": False}
