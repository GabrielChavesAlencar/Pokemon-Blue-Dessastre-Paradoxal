"""Clean-room 2F/3F reciprocal Lighthouse staircase constrained by original topology."""
from copy import deepcopy
import json,re,struct,subprocess,sys
from qa.unified_campaign import johto_olivine_lighthouse_2f_clean as prev
from server.ruby_marshal import RubyData,loads,text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC=prev.SPEC
CONNECTION_COUNT=0
SOURCE_ROW=None
DIMS=(17,21)
ROOM="Olivine Lighthouse 3F Clean-Room QA"
HOME=prev.ARRIVE
UP,SECOND=(13,6),(13,5)
BACK,LAND,RETURN=(13,7),(13,8),(12,6)
WEST,EAST,TERRACE=(6,7),(10,7),(8,18)
CONTROLS=((EAST,(10,8),8),(WEST,(6,8),8),(TERRACE,(8,17),2))
LEGS=[8,2,3,4,11,15,9]
RUBY="qa/unified_campaign/JohtoOlivineLighthouse3FCleanCheck.rb"
HARNESS="Data/blue-johto-olivine-lighthouse-3f-clean.rb"
MODULE="JohtoOlivineLighthouse3FCleanCheck"
SCHEMA=58
STATUS="WINDOWS_REGIONAL_JOHTO_OLIVINE_LIGHTHOUSE_CLEAN_ROOM_2F_3F_RECIPROCAL_STAIRS_PASSED_NOT_RELEASE_APPROVED"
PHASES=("LIGHTHOUSE_3F_PRIOR_2F_DRY_START","LIGHTHOUSE_3F_NATIVE_RECIPROCAL_STAIR_UP",
        "LIGHTHOUSE_3F_NATIVE_FUTURE_LANES_CLOSED","LIGHTHOUSE_3F_NATIVE_RECIPROCAL_STAIR_DOWN")
PRIOR={"physical_2f_landing_only":{"run":46820690259,"job":143258493269,"attempt":2,
       "commit":"8d2e5f66ae6792b2a0da695b16496f6de7ee5386","marker":prev.STATUS,
       "harness_git_blob":"77973da0883d24e510468b57d3f34b0cbefe4181"}}
SCOPE={"route34_started_on_previously_verified_apron":False,"spawn_on_previous_2f_landing":HOME,
       "v57_exterior_and_floor1_payload_byte_identical":True,"only_one_2f_tile_and_event_opened":UP,
       "no_duplicate_upstairs_lane":SECOND,"actual_3f_pair":BACK,"native_controls_for_sealed_4f_and_terrace":CONTROLS,
       "both_clean_room_geometry_not_original_import":True,
       "hgss_topology_references_only":{"206_D27R0102.json":"49fcae8af2473b2583ac3beb704c4c6304382c04",
                                      "208_D27R0104.json":"8b670eb56a5f2ff10022fb19a18a0ae3d9329d9f"},
       "no_3f_actors_or_items_installed":True,"no_floor_flags_elevator_4f_exterior_or_jasmine":True}

def room_data(tile,flags):
    w,h=DIMS
    data=[0]*(3*w*h)
    def put(x,y,z,n):
        REQUIRE(0<=x<w and 0<=y<h and 0<=n<len(flags),"Tile 3F fora do Inside.")
        data[x+w*(y+h*z)]=n
    for y in range(h):
        for x in range(w):
            border=x in (0,w-1) or y in (0,h-1)
            wall=tile(169,3) if y in (0,h-1) and 0<x<w-1 else tile(169,0)
            put(x,y,0,wall if border else tile(88,(x+y)%2))
            if y==1 and 0<x<w-1: put(x,y,1,tile(170,3))
    for x in (6,10):
        for dx in (0,1):
            put(x+dx,6,2,tile(238,1+dx))
            put(x+dx,7,2,tile(239,1+dx))
    # Existing stock closed door marks only the unimplemented DS terrace exit.
    for x,y,row,col in ((8,18,201,1),(7,18,194,3),(9,18,194,3),
                       (13,6,238,1),(14,6,238,2),(14,7,239,2),
                       (3,11,257,0),(4,11,257,1),(5,11,257,2),(15,10,267,0)):
        put(x,y,2,tile(row,col))
    put(*BACK,0,prev.OPEN)
    return struct.pack("<5I",3,w,h,3,len(data))+struct.pack(f"<{len(data)}H",*data)

