"""J17.1 source: one optional late host in the already authored Dance Theater."""
from __future__ import annotations

from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED
from johto_dance_theater import PREFIX as DANCE, SYMBOL, _point
from johto_ecruteak_approach import CITY, PINNED
from johto_ecruteak_composition import _map_path
from johto_jasmine_residence import _map_event
from johto_opening import add_event
from johto_radio_disguise import _walk
from johto_radio_occupation import _transfer
from server.ruby_marshal import loads, text

EVENT = "JH_J17_KIMONO_INVITE_HOST"


def build(*, ecruteak_plan: dict, native_tilesets: list, dry_tags: frozenset[int],
          reviewed_host: tuple[int, int], room_walk: tuple[tuple[int, int], ...],
          host_sprite: str, authorized_sprite_names: frozenset[str]) -> dict:
    if (ecruteak_plan.get("ready") is not False or
            ecruteak_plan.get("status") != "SOURCE_OVERLAY_STAGED_IN_MEMORY_NOT_INSTALLED"):
        raise ValueError("Use somente a autoria não instalada original do Teatro de Ecruteak")
    city = PINNED[CITY][1]
    theater = ecruteak_plan["reviewed_map_roles"].get(SYMBOL)
    if (type(theater) is not int or not 1 <= theater <= 999 or theater in PROTECTED or theater == city or
            ecruteak_plan["pending_runtime_conditions"]["route42_theater_scope"][1] != theater):
        raise ValueError("Preserve a identidade aprovada do teatro; não destine um MapID novo")
    files = ecruteak_plan["pending_files"]
    exterior, room = (loads(files[_map_path(mid)]) for mid in (city, theater))
    door, native_goal = _transfer(exterior, DANCE + "ENTER", theater)
    native_exit, _ = _transfer(room, DANCE + "RETURN", city)
    if native_goal[:2] != _point("I") or native_exit != _point("X"):
        raise ValueError("Preserve o ponto de entrada e a saída nativa do teatro")
    mandatory_actor_points = []
    for token, mark in (("PERFORMER", "K"), ("ROCKET", "R"), ("SPECTATOR", "S")):
        actor = _map_event(room, DANCE + token)
        where = (actor.attrs.get("@x"), actor.attrs.get("@y"))
        if where != _point(mark):
            raise ValueError("O artista, o Rocket e o espectador originais precisam permanecer")
        mandatory_actor_points.append(where)
    if any(text(event.attrs.get("@name")) == EVENT
           for event in room.attrs.get("@events", {}).values()):
        raise ValueError("Não duplique o convite das Kimono Girls")
    if (not isinstance(host_sprite, str) or not ART_NAME.fullmatch(host_sprite)
            or host_sprite not in authorized_sprite_names):
        raise ValueError("Use um único sprite já aprovado para a anfitriã")
    if (not dry_tags or 12 in dry_tags or not isinstance(room_walk, tuple) or not room_walk
            or any(type(tag) is not int or tag < 0 for tag in dry_tags)):
        raise ValueError("Use posições revisadas em piso seco, incluindo a rota de saída")
    # Conservative path still traversable with all original actors present
    # and the new host solid; no shared tile or redirection of old events.
    _walk(room, native_tilesets, dry_tags, (native_goal[:2], *room_walk),
          (native_exit, *mandatory_actor_points), (reviewed_host,))
    target = deepcopy(room)
    base = event_page(script="nil", touch=True)
    base.attrs["@trigger"] = 0
    host = add_event(target, EVENT, reviewed_host, base)
    shown = event_page(script="BlueJohtoKimonoInvite.talk", sprite=host_sprite)
    shown.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
    host.attrs["@pages"].append(shown)
    return {"maps": {theater: target}, "files": {}, "logical_ids": {SYMBOL: theater},
            "runtime": ("JohtoDanceTheater.rb", "JohtoKimonoInvite.rb"),
            "pending_registration": {"method": "BlueJohtoKimonoInvite.register",
                                     "city": city, "theater": theater, "door": list(door),
                                     "landing": list(native_goal), "host": host.attrs["@id"],
                                     "host_at": list(reviewed_host)},
            "native_dance_events_preserved": True, "invitation_only": True, "ready": False}
