"""Reserve the four compiled Mine-corridor rooms beside the signed 18-map world.

This retains the existing city and archived story pages byte for byte unless
the one prior fenced west gate is merged. It never registers a live runtime.
"""
from hashlib import sha1,sha256
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import galar_postwick_pilot as native
import galar_g03_route3_combined_stage as route
import galar_g02_sonia_native_pages as ev
from galar_g02_south_delta import audit_stock,load_checked
from galar_g03_first_mine_pages import MAPS,PAIR,ACTORS
from galar_g03_first_mine_compose import RESERVATIONS
from galar_g02_six_map_bundle import check_cell

ROOT=Path(__file__).resolve().parents[2]
ROLES=("r03","mine","r04","turffield")
CITY="Data/Map7002.rxdata"
INDEX="Data/MapInfos.rxdata"
TILES="Data/Tilesets.rxdata"
WEST=7360
ALIASES={
 "Graphics/Characters/BlueGalarBedeQA.png":("Graphics/Characters/trainer_PSYCHIC_M.png","874864bdb6e13dea37b97b2b788fc1f57d37822d"),
 "Graphics/Trainers/BLUE_GALAR_MINE_BEDE.png":("Graphics/Trainers/PSYCHIC_M.png","b86d5d24dbef6a9a3876dfe046baf8227925eda4"),
 "Graphics/Items/BLUE_GALAR_ESCAPE_ROPE.png":("Graphics/Items/ESCAPEROPE.png","f483d449e7c011c295559ba15e3d6b10980ef67b")
}
PORTRAITS=("LASS","SCHOOLGIRL","SCHOOLBOY","POSTMAN")
def sha(a):return sha256(a).hexdigest()
def enc(a):return(json.dumps(a,sort_keys=True,ensure_ascii=False,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def native_map(raw):return native.loads(raw)
def stage(world,stock,base,faces,inside,seed,pins,bede,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==tmp and not p.is_symlink() for p in
       (world,bede,out)) and not out.exists(),"new hosted data only")
    wr=(world/"receipt.json").read_bytes(); w=json.loads(wr)
    ck(w["candidate_maps"]==18 and w["rekeyed_motostoke"] and not any(w[k] for k in
       ("native","installer","mounted","launcher_linked","motostoke_source_armed")),"wrong 18-map base")
    br=json.loads((bede/"receipt.json").read_bytes())
    ck(br["world"]==sha(wr) and br["role"]=="first_mine_bede" and not any(br[k] for k in ("native","installer","mounted")),
       "Bede compilation is for a different candidate")
    wfiles=w["files"]
    def read(key):return load_checked(world,key,wfiles[key])
    preindex=native.loads(read(INDEX)); roles=native.loads(read(TILES))
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    assigned={MAPS[r] for r in ROLES}
    ck(len(assigned)==4 and not assigned&set(preindex) and all(f"Data/Map{i}.rxdata" not in wfiles for i in assigned) and
       all((reg[RESERVATIONS[k]]["owner"],reg[RESERVATIONS[k]]["state"],reg[RESERVATIONS[k]]["id"])==
         ("galar","reserved",MAPS[k]) for k in ROLES),"corridor map ID already has an owner")
    stock_proof=audit_stock(stock,json.loads(read("Runtime/rail-stock-audit.json")),watch=assigned)
    ck(stock_proof["southern_ids_absent_in_stock"]==sorted(assigned),"conflicting original MapID")
    graph=native.loads(read("Data/map_connections.dat"))
    ck(not any({e[0],e[3]}&assigned for e in graph),"existing connection into the reserved set")
    out.mkdir()
    scratch=out/"corridor"
    bodies,inputs,compiled=route.stage(base,faces,inside,seed,pins,scratch)
    raw=read(CITY)
    city=native_map(raw)
    archived=native_map(bodies["city"]).attrs["@events"]
    expected_city={7336,7344,7345,7346,7347,7348,7350,7352}
    ck(set(city.attrs["@events"])==expected_city and set(archived)=={WEST},"wrong city ownership")
    _,tag,cap,stand,direction,_=PAIR["motostoke_to_r03"]
    ck(tag==WEST,"wrong Fenced west ID")
    check_cell(raw,roles[city.attrs["@tileset_id"]],cap,stand,direction)
    newcity=ev.mount_only_pages(raw,{WEST:archived[WEST]})
    nc=native_map(newcity)
    ck(set(nc.attrs["@events"])==expected_city|{WEST} and all(nc.attrs["@events"][id]==row for id,row in
      city.attrs["@events"].items()) and {k:v for k,v in city.attrs.items() if k!="@events"}==
      {k:v for k,v in nc.attrs.items() if k!="@events"},"G03 overwrote a Motostoke story page")
    compiled_bytes={CITY:newcity}
    row_pins={"city":sha(newcity)}
    for key in ROLES:
        obj=native_map(bodies[key])
        tile=inputs[key]
        name=tile.attrs["@tileset_name"].decode()
        atlas=scratch/("QA_Galar03_r03.png" if key=="r03" else f"post-ceremony/{key}-atlas.png")
        ck(obj.attrs["@tileset_id"]==tile.attrs["@id"]==1 and name=="QA_Galar03_"+key and atlas.is_file() and
          not atlas.is_symlink() and not any(v and v.attrs["@tileset_name"]==name.encode() for v in roles),
          "wrong corridor role or image")
        number=len(roles);roles.append(tile)
        obj.attrs["@tileset_id"]=tile.attrs["@id"]=number
        mid=MAPS[key]
        title={"r03":"Route 3","mine":"Galar Mine","r04":"Route 4","turffield":"Turffield"}[key]
        preindex[mid]=native.obj("RPG::MapInfo",name=title.encode(),parent_id=7002,
          order=max(x.attrs["@order"] for x in preindex.values())+1,expanded=False,scroll_x=0,scroll_y=0)
        rel=f"Data/Map{mid}.rxdata"
        compiled_bytes[rel]=native.serialize(obj,extra_classes=ev.RULES)
        row_pins[key]=sha(compiled_bytes[rel])
        compiled_bytes["Graphics/Tilesets/"+name+".png"]=atlas.read_bytes()
    field_set={"trainer_"+name+".png":slug for name,slug in route.STOCK.items()}
    for fi,(pin,_front) in field_set.items():
        rel="Graphics/Characters/"+fi
        raw=(base/rel).read_bytes()
        ck(sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==pin,"wrong approved optional trainer field sheet")
        if rel not in wfiles:compiled_bytes[rel]=raw
        else:ck(sha(raw)==wfiles[rel],"existing field graphic shares name with different bytes")
    for dest,(rel,source) in ALIASES.items():
        raw=(base/rel).read_bytes()
        ck(dest not in wfiles and sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==source,"wrong temporary alias asset")
        compiled_bytes[dest]=raw
    for typ in PORTRAITS:
        dest="Graphics/Trainers/BLUE_GALAR_R03_"+typ+".png"
        ck(dest not in wfiles,"optional trainer front asset overlaps previous Role")
        compiled_bytes[dest]=(scratch/dest).read_bytes()
    grass=json.loads((scratch/"route3-grass-receipt.json").read_bytes())
    ck(grass["map"]==7013 and not grass["stock_encounter_catalog_activated"] and
       [len(grass[k]) for k in ("mine","motostoke")]==[42,75],"wrong Route 3 grass bands")
    healer=(scratch/"BlueGalarRoute3HealerQA.png").read_bytes()
    compiled_bytes["Graphics/Characters/BlueGalarRoute3HealerQA.png"]=healer
    compiled_bytes[INDEX]=native.serialize(preindex)
    compiled_bytes[TILES]=native.serialize(roles)
    for filename,v in br["catalogs"].items():
        name="Data/"+filename
        ck(v["before"]==wfiles[name],"wrong preexisting trainer table")
        compiled_bytes[name]=load_checked(bede,filename,v["after"])
    allowed={}
    for key,(role,id,_,_,_,peer) in PAIR.items():
        other,_,_,dest,direction,_=PAIR[peer]
        facing={2:8,8:2,4:6,6:4}[direction]
        allowed[MAPS[role],id]=[0,MAPS[other],*dest,facing,0]
    found=set()
    for name in sorted(set(wfiles)|set(compiled_bytes)):
        s=name[8:-7]
        if not(name.startswith("Data/Map") and name.endswith(".rxdata") and s.isdigit()):continue
        mid=int(s)
        body=native_map(compiled_bytes[name] if name in compiled_bytes else read(name))
        for eid,event in body.attrs["@events"].items():
            for page in event.attrs["@pages"]:
                seq=page.attrs["@list"]
                for inst in seq:
                    p=inst.attrs["@parameters"]
                    if inst.attrs["@code"]!=201:continue
                    if mid not in assigned and (p[0]!=0 or p[1] not in assigned):continue
                    ck(p[0]==0 and allowed.get((mid,eid))==p and (mid,eid) not in found and
                       [v.attrs["@code"] for v in seq]==[111,201,0,412,0],
                       "unexpected unguarded Mine corridor transfer")
                    found.add((mid,eid))
    ck(found==set(allowed),"missing guarded reciprocal Mine seam")
    for name,rawbody in compiled_bytes.items():
        path=out/"delta"/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(rawbody)
    (out/"receipt.json").write_bytes(enc({"source":sha(wr),"candidate_maps":22,"stock_untouched":stock_proof,
      "new_ids":sorted(assigned),"approved_maps":row_pins,"guarded_actions":len(found),
      "opening_city_overlap_preserved":sorted(expected_city),
      "r03_confirmed":compiled["candidate"],"r03_optional_trainers":compiled["native_optional_trainers"],
      "temporary_bede_visual_alias":True,"r03_grass":compiled["exact_grass"],"r03_grass_roles":{k:grass[k] for k in ("mine","motostoke")},"new_mounted":False,
      "native":False,"installer":False,"assigned_in_production":False,
      "delta":{key:{"before":wfiles.get(key),"after":sha(body)} for key,body in compiled_bytes.items()}}))
    print("MAPID_GALAR_G03_MINE_CORRIDOR_WORLD_DELTA_OK maps=22 new_maps=4 guarded_doors=8 stock_preserved=true native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
