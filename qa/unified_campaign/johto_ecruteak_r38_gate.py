"""Paired authored Ecruteak/R38 thresholds with a bounded new QA connector."""
from copy import deepcopy
import json,re,struct,subprocess,sys
from qa.unified_campaign import johto_r37_ecruteak_native as e
from qa.unified_campaign import johto_r38_r39_native as r
from server.ruby_marshal import RubyData,RubyObject,loads,text

a,gold,REQUIRE=r.a,r.gold,r.REQUIRE
SPEC=(e.SPEC[1],r.SPEC[0])
CITY,ROUTE=84,118
SOURCE_ROW=None
CONNECTION_COUNT=0
HOME=(25,56)
CD,CP,RD,RP,MARK=(11,44),(12,44),(86,19),(85,19),(84,19)
EAST,WEST=(10,7),(1,7)
EL,WL=(9,7),(2,7)
ROOM="Ecruteak Route 38 Gatehouse Clean-Room QA"
DIM=(12,10)
RUBY="qa/unified_campaign/JohtoEcruteakR38GateCheck.rb"
HARNESS="Data/blue-johto-ecruteak-r38-gate.rb"
MODULE="JohtoEcruteakR38GateCheck"
SCHEMA=44
STATUS="WINDOWS_REGIONAL_JOHTO_ECRUTEAK_R38_NATIVE_GATED_CONNECTOR_ROUNDTRIP_PASSED_NOT_RELEASE_APPROVED"
PHASES=("ECRUTEAK_R38_AUTHORED_APPROACH","ECRUTEAK_R38_COLD_REFUSALS",
        "ECRUTEAK_R38_NATIVE_GATE_TO_ROUTE","R38_NATIVE_PRIOR_FOG_ROUTE_CALLBACK",
        "R38_ECRUTEAK_NATIVE_RETURN")
STORY="scripts/regions/JohtoOlivineCianwood.rb"
STORY_BLOB="695c2bc623eed2cb3458f2839834bb4c7c3547a0"
SCRIPT="Data/blue-johto-ecruteak-r38-story.rb"
PRIOR_RUBY="qa/unified_campaign/JohtoOlivineGymColdCheck.rb"
LEDGER="docs/MAPIDS_REGISTRO_CENTRAL.md"
LEDGER_BLOB="906d03691d8cec1da8d504fcd5fb33537b3c209e"
ART="Graphics/Tilesets/Inside.png"
ART_BLOB="a100dfb30a821539cb4d9b7c78aa7ff96044c327"
GUARD='BlueJohtoOlivineCianwood.progress&.fetch("ecruteak_visited",false)==true && BlueJohtoOlivineCianwood.earned?("FOG")'
CALL="BlueJohtoOlivineCianwood.route38"
PRIOR={"ecruteak_arrival":{"run":46723233667,"commit":"1f9751edb119e4a6352716f05670be4c8a782ff5"},
       "regional_fog":{"run":46767090158,"commit":"ec40636570cb16a533b18dfaa2ed4b5d625debbc"},
       "r38_land_context":{"run":46781563284,"commit":"4679a3c66154cde0dee6439b1846506716a8c06c"},
       "regional_qa_branch":{"run":46789828476,"job":143149117185,"commit":"6db283c195f16b462b17ba010c7daa6380fcad2e",
         "harness_git_blob":"d353822926607411854d3357513d739568712550"}}
ORIGIN="https://github.com/pret/pokeheartgold/blob/1bb969ba758933a0bc319bbf4017ea0a2ffda588/"
SCOPE={"route34_started_on_previously_verified_apron":False,"authored_outdoors_no_terrain_changes":True,
       "clean_room_gatehouse_not_authored_hgss_map":True,"author_existing_doors_and_pavement":[CD,CP,RD,RP],
       "hgss_authentic_exit_points":[EAST,WEST],
       "existing_project_route38_callback_fog_and_ecruteak_visit":True,
       "prior_receipts_synthetic_context_no_battle_replayed":True,"no_hm03_or_lighthouse_cianwood_claim":True,
       "source_references":{ORIGIN+"files/fielddata/eventdata/zone_event/"+n+".json":h for n,h in (
        ("075_T27","8f6fae4c4491b5611057f866564c010d09cd04b2"),("039_R38","6a43197c9dfee225e214f1e059c53dcd75d2375b"),
        ("166_R38R0101","24e849f612995791b6a16746b7810d33d7e11ab4"))},
       "inside_art_git_blob":ART_BLOB,"central_ledger_reviewed_git_blob":LEDGER_BLOB}

