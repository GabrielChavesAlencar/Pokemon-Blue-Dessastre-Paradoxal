"""Original Jasmine encounter and native Iron Tail TM for the existing gym."""
from __future__ import annotations

import re
from copy import deepcopy

from johto_jasmine_residence import GYM, PREFIX, _map_event
from johto_olivine_approach import OLIVINE, PINNED
from johto_olivine_lighthouse import LANTERN
from server.ruby_marshal import text

LEADER = "BLUE_JOHTO_LEADER_JASMINE_AUTHORED"
TM = "TMJOHTOIRONTAIL"
MOVE = "IRONTAIL"
TRAINER_TYPES = "PBS/trainer_types_johto_jasmine_battle.txt"
TRAINERS = "PBS/trainers_johto_jasmine_battle.txt"
ITEMS = "PBS/items_johto_jasmine_battle.txt"
FAMILY = re.compile(r"PBS/(trainer_types|trainers|items)(?:_[^/]+)?\.txt", re.I)
HEADER = re.compile(r"^\s*\[([^\]]+)\]\s*$")
ITEM_KEY = re.compile(r"TM[A-Z0-9_]{1,35}")
TEAMS = (
    (("MAGNEMITE", 30), ("MAGNETON", 31), ("STEELIX", 34)),
    (("MAGNETON", 33), ("SKARMORY", 33), ("FORRETRESS", 34), ("STEELIX", 36)),
)


def _reward_definition(selected, prior, registered_tm_moves, bag_pockets):
    if not isinstance(selected, str) or ITEM_KEY.fullmatch(selected) is None:
        raise ValueError("A recompensa de Jasmine precisa ser um símbolo de TM estável")
    if len(prior) > 1:
        raise ValueError("Mais de um cadastro da TM escolhida")
    if prior:
        parsed = prior[0]
        if (parsed.get("fielduse") != "tm" or parsed.get("move") != MOVE.casefold()
                or registered_tm_moves.get(selected) != MOVE):
            raise ValueError("A TM selecionada precisa ensinar Iron Tail no catálogo compilável nativo")
        return {}
    if selected != TM or selected in registered_tm_moves or "Machines" not in bag_pockets:
        raise ValueError("Forneça uma TM verificada ou a opção autoral com o pocket nativo Machines")
    entry = ("[TMJOHTOIRONTAIL]\nName = TM Iron Tail\nNamePlural = TMs Iron Tail\n"
             "Pocket = Machines\nPrice = 0\nFieldUse = TM\nMove = IRONTAIL\n"
             "Description = Ensina Iron Tail. Recompensa do Ginásio de Olivine.\n")
    return {ITEMS: entry.encode("utf-8")}


def _pbs(effective, selected, registered_species, registered_moves, registered_tm_moves, bag_pockets):
    if not {mon for team in TEAMS for mon, _ in team} <= registered_species or MOVE not in registered_moves:
        raise ValueError("A base aprovada precisa conter as espécies da equipe e Iron Tail")
    if len({name.casefold() for name in effective}) != len(effective):
        raise ValueError("Nome PBS duplicado")
    if not isinstance(selected, str):
        raise ValueError("Escolha explicitamente como registrar a TM de Iron Tail")
    existing = []
    for name, blob in effective.items():
        if name.casefold() in (TRAINER_TYPES.casefold(), TRAINERS.casefold(), ITEMS.casefold()):
            raise ValueError("Não substitua o PBS já existente de Jasmine")
        family = FAMILY.fullmatch(name)
        if not family:
            continue
        current = None
        for row in blob.decode("utf-8-sig").splitlines():
            line = row.partition("#")[0].strip()
            if not line:
                continue
            match = HEADER.fullmatch(line)
            if match:
                token = match[1].split(",", 1)[0].strip()
                current = None
                if family[1].casefold() != "items" and token.casefold() == LEADER.casefold():
                    raise ValueError("A identidade autoral de Jasmine já está cadastrada")
                if family[1].casefold() == "items" and token.casefold() == selected.casefold():
                    if token != selected:
                        raise ValueError("A grafia do símbolo da TM não coincide exatamente")
                    current = {}
                    existing.append(current)
                continue
            if current is not None:
                key, separator, value = line.partition("=")
                key = key.strip().casefold()
                if not separator or key in current:
                    raise ValueError("A definição existente da TM é ambígua")
                current[key] = value.strip().casefold()
    pending = _reward_definition(selected, existing, registered_tm_moves, bag_pockets)
    kind = (f"[{LEADER}]\nName = Líder de Ginásio\nGender = Female\n"
            "BaseMoney = 70\nSkillLevel = 64\n")
    trainer = []
    for version, roster in enumerate(TEAMS):
        suffix = f",{version}" if version else ""
        trainer.extend((f"[{LEADER},Jasmine{suffix}]", "LoseText = Sua equipe mostrou firmeza."))
        trainer.extend(f"Pokemon = {mon},{level}" for mon, level in roster)
        trainer.append("")
    return {**pending, TRAINER_TYPES: kind.encode("utf-8"), TRAINERS: ("\n".join(trainer) + "\n").encode("utf-8")}


