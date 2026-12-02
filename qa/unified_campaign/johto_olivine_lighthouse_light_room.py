"""Isolated 5F/Light Room stairs in the reconstructed Olivine Lighthouse."""
from copy import deepcopy
import json,re,struct,subprocess,sys
from qa.unified_campaign import johto_olivine_lighthouse_5f_clean as prev
from server.ruby_marshal import RubyData,loads,text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC=prev.SPEC
CONNECTION_COUNT=0
SOURCE_ROW=None
DIMS=(17,17)
ROOM="Olivine Lighthouse Light Room Clean-Room QA"
HOME,UP,LAND,BACK,RETURN=prev.LAND,(10,10),(9,11),(9,10),(10,11)
ALT,ALT_NEAR,ALT_TILE=(10,9),(9,9),2289
LIFT,LIFT_NEAR,LIFT_TILE=(8,4),(8,5),1993
VACANT=((7,8),(8,8))
FLOOR=(1092,1093)
LEGS=[8,2,7,6,11]
OPEN=1092
RUBY="qa/unified_campaign/JohtoOlivineLighthouseLightRoomCheck.rb"
HARNESS="Data/blue-johto-olivine-lighthouse-light-room.rb"
MODULE="JohtoOlivineLighthouseLightRoomCheck"
SCHEMA=61
STATUS="WINDOWS_REGIONAL_JOHTO_OLIVINE_LIGHTHOUSE_CLEAN_ROOM_5F_LIGHT_ROOM_RECIPROCAL_STAIRS_PASSED_NOT_RELEASE_APPROVED"
PHASES=("LIGHTHOUSE_LIGHT_ROOM_PRIOR_5F_START","LIGHTHOUSE_LIGHT_ROOM_NATIVE_ASCENT",
        "LIGHTHOUSE_LIGHT_ROOM_EMPTY_DIM_STOCK_AND_SEALED_LIFT","LIGHTHOUSE_LIGHT_ROOM_NATIVE_DESCENT")
PRIOR={"actual_5f_landing_only":{"run":46827951266,"job":143277612249,
       "commit":"932607cec01b6b0b877821943303ddf2b23fd3eb","marker":prev.STATUS,
       "harness_git_blob":"d3b8534a0d178100f40f98b1c113ff58131d27d9"}}
SCOPE={"spawn_on_previous_5f_landing_not_full_route":HOME,"exterior_1f_to_4f_byte_identical":True,
       "only_5f_tile_and_event_opened":UP,"actual_reciprocal_stair":[UP,BACK],
       "hgss_event_coordinate_references_only":{"210_D27R0106.json":"58595be5dd77623ab9e3986c15b0a0dd667c9133",
         "211_D27R0107.json":"f13bdcd507edd8a1532d26aad72a318afffa4f11"},
       "new_dim_clean_room_uses_stock_tiles_not_original_layout_or_lighting":FLOOR,
       "physically_closed_5f_alternate":ALT,"physically_closed_lift":LIFT,
       "not_populated_no_actor_story_medicine_items_flags":True,"source_actor_positions_left_empty":VACANT}

def room_data(tile,flags):
    w,h=DIMS; data=[0]*(3*w*h)
    def put(x,y,z,n):
        REQUIRE(0<=x<w and 0<=y<h and 0<=n<len(flags),"Tile fora da sala proposta.")
        data[x+w*(y+h*z)]=n
    for y in range(h):
        for x in range(w):
            border=x in (0,w-1) or y in (0,h-1)
            wall=tile(190,3) if y in (0,h-1) and 0<x<w-1 else tile(190,0)
            put(x,y,0,wall if border else FLOOR[(x+y)%2])
            if y==1 and 0<x<w-1: put(x,y,1,tile(191,3))
    put(*LIFT,2,LIFT_TILE)
    return struct.pack("<5I",3,w,h,3,len(data))+struct.pack(f"<{len(data)}H",*data)

