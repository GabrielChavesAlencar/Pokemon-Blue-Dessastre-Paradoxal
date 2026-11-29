"""QA-only binding of symbolic map portals in a verified disposable copy."""
import hashlib
import json
from pathlib import Path
import re

from build_johto_events import EVENT_CLASSES, event_page, ruby
from server.ruby_marshal import loads
from stage import serialize

FIXTURE = {"QUARTO": 98001, "TERREO": 98002, "VANIVILLE": 98003}


def write_links(game: Path, drafts: Path):
    if game.name != "KalosOnlyNativeLoad-links" or game.parent != drafts.parent or drafts.name != "kalos-native-drafts":
        raise ValueError("No fixture in an installed game.")
    dat = game / "Data"
    receipt = json.loads((drafts/"drafts.json").read_bytes())
    assert receipt["allocates_ids"] is False
    infos = loads((dat/"MapInfos.rxdata").read_bytes())
    assert all(i not in infos and not (dat/f"Map{i}.rxdata").exists() for i in FIXTURE.values())
    parts = []
    for source, num in FIXTURE.items():
        raw = (drafts/f"{source}.rxdata").read_bytes()
        assert hashlib.sha256(raw).hexdigest() == receipt["maps"][source]
        obj = loads(raw)
        assert obj.attrs["@events"] == {}
        ports = receipt["links"][source]
        for event_id, (target, portal) in enumerate(sorted(ports.items()),1):
            assert re.fullmatch("[A-Z]+",target) and target in FIXTURE
            x,y = portal["trigger"]
            standx,standy = portal["standing"]
            dx,dy = receipt["links"][target][source]["standing"]
            assert 0 <= x < obj.attrs["@width"] and 0 <= y < obj.attrs["@height"]
            assert abs(x-standx)+abs(y-standy)==1
            e = ruby("RPG::Event", id=event_id, name=f"Kalos QA Link {target}".encode("ascii"),
                     x=x,y=y,pages=[event_page(warp=(FIXTURE[target],dx,dy),touch=True)])
            obj.attrs["@events"][event_id] = e
            parts.append(f"{num},{event_id},{standx},{standy},{FIXTURE[target]},{dx},{dy}")
        raw = serialize(obj,EVENT_CLASSES)
        with (dat/f"Map{num}.rxdata").open("xb") as out:
            out.write(raw)
    assert len(parts) == 4
    (drafts/"transfer-fixture.csv").write_text("\n".join(parts)+"\n",encoding="ascii")
