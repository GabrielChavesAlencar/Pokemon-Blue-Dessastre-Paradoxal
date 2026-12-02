"""Candidate Cianwood pharmacy room and original fail-closed medicine handler."""
from copy import deepcopy
import json,re,struct,subprocess,sys
from qa.unified_campaign import johto_cianwood_center_native as ctr
from qa.unified_campaign import johto_olivine_lighthouse_jasmine as request
from server.ruby_marshal import RubyData,RubyObject,loads,text

a,gold,REQUIRE=ctr.a,ctr.gold,ctr.REQUIRE
dock=ctr.prev
CITY,SPEC,SOURCE_ROW,CONNECTION_COUNT=ctr.CITY,ctr.SPEC,None,0
RUBY="qa/unified_campaign/JohtoCianwoodPharmacyCheck.rb"
HARNESS="Data/blue-johto-cianwood-pharmacy.rb"
MODULE="JohtoCianwoodPharmacyCheck"
SCHEMA=63
STATUS="WINDOWS_REGIONAL_JOHTO_CIANWOOD_PHARMACY_CANDIDATE_NATIVE_DOORS_AND_MISSING_MEDICINE_DENIAL_PASSED_NOT_RELEASE_APPROVED"
PHASES=("CIANWOOD_PHARMACY_CANDIDATE_DRY_DOOR","CIANWOOD_PHARMACY_NO_REQUEST_DENIED",
        "CIANWOOD_PHARMACY_CERTIFIED_REQUEST_STOCK_ITEM_MISSING","CIANWOOD_PHARMACY_CANDIDATE_NATIVE_RETURN")
HOME,DOOR,STREET=(38,37),(22,50),(22,51)
CLERK,STANCE,EXIT,ARRIVAL=(5,5),(5,6),(5,9),(5,8)
DIMS=(11,11)
LEGS=[31,2,3,30]
STEPS=sum(LEGS)
ROOM="Cianwood Pharmacy Clean-Room QA"
SPRITE="NPC_DPP_PokeMart_Man"
CALL="JohtoCianwoodPharmacyCheck.native_pharmacy"
ITEM_BLOB="a95f40c9ae7e7b6616d2b2de181946a4f46fa42c"
PINS={
 "Data/items.dat":ITEM_BLOB,
 "Data/Scripts.rxdata":"0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35",
 "Graphics/Tilesets/Inside.png":"a100dfb30a821539cb4d9b7c78aa7ff96044c327",
 "Graphics/Characters/NPC_DPP_PokeMart_Man.png":"daa118e57c518d174b1aad3fcab0689dec2020e5"}
PRIOR={"only_reconstituted_jasmine_request":{
       "run":46831588682,"job":143289729003,"commit":"68deec2294b622fc74a57a67862b074166243b9f",
       "harness":request.RUBY,"harness_git_blob":"5e989d6c47f920bafb51d027cab28beff7208ad6","marker":request.STATUS},
       "only_reconstituted_cianwood_arrival":{
       "run":46812645862,"job":143226463163,"commit":"d148896342dafedd8f4502a0ac4e4dc1f561da93",
       "harness":"qa/unified_campaign/JohtoCianwoodStoryArrivalCheck.rb",
       "harness_git_blob":"0d3cb726b7b9d3dba3d2918b08848e32602bfaa5",
       "marker":"WINDOWS_REGIONAL_JOHTO_CIANWOOD_NATIVE_DOCK_AND_AUTHORED_ARRIVAL_PASSED_NOT_RELEASE_APPROVED"}}
SCOPE={"route34_started_on_previously_verified_apron":False,
       "original_city_dry_dock":HOME,"candidate_signed_facade_donor_threshold_not_original_event":DOOR,
       "candidate_facade_evidence":"sole sign-front entry southwest of Center; canonical Center 187,369 vs Pharmacy 179,370",
       "alternate_blue_candidate_northwest_near_central_house_not_used":(24,43),
       "source_coordinate_references_not_original_interior":{
        "072_T24.json":{"blob":"b063e77d4555a6e4f1570f1d9ce2c5a51c83164e","pharmacy_warp":[179,370]},
        "219_T24R0501.json":{"blob":"35856dfc61a049c3e69758d69b47f246e34247b3","clerk":CLERK,"return":EXIT},
        "scr_seq_0881_T24R0501.s":"e6161c255ba5fc769a83c721a832cce12a7d289"},
       "stock_clerk_visual_stand_in_not_sunglasses":SPRITE,"no_shop_or_canon_cutscene":True,
       "exact_request_only_reconstituted_after_before_request_refusal":True,
       "stock_item_missing_no_backend_marker_or_candidate_item":True,"no_heal_chuck_delivery_or_cure":True}