def build(*, residence: dict, reward_item: str, effective_pbs: dict[str, bytes],
          registered_species: frozenset[str], registered_moves: frozenset[str],
          registered_tm_moves: dict[str, str], approved_bag_pockets: frozenset[str],
          approved_trainer_front_types: frozenset[str]) -> dict:
    """Upgrade only the actor Jasmine already uses after the cure."""
    if residence.get("ready") is not False or residence.get("no_battle_or_prize") is not True:
        raise ValueError("Use o Ginásio de Olivine em fonte, com o retorno de Jasmine")
    roles, maps = residence["logical_ids"], residence["maps"]
    opts = residence["registration"]
    mid = roles.get(GYM)
    if (type(mid) is not int or opts.get("gym_map") != mid
            or roles.get(OLIVINE) != PINNED[OLIVINE][1]
            or type(roles.get(LANTERN)) is not int
            or set(maps) != {mid, roles[OLIVINE], roles[LANTERN]}):
        raise ValueError("Não altere a realidade do ginásio, cidade ou farol já montados")
    room = deepcopy(maps[mid])
    actor = _map_event(room, PREFIX + "LEADER")
    event_id = opts.get("gym_jasmine")
    pages = actor.attrs.get("@pages", [])
    if type(event_id) is not int or event_id != actor.attrs["@id"] or len(pages) != 2:
        raise ValueError("Preserve a atriz do ginásio com as duas aparências existentes")
    idle, active = pages
    attrs = active.attrs
    cond = attrs["@condition"].attrs
    command = attrs["@list"]
    expected = f"BlueJohtoJasmineResidence.welcome({mid})".encode("ascii")
    if (text(idle.attrs["@graphic"].attrs["@character_name"]) != ""
            or not text(attrs["@graphic"].attrs["@character_name"])
            or cond.get("@self_switch_valid") is not True or text(cond.get("@self_switch_ch")) != "A"
            or attrs.get("@trigger") != 0 or len(command) != 2
            or command[0].attrs.get("@code") != 355 or command[0].attrs.get("@parameters") != [expected]
            or command[1].attrs.get("@code") != 0):
        raise ValueError("A página que apresenta Jasmine após a cura não corresponde à anterior")
    if LEADER not in approved_trainer_front_types:
        raise ValueError("Forneça o retrato de batalha autorizado de Jasmine")
    files = _pbs(effective_pbs, reward_item, registered_species, registered_moves,
                 registered_tm_moves, approved_bag_pockets)
    command[0].attrs["@parameters"] = [
        f"BlueJohtoJasmineBattle.challenge({mid},{event_id},:{reward_item})".encode("ascii")]
    return {"maps": {mid: room}, "files": files, "logical_ids": {GYM: mid},
            "required_runtime": ("JohtoJasmineResidence.rb", "JohtoAmphyCure.rb", "JohtoJasmineBattle.rb"),
            "required_trainer_keys": ((LEADER, "Jasmine", 0), (LEADER, "Jasmine", 1)),
            "required_item": reward_item, "required_front_type": LEADER, "ready": False}