def audit(grids,rows):
    g=a.g; c,p=(grids[k] for k in (CITY,ROUTE))
    relevant=[x for x in rows if {CITY,ROUTE}&{x["from_id"],x["to_id"]}]
    expected=[e.SOURCE_ROW,*e.EXCLUDED[1:],r.SOURCE_ROW]
    REQUIRE(len(relevant)==4 and all(x in relevant for x in expected) and
        all({CITY,ROUTE}!={x["from_id"],x["to_id"]} for x in relevant),"Conexões fonte mudaram.")
    REQUIRE([g.tile_stack(c,x) for x in (CD,CP)]+[g.tile_stack(p,x) for x in (RD,RP,MARK)]==
      [(1982,96),(96,),(1977,96),(96,),(96,)] and
      [g.walk(c,x,(CD,)).get(y) for x,y in ((HOME,CP),(CP,HOME))]==[25,25] and
      [g.walk(p,x,(RD,)).get(y) for x,y in ((r.APRON,RP),(RP,r.APRON))]==[68,68] and
      [g.walk(c,CP).get(CD),g.walk(p,RP).get(RD),g.walk(p,RP).get(MARK)]==[1,1,1],
      "Soleiras autorais ou continuidades secas mudaram.")
    REQUIRE(not any(x==0 for x,_ in g.walk(c,HOME)) and
            not any(x==p.width-1 for x,_ in g.walk(p,r.APRON)),"Não presumir passagem pelo limite cru.")
    return []

def mount(game,stage,rows,serialize):
    payload,before,old,widths=gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)
    orig=loads(a.o.read(game,a.o.INFOS)); manifest=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    REQUIRE(not any(x["symbol"]=="JOHTO_ROUTE_38_GATE" for x in manifest["maps"]),"Revisar interior autoral novo.")
    ids=a.select_pair(a.o.native_claims(game,orig),{x["destination_id"] for x in manifest["maps"]},count=3)
    REQUIRE(ids[:2]==old,"Recorte efêmero divergiu.")
    c,rid,g=ids; rel={k:f"Data/Map{k:03d}.rxdata" for k in ids}
    maps={k:loads(payload[rel[k]]) for k in (c,rid)}
    originals={k:deepcopy(m.attrs) for k,m in maps.items()}
    room=maps[g]=deepcopy(maps[c])
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try: from build_johto_violet_stage11 import tile,table_values
    finally: sys.path.pop(0)
    tiles=loads(payload[a.o.TILES]); tid=26
    REQUIRE(text(tiles[tid].attrs["@tileset_name"])=="Inside","Tileset do vestíbulo mudou.")
    _,f=table_values(tiles[tid].attrs["@passages"].data,dimension=1)
    w,h=DIM
    floor=(tile(88,0),tile(88,1)); wall=tile(190,0)
    REQUIRE([f[i]&15 for i in (*floor,wall)]==[0,0,15],"Passabilidade stock mudou.")
    cells=[floor[(x+y)%2] if 1<=x<=10 and 5<=y<=8 else wall for y in range(h) for x in range(w)]+[0]*(2*w*h)
    room.attrs.update({"@width":w,"@height":h,"@tileset_id":tid,"@events":{},"@encounter_list":[],
        "@autoplay_bgm":False,"@autoplay_bgs":False,"@data":RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
        struct.pack(f"<{len(cells)}H",*cells))})
    for name in ("@bgm","@bgs"):
        if isinstance(room.attrs.get(name),RubyObject): room.attrs[name].attrs["@name"]=b""
    geom=a.g.Ground(room,tiles)
    REQUIRE([a.g.walk(geom,EL).get(WEST),a.g.walk(geom,WL).get(EAST)]==[8,8] and
            len(a.g.walk(geom,EL))==40,"Portaria abriu espaço inesperado.")
    def op(code,depth,*x):
        return ruby("RPG::EventCommand",code=code,indent=depth,parameters=list(x))
    def add(n,i,p,pg):
        maps[n].attrs["@events"][i]=ruby("RPG::Event",id=i,name=f"JH_R38_GATE_QA_{i}".encode(),
                                            x=p[0],y=p[1],pages=[pg])
    for n,i,p,dst,arr,facing in ((c,1,CD,g,EL,4),(g,1,WEST,rid,RP,4),
                                 (rid,1,RD,g,WL,6),(g,2,EAST,c,CP,6)):
        pg=page(warp=(dst,*arr),touch=True)
        pg.attrs["@list"]=[op(111,0,12,GUARD.encode()),op(201,1,0,dst,*arr,facing,0),
                            op(0,1),op(412,0),op(0,0)]
        add(n,i,p,pg)
    add(rid,2,MARK,page(script=CALL,touch=True))
    for k,m in maps.items():
        if k!=g:
            REQUIRE(all(v==m.attrs[f] for f,v in originals[k].items() if f!="@events"),
                    "Terreno/atributos originais alterados.")
        payload[rel[k]]=marshal(m,classes)
        REQUIRE(loads(payload[rel[k]])==m,"Serialização nativa divergiu.")
    REQUIRE(a.o.read(game,rel[g],optional=True) is None,"Portaria ocuparia um mapa nativo.")
    before[rel[g]]=None
    info=loads(payload[a.o.INFOS]); n=deepcopy(info[c]); n.attrs.update({"@name":ROOM.encode(),"@parent_id":c})
    info[g]=n; payload[a.o.INFOS]=serialize(info)
    REQUIRE(loads(payload[a.o.INFOS])==info,"Índice efêmero divergiu.")
    return payload,before,ids,widths

