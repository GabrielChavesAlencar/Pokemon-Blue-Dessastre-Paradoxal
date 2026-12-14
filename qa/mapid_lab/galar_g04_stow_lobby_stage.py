"""Compile the approved Stow reception central aisle without assigning a MapID."""
from hashlib import sha256
import io
import json
import os
import sys
from pathlib import Path
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as visual

BOARD="17-stow-on-side-estadio-recepcao-v1"
META="28ecde45b4c6b3ca01b8a482900a66ae10a74497"
ART="a1c2d85ac2140bf197ae6cd47fe895b7b417e8a7058b323c8e30c937315bf179"
W,H=29,19
NORTH=(14,4)
SOUTH=(14,18)
ENTRANCE=(14,17)
APPROACH=(14,5)
COURSES={"sword":"17-stow-on-side-estadio-missao-sword-v1",
         "shield":"17-stow-on-side-estadio-missao-shield-v1"}
ARENA="17-stow-on-side-estadio-arena-v1"

def sha(raw):
    return sha256(raw).hexdigest()

def stage(approved,seed,interiors,arena_dir,out):
    temp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.environ.get("GITHUB_ACTIONS")=="true" and out.parent.resolve()==temp and not out.exists(),
             "a fresh hosted scratch directory is required")
    meta=(approved/(BOARD+".json")).read_bytes()
    raw=(approved/(BOARD+".png")).read_bytes()
    doc=json.loads(meta)
    lab.need(lab.blob(meta)==META and sha(raw)==ART and doc["tiles"]==[W,H] and doc["tilepx"]==32 and
             doc["mapid"] is None and not any(doc[k] for k in ("events_added","collision_authored","engine_tested")),
             "Stow lobby source does not match approved revision")
    lab.need(doc["anchors_visual_only"]=={"soleira sul visual":list(SOUTH),"acesso norte visual":list(NORTH)},
             "Stow lobby thresholds no longer match the approved board")
    image=Image.open(io.BytesIO(raw)).convert("RGBA")
    lab.need(image.size==(W*32,H*32),"incorrect lobby pixel grid")
    # The central carpet and its clear upper approach are authored here. The
    # reception furniture and the two visual thresholds are deliberately sealed.
    dry={(x,y) for x in range(12,17) for y in range(6,18)}|{APPROACH}
    flags=[[15]*W for _ in range(H)]
    for x,y in dry:
        flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in dry)
    _,tpl,tables=lab.donor_interior(seed)
    body,role,atlas=lab.layer.materialize(visual.render_layers(image,dry,set(),W,H),flags,set(),tpl,tables,1,"QA_Galar04_StowLobby")
    m=lab.gon.loads(body).attrs
    dims,data=lab.gon.table_values(m["@data"])
    mask=lab.gon.table_values(role.attrs["@passages"])[1]
    tags=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
    lab.need(dims==(3,W,H,3) and not m["@events"] and not m["@encounter_list"],"lobby unexpectedly contains live content")
    for y in range(H):
        for x in range(W):
            layers=[data[z*W*H+y*W+x] for z in range(3)]
            lab.need(layers[0]>0 and all((mask[t]&15)==flags[y][x] and tags[t]!=10 for t in layers if t),
                     "lobby collision or encounter terrain differs from the authored grid")
    def reach(start):
        todo=[start]
        seen={start}
        for x,y in todo:
            for bit,dx,dy,reverse in lab.DIRS:
                p=(x+dx,y+dy)
                if p in dry and p not in seen and not (flags[y][x]&bit or flags[p[1]][p[0]]&reverse):
                    seen.add(p)
                    todo.append(p)
        return seen
    lab.need(reach(ENTRANCE)==reach(APPROACH)==dry and NORTH not in dry and SOUTH not in dry,
             "lobby is disconnected or an unsigned threshold opened")
    stage=json.loads((interiors/"receipt.json").read_bytes())
    battle=json.loads((arena_dir/"receipt.json").read_bytes())
    lab.need(stage["native"] is False and stage["installer"] is False and battle["map_id"] is None and
             battle["native"] is False and battle["mounted"] is False and battle["single_arena"] is True and
             battle["entry_visual"]==[17,19] and
             sha((arena_dir/"StowArena.candidate.rxdata").read_bytes())==battle["map_sha256"],
             "arena is not the expected single signed candidate")
    edition_maps={}
    for edition,slug in COURSES.items():
        row=stage["rooms"][slug]
        lab.need(row["mapid"] is None and row["events"]==row["warps"]==0 and len(row["sections"])==3 and
                 sha((interiors/(slug+".rxdata")).read_bytes())==row["map_hash"],"unsigned Stow course")
        edition_maps[edition]={"course_sha256":row["map_hash"],
                               "atlas_sha256":sha((interiors/(slug+"-atlas.png")).read_bytes()),
                               "course_start":[15,4],"sealed":True}
    lab.need(edition_maps["sword"]["atlas_sha256"]!=edition_maps["shield"]["atlas_sha256"],
             "Stow editions cannot be distinguished by the assembled map")
    out.mkdir()
    r=lab.gon.serialize([None,role])
    art=lab.visual.png(atlas)
    (out/"StowLobby.candidate.rxdata").write_bytes(body)
    (out/"StowLobby-role.rxdata").write_bytes(r)
    (out/"QA_Galar04_StowLobby.png").write_bytes(art)
    receipt={"map_id":None,"map_sha256":sha(body),"role_sha256":sha(r),"atlas_sha256":sha(art),
             "entry":ENTRANCE,"approach":APPROACH,"thresholds_sealed":[NORTH,SOUTH],"connected_cells":len(dry),
             "variant_courses":edition_maps,"arena_sha256":battle["map_sha256"],"warps":0,"events":0,
             "mounted":False,"native":False,"installer":False}
    (out/"receipt.json").write_text(json.dumps(receipt,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G04_STOW_LOBBY_COMPOSED_OK rooms=4 editions=2 warps=0 native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
