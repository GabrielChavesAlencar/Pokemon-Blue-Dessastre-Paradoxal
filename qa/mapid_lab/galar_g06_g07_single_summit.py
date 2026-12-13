"""Compile the single approved Tower Summit exterior shared by finale/postgame.

No MapID is allocated for this candidate. No duplicate summit, new postgame
room, wild table, story warp or capture event is opened here.
"""
from hashlib import sha256
import io,json,os,sys
from pathlib import Path
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as earlier

ART="25-tower-summit-v1"
META="9a1a99ab95dab90acc062641ed9c33db96b379e4"
PNG="3af12df5dd78f39605b3f48afa272922bfa41ee3"
SITE=(22,20)
ARRIVAL=(22,32)
STAIR_CAP=(22,33)

def stage(art,seed,out):
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir() and
             not out.resolve().is_relative_to(lab.gon.ROOT),"require empty hosted scratch")
    meta=(art/(ART+".json")).read_bytes()
    png=(art/(ART+".png")).read_bytes()
    lab.need(lab.blob(meta)==META and lab.blob(png)==PNG,"single signed summit art modified")
    doc=json.loads(meta)
    picture=Image.open(io.BytesIO(png)).convert("RGBA")
    w,h=44,34
    lab.need(doc["integrado"] is False and doc["dimensoes_grade"]==[w,h] and
       picture.size==(w*32,h*32) and picture.getchannel("A").getextrema()==(255,255),
       "unexpected summit package or dimensions")
    # Author a conservative ellipse inside the retained ring, not over
    # water, wall blocks, outer rail or raised central emblem.
    platform={(x,y) for x in range(4,40) for y in range(4,28)
              if ((x+.5-22)/17)**2+((y+.5-16)/11)**2<=1.0}
    block={(x,y) for x in range(18,26) for y in range(12,19)}
    stair={(x,y) for x in range(17,27) for y in range(25,33)}
    floor=(platform-block)|stair
    reach=lab.distances(ARRIVAL,floor)
    lab.need(len(reach)==len(floor) and SITE in reach and STAIR_CAP not in floor and
             SITE not in block and 10<=reach[SITE]<=20,"summit access or sealed emblem changed")
    flags=[[15]*w for _ in range(h)]
    for x,y in floor:
        flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in floor)
    _,template,tables=lab.donor_interior(seed)
    layers=earlier.render_layers(picture,floor,set(),w,h)
    body,role,atlas=lab.layer.materialize(layers,flags,set(),template,tables,1,"QA_Galar_Single_Tower_Summit")
    map_=lab.gon.loads(body).attrs
    shape,tiles=lab.gon.table_values(map_["@data"])
    bits=lab.gon.table_values(role.attrs["@passages"])[1]
    tags=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
    lab.need(shape==(3,w,h,3) and not map_["@events"] and not map_["@encounter_list"] and
        all(bits[t]&15==flags[(i//w)%h][i%w] and tags[t]!=10 for i,t in enumerate(tiles) if t),
        "a live capture actor, encounter or perimeter appeared in the room")
    out.mkdir()
    (out/"summit.rxdata").write_bytes(body)
    (out/"summit-role.rxdata").write_bytes(lab.gon.serialize([None,role]))
    (out/"summit-atlas.png").write_bytes(lab.visual.png(atlas))
    receipt={"single_summit":True,"approved_art":PNG,"body_sha256":sha256(body).hexdigest(),
             "walkable":len(floor),"battle_approach":SITE,"stair_stand":ARRIVAL,"stairs_cap":STAIR_CAP,
             "steps_stair_to_approach":reach[SITE],"map_id":None,"native":False,"installer":False,"capture_bound":False}
    (out/"receipt.json").write_text(json.dumps(receipt,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G06_G07_ONE_APPROVED_SUMMIT_CANDIDATE_OK rooms=1 native=false installer=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
