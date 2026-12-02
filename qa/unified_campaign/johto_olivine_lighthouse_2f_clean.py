"""Staged clean-room Lighthouse first/second-floor reciprocal stair test."""
from copy import deepcopy
import json,re,struct,subprocess,sys
from qa.unified_campaign import johto_olivine_lighthouse_1f_clean as first
from server.ruby_marshal import RubyData,loads,text

a,gold,REQUIRE=first.a,first.gold,first.REQUIRE
SPEC=first.SPEC
SOURCE_ROW=None
CONNECTION_COUNT=0
DIMS=(17,17)
ROOM2="Olivine Lighthouse 2F Clean-Room QA"
DOWN,ARRIVE=(5,3),(5,4)
UPPER=((13,5),(13,6))
STANDS=((12,5),(12,6))
OPEN=1092  # Stock Inside tile(88,4), passable landing marker.
LEGS=[1,11,8,8,1,10,19]
RUBY="qa/unified_campaign/JohtoOlivineLighthouse2FCleanCheck.rb"
HARNESS="Data/blue-johto-olivine-lighthouse-2f-clean.rb"
MODULE="JohtoOlivineLighthouse2FCleanCheck"
SCHEMA=57
STATUS="WINDOWS_REGIONAL_JOHTO_OLIVINE_LIGHTHOUSE_CLEAN_ROOM_1F_2F_RECIPROCAL_STAIRS_PASSED_NOT_RELEASE_APPROVED"
PHASES=("LIGHTHOUSE_2F_ORIGINAL_FACADE_ENTRY","LIGHTHOUSE_2F_1F_ELEVATOR_STAYS_CLOSED",
        "LIGHTHOUSE_2F_NATIVE_1F_UPSTAIR","LIGHTHOUSE_2F_NATIVE_CLOSED_3F_LANDMARKS",
        "LIGHTHOUSE_2F_NATIVE_2F_DOWNSTAIR_AND_PORCH")
PRIOR={"exact_v56_native_1f_no_actors":{"run":46819316454,"job":143248781987,
       "commit":"1866d98c020bcf44ffc5d4543c1be7b343d6efa0","marker":first.STATUS,
       "harness_git_blob":"368829f8c0dbc00d3eed0ca8173304b74fed2ac9"}}
SCOPE={"route34_started_on_previously_verified_apron":False,"native_prior_porch_start":True,
       "exterior_v56_bytes_unchanged":True,"only_first_floor_stair_tile_and_qa_event_added":first.STAIR,
       "new_2f_clean_room_not_original_geometry":True,
       "two_native_reciprocal_door_pairs_no_other_transfer":[[first.ENTRY,first.EXIT],[first.STAIR,DOWN]],
       "reference_hgss_topology_only":{
         "112_D27R0101.json":"380f6c22b55f61b350fc13d754e13bad3de6318b",
         "206_D27R0102.json":"49fcae8af2473b2583ac3beb704c4c6304382c04"},
       "reserved_closed_1f_elevator":first.LIFT,"reserved_closed_2f_3f":UPPER,
       "no_actors_trainer_battles_items_or_story_flag":True}

def room_data(tile,flags):
    w,h=DIMS
    data=[0]*(3*w*h)
    def put(x,y,z,number):
        REQUIRE(0<=x<w and 0<=y<h and 0<=number<len(flags),"Tile fora da 2F proposta.")
        data[x+w*(y+h*z)]=number
    for y in range(h):
        for x in range(w):
            border=x in (0,w-1) or y in (0,h-1)
            shade=tile(194,3) if y in (0,h-1) and 0<x<w-1 else tile(194,0)
            put(x,y,0,shade if border else tile(88,(x+y)%2))
            if y==1 and 0<x<w-1: put(x,y,1,tile(195,3))
    for x,y,row,col in ((5,2,238,1),(6,2,238,2),(6,3,239,2),
                       (13,5,238,1),(14,5,238,2),(13,6,239,1),(14,6,239,2),
                       (4,10,257,0),(5,10,257,1),(6,10,257,2),
                       (11,13,267,0),(3,13,267,0)):
        put(x,y,2,tile(row,col))
    put(*DOWN,0,OPEN)
    return struct.pack("<5I",3,w,h,3,len(data))+struct.pack(f"<{len(data)}H",*data)

