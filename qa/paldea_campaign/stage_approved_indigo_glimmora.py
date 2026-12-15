"""Extends only the signed first Indigo E06 archive with its real Glimmora encounter."""
import argparse
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
import struct

from PIL import Image
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page, ruby
from mount_approved_cabo_poco_path import serialize
from paldea_cabo_poco import RubyData
from stage_approved_opening_art import require
from stage_approved_indigo_zero_entry import DEPTHS,ART,ART_SHA,digest,floor_candidates,member,pinned_zip,route

ENTRY_SHA="70c8ce239451f98c9998a5016dd7cf87559a321dc90584d96d0557a7d890eca8"
SPRITE="Graphics/Characters/Followers/GLIMMORA.png"
BGM="Audio/BGM/SV 410 Battle! (Pokémon in Area Zero).ogg"
ME="Audio/BGM/SV 011 Victory! (Wild Pokémon).ogg"
CUES={SPRITE:"71eed1ef1a279fc757e87b2b9bd49193202cf785",
      BGM:"d42852c6f541703cb8a7de263ac8679d48fb7f86",ME:"95fb8a9fb3a6174f84ace8a4ed7b537b23a1ade7"}
NAME="Paldea: Glimmora Stellar da passagem [QA]"
APPROACH=(53,13)
ACTOR=(54,13)
ROAD_SWATCH=((34,21),(42,17),(51,13))

def primary_swatches(image):
    result=[]
    for x,y in ROAD_SWATCH:
        block=image.crop((x*32+8,y*32+8,x*32+24,y*32+24))
        p,n=Counter(block.getdata()).most_common(1)[0]
        require(n>=120,"Visually reviewed road swatch is no longer uniform")
        require(100<=p[0]<=169 and p[0]<p[1]<p[2] and p[2]-p[0]<70,
                "Visually reviewed swatch no longer appears to be the slate-painted path")
        result.append(p)
    return set(result)

def road_cells(image):
    colors=primary_swatches(image)
    def close(p):
        return any(sum(abs(a-b) for a,b in zip(p,c))<=8 for c in colors)
    return {(x,y) for y in range(11,31) for x in range(9,56)
            if all(close(image.getpixel((32*x+a,32*y+b))) for a,b in
                   ((16,10),(11,16),(16,16),(21,16),(16,22))) and
                   sum(close(image.getpixel((32*x+a,32*y+b))) for a in range(4,30,4) for b in range(4,30,4))>=37}

E10="cavernas/e10-camara-de-terapagos/mapa.png"
E10_SHA="0ab72fc679b8ae1f8a1eea1b0e13b668effc18f51205c2c33f5c9d7638ce0f49"
E10_START=(34,5)
E10_GEM=(35,29) # near edge of the visible gem; its drawn tip starts in this cell
E10_STAND=(35,28) # last full dry terrace tile before the gem sprite
E10_LABEL="Paldea: camara de Terapagos [QA]"

