"""J17.2: physically stage five cooperative challengers without a reward."""
from __future__ import annotations

from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED
from johto_dance_theater import PREFIX as DANCE, SYMBOL, _point
from johto_ecruteak_approach import CITY, PINNED
from johto_jasmine_residence import _map_event
from johto_kimono_invite import EVENT as HOST
from johto_opening import add_event
from johto_radio_disguise import _walk
from johto_radio_occupation import _transfer
from johto_radio_tower_climb import HEADER, PBS
from server.ruby_marshal import text

PREFIX = "JH_J17_KIMONO_BATTLE_"
CLASS = "BLUE_JOHTO_KIMONO_AUTHORED"
TYPES = "PBS/trainer_types_johto_kimono_challenges.txt"
TRAINERS = "PBS/trainers_johto_kimono_challenges.txt"
ROSTERS = (
    ("Zuki", "UMBREON", 39, 43),
    ("Naoko", "ESPEON", 39, 43),
    ("Miki", "FLAREON", 40, 44),
    ("Sayo", "JOLTEON", 40, 44),
    ("Kuni", "VAPOREON", 41, 45),
)


def _pbs(effective, species, front_types):
    if (CLASS not in front_types or not {pokemon for _, pokemon, *_ in ROSTERS} <= species
            or len({name.casefold() for name in effective}) != len(effective)):
        raise ValueError("Use o retrato autorizado e as cinco evoluções conhecidas")
    for name, blob in effective.items():
        if name.casefold() in (TYPES.casefold(), TRAINERS.casefold()):
            raise ValueError("Não sobrescreva dados próprios das Kimono Girls")
        family = PBS.fullmatch(name)
        if not family or family[1].casefold() == "items":
            continue
        for row in blob.decode("utf-8-sig").splitlines():
            h = HEADER.fullmatch(row.split("#", 1)[0].strip())
            if h and h[1].split(",", 1)[0].strip().casefold() == CLASS.casefold():
                raise ValueError("A categoria autoral já existe em PBS efetivo")
    items = []
    for person, mon, normal, master in ROSTERS:
        for version, level in enumerate((normal, master)):
            items += [f"[{CLASS},{person}{',' + str(version) if version else ''}]",
                      "LoseText = Vamos honrar esta batalha.", f"Pokemon = {mon},{level}", ""]
    data = (f"[{CLASS}]\nName = Kimono Girl\nGender = Female\nBaseMoney = 55\nSkillLevel = 77\n")
    return {TYPES: data.encode("utf-8"), TRAINERS: ("\n".join(items) + "\n").encode("utf-8")}


def build(*, invitation: dict, native_tilesets: list, dry_tags: frozenset[int],
          reviewed_people: dict[str, tuple[int, int]], room_walk: tuple[tuple[int, int], ...],
          sprites: dict[str, str], approved_sprite_names: frozenset[str],
          effective_pbs: dict[str, bytes], registered_species: frozenset[str],
          approved_trainer_front_types: frozenset[str]) -> dict:
    if (invitation.get("ready") is not False or invitation.get("native_dance_events_preserved") is not True
            or invitation.get("invitation_only") is not True):
        raise ValueError("Preserve o convite autoral e a sala nativa de Ecruteak")
    roster = {name for name, *_ in ROSTERS}
    if set(reviewed_people) != roster or set(sprites) != roster:
        raise ValueError("Cinco presenças físicas revisadas, sem posições automáticas")
    if (not dry_tags or 12 in dry_tags or not room_walk or not isinstance(room_walk, tuple)
            or any(type(tag) is not int or tag < 0 for tag in dry_tags)):
        raise ValueError("Forneça pontos de circulação e piso secos revisados")
    if any(not isinstance(sprite, str) or not ART_NAME.fullmatch(sprite) or sprite not in approved_sprite_names
           for sprite in sprites.values()):
        raise ValueError("Use somente os cinco sprites de palco já aprovados")
    mid = invitation["logical_ids"][SYMBOL]
    reg = invitation["pending_registration"]
    if (type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED
            or set(invitation["maps"]) != {mid} or reg.get("theater") != mid
            or reg.get("method") != "BlueJohtoKimonoInvite.register" or reg.get("city") != PINNED[CITY][1]):
        raise ValueError("A série de desafios usa o próprio Teatro já autorizado")
    room = invitation["maps"][mid]
    host = _map_event(room, HOST).attrs
    exit_at, _ = _transfer(room, DANCE + "RETURN", reg["city"])
    if (host["@id"] != reg.get("host") or [host["@x"], host["@y"]] != reg.get("host_at")
            or tuple(reg["landing"][:2]) != _point("I") or exit_at != _point("X")):
        raise ValueError("Preserve anfitriã, patamar de chegada e volta original")
    originals = [exit_at, (host["@x"], host["@y"])]
    for role, mark in (("PERFORMER", "K"), ("ROCKET", "R"), ("SPECTATOR", "S")):
        old = _map_event(room, DANCE + role).attrs
        if (old["@x"], old["@y"]) != _point(mark):
            raise ValueError("Preserve artista, encontro Rocket e espectador")
        originals.append(_point(mark))
    if any(text(evt.attrs.get("@name")).startswith(PREFIX) for evt in room.attrs["@events"].values()):
        raise ValueError("Já existem desafiantes autorais nessa sala")
    positions = [reviewed_people[row[0]] for row in ROSTERS]
    if len(set(positions)) != 5:
        raise ValueError("As treinadoras não podem compartilhar ou bloquear um único tile")
    _walk(room, native_tilesets, dry_tags, (_point("I"), *room_walk), tuple(originals), tuple(positions))
    output, actors = deepcopy(room), []
    for index, (name, *_) in enumerate(ROSTERS):
        page = event_page(script="nil", touch=True)
        page.attrs["@trigger"] = 0
        actor = add_event(output, PREFIX + name, positions[index], page)
        visible = event_page(script=f"BlueJohtoKimonoChallenges.talk({index})", sprite=sprites[name])
        visible.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
        actor.attrs["@pages"].append(visible)
        actors.append([actor.attrs["@id"], list(positions[index])])
    return {"maps": {mid: output}, "files": _pbs(effective_pbs, registered_species, approved_trainer_front_types),
            "logical_ids": {SYMBOL: mid}, "runtime": ("JohtoKimonoInvite.rb", "JohtoKimonoChallenges.rb"),
            "pending_registration": {"method": "BlueJohtoKimonoChallenges.register", "theater": mid,
                                     "actors": actors},
            "native_dance_events_preserved": True, "no_reward_or_version": True, "ready": False}
