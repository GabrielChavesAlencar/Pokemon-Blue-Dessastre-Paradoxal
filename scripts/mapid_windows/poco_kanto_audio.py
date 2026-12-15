"""Port the verified POCO Kanto field cues into the staged Windows runtime."""
from pathlib import Path

from scripts.mapid_windows.deployment import all_parents
from scripts.music.install_kanto_music import install

# Compiled Windows scope (also checked by symbolic role). POCO v6 archive:
# dd189222d8495457a0a7b667a89eac5fcce8792e. Do not activate preview routes.
CUES = {
    347: ("ROUTE_9", 32, 100),
    348: ("ROUTE_10", 32, 100),
    349: ("ROCK_TUNNEL_CENTER", 21, 100),
    350: ("ROCK_TUNNEL_1F", 34, 100),
    351: ("ROCK_TUNNEL_B1F", 34, 100),
    352: ("LAVENDER_TOWN", 38, 80),
    **{357 + floor: (f"POKEMON_TOWER_{floor}F", 39, 80) for floor in range(1, 8)},
}
TRACKS = {
    21: "1-21. Pokémon Center.mp3",
    32: "1-32. Road to Cerulean City - Leaving Mt. Moon.mp3",
    34: "1-34. Mt. Moon.mp3",
    38: "1-38. Lavender Town.mp3",
    39: "1-39. Pokémon Tower.mp3",
}


def merge(native: str) -> str:
    lines = native.splitlines()
    if not lines or not lines[0].startswith("BLUE_KANTO_MUSIC_V1\tKANTO\t"):
        raise ValueError("Unknown Windows Kanto music file")
    for map_id, (symbol, track, volume) in CUES.items():
        scope = f"SCOPE\t{map_id}\t"
        if [line for line in lines if line.startswith(scope)] != [f"{scope}{symbol}\t0"]:
            raise ValueError(f"Not a published Kanto map: {map_id} ({symbol})")
        prefix = f"MAP\t{map_id}\t"
        expected = f"{prefix}Kanto/{TRACKS[track]}\t{volume}\t100"
        prior = [line for line in lines if line.startswith(prefix)]
        if prior and prior != [expected]:
            raise ValueError(f"Conflicting Kanto cue: {map_id}")
        if not prior:
            lines.append(expected)
    return "\n".join(lines) + "\n"


def prepare(game: Path) -> None:
    game = all_parents(game)
    music = all_parents(game / "Data/blue-kanto-music.txt")
    for map_id in CUES:
        if not all_parents(game / "Data" / f"Map{map_id:03}.rxdata").is_file():
            raise ValueError(f"Missing published map body: {map_id}")
    result = merge(music.read_text(encoding="utf-8"))
    # Reuses the repository's exact existing licensed-status-neutral catalog
    # and integrity/in-place collision guards. Never load Android scripts.
    install(game, apply=True, numbers=set(TRACKS))
    for filename in TRACKS.values():
        if not all_parents(game / "Audio/BGM/Kanto" / filename).is_file():
            raise ValueError(f"Missing checked Kanto soundtrack: {filename}")
    music.write_bytes(result.encode("utf-8"))