def room_data(tile,flags):
    w,h=DIMS; data=[0]*(w*h*3)
    def put(x,y,z,value):
        REQUIRE(0<=value<len(flags),"Tile stock inválido.")
        data[x+w*(y+h*z)]=value
    for y in range(h):
        for x in range(w):
            border=x in (0,w-1) or y in (0,h-1)
            put(x,y,0,tile(190,0) if border else tile(88,(x+y)%2))
            if y==1 and 0<x<w-1:
                put(x,y,1,tile(191,3))
    for x,y,r,c in ((2,2,238,1),(3,2,238,2),(2,3,239,1),(3,3,239,2),
                  (7,2,238,1),(8,2,238,2),(7,3,239,1),(8,3,239,2)):
        put(x,y,2,tile(r,c))
    put(*EXIT,0,1092)
    return struct.pack("<5I",3,w,h,3,len(data))+struct.pack(f"<{len(data)}H",*data)

def audit(grids,rows):
    g,d=a.g,grids[CITY]
    REQUIRE([p for p in rows if CITY in (p["from_id"],p["to_id"])]==[dock.SOURCE_ROW],
            "Conexão fonte de Cianwood mudou.")
    REQUIRE([g.tile_stack(d,p) for p in (HOME,(21,50),DOOR,(23,50),(22,49),STREET)]==
            [(1023,396),(1152,527),(513,),(1154,513),(1145,513),(1126,513)] and
            all(not g.allows(d,p,0) for p in ((21,50),(23,50),(22,49))) and
            [g.walk(d,HOME).get(DOOR),g.walk(d,STREET).get(DOOR),g.walk(d,STREET,(DOOR,)).get(HOME)]==
            [31,1,30],"Fachada candidata ou passeio mudou.")
    return []

def mount(game,stage,rows,serialize):
    payload,before,old,widths=gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)
    orig=loads(a.o.read(game,a.o.INFOS))
    manifest=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    REQUIRE([s["symbol"] for s in manifest["maps"] if "CIANWOOD" in s["symbol"]]==[SPEC[0][1]],
            "Possível interior original de Cianwood apareceu; reauditar.")
    ids=a.select_pair(a.o.native_claims(game,orig),{r["destination_id"] for r in manifest["maps"]})
    REQUIRE(ids[:1]==old,"Cidade mudou de ID temporário.")
    city,roomid=ids
    rel,nrel=(f"Data/Map{id:03d}.rxdata" for id in ids)
    old_map=loads(payload[rel]); outside=deepcopy(old_map); room=deepcopy(old_map)
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import table_values,tile
    finally:
        sys.path.pop(0)
    tiles=loads(payload[a.o.TILES]); tid=26
    REQUIRE(text(tiles[tid].attrs["@tileset_name"])=="Inside","Tileset stock Inside mudou.")
    _,flags=table_values(tiles[tid].attrs["@passages"].data,dimension=1)
    room.attrs.update({"@width":DIMS[0],"@height":DIMS[1],"@tileset_id":tid,"@events":{},"@encounter_list":[],
        "@autoplay_bgm":False,"@autoplay_bgs":False,"@data":RubyData("Table",room_data(tile,flags))})
    for key in ("@bgm","@bgs"):
        if isinstance(room.attrs.get(key),RubyObject):
            room.attrs[key].attrs["@name"]=b""
    floor=a.g.Ground(room,tiles)
    REQUIRE([a.g.walk(floor,ARRIVAL,(CLERK,EXIT)).get(STANCE),a.g.walk(floor,STANCE,(CLERK,)).get(EXIT)]==
            LEGS[1:3] and all(a.g.allows(floor,p,0) for p in (CLERK,STANCE,EXIT,ARRIVAL)),
            "Interior proposto não manteve posições fonte.")
    def event(m,i,label,xy,p):
        m.attrs["@events"][i]=ruby("RPG::Event",id=i,name=label.encode(),x=xy[0],y=xy[1],pages=[p])
    entry=page(warp=(roomid,*ARRIVAL),touch=True)
    entry.attrs["@list"][0].attrs["@parameters"][4]=8
    event(outside,1,"JH_CIANWOOD_PHARMACY_QA_ENTRY",DOOR,entry)
    event(room,1,"JH_CIANWOOD_PHARMACY_QA_EXIT",EXIT,page(warp=(city,*STREET),touch=True))
    event(room,2,"JH_CIANWOOD_PHARMACY_QA_CLERK",CLERK,page(script=CALL,sprite=SPRITE))
    REQUIRE({k:v for k,v in outside.attrs.items() if k!="@events"}==
            {k:v for k,v in old_map.attrs.items() if k!="@events"} and a.o.read(game,nrel,optional=True) is None,
            "Exterior alterado fora da porta ou colisão de ID.")
    before[nrel]=None
    for file,item in ((rel,outside),(nrel,room)):
        payload[file]=marshal(item,classes)
        REQUIRE(loads(payload[file])==item,"Sala ou fachada não serializou.")
    info=loads(payload[a.o.INFOS]); idx=deepcopy(info[city])
    REQUIRE(set(info)-set(orig)=={city},"Índice efêmero inesperado.")
    idx.attrs.update({"@name":ROOM.encode(),"@parent_id":city})
    info[roomid]=idx; payload[a.o.INFOS]=serialize(info)
    REQUIRE(loads(payload[a.o.INFOS])==info,"Índice da sala não serializou.")
    return payload,before,ids,widths

