"""Mount approved Route 3 V1 beside the approved Wellspring 1F, static QA only."""
import argparse
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image
from mount_unova_r01_v5 import GAME_CLASSES, ROOT, need, transfers
from author_sinnoh_playable_j10 import build_rxdata
from build_johto_events import event_page
from compile_sinnoh_playable_j04 import passable_point
from mount_nuvema_interiors_static import route as reachable
from mount_unova_accumula_raster_static import stage_script
from mount_unova_wellspring_static import build as approved_cave, ARRIVAL as CAVE_LANDING
from mount_unova_route2_approved_static import apply_event, rebind_code, FLAG_TILE, BLOCK_TILE
from un01_ib02_original_art import walking, portrait
from unova_r02_v2_visual_preflight import inside
from server.ruby_marshal import loads
from stage import serialize

MID,CAVE=4048,4076
W,H=96,52
VISUAL="routes/r03-v1/Unova-Rota-3-V1-mapa-32px.png"
PIN="3f78576555787a0f0b769581ab01c1f25d5c4395b7eb9238f17cb174c7c7c673"
CAVE_EDGE,CAVE_RETURN=(5,8),(6,8)
CHEREN,CHEREN_STAND=(42,15),(42,16)
BIANCA,BIANCA_STAND=(12,45),(12,46)
NACRENE,STRIATON=(7,47),(82,29)
LABEL="UnovaApprovedRoute34048"

def shape(g):
    need(g["mapid"]==MID and g["preview_size"]==[W,H] and g["output_sha256"]["map"]==PIN,
         "Route 3 approved identity drifted")
    p=g["geometry"]
    bx,by,bX,bY=p["bridge_xy"]
    road,water,deck=set(),set(),set()
    for y in range(H):
        for x in range(W):
            X,Y=x+.5,y+.5
            at=(x,y)
            if not inside(X,Y,p["outline"]):
                continue
            if any(inside(X,Y,q) for q in p["road"]): road.add(at)
            if any(inside(X,Y,q) for q in p["ponds"]): water.add(at)
            if bx<=X<=bX and by<=Y<=bY: deck.add(at)
    mask=(road-(water-deck))-{NACRENE,STRIATON}
    path=reachable(mask-{CHEREN,BIANCA},CAVE_RETURN)
    expected={CAVE_EDGE,CHEREN_STAND,BIANCA_STAND,(7,46),(82,28),(28,41)}
    need(expected<=path and {CHEREN,BIANCA}<=mask,
         "A historic story approach or the authorized bridge is disconnected")
    need(not mask&(water-deck) and not mask&{NACRENE,STRIATON},
         "Opened water shortcut or unapproved external door")
    return mask

def source_payload():
    folder=Path(__file__).parent
    skip="un04_route3_nacrene_gate_event" # Kept closed in this isolated build.
    names=("un03_kanto_fennel_cut","un03_fennel_followup","un04_route3_wellspring_contract",
           "un04_route3_cheren_event","un04_wellspring_return_event",skip)
    raw={x:(folder/(x+".rb")).read_text("utf-8") for x in names}
    raw[names[3]]=rebind_code(raw[names[3]],"[24,15].freeze","[42,16].freeze")
    raw[names[4]]=rebind_code(raw[names[4]],"[16,14].freeze","[12,46].freeze")
    raw[skip]=rebind_code(raw[skip],"==[0,17]","==[7,47]")
    renderer=(folder/"mount_unova_accumula_raster_static.rb").read_text("utf-8")
    renderer=renderer.replace("UnovaApprovedTown4005",LABEL).replace("4005","4048").replace("Accumula","Route3").replace(
        "(0...3).flat_map { |iy| (0...3)", "(0...4).flat_map { |iy| (0...6)").replace(
        "1152","3072").replace("1088","1664").replace("unova_qa_","unova_route3_qa_")
    need("(0...4).flat_map { |iy| (0...6)" in renderer and LABEL in renderer,"Wrong raster width/height")
    return ("\n".join(raw.values())+"\n"+renderer).encode("utf-8")