def mount(game,stage,rows,serialize):
    data,before,prior,widths=prev.mount(game,stage,rows,serialize)
    orig=loads(a.o.read(game,a.o.INFOS))
    meta=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    ids=a.select_pair(a.o.native_claims(game,orig),{x["destination_id"] for x in meta["maps"]},count=7)
    REQUIRE(ids[:6]==prior,"IDs anteriores mudaram.")
    c,l,s,t,u,v,z=ids
    earlier={f"Data/Map{i:03d}.rxdata":data[f"Data/Map{i:03d}.rxdata"] for i in ids[:5]}
    five,top=f"Data/Map{v:03d}.rxdata",f"Data/Map{z:03d}.rxdata"
    existing=loads(data[five]); lower=deepcopy(existing); higher=deepcopy(existing)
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
      g.allows(lower_grid,UP,6) and not g.allows(lower_grid,ALT,0) and
      g.tile_stack(lower_grid,ALT)[0]==ALT_TILE and
      [g.walk(lower_grid,p,avoid).get(q) for p,q,avoid in
       ((HOME,ALT_NEAR,(prev.BACK,UP)),(ALT_NEAR,UP,(prev.BACK,)),
        (RETURN,HOME,(prev.BACK,UP)))]==[8,2,11],"A abertura não preservou a 5F.")
    floor=g.Ground(higher,tiles)
    REQUIRE(floor.shape==DIMS and not g.allows(floor,LIFT,0) and
      g.tile_stack(floor,LIFT)[0]==LIFT_TILE and
      all(g.allows(floor,p,0) for p in (LAND,BACK,LIFT_NEAR,*VACANT)) and
      [g.tile_stack(floor,p)[-1] for p in VACANT]==[1093,1092] and
      [g.walk(floor,p,avoid).get(q) for p,q,avoid in
       ((LAND,LIFT_NEAR,(BACK,)),(LIFT_NEAR,BACK,()))]==[7,6],
        "Sala do Farol não montou o trajeto vazio com elevador fechado.")
    def event(i,name,xy,dest,arrival,face):
        p=page(warp=(dest,*arrival),touch=True);p.attrs["@list"][0].attrs["@parameters"][4]=face
        return ruby("RPG::Event",id=i,name=name,x=xy[0],y=xy[1],pages=[p])
    lower.attrs["@events"][2]=event(2,b"JH_LIGHTHOUSE_QA_TO_LIGHT_ROOM",UP,z,LAND,2)
    higher.attrs["@events"][1]=event(1,b"JH_LIGHTHOUSE_QA_TO_5F",BACK,v,RETURN,2)
    REQUIRE(a.o.read(game,top,optional=True) is None and all(data[k]==v for k,v in earlier.items()) and
      all(lower.attrs[k]==v for k,v in existing.attrs.items() if k not in ("@events","@data")) and
      lower.attrs["@events"][1]==existing.attrs["@events"][1] and higher.attrs["@encounter_list"]==[],
      "O exterior, as salas anteriores ou a base não ficaram íntegros.")
    before[top]=None
    for file,m in ((five,lower),(top,higher)):
        data[file]=marshal(m,classes)
        REQUIRE(loads(data[file])==m,"Sala efêmera não serializou.")
    info=loads(data[a.o.INFOS]); idx=deepcopy(info[v])
    REQUIRE(set(info)-set(orig)=={c,l,s,t,u,v},"Índice anterior não isolado.")
    idx.attrs.update({"@name":ROOM.encode(),"@parent_id":v}); info[z]=idx
    data[a.o.INFOS]=serialize(info)
    system=loads(data[a.o.SYSTEM])
    system.attrs.update({"@start_map_id":v,"@start_x":HOME[0],"@start_y":HOME[1]})
    data[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(data[a.o.INFOS])==info and loads(data[a.o.SYSTEM])==system,"Índice/spawn de QA incorretos.")
    return data,before,ids,widths

def additional_files(game):
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==
       PRIOR["actual_5f_landing_only"]["harness_git_blob"],"Recibo anterior 5F mudou.")
    return prev.additional_files(game)

def regional_pbs(ids):
    data=prev.regional_pbs(ids[:6])
    data[a.LOCAL_PBS_METADATA]+=f"[{ids[6]:03d}]\nName = {ROOM}\nOutdoor = false\n".encode()
    return data

def preserve_tables(old,new,om,nm,ids):
    REQUIRE(isinstance(old,list) and new==old and not any({p[0],p[3]}&set(ids) for p in old) and
      set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
      [(text(nm[i].attrs["@real_name"]),nm[i].attrs["@outdoor_map"]) for i in ids]==
       [(SPEC[0][2],True),(prev.prev.prev.prev.first.ROOM,False),(prev.prev.prev.prev.ROOM2,False),(prev.prev.prev.ROOM,False),(prev.prev.ROOM,False),(prev.ROOM,False),(ROOM,False)],
      "Tabelas stock foram alteradas.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_OLIVINE_LIGHTHOUSE_LIGHT_ROOM_CONFIG_V1\n{token}\n{','.join(map(str,ids))}\n".encode()

def proof(raw,token,ids):
    *_,v,z=ids
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==10 and ls[:2]==["JOHTO_OLIVINE_LIGHTHOUSE_LIGHT_ROOM_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    expect=[[v,*HOME],LEGS,[v,*UP,z,*LAND],[z,*BACK,v,*RETURN],
        [v,*ALT_NEAR,6,*ALT,0,z,*LIFT_NEAR,8,*LIFT,0],
        [v,*HOME],[OPEN,ALT_TILE,LIFT_TILE,1093,1092,0,0],[36,34,2,0,0]]
    REQUIRE([list(map(int,x.split(","))) for x in ls[2:]]==expect,"Ida, retorno, paleta ou barreiras não comprovados.")
    return {"native_5f_light_room_reciprocal_doors":2,"native_steps":34,"native_callbacks":36,"native_closed_attempts":2,
            "empty_reconstructed_light_room":True,"native_actor_story_or_lift_claim":False,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto escada 5F–sala do Farol não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
