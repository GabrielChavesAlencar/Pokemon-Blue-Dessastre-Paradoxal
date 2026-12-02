"""Isolated clean-room Lighthouse 4F/5F reciprocal staircase."""
from copy import deepcopy
import json,re,struct,subprocess,sys
from qa.unified_campaign import johto_olivine_lighthouse_4f_clean as prev
from server.ruby_marshal import RubyData,loads,text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC=prev.SPEC
CONNECTION_COUNT=0
SOURCE_ROW=None
DIMS=(17,17)
ROOM="Olivine Lighthouse 5F Clean-Room QA"
HOME,UP,LAND,BACK,RETURN=prev.LAND,(3,5),(4,6),(4,5),(3,6)
WEST=(6,7)
LOWER_CONTROLS=((WEST,(6,8),8),)
UPPER_CONTROLS=(((10,10),(10,11),8),((10,9),(9,9),6))
LEGS=[4,6,11,3,9,9]
OPEN=1092
RUBY="qa/unified_campaign/JohtoOlivineLighthouse5FCleanCheck.rb"
HARNESS="Data/blue-johto-olivine-lighthouse-5f-clean.rb"
MODULE="JohtoOlivineLighthouse5FCleanCheck"
SCHEMA=60
STATUS="WINDOWS_REGIONAL_JOHTO_OLIVINE_LIGHTHOUSE_CLEAN_ROOM_4F_5F_RECIPROCAL_STAIRS_PASSED_NOT_RELEASE_APPROVED"
PHASES=("LIGHTHOUSE_5F_PRIOR_4F_DRY_START","LIGHTHOUSE_5F_NATIVE_STAIR_UP",
        "LIGHTHOUSE_5F_NATIVE_LIGHT_ROOM_STAYS_CLOSED","LIGHTHOUSE_5F_NATIVE_STAIR_DOWN")
PRIOR={"actual_4f_landing_only":{"run":46826143090,"job":143271572913,
       "commit":"6643f99e7733bcff7e651feba9c381cbea695e07","marker":prev.STATUS,
       "harness_git_blob":"a792fef56d2d41691cd25949e0bc9ae92cecd8de"}}
SCOPE={"route34_started_on_previously_verified_apron":False,
       "spawn_on_prior_4f_landing_not_full_route":HOME,"earlier_outside_and_1f_2f_3f_byte_identical":True,
       "only_4f_tile_and_event_opened":UP,"actual_one_reciprocal_stair":[UP,BACK],
       "hgss_topology_references_only":{"209_D27R0105.json":"732883dad10255ff73c33ee6d78097b5902570e1",
                                      "210_D27R0106.json":"58595be5dd77623ab9e3986c15b0a0dd667c9133"},
       "new_5f_clean_room_uses_stock_palette_not_original_map":True,
       "physically_closed_4f_west":LOWER_CONTROLS,"physically_closed_upper_light_room":UPPER_CONTROLS,
       "no_lift_actors_6f_floor_story_jasmine_medicine_or_items":True}

def room_data(tile,flags):
    w,h=DIMS; data=[0]*(3*w*h)
    def put(x,y,z,n):
        REQUIRE(0<=x<w and 0<=y<h and 0<=n<len(flags),"Tile fora da 4F proposta.")
        data[x+w*(y+h*z)]=n
    for y in range(h):
        for x in range(w):
            border=x in (0,w-1) or y in (0,h-1)
            wall=tile(190,3) if y in (0,h-1) and 0<x<w-1 else tile(190,0)
            put(x,y,0,wall if border else tile(88,(x+y+1)%2))
            if y==1 and 0<x<w-1: put(x,y,1,tile(191,3))
    for x,y,row,col in ((4,4,238,1),(5,4,238,2),(5,5,239,2),
                       (10,9,238,1),(11,9,238,2),(10,10,239,1),(11,10,239,2)):
        put(x,y,2,tile(row,col))
    for x,y,row,col in ((3,10,257,0),(4,10,257,1),(5,10,257,2),(12,13,267,0)):
        put(x,y,2,tile(row,col))
    put(*BACK,0,OPEN)
    return struct.pack("<5I",3,w,h,3,len(data))+struct.pack(f"<{len(data)}H",*data)

