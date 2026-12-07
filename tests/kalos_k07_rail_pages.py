"""Compare real Coumarine station pages with the regional runtime contract, no engine."""
import json
import sys
from pathlib import Path

from kalos_coumarine_rail import MONORAIL, conductor_page, layouts
from kalos_opening_terrain import Terrain

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "pinned-parent/qa/mapid_lab/kalos_lab_candidate.json"


def main():
    registry = json.loads(REGISTRY.read_bytes())["maps"]
    symbols = set().union(*MONORAIL)
    ids = {row["symbol"]: row["id"] for row in registry if row["symbol"] in symbols}
    if set(ids) != symbols or len(set(ids.values())) != 2:
        raise ValueError("Expected exact station identities")
    # Only the actual authored station layouts are inspected. A blank harbor
    # predecessor supplies required mutable slots, never proof of harbor terrain.
    seed = Terrain(33, 23)
    seed.port("R12_LESTE", 0, 9, 1, 9)
    scenes = layouts({"COUMARINE_MARINA": seed.layout()})
    result = {}
    for (origin, target), direction in sorted(MONORAIL.items()):
        origin_port, target_port = scenes[origin]["links"][target], scenes[target]["links"][origin]
        page = conductor_page(
            {"target": target, "arrival": target_port["standing"], "arrival_direction": 2},
            ids, "QA_Marker", direction
        )
        def data(param):
            return param.decode("ascii") if isinstance(param, bytes) else param
        commands = [
            [cmd.attrs["@code"], cmd.attrs["@indent"], [data(v) for v in cmd.attrs["@parameters"]]]
            for cmd in page.attrs["@list"]
        ]
        if origin_port["event"] != 2 or target_port["event"] != 2 or len(commands) != 5:
            raise ValueError("Departure or reciprocal platform identity drifted")
        result[direction] = {
            "from": ids[origin], "to": ids[target],
            "platform": origin_port["trigger"], "standing": origin_port["standing"],
            "shape": [len(scenes[origin]["local_tile_slots"][0]), len(scenes[origin]["local_tile_slots"])],
            "commands": commands
        }
    if set(result) != {"hill", "harbor"}:
        raise ValueError("Expected both directions")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
