"""Isolated clean-room Lighthouse 3F/4F eastern reciprocal staircase."""
from copy import deepcopy
import json,re,struct,subprocess,sys
from qa.unified_campaign import johto_olivine_lighthouse_3f_clean as prev
from server.ruby_marshal import RubyData,loads,text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC=prev.SPEC
CONNECTION_COUNT=0
SOURCE_ROW=None
DIMS=(17,17)
ROOM="Olivine Lighthouse 4F Clean-Room QA"
HOME,UP,LAND,BACK,RETURN=prev.LAND,(10,7),(10,8),(10,7),(10,8)
WEST,TERRACE,FIFTH=(6,7),(8,18),(3,5)
LOWER_CONTROLS=((TERRACE,(8,17),2),(WEST,(6,8),8))
UPPER_CONTROLS=((WEST,(6,8),8),(FIFTH,(3,6),8))
LEGS=[14,11,5,4,5,10,3]
RUBY="qa/unified_campaign/JohtoOlivineLighthouse4FCleanCheck.rb"
HARNESS="Data/blue-johto-olivine-lighthouse-4f-clean.rb"
MODULE="JohtoOlivineLighthouse4FCleanCheck"
SCHEMA=59
STATUS="WINDOWS_REGIONAL_JOHTO_OLIVINE_LIGHTHOUSE_CLEAN_ROOM_3F_4F_RECIPROCAL_STAIRS_PASSED_NOT_RELEASE_APPROVED"
PHASES=("LIGHTHOUSE_4F_PRIOR_3F_DRY_START","LIGHTHOUSE_4F_NATIVE_EAST_STAIR_UP",
        "LIGHTHOUSE_4F_NATIVE_FUTURE_LANES_CLOSED","LIGHTHOUSE_4F_NATIVE_EAST_STAIR_DOWN")
PRIOR={"actual_3f_landing_only":{"run":46824794745,"job":143267105047,
       "commit":"11977a489452fa6e9c3a04b0200d31cb85ce7b2c","marker":prev.STATUS,
       "harness_git_blob":"f59395e4774085031c03483b98f70cecf25d7af0"}}
SCOPE={"route34_started_on_previously_verified_apron":False,
       "spawn_on_prior_3f_landing_not_full_route":HOME,"earlier_outside_1f_2f_byte_identical":True,
       "only_3f_tile_and_event_opened":UP,"actual_one_reciprocal_eastern_stair":[UP,BACK],
       "hgss_topology_references_only":{"208_D27R0104.json":"8b670eb56a5f2ff10022fb19a18a0ae3d9329d9f",
                                      "209_D27R0105.json":"732883dad10255ff73c33ee6d78097b5902570e1"},
       "new_4f_clean_room_uses_stock_palette_not_original_map":True,
       "physically_closed_alternates_and_terrace":LOWER_CONTROLS,
       "physically_closed_4f_west_and_5f":UPPER_CONTROLS,
       "no_lift_actors_5f_floor_story_medicine_or_jasmine":True}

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
    for x,y,col in ((3,4,1),(4,4,2),(3,5,1),(4,5,2),
                    (6,6,1),(7,6,2),(6,7,1),(7,7,2),
                    (10,6,1),(11,6,2),(11,7,2)):
        put(x,y,2,tile((239 if y in (5,7) else 238),col))
    for x,y,row,col in ((11,11,257,0),(12,11,257,1),(13,11,257,2),(4,13,267,0)):
        put(x,y,2,tile(row,col))
    put(*BACK,0,prev.prev.OPEN)
    return struct.pack("<5I",3,w,h,3,len(data))+struct.pack(f"<{len(data)}H",*data)

