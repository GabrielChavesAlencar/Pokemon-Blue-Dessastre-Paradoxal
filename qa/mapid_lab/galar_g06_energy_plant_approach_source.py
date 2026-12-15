"""Materialize the approved energy-plant walk and keep stadium/Summit elevators sealed."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as visual
import galar_g06_wyndon_tower_plant_rooms as previous
import galar_g06_finale_scene_contacts as finale
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell
from galar_g06_wyndon_held_portals import inward

APPROACH="28-hammerlocke-usina-chegada-v1"
PLATFORM="28-hammerlocke-usina-rose-v1"
PINS=("3ba423bdbf496deebf8b18c5479fad93a67703b4","1f4bc90d6be5d94059eeaffd9606b9a3b6b8b9cd")
W,H=24,25
CONTACTS={
  "stadium_elevator_threshold":("approach",7680,(11,24),(11,23),2,(11,22)),
  "approach_to_rose":("approach",7681,(11,4),(11,5),8,(11,6)),
  "rose_to_approach":("platform",7682,(18,23),(18,22),2,(18,21)),
}
RGB={
   "stadium_elevator_threshold":((27,36,46),(75,57,75),(75,57,75)),
   "approach_to_rose":((131,66,82),(97,79,98),(100,82,101)),
   "rose_to_approach":((27,36,46),(102,84,102),(82,64,82)),
}
def ck(v,m):
    if not v:raise ValueError(m)
def sha(v):return sha256(v).hexdigest()
def floor():
    # Keep the central, lower disk solid. Use the tiled western strip past
    # its rim, then rejoin the tiled north neck. Never walk on the columns.
    b=previous.box
    return (b(10,20,13,23)|b(8,18,14,19)|b(7,18,7,18)|b(7,14,7,17)|
            b(8,12,8,14)|b(8,12,14,12)|b(9,9,14,11)|b(10,5,13,8))

def stage(art,seed,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==tmp and seed.resolve().parent==tmp
       and not out.exists() and not out.is_symlink(),"fresh source-only scratch")
    pre=tmp/"energy-plant-prior-rooms"
    scenes=tmp/"energy-plant-prior-scenes"
    previous.stage(art,seed,pre)
    finale.stage(pre,scenes)
    old=json.loads((pre/"receipt.json").read_bytes())
    story=json.loads((scenes/"receipt.json").read_bytes())
    scene=story["contacts"]["plant_rose"]
    ck(not old["native"] and not story["native"] and story["eternatus_unmounted"] and not story["armed"] and
       scene["xy"]==[18,9] and scene["stand"]==[18,10] and scene["event"]==7653 and
       scene["scene_keys"]==["chairman_rose"],"earlier Rose actor still needs its exact role")
    js=(art/(APPROACH+".json")).read_bytes()
    buf=(art/(APPROACH+".png")).read_bytes()
    m=json.loads(js)
    ck((lab.blob(js),lab.blob(buf))==PINS and m["drawing_only"] and not m["warps"] and not m["events"] and
       m["map_id"] is None and m["collision"] is None and m["tile_grid"]==[W,H] and
       any(g["label"]=="Limiar aproximado do elevador de Hammerlocke" and g["proposed_extent_pct"][-1]=="sem cabine representada"
           for g in m["geometry"]) and
       any(g["label"]=="Continuação da mesma passarela para o palco" for g in m["geometry"]),
       "no new lift cabin or alternate summit is part of the signed approach")
    ap=Image.open(io.BytesIO(buf)).convert("RGBA")
    pl=Image.open(art/(PLATFORM+".png")).convert("RGB")
    ck(ap.size==(W*32,H*32) and ap.getchannel("A").getextrema()==(255,255),"approved art dimensions changed")
    approved=floor()
    d=lab.distances((11,23),approved)
    ck(d.keys()==approved and (11,5) in d and d[(11,5)]>=24 and not any(p in approved for p in
       ((11,16),(12,16),(10,15),(3,13),(20,13),(6,4),(11,24),(11,4))),"plant path enters disk, void, or early exit")
    blank=[[15]*W for _ in range(H)]
    for x,y in approved:
        blank[y][x]=sum(k for k,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in approved)
    _,template,tables=lab.donor_interior(seed)
    raw,role,atlas=lab.layer.materialize(visual.render_layers(ap,approved,set(),W,H),blank,set(),
        template,tables,1,"QA_GalarG06_EnergyPlantApproach")
    initial=native.loads(raw).attrs
    dims,ids=native.table_values(initial["@data"])
    _,passages=native.table_values(role.attrs["@passages"])
    _,tags=native.table_values(role.attrs["@terrain_tags"])
    ck(dims==(3,W,H,3) and all(passages[t]&15==blank[(i//W)%H][i%W] and tags[t]!=10 for i,t in enumerate(ids) if t),
       "native-format only: real approach does not match authored collision")
    maps={"approach":raw,"platform":load_checked(scenes,"plant_rose.candidate.rxdata",scene["map_after"])}
    roles={"approach":role,"platform":native.loads((pre/(PLATFORM+"-role.rxdata")).read_bytes())[1]}
    graphics={"approach":ap.convert("RGB"),"platform":pl}
    edits={k:{} for k in maps}
    for key,(m,eid,cap,stand,face,step) in CONTACTS.items():
        ck(tuple(graphics[m].getpixel((x*32+16,y*32+16)) for x,y in (cap,stand,step))==RGB[key],"placement no longer visually supported")
        check_cell(maps[m],roles[m],cap,stand,face)
        away=2 if face==8 else 8
        ck(inward(maps[m],roles[m],stand,away)==(away,step),"held approach is not a dry landing")
        cmd=f"BlueGalarPlantApproach.offer(:{key},self) if defined?(BlueGalarPlantApproach)".encode("ascii")
        edits[m][eid]=pages.action(eid,*cap,"GALAR_HELD_PLANT_"+key.upper(),[pages.cmd(355,0,cmd),pages.cmd(0,0)])
    out.mkdir()
    records={}
    for n,body in maps.items():
        base=native.loads(body).attrs
        new=pages.mount_only_pages(body,edits[n])
        result=native.loads(new).attrs
        wanted={7653} if n=="platform" else set()
        ck(set(base["@events"])==wanted and not base["@encounter_list"] and
           result["@events"]=={**base["@events"],**edits[n]} and all(v==result[k] for k,v in base.items() if k!="@events"),
           "Plant source must not remove Rose, place a battle or change old mask")
        (out/(n+".candidate.rxdata")).write_bytes(new)
        records[n]={"before":sha(body),"after":sha(new),"existing":sorted(wanted),"added":sorted(edits[n]),"map_id":None}
    (out/"approach-role.rxdata").write_bytes(lab.gon.serialize([None,role]))
    (out/"approach-atlas.png").write_bytes(lab.visual.png(atlas))
    (out/"receipt.json").write_text(json.dumps({"roles":records,"contacts":CONTACTS,
        "floor_cells":len(d),"approach_steps":d[(11,5)],"symbolic_walk_pair":["approach_to_rose","rose_to_approach"],
        "stadium_elevator_has_verified_origin":False,"summit_transfer_armed":False,
        "rose_actor_preserved":7653,"actual_transfers":0,"native":False,"installer":False},sort_keys=True)+"\n",encoding="utf-8")
    print(f"MAPID_GALAR_G06_ENERGY_PLANT_APPROACH_SOURCE_OK roles=2 dry_cells={len(d)} steps={d[(11,5)]} held_contacts=3 rose_preserved=1 active_transfers=0 native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
