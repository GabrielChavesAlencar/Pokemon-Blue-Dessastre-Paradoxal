"""Kalos opening encounter/staged PBS content, never edits native PBS."""
from pathlib import Path

from build_johto_events import event_page, ruby
from pbs import catalogue

# The X/Y-exclusive pairs are consolidated in a single edition. Route 2's
# exclusive eleven points are split 6:5; forest version differences use
# the midpoint of the X/Y weights. Unchanged entries keep original ranges.
ENCOUNTERS = {
    "R02": (
        (6, "CATERPIE", 3, 4), (5, "WEEDLE", 3, 4),
        (14, "PIDGEY", 3, 4), (15, "ZIGZAGOON", 3, 4),
        (20, "FLETCHLING", 2, 3), (20, "BUNNELBY", 2, 3), (20, "SCATTERBUG", 2, 3),
    ),
    "FLORESTA": (
        (15, "CATERPIE", 2, 3), (15, "WEEDLE", 2, 3),
        (2, "METAPOD", 4, 4), (2, "KAKUNA", 4, 4), (6, "PIKACHU", 3, 4),
        (10, "PANSAGE", 4, 4), (10, "PANSEAR", 4, 4), (10, "PANPOUR", 4, 4),
        (10, "FLETCHLING", 4, 4), (20, "SCATTERBUG", 2, 3),
    ),
    "R03": (
        (10, "PIDGEY", 4, 4), (5, "PIKACHU", 4, 5), (5, "DUNSPARCE", 5, 5),
        (10, "AZURILL", 5, 5), (20, "BIDOOF", 3, 4), (10, "BURMY", 5, 5),
        (20, "BUNNELBY", 3, 4), (20, "FLETCHLING", 3, 5),
    ),
}
TRAINERS = {
    "R02": ((201, (10, 9), "Austin", (("ZIGZAGOON", 5),)),),
    "FLORESTA": (
        (201, (7, 20), "Joey", (("SCATTERBUG", 3), ("FLETCHLING", 3))),
        (202, (14, 16), "Anna", (("PIKACHU", 5),)),
        (203, (24, 10), "Lise", (("WEEDLE", 2), ("BUNNELBY", 4))),
    ),
    "R03": (
        (201, (5, 12), "Oliver", (("CATERPIE", 2), ("AZURILL", 4))),
        (202, (19, 12), "Ella", (("PICHU", 5),)),
        (203, (9, 14), "Bridget", (("BIDOOF", 6),)),
        (204, (16, 11), "Brighton", (("PANSAGE", 3), ("PANSEAR", 3), ("PANPOUR", 3))),
    ),
    "GINASIO": (
        (201, (5, 8), "David", (("LEDYBA", 10),)),
        (202, (17, 8), "Zachary", (("SPEWPA", 10),)),
        (203, (11, 6), "Charlotte", (("KAKUNA", 7), ("COMBEE", 9))),
    ),
}
VIOLA = (
    ("SURSKIT", 10, ("QUICKATTACK", "BUBBLE", "WATERSPORT")),
    ("VIVILLON", 12, ("HARDEN", "INFESTATION", "TACKLE")),
)
VIOLA_EVENT = (211, (11, 2))