def mount(game,stage,rows,serialize):
    data,before,prior,widths=prev.mount(game,stage,rows,serialize)
    orig=loads(a.o.read(game,a.o.INFOS))
    meta=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    ids=a.select_pair(a.o.native_claims(game,orig),{x["destination_id"] for x in meta["maps"]},count=4)
    REQUIRE(ids[:3]==prior,"IDs anteriores mudaram.")
    c,l,s,t=ids
    outer,one,two,three=(f"Data/Map{i:03d}.rxdata" for i in ids)
    earlier=(data[outer],data[one])
    existing=loads(data[two]); lower=deepcopy(existing); higher=deepcopy(existing)
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import table_values,tile
    finally:
        sys.path.pop(0)
    tiles=loads(data[a.o.TILES]); tid=existing.attrs["@tileset_id"]
    REQUIRE(tid==26 and text(tiles[tid].attrs["@tileset_name"])=="Inside","Tileset da 2F mudou.")
    _,flags=table_values(tiles[tid].attrs["@passages"].data,dimension=1)
    higher.attrs.update({"@width":DIMS[0],"@height":DIMS[1],"@events":{},
                         "@data":RubyData("Table",room_data(tile,flags))})
    g=a.g
    pure=deepcopy(lower);pure.attrs["@events"]={}
    old_lower=g.Ground(pure,tiles); old=lower.attrs["@data"].data
    off=20+2*(UP[0]+old_lower.width*(UP[1]+2*old_lower.height))
    REQUIRE(struct.unpack_from("<H",old,off)==(tile(239,1),) and not g.allows(old_lower,UP,0),
            "A soleira anterior não está fechada por tile stock.")
    new=bytearray(old);struct.pack_into("<H",new,off,prev.OPEN)
    lower.attrs["@data"]=RubyData("Table",bytes(new))
    pure.attrs["@data"]=lower.attrs["@data"]; revised=g.Ground(pure,tiles)
    REQUIRE([i for i,(v,w) in enumerate(zip(old_lower.cells,revised.cells,strict=True)) if v!=w]==[(off-20)//2] and
      not g.allows(revised,SECOND,0) and g.allows(revised,UP,4) and
      [g.walk(revised,p,avoid).get(q) for p,q,avoid in
       ((HOME,prev.STANDS[0],(prev.DOWN,UP)),(prev.STANDS[0],UP,(prev.DOWN,)),
        (RETURN,HOME,(prev.DOWN,UP)))]==[8,2,9],"Apenas a entrada recíproca podia abrir.")
    floor=g.Ground(higher,tiles)
    REQUIRE(floor.shape==DIMS and all(not g.allows(floor,p,0) for p in
       (WEST,(6,6),EAST,(10,6),TERRACE)) and
      [g.tile_stack(floor,p)[0] for p in (EAST,WEST,TERRACE)]==[tile(239,1),tile(239,1),tile(201,1)] and
      [g.walk(floor,p,avoid).get(q) for p,q,avoid in
       ((LAND,CONTROLS[0][1],(BACK,)),(CONTROLS[0][1],CONTROLS[1][1],(BACK,)),
        (CONTROLS[1][1],CONTROLS[2][1],(BACK,)),(CONTROLS[2][1],BACK,()))]==[3,4,11,15],
        "O contorno da 3F ou suas cinco barreiras divergem.")
    def event(i,name,where,dest,arrival,facing=2):
        p=page(warp=(dest,*arrival),touch=True)
        p.attrs["@list"][0].attrs["@parameters"][4]=facing
        return ruby("RPG::Event",id=i,name=name,x=where[0],y=where[1],pages=[p])
    lower.attrs["@events"][2]=event(2,b"JH_LIGHTHOUSE_QA_TO_3F",UP,t,LAND)
    higher.attrs["@events"][1]=event(1,b"JH_LIGHTHOUSE_QA_TO_2F",BACK,s,RETURN,4)
    REQUIRE(a.o.read(game,three,optional=True) is None and (data[outer],data[one])==earlier and
      all(lower.attrs[k]==v for k,v in existing.attrs.items() if k not in ("@events","@data")) and
      lower.attrs["@events"][1]==existing.attrs["@events"][1] and higher.attrs["@encounter_list"]==[],
      "Exterior ou andares anteriores não foram preservados.")
    before[three]=None
    for file,m in ((two,lower),(three,higher)):
        data[file]=marshal(m,classes)
        REQUIRE(loads(data[file])==m,"Dados efêmeros não serializaram.")
    info=loads(data[a.o.INFOS]); idx=deepcopy(info[s])
    REQUIRE(set(info)-set(orig)=={c,l,s},"Índice anterior não estava isolado.")
    idx.attrs.update({"@name":ROOM.encode(),"@parent_id":s}); info[t]=idx
    data[a.o.INFOS]=serialize(info)
    system=loads(data[a.o.SYSTEM])
    system.attrs.update({"@start_map_id":s,"@start_x":HOME[0],"@start_y":HOME[1]})
    data[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(data[a.o.INFOS])==info and loads(data[a.o.SYSTEM])==system,"Índice e spawn de QA incorretos.")
    return data,before,ids,widths

def additional_files(game):
    pin=PRIOR["physical_2f_landing_only"]["harness_git_blob"]
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==pin,"Fonte da prova anterior mudou.")
    helper=subprocess.run(["git","cat-file","blob",pin],cwd=a.ci.ROOT,capture_output=True,check=True,timeout=10).stdout
    REQUIRE(0<len(helper)<12000 and b"module JohtoOlivineLighthouse2FCleanCheck" in helper,
            "Helper nativo fixado ausente.")
    return {**prev.additional_files(game),"Data/blue-johto-lighthouse-2f-v57-verified.rb":helper}