def mount(game,stage,rows,serialize):
    data,before,prior,widths=first.mount(game,stage,rows,serialize)
    old_info=loads(a.o.read(game,a.o.INFOS))
    meta=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    ids=a.select_pair(a.o.native_claims(game,old_info),{row["destination_id"] for row in meta["maps"]},count=3)
    REQUIRE(ids[:2]==prior,"Mapas anteriores mudaram de ID.")
    c,l,u=ids
    outer,lower,upper=(f"Data/Map{i:03d}.rxdata" for i in ids)
    outer_bytes=data[outer]
    old_lower=loads(data[lower]); one=deepcopy(old_lower); two=deepcopy(old_lower)
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import table_values,tile
    finally:
        sys.path.pop(0)
    tiles=loads(data[a.o.TILES]); tid=old_lower.attrs["@tileset_id"]
    REQUIRE(tid==26 and text(tiles[tid].attrs["@tileset_name"])=="Inside","Tileset Inside da 1F mudou.")
    _,flags=table_values(tiles[tid].attrs["@passages"].data,dimension=1)
    REQUIRE(OPEN==tile(88,4) and flags[OPEN]&15==0,"Piso de escada não é o tile stock fixado.")
    two.attrs.update({"@width":DIMS[0],"@height":DIMS[1],"@events":{},
        "@data":RubyData("Table",room_data(tile,flags))})
    g=a.g; old_grid=g.Ground(two,tiles)
    REQUIRE(old_grid.shape==DIMS,"2F não está montada de forma isolada.")
    base=loads(data[lower]); base.attrs["@events"]={}
    old_l=g.Ground(base,tiles)
    old_raw=one.attrs["@data"].data
    off=20+2*(first.STAIR[0]+old_l.width*(first.STAIR[1]+2*old_l.height))
    REQUIRE(struct.unpack_from("<H",old_raw,off)==(tile(239,1),) and not g.allows(old_l,first.STAIR,0),
            "Escada fechada da 1F não corresponde à prova anterior.")
    opened=bytearray(old_raw);struct.pack_into("<H",opened,off,OPEN)
    one.attrs["@data"]=RubyData("Table",bytes(opened))
    candidate=deepcopy(one);candidate.attrs["@events"]={}
    new_l=g.Ground(candidate,tiles)
    REQUIRE([i for i,(v,w) in enumerate(zip(old_l.cells,new_l.cells,strict=True)) if v!=w]==[(off-20)//2] and
      g.allows(new_l,first.STAIR,8) and not g.allows(new_l,first.LIFT,0) and
      [g.walk(new_l,p,blocked).get(q) for p,q,blocked in
       ((first.LAND,first.LIFT_NEAR,(first.EXIT,first.STAIR)),
        (first.LIFT_NEAR,first.STAIR,(first.EXIT,)),(first.STAIR_NEAR,first.EXIT,(first.STAIR,))) ]==[11,8,19],
        "Só o ponto de escada podia abrir e o elevador deve continuar sólido.")
    REQUIRE([g.walk(old_grid,p,blocked).get(q) for p,q,blocked in
       ((ARRIVE,STANDS[0],(DOWN,)),(STANDS[0],STANDS[1],(DOWN,)),(STANDS[1],DOWN,()))]==[8,1,10] and
      all(not g.allows(old_grid,p,0) for p in UPPER) and
      all(g.allows(old_grid,p,0) for p in ((1,8),(15,13))) and
      g.tile_stack(old_grid,UPPER[0])[0]==tile(238,1) and g.tile_stack(old_grid,UPPER[1])[0]==tile(239,1),
        "A 2F não montou os corredores, dois limites e posições sem atores.")
    def event(id,label,coord,target,land):
        return ruby("RPG::Event",id=id,name=label,x=coord[0],y=coord[1],pages=[page(warp=(target,*land),touch=True)])
    one.attrs["@events"][2]=event(2,b"JH_LIGHTHOUSE_QA_TO_2F",first.STAIR,u,ARRIVE)
    two.attrs["@events"][1]=event(1,b"JH_LIGHTHOUSE_QA_TO_1F",DOWN,l,first.STAIR_NEAR)
    REQUIRE(a.o.read(game,upper,optional=True) is None and data[outer]==outer_bytes and
      all(one.attrs[k]==v for k,v in old_lower.attrs.items() if k not in ("@events","@data")) and
      one.attrs["@events"][1]==old_lower.attrs["@events"][1] and two.attrs["@encounter_list"]==[],
      "Exterior, porta anterior ou mapa stock seria alterado.")
    before[upper]=None
    for rel,m in ((lower,one),(upper,two)):
        data[rel]=marshal(m,classes)
        REQUIRE(loads(data[rel])==m,"Mapas efêmeros não serializaram.")
    info=loads(data[a.o.INFOS]); idx=deepcopy(info[l])
    REQUIRE(set(info)-set(old_info)=={c,l},"Índice inicial não está isolado.")
    idx.attrs.update({"@name":ROOM2.encode(),"@parent_id":l}); info[u]=idx
    data[a.o.INFOS]=serialize(info)
    REQUIRE(loads(data[a.o.INFOS])==info,"Índice da 2F não serializou.")
    return data,before,ids,widths

def additional_files(game):
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{first.RUBY}")==
        PRIOR["exact_v56_native_1f_no_actors"]["harness_git_blob"],"A prova nativa anterior da 1F mudou.")
    return first.additional_files(game)