def chamber_base(archive,tiles,dimensions):
    """Sign the local visible chamber corridor. It does not create an entrance from E09."""
    manifest=json.loads((archive/"index.json").read_text(encoding="utf8"))["maps"]
    index={m["index"]:m for m in manifest if "index" in m}
    sheets=[next(f for f in index[f"E{i:02}"]["files"] if f["file"].endswith("mapa.png"))
            for i in range(5,11)]
    offset=sum(x["tiles"][0]+6 for x in sheets[:-1])
    require(offset==378 and sheets[-1]["file"]==E10 and sheets[-1]["sha256"]==E10_SHA,
            "Approved chamber offset changed")
    art_raw=(archive/E10).read_bytes()
    require(digest(art_raw)==E10_SHA,"Unrecognized final chamber art")
    art=Image.open(BytesIO(art_raw)).convert("RGB")
    w,h=dimensions
    local={(j%w-offset,j//w) for j,v in enumerate(tiles[:w*h]) if v==385 and offset<=j%w<offset+art.width//32}
    require((28,27) in local,"Expected previous native final chamber anchor")
    colors=[]
    for x,y in [(34,7),(34,12),(35,20),(35,24)]:
        im=art.crop((x*32+8,y*32+8,x*32+24,y*32+24))
        p,n=Counter(im.getdata()).most_common(1)[0]
        require(n>=145 and 120<=p[0]<p[1]<p[2]<=210,"The known chamber corridor swatch changed")
        colors.append(p)
    def good(p):
        return any(sum(abs(a-b) for a,b in zip(p,q))<=10 for q in colors)
    def dry(x,y):
        return all(good(art.getpixel((x*32+a,y*32+b))) for a,b in
                   ((10,10),(16,10),(22,10),(10,16),(16,16),(22,16),(10,22),(16,22),(22,22)))
    confirmed={(x,y) for x in range(31,39) for y in range(5,30) if dry(x,y)}
    routeproof=route(confirmed|local,E10_START,E10_STAND)
    print("E10 chamber signed probe",offset,(28,27) in local,E10_START in confirmed,
          E10_STAND in confirmed,E10_STAND in local,len(confirmed),sorted(set(colors)))
    require(routeproof and 24<=len(routeproof)<=35 and E10_GEM not in {E10_START,E10_STAND},
            "No continuous visually safe way from the chamber mouth to the gem; do not mount")
    suffix={(x+offset,y) for x,y in routeproof if (x,y) not in local}
    require(all(tiles[x+y*w]==384 for x,y in suffix),"Unexpected E10 geometry outside the corridor")
    for x,y in suffix: tiles[x+y*w]=385
    return suffix,offset,routeproof

def run(entry,archive,donor,out):
    require(not out.exists(),"Output must be fresh")
    with pinned_zip(entry,ENTRY_SHA) as z:
        previous=member(z,DEPTHS)
        receipt=json.loads(member(z,"indigo-zero-entry-receipt.json"))
    require(digest(previous)==receipt["files"][DEPTHS] and receipt["blocked_after_archive"],
            "Expected exact isolated entry preimage")
    from hashlib import sha1
    assets={}
    for f,wanted in CUES.items():
        b=(donor/f).read_bytes()
        require(sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==wanted and
                (b.startswith(b"\x89PNG\r\n\x1a\n") if f==SPRITE else b.startswith(b"OggS")),
                "Unrecognized Scarlet/Violet donor resource "+f)
        assets[f]=digest(b)

    origin=tuple(receipt["underdepths_apron"])
    offset=origin[0]-10
    require(offset==75,"Expected true E06 sector at offset 75, not E05 or later areas")
    raw=(archive/ART).read_bytes()
    require(digest(raw)==ART_SHA,"Not the exact approved E06 art")
    image=Image.open(BytesIO(raw)).convert("RGB")
    mapdata,shape,tiles=read_cells(previous)
    old,_,old_tiles=read_cells(previous)
    w,h=shape
    before={(i%w,i//w) for i,t in enumerate(tiles[:w*h]) if t==385}
    e06={(x-offset,y) for x,y in before if offset<=x<offset+image.width//32}
    road=road_cells(image)
    print("GLIMMORA approved road probe",len(road),sorted(primary_swatches(image)),APPROACH in road,ACTOR in road)
    require({APPROACH,ACTOR}<=road,"An encounter point is off the original signed road")
    apron=floor_candidates(image)
    # This single transitional tile is already independently signed by the ingress fixture.
    join=(11,30)
    require(join in apron and (12,30) in road,"No approved shared join from the left archive apron")
    proof=route(e06|road|{join},(10,30),APPROACH)
    print("E06 BFS reach",len(proof) if proof else 0,
          "start road edges",sorted(v for v in road if v[0]<=23),
          "first floor arrivals",sorted(v for v in e06 if v[1]>=25),flush=True)
    glim_verified=bool(proof and 38<=len(proof)<=105)
    if not glim_verified:
        reachable=sorted((p for p in road if route(e06|road|{join},(10,30),p)),reverse=True)
        print("INDIGO_E06_GLIMMORA_SEALED; furthest signed dry points:",reachable[:5],flush=True)
    additions={(x+offset,y) for x,y in set(proof+[ACTOR])-e06} if glim_verified else set()
    require(all(tiles[x+y*w]==384 for x,y in additions),"Unexpected prior collision classifier")
    for x,y in additions: tiles[x+y*w]=385
    deep_added,deep_x,deep_path=chamber_base(archive,tiles,shape)
    require(additions.isdisjoint(deep_added),"Archive and final chamber collision edits overlapped")
    mapdata.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(tiles))+struct.pack(f"<{len(tiles)}H",*tiles))
    events=mapdata.attrs["@events"]
    require(len(events)==1 and len(set(events))==1,"Expected the sole E06 return elevator event")
    eid=max(events)+1
    px,py=(ACTOR[0]+offset,ACTOR[1])
    stand=(APPROACH[0]+offset,APPROACH[1])
    page=event_page(sprite="Followers/GLIMMORA",script="PaldeaIndigoCrystalBattles.event(@event_id,get_character(0),:glimmora)")
    page.attrs["@graphic"].attrs["@direction"]=4
    if glim_verified:
        events[eid]=ruby("RPG::Event",id=eid,name=NAME.encode(),x=px,y=py,pages=[page])
    cid=eid+int(glim_verified)
    cx,cy=E10_GEM[0]+deep_x,E10_GEM[1]
    chamber_stand=(E10_STAND[0]+deep_x,E10_STAND[1])
    fight=event_page(script="PaldeaIndigoChamberEvent.use(@event_id,get_character(0))")
    fight.attrs["@graphic"].attrs["@direction"]=8
    events[cid]=ruby("RPG::Event",id=cid,name=E10_LABEL.encode(),x=cx,y=cy,pages=[fight])
    patched=serialize(mapdata,EVENT_CLASSES)
    check,new_shape,check_tiles=read_cells(patched)
    require(new_shape==shape and check_tiles==tiles and set(check.attrs["@events"])-set(old.attrs["@events"])==({eid,cid} if glim_verified else {cid}) and
            all(check.attrs["@events"][k]==v for k,v in old.attrs["@events"].items()) and
            {i for i,(x,y) in enumerate(zip(old_tiles,check_tiles)) if x!=y}=={x+y*w for x,y in additions|deep_added},
            "Changed unrelated terrain or event data")
    runtime=Path(__file__).with_name("paldea_indigo_crystal_battles.rb").read_text(encoding="utf8")
    if glim_verified:
        runtime+="\nPaldeaIndigoUnderdepths.install_bindings!({glimmora: "+json.dumps([8057,stand,NAME])+"})\n"
        runtime+=("BLUE_PALDEA_BB_CRYSTAL_MEDIA={glimmora:{battle:"+json.dumps(Path(BGM).stem)+
                  ",victory:"+json.dumps(Path(ME).stem)+"}.freeze}.freeze\n")
    for scene in ("kieran","stellar","capture"):
        runtime+="PaldeaIndigoUnderdepths.install_bindings!({"+scene+": "+json.dumps([8057,chamber_stand,E10_LABEL])+"})\n"
    runtime+=Path(__file__).with_name("paldea_indigo_chamber_event.rb").read_text(encoding="utf8")
    out.mkdir()
    files={DEPTHS:patched,"paldea-indigo-glimmora-runtime.rb":runtime.encode()}
    for rel,b in files.items():
        p=out/rel
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(b)
    (out/"indigo-glimmora-receipt.json").write_text(json.dumps({
      "qa_only":True,"native_gameplay":False,"before_map_sha256":digest(previous),
      "patched_files":{r:digest(b) for r,b in files.items()},
      "authentic_existing_engine_resources":assets,"closed_beyond_first_boss":True,
      "approved_walk_length":len(proof or []),"glimmora_scene_mounted":glim_verified,"added_collision_cells":sorted(additions),
      "isolated_final_chamber":{"art_sha256":E10_SHA,"path":[(x+deep_x,y) for x,y in deep_path],
        "added_collision_cells":sorted(deep_added),"event":[cid,cx,cy],"stance":chamber_stand,
        "physically_connected_to_e09":False,"exact_final_media_present":False},
      "stand":stand if glim_verified else None,"event":[eid,px,py] if glim_verified else None,"tile_map":8057},indent=2)+"\n",encoding="utf8")
    if glim_verified:
        print("INDIGO_E06_GUARDED_GLIMMORA_STAGE_OK",len(proof),len(additions),stand,(px,py))
    print("INDIGO_E10_CHAMBER_BINDINGS_SEALED_OK",len(deep_path),len(deep_added),chamber_stand,(cx,cy))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("entry","archive","donor","out"): p.add_argument(n,type=Path)
    a=p.parse_args()
    run(a.entry,a.archive,a.donor,a.out)