def additional_files(game):
    for p in PRIOR.values():
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{p['harness']}")==p["harness_git_blob"],
                "Recibo de pedido ou desembarque mudou.")
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{request.SOURCE}")==request.SOURCE_BLOB,
            "Método original da farmácia mudou.")
    for path,sha in PINS.items():
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{path}")==sha and
                a.ci.run_git(game,"hash-object","--no-filters",path)==sha,"Dados/arte Decades fora da revisão.")
    items=loads(a.o.read(game,"Data/items.dat",limit=500_000))
    REQUIRE(len(items)==1179 and "SECRETPOTION" not in items,"Catálogo mudou; reauditar a medicina original antes de avançar.")
    src=subprocess.run(["git","cat-file","blob",request.SOURCE_BLOB],cwd=a.ci.ROOT,
                       capture_output=True,check=True,timeout=10).stdout
    REQUIRE(0<len(src)<16000 and b"def self.pharmacy" in src and b"MEDICINE_ITEM = :SECRETPOTION" in src,
            "Fonte candidata da farmácia inválida.")
    out=a.story.checked_story(a.ci.ROOT,a.ci.run_git)
    del out["Data/blue-johto-well-azalea.rb"]
    helper="qa/unified_campaign/JohtoOlivineLighthouse2FCleanCheck.rb"
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{helper}")==
       "77973da0883d24e510468b57d3f34b0cbefe4181","Helper nativo de portas mudou.")
    return {**out,request.STORY:src,"Data/blue-johto-lighthouse-2f-v57-verified.rb":
       a.o.read(a.ci.ROOT,helper,limit=8000)}

def regional_pbs(ids):
    c,r=ids
    return {a.LOCAL_PBS_METADATA:f"[{c:03d}]\nName = {SPEC[0][2]}\nOutdoor = true\n[{r:03d}]\nName = {ROOM}\nOutdoor = false\n".encode()}

def preserve_tables(old,new,om,nm,ids):
    REQUIRE(isinstance(old,list) and new==old and not any({l[0],l[3]}&set(ids) for l in old),
            "Cianwood não pode abrir conexões extras.")
    REQUIRE(set(nm)==set(om)|set(ids) and all(nm.get(p)==row for p,row in om.items()) and
            [(text(nm[i].attrs["@real_name"]),nm[i].attrs["@outdoor_map"]) for i in ids]==
            [(SPEC[0][2],True),(ROOM,False)],"Metadados originais ou da sala alterados.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_CIANWOOD_PHARMACY_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    c,r=ids
    REQUIRE(len(ls)==11 and ls[:2]==["JOHTO_CIANWOOD_PHARMACY_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    expect=[[c,*HOME],LEGS,[c,*DOOR,r,*ARRIVAL],[r,*STANCE,8,*CLERK],
            [0,0,0,0],[1,1,0,0,3],[r,*EXIT,c,*STREET],[c,*HOME],[STEPS,STEPS,0,0,0]]
    REQUIRE([list(map(int,x.split(","))) for x in ls[2:]]==expect,"Portas, guardas e ausência de item não comprovados.")
    return {"native_candidate_pharmacy_doors":2,"native_clerk_action_calls":3,
            "original_no_request_refusal":True,"original_post_request_backend_unready_refusals":2,
            "stock_item_exists":False,"medicine_received":False,"native_steps":STEPS,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto farmácia candidata não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
