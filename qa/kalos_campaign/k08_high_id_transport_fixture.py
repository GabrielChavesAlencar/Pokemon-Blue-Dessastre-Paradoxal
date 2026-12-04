"""Generate descriptor fixtures from actual authored layouts and the pinned ID ledger."""
from pathlib import Path
import json
import sys

import kalos_coumarine_rail as rail
import kalos_lumiose_north as cab
import kalos_reflection as reflection
import kalos_route13_fly as fly


def prior(width, height, names):
    return {"links": {name: {} for name in names}, "landmarks": {},
            "local_tile_slots": [[(0, 0) for _ in range(width)] for _ in range(height)]}


def main(output):
    ledger = json.loads(Path("pinned-parent/qa/mapid_lab/kalos_lab_candidate.json").read_text())
    ids = {row["symbol"]: row["id"] for row in ledger["maps"]}
    assert len(ids) == len(ledger["maps"]) and len(set(ids.values())) == len(ids)
    geom = reflection.layouts({"R11": prior(42, 31, ["GEOSENGE"])})
    geom.update(rail.layouts({"COUMARINE_MARINA": prior(41, 29, ["R12_LESTE"])}))
    old = {
        "LUMIOSE_SUL": prior(43, 31, ["LAB_SYCAMORE", "R04", "R05"]),
        "R13_SUL": prior(40, 26, ["R13_NORTE", "USINA_ENTRADA"]),
    }
    old.update(cab.layouts(old))
    output.mkdir(parents=True, exist_ok=True)
    (output/"fly.rb").write_bytes(fly.binding_source(geom, ids))
    (output/"cab.rb").write_bytes(cab.fragments(old, ids)[cab.BINDINGS])
    metadata = {"ids": ids, "visits": {clinic: [event, name.decode("ascii"), key]
                for clinic, (event, name, key, _) in fly.VISIT_EVENTS.items()},
                "cab": {callback: [number, list(tile), name] for area in cab.ACTIONS.values()
                        for number, tile, name, callback in area if callback.startswith("taxi(")}}
    (output/"metadata.json").write_text(json.dumps(metadata), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