def additional_files(game):
    for path,sha in ((STORY,STORY_BLOB),(LEDGER,LEDGER_BLOB),
                     (PRIOR_RUBY,PRIOR["regional_qa_branch"]["harness_git_blob"])):
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{path}")==sha,"Fonte/recibo fora da revisão: "+path)
    REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{ART}")==ART_BLOB and
            a.ci.run_git(game,"hash-object","--no-filters",ART)==ART_BLOB,"Arte stock da portaria divergiu.")
    data=subprocess.run(["git","cat-file","blob",STORY_BLOB],cwd=a.ci.ROOT,check=True,capture_output=True,timeout=10).stdout
    REQUIRE(b"def self.route38" in data and len(data)<16000,"Roteiro original não encontrado.")
    out=a.story.checked_story(a.ci.ROOT,a.ci.run_git); del out["Data/blue-johto-well-azalea.rb"]
    return {**out,SCRIPT:data}

def regional_pbs(ids):
    return {a.LOCAL_PBS_METADATA:"".join(f"[{i:03d}]\nName = {name}\nOutdoor = {out}\n" for i,name,out in
        zip(ids,(SPEC[0][2],SPEC[1][2],ROOM),("true","true","false"),strict=True)).encode()}

def preserve_tables(old,new,om,nm,ids):
    REQUIRE(new==old and not any({l[0],l[3]}&set(ids) for l in old) and
        set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
        [(text(nm[k].attrs["@real_name"]),nm[k].attrs["@outdoor_map"]) for k in ids]==
        [(SPEC[0][2],True),(SPEC[1][2],True),(ROOM,False)],"Metadados ou costuras globais divergem.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return ("JOHTO_ECR_R38_GATE_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1500 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==11 and ls[:2]==["JOHTO_ECR_R38_GATE_RESULT_V1",token] and
      all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    c,rid,g=ids
    expected=[[c,*HOME],[25,1,1,1,1,1,8,1,1,1,1,1,8,25],
      [c,*CD,0,c,*CD,0],[c,*CD,g,*EL],[g,*WEST,rid,*RP],
      [rid,*MARK,1,1,1,2],[rid,*RD,g,*WL],[g,*EAST,c,*CP],[c,*HOME,76,76,0,0]]
    REQUIRE([list(map(int,s.split(","))) for s in ls[2:]]==expected,"Recibo não comprovou ida, volta e guardas nativas.")
    return {"cold_no_visit_or_fog_refusal":True,"visited_without_fog_refusal":True,"native_player_touch_transfers":4,
            "native_route38_original_callback_once":True,"native_walk_steps":76,"synthetic_autosaves":0,
            "candidate_gatehouse_not_release":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as x:
        print("Johto Ecruteak/R38 não completou: "+str(x),file=sys.stderr)
        sys.exit(1)
