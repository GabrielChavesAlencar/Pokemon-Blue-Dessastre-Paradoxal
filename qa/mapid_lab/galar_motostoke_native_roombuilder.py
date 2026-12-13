"""Room builders for the staged native Motostoke first-visit proof."""
import json
from pathlib import Path
import re

TEMP_CENTER=7100
TEMP_LOBBY=7101

def audit(ctx,game,existing_rows,registry):
    require=ctx.check
    temporary={TEMP_CENTER,TEMP_LOBBY}
    allowed={v["id"] for v in registry["maps"].values()}
    require(not (temporary&allowed) and not (temporary&existing_rows.keys()),
            "Motostoke QA-only template overlaps stable region registry or native MapInfos")
    for slot in temporary:
        require(not (game/"Data"/f"Map{slot}.rxdata").exists(),"QA-only room already exists")
    for f in (game/"Data").glob("Map[0-9]*.rxdata"):
        for e in ctx.loads(f.read_bytes()).attrs["@events"].values():
            for p in e.attrs["@pages"]:
                for cmd in p.attrs["@list"]:
                    a=cmd.attrs["@parameters"]
                    require(not (cmd.attrs["@code"]==201 and len(a)>1 and a[0]==0 and a[1] in temporary),
                            "existing fixed transfer already uses proposed Motostoke room "+f.name)
    for key in ("map_connections.txt","map_metadata.txt","encounters.txt"):
        p=game/"PBS"/key
        if p.is_file():
            require(not re.search(r"(?<!\d)(?:7100|7101)(?!\d)",p.read_text(encoding="utf-8-sig")),
                    "temporary room slot referenced in native PBS "+key)

def template_center(ctx, native, catalog, maps):
    in_=ctx.loads(native)
    current=maps["center"]
    ctx.check(current["id"]==7098 and current["size"]==[28,17] and current["sha256"]==ctx.sha(native) and
      [in_.attrs["@width"],in_.attrs["@height"]]==current["size"] and
      sorted(in_.attrs["@events"])==[7244,7282] and not in_.attrs["@encounter_list"],
      "predecessor Center prefab isn't the exact accepted Wedgehurst room")
    in_.attrs["@events"]={}
    tileset=catalog[in_.attrs["@tileset_id"]]
    return ctx.serialize(in_),tileset

def detach_lobby(ctx, rooms_builder, art, archive, out, exact):
    rooms_builder.stage(art,archive,out)
    current=json.loads((out/"receipt.json").read_bytes())
    ctx.check(current==exact and current["rooms"]["lobby"]["map_id"] is None and
              current["events"]==0 and current["warps"]==0 and current["installer"] is False,
             "Motostoke interior candidate does not match the exact approved structural receipt")
    return (out/"lobby.rxdata").read_bytes(),ctx.loads((out/"lobby-role.rxdata").read_bytes())[1],out/"lobby-atlas.png"

def dry_visual_actor(cell_flags,raw,role,at,stand,face):
    vec={2:(0,1,1),4:(-1,0,2),6:(1,0,4),8:(0,-1,8)}
    u,v,mask=vec[face]
    if at!=(stand[0]+u,stand[1]+v):return False
    f=cell_flags(raw,role)
    # An actual named graphic on passable terrain is a native-facing
    # normal-level Action. Do not overlay an existing wall actor or water.
    a,b=f.get(at,()),f.get(stand,())
    return bool(a and b and all(p!=15 and tag!=10 for p,tag in a+b) and all(not(bits&mask) for bits,_ in b))
