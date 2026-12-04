"""Build synthetic event records using the real Kalos authoring binders."""
import json
from pathlib import Path
from subprocess import check_output
from types import SimpleNamespace

import kalos_frost_cavern as frost

ROOT = Path(__file__).resolve().parents[1]
READ_CONTACTS = (
    'require "json"; '
    'require_relative "scripts/regions/KalosFrostCavern"; '
    'puts JSON.generate(BlueKalosFrostCavern::STORY_EVENTS)'
)
contacts = json.loads(check_output(["ruby", "-e", READ_CONTACTS], cwd=ROOT))
actual = {}
dry_map = {(x, y) for x in range(64) for y in range(64)}
for area in ("FROST_ENTRADA", "FROST_GELO", "FROST_REFUGIO"):
    room = SimpleNamespace(attrs={"@events": {}})
    walkable = dry_map - frost.ICE_CELLS if area == frost.ICE_AREA else dry_map
    rows = frost.bind(room, area, walkable, [], "ExistingMarker")
    for row in rows:
        event = room.attrs["@events"][row["event"]]
        assert event.attrs["@id"] == row["event"]
        (page,) = event.attrs["@pages"]
        (script,) = [c.attrs["@parameters"][0].decode("ascii")
                     for c in page.attrs["@list"] if c.attrs["@code"] == 355]
        assert script.startswith("BlueKalosFrostCavern.")
        call = script.removeprefix("BlueKalosFrostCavern.")
        key = call[8:-1] if call.startswith("battle(:") else call
        if key in ("guide", "ice_sign"):
            continue
        assert key not in actual, (key, area)
        actual[key] = [event.attrs["@id"], event.attrs["@name"].decode("ascii"),
                       event.attrs["@x"], event.attrs["@y"]]
assert actual == contacts, (actual, contacts)
print("KALOS_FROST_GENERATED_EVENT_IDENTITY_OK")