def regional_pbs(ids):
    c,l,u=ids
    data=first.regional_pbs((c,l))
    data[a.LOCAL_PBS_METADATA]+=f"[{u:03d}]\nName = {ROOM2}\nOutdoor = false\n".encode()
    return data

def preserve_tables(old,new,om,nm,ids):
    c,l,u=ids
    REQUIRE(isinstance(old,list) and new==old and not any({p[0],p[3]}&set(ids) for p in old) and
       set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
       [(text(nm[i].attrs["@real_name"]),nm[i].attrs["@outdoor_map"]) for i in ids]==
        [(SPEC[0][2],True),(first.ROOM,False),(ROOM2,False)],"Falha ao preservar as tabelas stock.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_OLIVINE_LIGHTHOUSE_2F_CONFIG_V1\n{token}\n{','.join(map(str,ids))}\n".encode()

def proof(raw,token,ids):
    c,l,u=ids
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==12 and ls[:2]==["JOHTO_OLIVINE_LIGHTHOUSE_2F_RESULT_V1",token] and
      all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    marks=[l,*first.LIFT_NEAR,8,*first.LIFT,0,u,*STANDS[0],6,*UPPER[0],0,u,*STANDS[1],6,*UPPER[1],0]
    expect=[[c,*first.PORCH],LEGS,[c,*first.ENTRY,l,*first.LAND],
       [l,*first.STAIR,u,*ARRIVE],[u,*DOWN,l,*first.STAIR_NEAR],[l,*first.EXIT,c,*first.PORCH],
       marks,[c,*first.PORCH],[775,440,441,775,440,441],[61,58,3,0,0]]
    REQUIRE([list(map(int,x.split(","))) for x in ls[2:]]==expect,"Escada, portais ou barreiras não comprovados.")
    return {"native_roundtrip_doors":4,"native_reciprocal_1f_2f_gateways":2,
      "both_floors_clean_room_not_original":True,"native_still_closed_elevator_and_two_3f":3,
      "native_walk_steps":58,"native_callbacks":61,"synthetic_autosaves":0,"no_story_actor_or_item":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto escada superior do Farol não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
