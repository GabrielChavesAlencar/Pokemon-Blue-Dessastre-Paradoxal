"""Scope-limited clean-room Olivine Lighthouse 1F with stock Inside tiles."""
from copy import deepcopy
import json,re,struct,subprocess,sys
from qa.unified_campaign import johto_olivine_lighthouse_stair as stair
from server.ruby_marshal import RubyData,RubyObject,loads,text

a,gold,REQUIRE=stair.a,stair.gold,stair.REQUIRE
SPEC=stair.SPEC
ENTRY,PORCH=stair.DOOR,stair.PORCH
DIMS=(17,19)
LAND,EXIT=(8,16),(8,17)
STAIR,STAIR_NEAR=(2,3),(2,4)
LIFT,LIFT_NEAR=(8,4),(8,5)
LEGS=[1,18,7,12]
RUBY="qa/unified_campaign/JohtoOlivineLighthouse1FCleanCheck.rb"
HARNESS="Data/blue-johto-olivine-lighthouse-1f-clean.rb"
MODULE="JohtoOlivineLighthouse1FCleanCheck"
SCHEMA=56
STATUS="WINDOWS_REGIONAL_JOHTO_OLIVINE_LIGHTHOUSE_CLEAN_ROOM_1F_DOORS_AND_CLOSED_UPPER_PASSAGES_PASSED_NOT_RELEASE_APPROVED"
CONNECTION_COUNT=0
SOURCE_ROW=None
ROOM="Olivine Lighthouse 1F Clean-Room QA"
PHASES=("LIGHTHOUSE_1F_ORIGINAL_FACADE","LIGHTHOUSE_1F_NATIVE_CLEAN_ROOM_ENTRY",
        "LIGHTHOUSE_1F_NATIVE_CLOSED_UPPER_ACCESS","LIGHTHOUSE_1F_NATIVE_RETURN_TO_PORCH")
STOCK="Graphics/Tilesets/Inside.png"
STOCK_BLOB="a100dfb30a821539cb4d9b7c78aa7ff96044c327"
PRIOR={"native_exterior_trial_not_replayed":{"run":46814877895,"job":143240071463,"attempt":2,
       "commit":"5f723bb82660975b86df8aae30e93a36b39f198b","marker":stair.STATUS,
       "harness_git_blob":"6a4916c0b85698ba4a8c6562bf0f43171b01a4af"}}
SCOPE={"route34_started_on_previously_verified_apron":False,
 "starts_on_proven_olivine_porch_not_full_walk":True,"existing_v55_two_tile_candidate_retained":True,
 "original_threshold_at_exterior_qa_overlay_door_not_authored_event":ENTRY,
 "completely_new_clean_room_1f_layout_aligned_by_source_anchors_only":True,
 "reference_hgss_geometry_not_copied":True,"source_references":{
   "074_T26.json":"cd01a12eaa7fb6824db129e47dfb313bb15e8d5b",
   "112_D27R0101.json":"380f6c22b55f61b350fc13d754e13bad3de6318b"},
 "known_source_positions":{"exit":EXIT,"closed_stair":STAIR,"closed_lift":LIFT},
 "uses_stock_inside_blob":STOCK_BLOB,"no_original_map_import_or_actors":True,
 "two_physical_doors_and_two_solid_controls":True,"no_2f_elevator_story_flows_or_jasmine":True}

def room_data(tile,flags):
    w,h=DIMS
    data=[0]*(3*w*h)
    def put(x,y,z,number):
        REQUIRE(0<=x<w and 0<=y<h and 0<=number<len(flags),"Tile fora da 1F proposta.")
        data[x+w*(y+h*z)]=number
    solid=tile(190,0)
    for y in range(h):
        for x in range(w):
            border=x in (0,w-1) or y in (0,h-1)
            wall=tile(190,3) if y in (0,h-1) and 0<x<w-1 else solid
            put(x,y,0,wall if border else tile(88,(x+y)%2))
            if y==1 and 0<x<w-1: put(x,y,1,tile(191,3))
    for dy in range(3):
        for dx in range(3): put(7+dx,15+dy,0,tile(84+dy,3+dx))
    # Newly composed left wooden staircase near the outer wall, and separate
    # central service alcove with a closed stock metal door. Not DS geometry.
    for x,y,row,col in ((2,2,238,1),(3,2,238,2),(2,3,239,1),(3,3,239,2),
                       (7,3,194,3),(8,3,200,1),(9,3,194,3),(8,4,201,1),
                       (12,8,257,0),(13,8,257,1),(14,8,257,2),
                       (13,11,267,0),(3,12,267,0)):
        put(x,y,2,tile(row,col))
    return struct.pack("<5I",3,w,h,3,len(data))+struct.pack(f"<{len(data)}H",*data)