def mount(stock, work, archive, frlg):
    approved=(archive/VISUAL).read_bytes()
    need(sha256(approved).hexdigest()==PIN,"Route 3 raw approved art does not match")
    geo=json.loads((ROOT/"qa/mapid_lab/unova-r03-v1-geometry.json").read_bytes())
    eligible=shape(geo)
    approved_cave(stock,work,archive,frlg)
    overlay=work/"isolated-overlay"
    data=overlay/"Data"
    cave=loads((data/f"Map{CAVE}.rxdata").read_bytes())
    old=loads((data/f"Map{MID}.rxdata").read_bytes())
    tiles=loads((data/"Tilesets.rxdata").read_bytes())
    infos=loads((data/"MapInfos.rxdata").read_bytes())
    need(set(old.attrs["@events"])=={1} and set(cave.attrs["@events"])=={1} and
         {MID,CAVE}<=infos.keys() and not ({4035,4066,4040}&infos.keys()),"Wrong paired fixture scope")
    prior_tiles=deepcopy(tiles)
    collision=deepcopy(tiles[old.attrs["@tileset_id"]])
    from mount_unova_r01_v5 import table
    slot=len(tiles)
    count=386
    collision.attrs.update({"@id":slot,"@name":LABEL.encode(),"@tileset_name":LABEL.encode(),
        "@passages":table((count,1,1),[15]*385+[0]),
        "@priorities":table((count,1,1),[0]*count),"@terrain_tags":table((count,1,1),[0]*count)})
    tiles.append(collision)
    layers=[[FLAG_TILE if (x,y) in eligible else BLOCK_TILE for y in range(H) for x in range(W)],
            [0]*(W*H),[0]*(W*H)]
    road=loads(build_rxdata({"width":W,"height":H,"tileset_id":slot,"layers":layers},b""))
    old_door=deepcopy(old.attrs["@events"][1])
    need(transfers(old)[0][1][:4]==[0,CAVE,*CAVE_LANDING],"Loss of authentic Wellspring destination")
    old_door.attrs["@x"],old_door.attrs["@y"]=CAVE_EDGE
    old_door.attrs["@pages"][0].attrs["@list"][0].attrs["@parameters"][4]=4
    road.attrs["@events"][1]=old_door
    prev_back,=[p for _,p in transfers(cave)]
    need(prev_back[:4]==[0,MID,12,1],"Expected legacy Route 3 return")
    prev_back[2:5]=[*CAVE_RETURN,6]
    for eid,pt,role,callback in (
        (2,CHEREN,"Cheren","BlueUnovaRoute3Cheren.play"),
        (3,BIANCA,"Bianca","BlueUnovaWellspringReturn.play")):
        name="BlueUnovaRoute3ApprovedQA"+role
        p=event_page(sprite=name,script=callback)
        p.attrs["@direction_fix"]=True
        apply_event(road,eid,pt,p,"Unova QA "+role)
        char=overlay/"Graphics/Characters"/(name+".png")
        char.parent.mkdir(parents=True,exist_ok=True)
        char.write_bytes(walking(role))
    trainer=overlay/"Graphics/Trainers/UNOVA_QA_KANTO_CHEREN_ROUTE3.png"
    trainer.parent.mkdir(parents=True,exist_ok=True)
    trainer.write_bytes(portrait("Cheren"))
    need(tiles[:len(prior_tiles)]==prior_tiles and set(road.attrs["@events"])=={1,2,3},
         "Unrelated tilesets or Route 3 events changed")
    need(len(transfers(road))==1 and transfers(road)[0][1][:5]==[0,CAVE,*CAVE_LANDING,4] and
         len(transfers(cave))==1 and transfers(cave)[0][1][:5]==[0,MID,*CAVE_RETURN,6],
         "Unexpected transfer or wrong Wellspring landing")
    need(all(passable_point(road,tiles,*p) for p in (CAVE_EDGE,CAVE_RETURN,CHEREN_STAND,BIANCA_STAND)) and
         passable_point(cave,tiles,*CAVE_LANDING),"Rebound passage or actor approach blocked")
    for key,m in ((MID,road),(CAVE,cave)):
        compiled=serialize(m,GAME_CLASSES)
        need(loads(compiled)==m,"Route 3 or Wellspring failed round trip")
        (data/f"Map{key}.rxdata").write_bytes(compiled)
    (data/"Tilesets.rxdata").write_bytes(serialize(tiles))
    Image.new("RGBA",(256,32)).save(overlay/"Graphics/Tilesets"/(LABEL+".png"))
    stage_script(stock/"Data/Scripts.rxdata",data/"Scripts.rxdata",source_payload())
    (work/"route3-source.rb").write_bytes(source_payload())
    art=Image.open(BytesIO(approved)).convert("RGBA")
    need(art.size==(3072,1664),"Source grid outside Route 3 adapter")
    folder=overlay/"Graphics/Pictures/UnovaRoute3QA"
    folder.mkdir(parents=True)
    replay=Image.new("RGBA",art.size)
    count=0
    for y in range(0,1664,512):
        for x in range(0,3072,512):
            chunk=folder/f"{count:03d}.png"
            art.crop((x,y,min(x+512,3072),min(y+512,1664))).save(chunk)
            with Image.open(chunk) as q:
                replay.paste(q,(x,y))
            count+=1
    need(count==24 and replay.tobytes()==art.tobytes(),"Route 3 approved raster changed")
    receipt={"approved_maps":[MID,CAVE],"new_mounts":[MID],"accurate_raster_pages":count,
        "encoded_passages":2,"no_water_shortcut":True,"open_land_cells":len(eligible),
        "preserved_story_callbacks":["BlueUnovaRoute3Cheren.play","BlueUnovaWellspringReturn.play"],
        "nacrene_closed":True,"striaton_closed":True,"wellspring_plasma_not_in_this_fixture":True,
        "terrain_badge_rules_untested":True,"tested_in_engine":False,"campaign_changed":False}
    (work/"route3-approved-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("UNOVA_APPROVED_ROUTE3_WELLSPRING_STATIC_OK",json.dumps(receipt))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("stock","work","archive","frlg"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    mount(a.stock,a.work,a.archive,a.frlg)
