"""Build only the unpublished three-map Kalos overlay; never modify its input game."""
import hashlib
import json
from pathlib import Path
import re

from build_johto_events import EVENT_CLASSES, event_page, ruby
from server.ruby_marshal import loads
from stage import serialize

EDGES = (("QUARTO","TERREO"),("TERREO","VANIVILLE"))

PROBE_IDS = {"QUARTO":297,"TERREO":298,"VANIVILLE":299}
LABELS = {"QUARTO":"Kalos - Quarto","TERREO":"Kalos - Casa (terreo)","VANIVILLE":"Kalos - Vaniville"}
BASE_INDEX_SHA256 = "9dd4a326917cf34fce772722a0b9a17cf93d4b3c31296e172f70958551d50845"


def stage_overlay(game: Path, drafts: Path, output: Path, manifest: Path):
    """Build an unpublished overlay in a new directory. The input game is read-only."""
    game=game.resolve(strict=True)
    drafts=drafts.resolve(strict=True)
    output=output.resolve()
    if (output.exists() or output.is_relative_to(game) or game.is_relative_to(output)
            or output.is_relative_to(drafts) or drafts.is_relative_to(output)):
        raise ValueError("Overlay must use a new directory outside the input game and layout")
    fixed=json.loads(manifest.read_bytes())
    if fixed!={"status":"runner-only-unreserved","map_ids":PROBE_IDS}:
        raise ValueError("Invalid unpublished pilot manifest")
    FIXTURE=PROBE_IDS
    dat = game / "Data"
    receipt = json.loads((drafts/"drafts.json").read_bytes())
    assert receipt["allocates_ids"] is False
    index = dat/"MapInfos.rxdata"
    before = index.read_bytes()
    if hashlib.sha256(before).hexdigest()!=BASE_INDEX_SHA256:
        raise ValueError("MapInfos revision was not approved for this draft overlay")
    infos = loads(before)
    footprint = {item.name.casefold() for item in dat.iterdir()}
    if (not isinstance(infos,dict) or set(infos)&set(FIXTURE.values()) or
            footprint&{f"map{i}.rxdata" for i in FIXTURE.values()}):
        raise ValueError("Fixture cannot overwrite an existing map or registry entry.")
    expected = set(EDGES) | {(b,a) for a,b in EDGES}
    assert set(receipt["links"])==set(receipt["maps"])==set(FIXTURE)
    assert {(a,b) for a in receipt["links"] for b in receipt["links"][a]}==expected
    original = {i: info for i,info in infos.items()}
    order = max(info.attrs["@order"] for info in infos.values()) if infos else 0
    parts, blobs = [], {}
    for source, num in FIXTURE.items():
        raw = (drafts/f"{source}.rxdata").read_bytes()
        assert hashlib.sha256(raw).hexdigest() == receipt["maps"][source]
        obj = loads(raw)
        assert obj.attrs["@events"] == {}
        ports = receipt["links"][source]
        for event_id, (target, portal) in enumerate(sorted(ports.items()),1):
            assert re.fullmatch("[A-Z][A-Z0-9]*",target) and target in FIXTURE
            x,y = portal["trigger"]
            standx,standy = portal["standing"]
            dx,dy = receipt["links"][target][source]["standing"]
            assert 0 <= x < obj.attrs["@width"] and 0 <= y < obj.attrs["@height"]
            assert abs(x-standx)+abs(y-standy)==1
            e = ruby("RPG::Event", id=event_id, name=f"Kalos Portal {target}".encode("ascii"),
                     x=x,y=y,pages=[event_page(warp=(FIXTURE[target],dx,dy),touch=True)])
            obj.attrs["@events"][event_id] = e
            parts.append(f"{num},{event_id},{standx},{standy},{FIXTURE[target]},{dx},{dy}")
        blobs[num]=serialize(obj,EVENT_CLASSES)
        order+=1
        infos[num]=ruby("RPG::MapInfo",name=LABELS[source].encode("ascii"),parent_id=0,
                        order=order,expanded=False,scroll_x=0,scroll_y=0)
    assert len(parts)==4
    new_index=serialize(infos)
    parsed=loads(new_index)
    assert set(parsed)-set(original)==set(FIXTURE.values())
    assert all(parsed[k]==info for k,info in original.items())
    assert index.read_bytes()==before
    output.mkdir()
    for num,raw in blobs.items():
        with (output/f"Map{num}.rxdata").open("xb") as f:
            f.write(raw)
    with (output/"MapInfos.rxdata").open("xb") as f:
        f.write(new_index)
    with (output/"transfer-fixture.csv").open("x",encoding="ascii",newline="\n") as f:
        f.write("\n".join(parts)+"\n")
    assert index.read_bytes()==before
    return before
