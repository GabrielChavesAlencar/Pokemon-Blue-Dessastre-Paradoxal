"""Route 9 / Glittering Cave authored RMXP variant with real battle gates."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

LABELS = {
    "R09": "Rota 9 - Passagem Rochosa",
    "CINTILANTE_GALERIA": "Caverna Cintilante - Galeria",
    "CINTILANTE_ESCAVACAO": "Caverna Cintilante - Escavacao",
}
META_LABELS = {
    "R09": ("Rota 9 · Passagem Rochosa", True),
    "CINTILANTE_GALERIA": ("Caverna Cintilante · Galeria", False),
    "CINTILANTE_ESCAVACAO": ("Caverna Cintilante · Escavação", False),
}
EDGES = (
    ("AMBRETTE", "R09"), ("R09", "CINTILANTE_GALERIA"),
    ("CINTILANTE_GALERIA", "CINTILANTE_ESCAVACAO"),
)
GATE = EDGES[-1]
RUNTIME = "KalosGlittering.rb"
PBS_NAMES = (
    "PBS/trainer_types_kalos_glittering.txt", "PBS/trainers_kalos_glittering.txt",
    "PBS/encounters_kalos_glittering.txt",
)
TYPE = "BLUE_KALOS_GLITTERING_FLARE"
TYPE_F = "BLUE_KALOS_GLITTERING_FLARE_F"
ALLY_TYPES = (("BLUE_KALOS_GLITTERING_CA", "Calem", "Male"),
              ("BLUE_KALOS_GLITTERING_SE", "Serena", "Female"))
ALLY_STARTERS = ("BRAIXEN", "FROGADIER", "QUILLADIN")
ALLY_SPECIES = {"ESPURR", "ABSOL", *ALLY_STARTERS}
ROSTERS = {
    1: (("HOUNDOUR", 18, "male"), ("ZUBAT", 18, "male")),
    2: (("GULPIN", 18, "female"), ("ELECTRIKE", 18, "female")),
    3: (("SCRAGGY", 20, "male"),),
    4: (("CROAGUNK", 20, "female"),),
    5: (("SCRAGGY", 20, "male"), ("CROAGUNK", 20, "female")),
}
CAVE = (
    (30, "MACHOP", 15, 17), (10, "ONIX", 17, 17), (20, "CUBONE", 15, 16),
    (10, "RHYHORN", 17, 17), (5, "KANGASKHAN", 17, 17), (5, "MAWILE", 15, 16),
    (10, "LUNATONE", 17, 17), (10, "SOLROCK", 17, 17),
)
NPCS = {
    "R09": ((801, (16, 3), "KALOS_R09_RANGER", "ranger"),),
    "CINTILANTE_GALERIA": (
        (801, (24, 5), "KALOS_FLARE_GALLERY", "battle(:entrance)"),
        (810, (6, 6), "KALOS_GLITTERING_HARD_STONE", "gallery_find(:hard_stone)"),
        (811, (25, 18), "KALOS_GLITTERING_SHADOW_CLAW", "gallery_find(:shadow_claw)"),
    ),
    "CINTILANTE_ESCAVACAO": (
        (801, (8, 13), "KALOS_FLARE_LOWER", "battle(:lower)"),
        (802, (17, 9), "KALOS_FLARE_PAIR", "battle(:pair)"),
        (803, (18, 5), "KALOS_FOSSIL_SCIENTIST", "scientist"),
    ),
}


def layouts(previous):
    town = previous["AMBRETTE"]
    # Appended R09 sorts after all three previous town portals.
    town["local_tile_slots"][14][33] = OUTDOOR["path"]
    town["local_tile_slots"][14][34] = OUTDOOR["path"]
    town["links"]["R09"] = {"trigger": [34, 14], "standing": [33, 14]}
    town["landmarks"].pop("fronteira_r09", None)

    # Walkable 2D canyon adaptation, no invented mount or break-rock API.
    route = Terrain(35, 26)
    route.fill(1, 1, 33, 24, "wall")
    for rect in ((0, 19, 12, 22), (9, 12, 13, 21), (11, 12, 22, 15),
                 (20, 9, 26, 14), (21, 7, 28, 10), (16, 4, 25, 8),
                 (14, 1, 19, 6), (22, 14, 25, 19), (23, 17, 30, 20)):
        route.path(*rect)
    route.port("AMBRETTE", 0, 20, 1, 20)
    route.port("CINTILANTE_GALERIA", 17, 0, 17, 1)
    route.landmarks.update(canion=(12, 15), acampamento_guarda=(16, 3),
                           desvio_pedras=(28, 19))

    gallery = Terrain(31, 23, indoor=True)
    gallery.fill(1, 1, 29, 21, "wall")
    for rect in ((5, 17, 11, 22), (7, 13, 19, 18), (16, 9, 20, 14),
                 (9, 7, 18, 11), (6, 5, 11, 10), (19, 6, 25, 10),
                 (23, 1, 27, 8), (20, 14, 25, 15), (23, 14, 25, 18)):
        gallery.fill(*rect, INDOOR["floor"])
    gallery.port("R09", 8, 22, 8, 21)
    gallery.port("CINTILANTE_ESCAVACAO", 25, 0, 25, 1)
    gallery.landmarks.update(galeria_curva=(17, 12), bolsao=(24, 17))

    deep = Terrain(29, 21, indoor=True)
    deep.fill(1, 1, 27, 19, "wall")
    for rect in ((7, 14, 13, 20), (5, 11, 17, 16), (14, 8, 20, 15),
                 (13, 4, 22, 9), (5, 6, 11, 12), (20, 10, 25, 13)):
        deep.fill(*rect, INDOOR["floor"])
    deep.port("CINTILANTE_GALERIA", 10, 20, 10, 19)
    deep.landmarks.update(fosseis=(18, 5), campo_flare=(17, 9))

    cave_maps = {}
    for area, terrain in (("CINTILANTE_GALERIA", gallery), ("CINTILANTE_ESCAVACAO", deep)):
        spec = terrain.layout()
        spec["kanto_map_role"] = "36"
        spec["automatic_cave_palette"] = True
        cave_maps[area] = spec
    return {"R09": route.layout()} | cave_maps


def apply_gate(page):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    denial = command(355, b"BlueKalosGlittering.deep_blocked")
    denial.attrs["@indent"] = 1
    yes_end, no_end = command(0), command(0)
    yes_end.attrs["@indent"] = no_end.attrs["@indent"] = 1
    page.attrs["@list"] = [
        command(111, 12, b"BlueKalosGlittering.deep_open?"),
        transfer, yes_end, command(411), denial, no_end, command(412), old[1],
    ]


def bind_events(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "AMBRETTE":
        guide = events.get(701)
        if not guide or guide.attrs["@name"] != b"KALOS_AMBRETTE_GUIDE":
            raise ValueError("Guia anterior de Ambrette não encontrado.")
        guide.attrs["@pages"] = [event_page(script="BlueKalosGlittering.ambrette_guide", sprite=marker)]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    definitions = NPCS.get(area, ())
    positions = {point for _, point, _, _ in definitions}
    if positions & taken or not positions <= walkable or len(positions) != len(definitions):
        raise ValueError(f"Posições ocupadas na Caverna Cintilante: {area}")
    records = []
    for event_id, point, name, callback in definitions:
        x, y = point
        adjacent = {(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
        if event_id in events or not adjacent & (walkable - taken - positions):
            raise ValueError(f"Interação inacessível na Caverna Cintilante: {name}")
        event = event_page(script=f"BlueKalosGlittering.{callback}", sprite=marker)
        events[event_id] = ruby("RPG::Event", id=event_id, name=name.encode("ascii"), x=x, y=y,
                                pages=[event])
        records.append({"event": event_id, "name": name, "tile": point})
    return records


def source_fragments(base, ids):
    if ({TYPE, TYPE_F} | {kind for kind, _, _ in ALLY_TYPES}) & catalogue(base, "trainer_types"):
        raise ValueError("Treinadores da Caverna Cintilante já instalados.")
    species = {p for party in ROSTERS.values() for p, _, _ in party}
    species.update(p for _, p, _, _ in CAVE)
    missing = species - catalogue(base, "pokemon")
    fossils = {"JAWFOSSIL", "SAILFOSSIL"} - catalogue(base, "items")
    if missing or fossils:
        raise ValueError(f"PBS Cintilante ausente: espécies {sorted(missing)}, fósseis {sorted(fossils)}.")
    trainer = []
    for version, party in ROSTERS.items():
        kind = TYPE_F if version in (2, 4) else TYPE
        trainer.extend((f"[{kind},Recruta,{version}]", "LoseText = Não pode ser!"))
        for ident, level, gender in party:
            trainer.extend((f"Pokemon = {ident},{level}", f"    Gender = {gender}"))
        trainer.append("")
    types = (f"[{TYPE}]\nName = Recruta da Equipe Flare\nBaseMoney = 40\nGender = Male\n\n"
             f"[{TYPE_F}]\nName = Recruta da Equipe Flare\nBaseMoney = 40\nGender = Female\n")
    if ALLY_SPECIES <= catalogue(base, "pokemon"):
        for kind, name, gender in ALLY_TYPES:
            types += f"\n[{kind}]\nName = Treinador de Kalos\nBaseMoney = 0\nGender = {gender}\n"
            for version, starter in enumerate(ALLY_STARTERS):
                trainer.extend((f"[{kind},{name},{version}]", "Pokemon = ESPURR,18",
                                "Pokemon = ABSOL,18", f"Pokemon = {starter},20", ""))
    encounter = [f"[{ids['CINTILANTE_GALERIA']:03d}]", "Cave,15"]
    encounter.extend("    " + ",".join(map(str, row)) for row in CAVE)
    return {
        PBS_NAMES[0]: types.encode(),
        PBS_NAMES[1]: ("\n".join(trainer) + "\n").encode(),
        PBS_NAMES[2]: ("\n".join(encounter) + "\n").encode(),
        RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes(),
    }
