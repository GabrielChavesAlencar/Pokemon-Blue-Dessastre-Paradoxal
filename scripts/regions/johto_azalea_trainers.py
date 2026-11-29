"""Original Essentials PBS teams for the authored Azalea/Slowpoke lot.

Proton and Bugsy base species follow the tracked HGSS reference; grunt
rosters, level seeds, AI and Master slot are authored for Blue. No assets
are packed, no maps or registries are edited, and nothing marks the region
or battles ready. Run only as part of a later approved package assembly.
"""
from __future__ import annotations

import re

from build_johto_events import event_page
from johto_authored_well import ART_NAME, DEPTHS, FOYER
from server.ruby_marshal import RubyObject, text

GRUNT = "BLUE_JOHTO_ROCKET_GRUNT"
PROTON = "BLUE_JOHTO_ROCKET_PROTON"
BUGSY = "BLUE_JOHTO_BUGSY"

TRAINER_TYPES = {
    GRUNT: ("Recruta Rocket", 22, 21),
    PROTON: ("Executivo Rocket", 36, 34),
    BUGSY: ("Líder de Ginásio", 48, 45),
}
TEAMS = {
    (GRUNT, "Rocket", 0): (
        "Não achei que encontraria resistência.",
        (("RATTATA", 9), ("ZUBAT", 10)),
    ),
    (GRUNT, "Rocket", 1): (
        "O comandante está logo adiante.",
        (("EKANS", 10), ("KOFFING", 11)),
    ),
    (PROTON, "Proton", 0): (
        "Vocês podem levar os Slowpoke... por enquanto.",
        (("ZUBAT", 11), ("KOFFING", 13)),
    ),
    (BUGSY, "Bugsy", 0): (
        "Que batalha! Você encontrou o ponto fraco da minha equipe.",
        (("METAPOD", 11), ("KAKUNA", 11), ("SCYTHER", 14)),
    ),
    (BUGSY, "Bugsy", 1): (
        "Foi além da minha estratégia. A vitória é sua!",
        (("METAPOD", 11), ("KAKUNA", 11), ("PINSIR", 13), ("SCYTHER", 14)),
    ),
}

TYPE_PATH = "PBS/trainer_types_johto_azalea.txt"
TEAM_PATH = "PBS/trainers_johto_azalea.txt"
HEADER = re.compile(r"^\s*\[([^\]]+)\]\s*(?:#.*)?$")
PBS_PATH = re.compile(r"PBS/(trainer_types|trainers)(?:_[^/]+)?\.txt", re.I)


def _has_handler(well_map, event_name: str, handler: str) -> bool:
    if not isinstance(well_map, RubyObject) or well_map.name != "RPG::Map":
        return False
    events = [ev for ev in well_map.attrs.get("@events", {}).values()
              if isinstance(ev, RubyObject) and ev.name == "RPG::Event"
              and text(ev.attrs.get("@name")) == event_name]
    if len(events) != 1:
        return False
    commands = [cmd for page in events[0].attrs.get("@pages", [])
                for cmd in page.attrs.get("@list", [])
                if cmd.attrs.get("@code") == 355]
    return len(commands) == 1 and commands[0].attrs.get("@parameters") == [handler.encode("ascii")]


def _require_well_events(well: dict) -> None:
    logical = well.get("logical_ids", {})
    maps = well.get("maps", {})
    if set(logical) != {FOYER, DEPTHS} or set(logical.values()) != set(maps) or len(maps) != 2:
        raise ValueError("As equipes Rocket requerem os dois andares autorais do poço")
    expected = (
        (FOYER, "JH_WELL_ROCKET_0", "BlueJohtoAzalea.rocket_grunt(0)"),
        (DEPTHS, "JH_WELL_ROCKET_1", "BlueJohtoAzalea.rocket_grunt(1)"),
        (DEPTHS, "JH_WELL_PROTON", "BlueJohtoAzalea.rocket_executive"),
    )
    if not all(_has_handler(maps[logical[room]], name, handler) for room, name, handler in expected):
        raise ValueError("Os eventos Rocket/Proton não correspondem aos encontros autorais")


def _guard_pbs(groups: tuple[dict[str, bytes], ...]) -> None:
    for pbs_files in groups:
        for name, blob in pbs_files.items():
            pbs_name = PBS_PATH.fullmatch(name)
            if not pbs_name:
                continue
            if name.casefold() in {TYPE_PATH.casefold(), TEAM_PATH.casefold()}:
                raise ValueError("Arquivo Azalea PBS já existe: " + name)
            for line in blob.decode("utf-8-sig").splitlines():
                header = HEADER.fullmatch(line)
                if header and header[1].split(",", 1)[0].strip().upper() in TRAINER_TYPES:
                    raise ValueError("Tipo de treinador Azalea já registrado em " + name)


def build(*, well: dict, native_pbs: dict[str, bytes], overlay_pbs: dict[str, bytes]) -> dict:
    """Return trainer PBS files, never installing graphics or readiness files."""
    _require_well_events(well)
    _guard_pbs((native_pbs, overlay_pbs))
    classes = ["# Tipos de treinador autorais da campanha Blue em Azalea."]
    rosters = ["# Equipes autorais; os níveis são sementes para a escala nativa de Blue."]
    for kind, (label, money, skill) in TRAINER_TYPES.items():
        classes.extend((f"[{kind}]", f"Name = {label}", "Gender = Male",
                        f"BaseMoney = {money}", f"SkillLevel = {skill}"))
    for (kind, name, version), (dialogue, team) in TEAMS.items():
        header = f"{kind},{name},{version}" if version else f"{kind},{name}"
        rosters.extend((f"[{header}]", f"LoseText = {dialogue}"))
        rosters.extend(f"Pokemon = {species},{seed}" for species, seed in team)
    return {
        "files": {TYPE_PATH: ("\n".join(classes) + "\n").encode("utf-8"),
                  TEAM_PATH: ("\n".join(rosters) + "\n").encode("utf-8")},
        "required_trainer_keys": tuple(TEAMS),
        "required_front_sprites": tuple(f"Graphics/Trainers/{kind}.png" for kind in TRAINER_TYPES),
    }


def bugsy_page(*, sprite: str, installed_character_names: frozenset[str]):
    """Create the gym leader's native interaction page without placing it."""
    if not isinstance(sprite, str) or not ART_NAME.fullmatch(sprite) or sprite not in installed_character_names:
        raise ValueError("O evento de Bugsy requer um sprite de personagem já disponível")
    return event_page(script="BlueJohtoAzalea.bugsy", sprite=sprite)