def trainer_pbs_fragments(base):
    pokemon, moves = catalogue(base, "pokemon"), catalogue(base, "moves")
    registered_types = catalogue(base, "trainer_types")
    required_types = {"BLUE_KALOS_OPENING_TRAINER", "BLUE_KALOS_VIOLA"}
    if required_types & registered_types:
        raise ValueError("O rascunho não pode substituir uma classe de treinador existente.")
    roster_species = {p for _, entries in TRAINERS.items() for _, _, _, party in entries for p, _ in party}
    roster_species.update(p for p, _, _ in VIOLA)
    roster_species.update(p for entries in ENCOUNTERS.values() for _, p, _, _ in entries)
    needed_moves = {move for _, _, party_moves in VIOLA for move in party_moves}
    if roster_species - pokemon or needed_moves - moves:
        raise ValueError(f"PBS incompleto: espécies {sorted(roster_species - pokemon)}; "
                         f"golpes {sorted(needed_moves - moves)}")
    trainer_lines = []
    for rows in TRAINERS.values():
        for _, _, name, party in rows:
            trainer_lines.extend((f"[BLUE_KALOS_OPENING_TRAINER,{name},0]",
                                  "LoseText = Boa batalha!"))
            for species, level in party:
                trainer_lines.append(f"Pokemon = {species},{level}")
                if species == "COMBEE":
                    trainer_lines.append("    Gender = female")
            trainer_lines.append("")
    trainer_lines.extend(("[BLUE_KALOS_VIOLA,Viola,0]", "LoseText = Fantástico!"))
    for species, level, party_moves in VIOLA:
        trainer_lines.extend((f"Pokemon = {species},{level}", "    Gender = female",
                              "    AbilityIndex = 0", "    Moves = " + ",".join(party_moves)))
    types = (
        "[BLUE_KALOS_OPENING_TRAINER]\nName = Treinador de Kalos\nBaseMoney = 24\n"
        "Gender = Male\n\n[BLUE_KALOS_VIOLA]\nName = Líder\nBaseMoney = 160\n"
        "Gender = Female\nSkillLevel = 100\n"
    )
    return {
        "PBS/trainers_kalos_opening.txt": ("\n".join(trainer_lines) + "\n").encode(),
        "PBS/trainer_types_kalos_opening.txt": types.encode(),
        "KalosOpeningBattle.rb": Path(__file__).with_name("KalosOpeningBattle.rb").read_bytes(),
    }


def pbs_fragments(base, ids):
    # Encounter section IDs are concrete map destinations, not symbolic aliases.
    # A duplicate would emit two Land tables for one map and omit another map.
    if any(area not in ids for area in ENCOUNTERS):
        raise ValueError("IDs de encontro de Kalos incompletos.")
    destinations = [ids[area] for area in ENCOUNTERS]
    if any(type(i) is not int or not 1 <= i <= 10000 for i in destinations):
        raise ValueError("ID de encontro de Kalos inválido.")
    if len(set(destinations)) != len(destinations):
        raise ValueError("IDs de encontro de Kalos sobrepostos.")
    trainer = trainer_pbs_fragments(base)
    encounter_lines = []
    for area, slots in ENCOUNTERS.items():
        if sum(row[0] for row in slots) != 100:
            raise ValueError(f"Pesos incorretos: {area}")
        encounter_lines.extend((f"[{ids[area]:03d}]", "Land,25"))
        encounter_lines.extend("    " + ",".join(map(str, row)) for row in slots)
        encounter_lines.append("")
    return {"PBS/encounters_kalos_opening.txt": ("\n".join(encounter_lines) + "\n").encode()} | trainer


def bind_battles(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    forbidden = {tuple(p["trigger"]) for p in ports} | {tuple(p["standing"]) for p in ports}
    forbidden |= {(event.attrs["@x"], event.attrs["@y"]) for event in events.values()}
    rows = [(n, xy, f"KALOS_TRAINER_{name.upper()}", f"trainer(:{name})")
            for n, xy, name, _ in TRAINERS.get(area, ())]
    if area == "GINASIO":
        number, point = VIOLA_EVENT
        rows.append((number, point, "KALOS_VIOLA", "viola"))
    points = {xy for _, xy, _, _ in rows}
    if not points <= walkable or points & forbidden or len(points) != len(rows):
        raise ValueError(f"Batalhas sobre posições incompatíveis: {area}")
    for event_id, position, name, call in rows:
        x, y = position
        if event_id in events or not any((x + dx, y + dy) in walkable - points - forbidden
                    for dx, dy in ((1, 0), (-1, 0), (0, -1), (0, 1))):
            raise ValueError(f"Batalha sem acesso: {name}")
        events[event_id] = ruby(
            "RPG::Event", id=event_id, name=name.encode(), x=x, y=y,
            pages=[event_page(script=f"BlueKalosOpeningBattle.{call}", sprite=marker)],
        )
    return [{"event": n, "name": name, "tile": xy} for n, xy, name, _ in rows]