def mount(game,stage,rows,serialize):
    data,before,prior,widths=prev.mount(game,stage,rows,serialize)
    orig=loads(a.o.read(game,a.o.INFOS))
    meta=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    ids=a.select_pair(a.o.native_claims(game,orig),{x["destination_id"] for x in meta["maps"]},count=6)
    REQUIRE(ids[:5]==prior,"IDs anteriores mudaram.")
    c,l,s,t,u,v=ids
    earlier={f"Data/Map{i:03d}.rxdata":data[f"Data/Map{i:03d}.rxdata"] for i in ids[:4]}
    four,five=f"Data/Map{u:03d}.rxdata",f"Data/Map{v:03d}.rxdata"
    existing=loads(data[four]); lower=deepcopy(existing); higher=deepcopy(existing)
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import table_values,tile
    finally:
        sys.path.pop(0)
    tiles=loads(data[a.o.TILES]); tid=existing.attrs["@tileset_id"]
    REQUIRE(tid==26 and text(tiles[tid].attrs["@tileset_name"])=="Inside","Tileset anterior mudou.")
    _,flags=table_values(tiles[tid].attrs["@passages"].data,dimension=1)
    higher.attrs.update({"@width":DIMS[0],"@height":DIMS[1],"@events":{},
                         "@data":RubyData("Table",room_data(tile,flags))})
    g=a.g; pure=deepcopy(lower);pure.attrs["@events"]={}
    old_lower=g.Ground(pure,tiles); old=lower.attrs["@data"].data
    off=20+2*(UP[0]+old_lower.width*(UP[1]+2*old_lower.height))
    REQUIRE(struct.unpack_from("<H",old,off)==(tile(239,1),) and not g.allows(old_lower,UP,0),
            "A soleira anterior não está fechada.")
    opened=bytearray(old);struct.pack_into("<H",opened,off,OPEN)
    lower.attrs["@data"]=RubyData("Table",bytes(opened))
    pure.attrs["@data"]=lower.attrs["@data"]; lower_grid=g.Ground(pure,tiles)
    REQUIRE([i for i,(x,y) in enumerate(zip(old_lower.cells,lower_grid.cells,strict=True)) if x!=y]==[(off-20)//2] and
      g.allows(lower_grid,UP,8) and all(not g.allows(lower_grid,p,0) for p in (WEST,(3,4))) and
      [g.walk(lower_grid,p,avoid).get(q) for p,q,avoid in
       ((HOME,(6,8),(prev.BACK,UP)),((6,8),UP,(prev.BACK,)),
        (RETURN,HOME,(prev.BACK,UP)))]==[4,6,9],"A 4F não preservou suas barreiras.")
    floor=g.Ground(higher,tiles)
    REQUIRE(floor.shape==DIMS and all(not g.allows(floor,p,0) for p in ((10,9),(10,10))) and
      all(g.allows(floor,p,0) for p in ((6,9),(13,7),(11,3),(2,14))) and
      [g.tile_stack(floor,p)[0] for p in ((10,10),(10,9))]==[tile(239,1),tile(238,1)] and
      [g.walk(floor,p,avoid).get(q) for p,q,avoid in
       ((LAND,(10,11),(BACK,)),((10,11),(9,9),(BACK,)),((9,9),BACK,()))]==[11,3,9],
        "A 5F não montou o corredor previsto com o topo fechado.")
    def event(i,name,xy,dest,arrival,face):
        p=page(warp=(dest,*arrival),touch=True);p.attrs["@list"][0].attrs["@parameters"][4]=face
        return ruby("RPG::Event",id=i,name=name,x=xy[0],y=xy[1],pages=[p])
    lower.attrs["@events"][2]=event(2,b"JH_LIGHTHOUSE_QA_TO_5F",UP,v,LAND,2)
    higher.attrs["@events"][1]=event(1,b"JH_LIGHTHOUSE_QA_TO_4F",BACK,u,RETURN,2)
    REQUIRE(a.o.read(game,five,optional=True) is None and all(data[k]==v for k,v in earlier.items()) and
      all(lower.attrs[k]==v for k,v in existing.attrs.items() if k not in ("@events","@data")) and
      lower.attrs["@events"][1]==existing.attrs["@events"][1] and higher.attrs["@encounter_list"]==[],
      "O exterior, as salas anteriores ou a base não ficaram íntegros.")
    before[five]=None
    for file,m in ((four,lower),(five,higher)):
        data[file]=marshal(m,classes)
        REQUIRE(loads(data[file])==m,"Sala efêmera não serializou.")
    info=loads(data[a.o.INFOS]); idx=deepcopy(info[u])
    REQUIRE(set(info)-set(orig)=={c,l,s,t,u},"Índice anterior não isolado.")
    idx.attrs.update({"@name":ROOM.encode(),"@parent_id":u}); info[v]=idx
    data[a.o.INFOS]=serialize(info)
    system=loads(data[a.o.SYSTEM])
    system.attrs.update({"@start_map_id":u,"@start_x":HOME[0],"@start_y":HOME[1]})
    data[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(data[a.o.INFOS])==info and loads(data[a.o.SYSTEM])==system,"Índice/spawn de QA incorretos.")
    return data,before,ids,widths

def additional_files(game):
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==
       PRIOR["actual_4f_landing_only"]["harness_git_blob"],"Recibo anterior 4F mudou.")
    return prev.additional_files(game)

def regional_pbs(ids):
    data=prev.regional_pbs(ids[:5])
    data[a.LOCAL_PBS_METADATA]+=f"[{ids[5]:03d}]\nName = {ROOM}\nOutdoor = false\n".encode()
    return data

def preserve_tables(old,new,om,nm,ids):
    REQUIRE(isinstance(old,list) and new==old and not any({p[0],p[3]}&set(ids) for p in old) and
      set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
      [(text(nm[i].attrs["@real_name"]),nm[i].attrs["@outdoor_map"]) for i in ids]==
       [(SPEC[0][2],True),(prev.prev.prev.first.ROOM,False),(prev.prev.prev.ROOM2,False),(prev.prev.ROOM,False),(prev.ROOM,False),(ROOM,False)],
      "Tabelas stock foram alteradas.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_OLIVINE_LIGHTHOUSE_5F_CONFIG_V1\n{token}\n{','.join(map(str,ids))}\n".encode()

def proof(raw,token,ids):
    c,l,s,t,u,v=ids
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==10 and ls[:2]==["JOHTO_OLIVINE_LIGHTHOUSE_5F_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    blocked=[x for id,controls in ((u,LOWER_CONTROLS),(v,UPPER_CONTROLS)) for dest,start,dr in controls for x in (id,*start,dr,*dest,0)]
    expect=[[u,*HOME],LEGS,[u,*UP,v,*LAND],[v,*BACK,u,*RETURN],blocked,
        [u,*HOME],[1092,2289,2297,2297,2289],[45,42,3,0,0]]
    REQUIRE([list(map(int,x.split(","))) for x in ls[2:]]==expect,"Ida, retorno ou barreiras não comprovados.")
    return {"native_4f_5f_reciprocal_doors":2,"native_steps":42,"native_callbacks":45,"native_closed_attempts":3,
            "no_original_layout_actor_or_story_claim":True,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto escada 4F–5F não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
