"""QA-only binding of symbolic map portals in a verified disposable copy."""
import hashlib
import json
from pathlib import Path
import re

from build_johto_events import EVENT_CLASSES, event_page, ruby
from server.ruby_marshal import loads
from stage import serialize

EDGES = (("QUARTO","TERREO"),("TERREO","VANIVILLE"))

def write_links(game: Path, drafts: Path):
    if game.name != "KalosOnlyNativeLoad-links" or game.parent != drafts.parent or drafts.name != "kalos-native-drafts":
        raise ValueError("No fixture in an installed game.")
    fixed=json.loads(Path(__file__).with_name("ids.json").read_bytes())
    if fixed.get("status")!="runner-only-unreserved":
        raise ValueError("No accepted preview MapID manifest")
    FIXTURE=fixed.get("map_ids")
    if not isinstance(FIXTURE,dict) or set(FIXTURE)!={"QUARTO","TERREO","VANIVILLE"}:
        raise ValueError("Unexpected fixture roles")
    if len(set(FIXTURE.values()))!=3 or any(type(i) is not int or i not in range(282,300) for i in FIXTURE.values()):
        raise ValueError("Invalid or duplicate probe MapID")
    dat = game / "Data"
    receipt = json.loads((drafts/"drafts.json").read_bytes())
    assert receipt["allocates_ids"] is False
    index = dat/"MapInfos.rxdata"
    before = index.read_bytes()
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
            e = ruby("RPG::Event", id=event_id, name=f"Kalos QA Link {target}".encode("ascii"),
                     x=x,y=y,pages=[event_page(warp=(FIXTURE[target],dx,dy),touch=True)])
            obj.attrs["@events"][event_id] = e
            parts.append(f"{num},{event_id},{standx},{standy},{FIXTURE[target]},{dx},{dy}")
        blobs[num]=serialize(obj,EVENT_CLASSES)
        order+=1
        infos[num]=ruby("RPG::MapInfo",name=f"QA Kalos {source}".encode("ascii"),parent_id=0,
                        order=order,expanded=False,scroll_x=0,scroll_y=0)
    assert len(parts)==4
    new_index=serialize(infos)
    parsed=loads(new_index)
    assert set(parsed)-set(original)==set(FIXTURE.values())
    assert all(parsed[k]==info for k,info in original.items())
    assert index.read_bytes()==before
    stage=dat/"kalos-private-mapinfos.tmp"
    assert not stage.exists()
    created=[]
    try:
        for num,raw in blobs.items():
            target=dat/f"Map{num}.rxdata"
            with target.open("xb") as out:
                created.append(target)
                out.write(raw)
        with stage.open("xb") as out:
            out.write(new_index)
        assert index.read_bytes()==before
        stage.replace(index)
    except Exception:
        for target in created:
            target.unlink()
        stage.unlink(missing_ok=True)
        raise
    (drafts/"transfer-fixture.csv").write_text("\n".join(parts)+"\n",encoding="ascii")
    print("KALOS_QA_SHADOW_MAP_INDEX_OK:3;old_entries_preserved",flush=True)