def regional_pbs(ids):
    data=prev.regional_pbs(ids[:3])
    data[a.LOCAL_PBS_METADATA]+=f"[{ids[3]:03d}]\nName = {ROOM}\nOutdoor = false\n".encode()
    return data

def preserve_tables(old,new,om,nm,ids):
    c,l,s,t=ids
    REQUIRE(isinstance(old,list) and new==old and not any({p[0],p[3]}&set(ids) for p in old) and
      set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
      [(text(nm[i].attrs["@real_name"]),nm[i].attrs["@outdoor_map"]) for i in ids]==
       [(SPEC[0][2],True),(prev.first.ROOM,False),(prev.ROOM2,False),(ROOM,False)],
      "Tabelas stock foram alteradas.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_OLIVINE_LIGHTHOUSE_3F_CONFIG_V1\n{token}\n{','.join(map(str,ids))}\n".encode()

def proof(raw,token,ids):
    c,l,s,t=ids
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==10 and ls[:2]==["JOHTO_OLIVINE_LIGHTHOUSE_3F_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    barriers=[s,*prev.STANDS[0],6,*SECOND,0]+[x for dest,start,dir in CONTROLS for x in (t,*start,dir,*dest,0)]
    expect=[[s,*HOME],LEGS,[s,*UP,t,*LAND],[t,*BACK,s,*RETURN],barriers,
        [s,*HOME],[2289,1092,2297,2297,1993],[56,52,4,0,0]]
    REQUIRE([list(map(int,x.split(","))) for x in ls[2:]]==expect,"Prova de escadas ou limites incompleta.")
    return {"native_2f_3f_reciprocal_doors":2,"native_steps":52,"native_callbacks":56,"native_closed_attempts":4,
      "no_original_layout_or_actor_claim":True,"synthetic_autosaves":0,"no_story_or_upper_transfers":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto escada 2F–3F não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