def mount(game,stage,rows,serialize):
    data,before,only,widths=stair.mount(game,stage,rows,serialize)
    old_info=loads(a.o.read(game,a.o.INFOS))
    meta=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    REQUIRE(not any("LIGHTHOUSE" in x["symbol"] for x in meta["maps"]),"Novo doador original requer reauditoria.")
    ids=a.select_pair(a.o.native_claims(game,old_info),{row["destination_id"] for row in meta["maps"]})
    REQUIRE(ids[:1]==only,"ID de Olivine mudou antes da cópia.")
    c,r=ids
    outer,inner=(f"Data/Map{i:03d}.rxdata" for i in ids)
    exterior=loads(data[outer]); preserved={k:v for k,v in exterior.attrs.items() if k!="@events"}
    room=deepcopy(exterior)
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import table_values,tile
    finally:
        sys.path.pop(0)
    tiles=loads(data[a.o.TILES]); tid=26
    REQUIRE(text(tiles[tid].attrs["@tileset_name"])=="Inside","Tileset Inside nativo mudou.")
    _,flags=table_values(tiles[tid].attrs["@passages"].data,dimension=1)
    room.attrs.update({"@width":DIMS[0],"@height":DIMS[1],"@tileset_id":tid,"@events":{},
        "@encounter_list":[],"@autoplay_bgm":False,"@autoplay_bgs":False,
        "@data":RubyData("Table",room_data(tile,flags))})
    for key in ("@bgm","@bgs"):
        if isinstance(room.attrs.get(key),RubyObject): room.attrs[key].attrs["@name"]=b""
    g=a.g; floor=g.Ground(room,tiles); out=g.Ground(exterior,tiles)
    REQUIRE(g.walk(out,PORCH).get(ENTRY)==1 and
        [g.walk(floor,p,(EXIT,) if q!=EXIT else ()).get(q) for p,q in
            ((LAND,STAIR_NEAR),(STAIR_NEAR,LIFT_NEAR),(LIFT_NEAR,EXIT))]==LEGS[1:] and
        all(g.dry(floor,p) and not g.allows(floor,p,0) for p in (STAIR,LIFT)) and
        g.tile_stack(floor,STAIR)[0]==tile(239,1) and g.tile_stack(floor,LIFT)[0]==tile(201,1),
        "Sala de QA não respeita referências e duas barreiras sólidas.")
    def event(label,xy,p):
        return ruby("RPG::Event",id=1,name=label,x=xy[0],y=xy[1],pages=[p])
    enter=page(warp=(r,*LAND),touch=True)
    enter.attrs["@list"][0].attrs["@parameters"][4]=8
    exterior.attrs["@events"][1]=event(b"JH_LIGHTHOUSE_1F_QA_ENTRY",ENTRY,enter)
    room.attrs["@events"][1]=event(b"JH_LIGHTHOUSE_1F_QA_EXIT",EXIT,page(warp=(c,*PORCH),touch=True))
    REQUIRE({k:v for k,v in exterior.attrs.items() if k!="@events"}==preserved and
            a.o.read(game,inner,optional=True) is None,"O exterior ou um mapa stock seria sobrescrito.")
    before[inner]=None
    for rel,m in ((outer,exterior),(inner,room)):
        data[rel]=marshal(m,classes)
        REQUIRE(loads(data[rel])==m,"Mapas de QA não serializaram.")
    info=loads(data[a.o.INFOS]); idx=deepcopy(info[c])
    REQUIRE(set(info)-set(old_info)=={c},"Índice de Olivine não está isolado.")
    idx.attrs.update({"@name":ROOM.encode(),"@parent_id":c})
    info[r]=idx
    data[a.o.INFOS]=serialize(info)
    REQUIRE(loads(data[a.o.INFOS])==info,"Índice da 1F inválido.")
    system=loads(data[a.o.SYSTEM])
    system.attrs.update({"@start_x":PORCH[0],"@start_y":PORCH[1]})
    data[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(data[a.o.SYSTEM])==system,"System efêmero inválido.")
    return data,before,ids,widths

def additional_files(game):
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{stair.RUBY}")==
            PRIOR["native_exterior_trial_not_replayed"]["harness_git_blob"],
            "Teste anterior da escada está fora da revisão.")
    REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{STOCK}")==STOCK_BLOB and
            a.ci.run_git(game,"hash-object","--no-filters",STOCK)==STOCK_BLOB and
            a.o.read(game,STOCK,limit=900000).startswith(b"\x89PNG\r\n\x1a\n"),"Arte nativa Inside mudou.")
    return stair.additional_files(game)

def regional_pbs(ids):
    c,r=ids
    return {a.LOCAL_PBS_METADATA:f"[{c:03d}]\nName = {SPEC[0][2]}\nOutdoor = true\n[{r:03d}]\nName = {ROOM}\nOutdoor = false\n".encode()}

def preserve_tables(old,new,om,nm,ids):
    REQUIRE(isinstance(old,list) and new==old and not any({p[0],p[3]}&set(ids) for p in old) and
      set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
      [(text(nm[i].attrs["@real_name"]),nm[i].attrs["@outdoor_map"]) for i in ids]==[(SPEC[0][2],True),(ROOM,False)],
      "Exterior/1F alteraria as tabelas stock.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_OLIVINE_LIGHTHOUSE_1F_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    c,r=ids
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==10 and ls[:2]==["JOHTO_OLIVINE_LIGHTHOUSE_1F_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",q) for q in ls[2:]),"Wire inválido.")
    marks=[r,*STAIR_NEAR,8,*STAIR,0,r,*LIFT_NEAR,8,*LIFT,0]
    expect=[[c,*PORCH],LEGS,[c,*ENTRY,r,*LAND],marks,[r,*EXIT,c,*PORCH],
       [c,*PORCH],[775,440,441,775,440,441],[40,38,2,0,0]]
    REQUIRE([list(map(int,x.split(","))) for x in ls[2:]]==expect,"Sala, portas ou barreiras não comprovadas.")
    return {"clean_room_1f_not_original_geometry":True,"native_roundtrip_doors":2,
       "native_closed_2f_stair_and_lift_attempts":2,"native_walk_steps":38,"native_callbacks":40,
       "original_exterior_candidate_preserved":True,"native_autosaves":0,"no_story_or_actor_events":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto 1F do Farol não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