def mount(game,stage,rows,serialize):
    data,before,prior,widths=prev.mount(game,stage,rows,serialize)
    orig=loads(a.o.read(game,a.o.INFOS))
    meta=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    ids=a.select_pair(a.o.native_claims(game,orig),{x["destination_id"] for x in meta["maps"]},count=5)
    REQUIRE(ids[:4]==prior,"IDs anteriores mudaram.")
    c,l,s,t,u=ids
    earlier={f"Data/Map{i:03d}.rxdata":data[f"Data/Map{i:03d}.rxdata"] for i in ids[:3]}
    three,four=f"Data/Map{t:03d}.rxdata",f"Data/Map{u:03d}.rxdata"
    existing=loads(data[three]); lower=deepcopy(existing); higher=deepcopy(existing)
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
            "A soleira leste anterior não está fechada.")
    opened=bytearray(old);struct.pack_into("<H",opened,off,prev.prev.OPEN)
    lower.attrs["@data"]=RubyData("Table",bytes(opened))
    pure.attrs["@data"]=lower.attrs["@data"]; lower_grid=g.Ground(pure,tiles)
    REQUIRE([i for i,(x,y) in enumerate(zip(old_lower.cells,lower_grid.cells,strict=True)) if x!=y]==[(off-20)//2] and
      g.allows(lower_grid,UP,8) and all(not g.allows(lower_grid,p,0) for p in (WEST,(6,6),(10,6),TERRACE)) and
      [g.walk(lower_grid,p,avoid).get(q) for p,q,avoid in
       ((HOME,(8,17),(prev.BACK,UP)),((8,17),(6,8),(prev.BACK,UP)),((6,8),UP,(prev.BACK,)),
        (RETURN,HOME,(prev.BACK,UP)))]==[14,11,5,3],"A 3F não preservou o contorno e as barreiras.")
    floor=g.Ground(higher,tiles)
    REQUIRE(floor.shape==DIMS and all(not g.allows(floor,p,0) for p in (WEST,FIFTH,(3,4))) and
      all(g.allows(floor,p,0) for p in ((9,13),(14,6),(2,13))) and
      [g.tile_stack(floor,p)[0] for p in (WEST,FIFTH)]==[tile(239,1),tile(239,1)] and
      [g.walk(floor,p,avoid).get(q) for p,q,avoid in
       ((LAND,(6,8),(BACK,)),((6,8),(3,6),(BACK,)),((3,6),BACK,()))]==[4,5,10],
        "A 4F não montou o corredor previsto ou preservou as barreiras.")
    def event(i,name,xy,dest,arrival,face):
        p=page(warp=(dest,*arrival),touch=True);p.attrs["@list"][0].attrs["@parameters"][4]=face
        return ruby("RPG::Event",id=i,name=name,x=xy[0],y=xy[1],pages=[p])
    lower.attrs["@events"][2]=event(2,b"JH_LIGHTHOUSE_QA_TO_4F",UP,u,LAND,2)
    higher.attrs["@events"][1]=event(1,b"JH_LIGHTHOUSE_QA_TO_3F",BACK,t,RETURN,2)
    REQUIRE(a.o.read(game,four,optional=True) is None and all(data[k]==v for k,v in earlier.items()) and
      all(lower.attrs[k]==v for k,v in existing.attrs.items() if k not in ("@events","@data")) and
      lower.attrs["@events"][1]==existing.attrs["@events"][1] and higher.attrs["@encounter_list"]==[],
      "O exterior, as salas anteriores ou a base não ficaram íntegros.")
    before[four]=None
    for file,m in ((three,lower),(four,higher)):
        data[file]=marshal(m,classes)
        REQUIRE(loads(data[file])==m,"Sala efêmera não serializou.")
    info=loads(data[a.o.INFOS]); idx=deepcopy(info[t])
    REQUIRE(set(info)-set(orig)=={c,l,s,t},"Índice anterior não isolado.")
    idx.attrs.update({"@name":ROOM.encode(),"@parent_id":t}); info[u]=idx
    data[a.o.INFOS]=serialize(info)
    system=loads(data[a.o.SYSTEM])
    system.attrs.update({"@start_map_id":t,"@start_x":HOME[0],"@start_y":HOME[1]})
    data[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(data[a.o.INFOS])==info and loads(data[a.o.SYSTEM])==system,"Índice/spawn de QA incorretos.")
    return data,before,ids,widths

def additional_files(game):
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==
       PRIOR["actual_3f_landing_only"]["harness_git_blob"],"Recibo anterior 3F mudou.")
    return prev.additional_files(game)

def regional_pbs(ids):
    data=prev.regional_pbs(ids[:4])
    data[a.LOCAL_PBS_METADATA]+=f"[{ids[4]:03d}]\nName = {ROOM}\nOutdoor = false\n".encode()
    return data

def preserve_tables(old,new,om,nm,ids):
    REQUIRE(isinstance(old,list) and new==old and not any({p[0],p[3]}&set(ids) for p in old) and
      set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
      [(text(nm[i].attrs["@real_name"]),nm[i].attrs["@outdoor_map"]) for i in ids]==
       [(SPEC[0][2],True),(prev.prev.first.ROOM,False),(prev.prev.ROOM2,False),(prev.ROOM,False),(ROOM,False)],
      "Tabelas stock foram alteradas.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_OLIVINE_LIGHTHOUSE_4F_CONFIG_V1\n{token}\n{','.join(map(str,ids))}\n".encode()

def proof(raw,token,ids):
    c,l,s,t,u=ids
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==10 and ls[:2]==["JOHTO_OLIVINE_LIGHTHOUSE_4F_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    blocked=[x for id,controls in ((t,LOWER_CONTROLS),(u,UPPER_CONTROLS)) for dest,start,dr in controls for x in (id,*start,dr,*dest,0)]
    expect=[[t,*HOME],LEGS,[t,*UP,u,*LAND],[u,*BACK,t,*RETURN],blocked,
        [t,*HOME],[1092,2289,2297,1993,2297,2297,2289],[56,52,4,0,0]]
    REQUIRE([list(map(int,x.split(","))) for x in ls[2:]]==expect,"Ida, retorno ou barreiras não comprovados.")
    return {"native_3f_4f_reciprocal_doors":2,"native_steps":52,"native_callbacks":56,"native_closed_attempts":4,
            "no_original_layout_actor_or_story_claim":True,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto escada 3F–4F não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
