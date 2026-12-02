"""Paired authored Ecruteak/R42 thresholds with a bounded new QA connector."""
from copy import deepcopy
import json,re,struct,subprocess,sys
from qa.unified_campaign import johto_r37_ecruteak_native as e
from qa.unified_campaign import johto_r38_r39_native as r
from server.ruby_marshal import RubyData,RubyObject,loads,text

a,gold,REQUIRE=r.a,r.gold,r.REQUIRE
SPEC=(e.SPEC[1],(127,"JOHTO_ROUTE_42","Route 42 Regional QA",(82,52),
      "d3a190b1b256f912a71baa90d42546dd78cf86100709d50e3dfacd1bbd0fdeff",
      "b6ab65c8e2ad4b2f460aae148d02f345d83976a953ce4df8bd218b6ec19e3ab7"))
CITY,ROUTE=84,127
SOURCE_ROW=None
CONNECTION_COUNT=0
HOME=(25,56)
CD,CP,RD,RP,MARK=(68,50),(67,50),(13,26),(14,26),(15,26)
EAST,WEST=(10,7),(1,7)
EL,WL=(9,7),(2,7)
ROOM="Ecruteak Route 42 Gatehouse Clean-Room QA"
DIM=(12,10)
RUBY="qa/unified_campaign/JohtoEcruteakR42GateCheck.rb"
HARNESS="Data/blue-johto-ecruteak-r42-gate.rb"
MODULE="JohtoEcruteakR42GateCheck"
SCHEMA=72
STATUS="WINDOWS_REGIONAL_JOHTO_ECRUTEAK_R42_NATIVE_GATED_CONNECTOR_ROUNDTRIP_PASSED_NOT_RELEASE_APPROVED"
PHASES=("ECRUTEAK_R42_AUTHORED_APPROACH","ECRUTEAK_R42_COLD_REFUSALS",
        "ECRUTEAK_R42_NATIVE_GATE_TO_ROUTE","R42_NATIVE_PRIOR_MINERAL_ROUTE_CALLBACK",
        "R42_ECRUTEAK_NATIVE_RETURN")
STORY="scripts/regions/JohtoMahogany.rb"
STORY_BLOB="bc8ad8fd1982e0b5893ed855a74fd0cc7a2de594"
SCRIPT="Data/blue-johto-ecruteak-r42-story.rb"
PRIOR_V25="qa/unified_campaign/JohtoR37EcruteakNativeCheck.rb"
PRIOR_V71="qa/unified_campaign/JohtoOlivineJasmineBattleCheck.rb"
LEDGER="docs/MAPIDS_REGISTRO_CENTRAL.md"
LEDGER_BLOB="906d03691d8cec1da8d504fcd5fb33537b3c209e"
ART="Graphics/Tilesets/Inside.png"
ART_BLOB="a100dfb30a821539cb4d9b7c78aa7ff96044c327"
GUARD='BlueJohtoMahogany.progress&.fetch("ecruteak_visited",false)==true && BlueJohtoMahogany.earned?("MINERAL")'
CALL="BlueJohtoMahogany.route42"
PRIOR={"ecruteak_arrival":{"run":46723233667,"job":142914046309,
       "commit":"1f9751edb119e4a6352716f05670be4c8a782ff5",
       "harness_git_blob":"5d8fb917f26ee7ba5657ad43eb8da2cc64f55062","marker":e.STATUS},
       "regional_mineral":{"run":46852689391,"job":143361194268,
       "commit":"9e062615d10f4e6f85c28ce7fb3aa5d977a3f6ca",
       "harness_git_blob":"28e0205472fda17fe5b8bdf8cf5d0217f30c1b1f",
       "marker":"WINDOWS_REGIONAL_JOHTO_OLIVINE_NATIVE_JASMINE_THREE_KOS_AND_REGIONAL_MINERAL_PASSED_NOT_RELEASE_APPROVED"}}
ORIGIN="https://github.com/pret/pokeheartgold/blob/1bb969ba758933a0bc319bbf4017ea0a2ffda588/"
SCOPE={"route34_started_on_previously_verified_apron":False,"authored_outdoors_no_terrain_changes":True,
       "clean_room_gatehouse_not_authored_hgss_map":True,"author_existing_doors_and_pavement":[CD,CP,RD,RP],
       "hgss_authentic_exit_points":[EAST,WEST],"hgss_original_exterior_warp_sources":[[415,175],[422,175]],
       "existing_project_route42_callback_mineral_and_ecruteak_visit":True,
       "prior_receipts_synthetic_context_no_battle_replayed":True,"no_surf_mt_mortar_mahogany_or_full_r42_claim":True,
       "source_references":{ORIGIN+"files/fielddata/eventdata/zone_event/"+n+".json":h for n,h in (
        ("075_T27","8f6fae4c4491b5611057f866564c010d09cd04b2"),("041_R42","a01bbca589b04a186e37b85bf85ccde9b0f230ec"),
        ("128_R42R0101","c57eec3bb433d285cb5094f6fcea87ff94823a29"))},
       "inside_art_git_blob":ART_BLOB,"central_ledger_reviewed_git_blob":LEDGER_BLOB}
LEGS=[48,1,1,1,1,1,1,1,8,1,1,1,1,1,8,48]
STEPS=sum(LEGS)

def audit(grids,rows):
    g=a.g; c,p=(grids[k] for k in (CITY,ROUTE))
    relevant=[x for x in rows if {CITY,ROUTE}&{x["from_id"],x["to_id"]}]
    expected=[e.SOURCE_ROW,*e.EXCLUDED[1:],
        dict(from_id=131,from_edge="West",from_offset=48,to_id=127,to_edge="East",to_offset=0),
        dict(from_id=87,from_edge="West",from_offset=0,to_id=127,to_edge="East",to_offset=0)]
    REQUIRE(len(relevant)==5 and all(x in relevant for x in expected) and
        all({CITY,ROUTE}!={x["from_id"],x["to_id"]} for x in relevant),"Conexões fonte mudaram.")
    facade=[(1977,96),(1978,124),(1979,124),(1980,124),(1981,124),(1982,96)]
    REQUIRE([g.tile_stack(c,(x,50)) for x in range(68,74)]==facade and
            [g.tile_stack(p,(x,26)) for x in range(8,14)]==facade and
            all(g.tile_stack(world,xy)==(96,) for world,xy in ((c,CP),(p,RP),(p,MARK))) and
            [g.walk(c,x,(CD,)).get(y) for x,y in ((HOME,CP),(CP,HOME))]==[48,48] and
            [g.walk(c,CP).get(CD),g.walk(p,RP).get(RD),g.walk(p,RP).get(MARK)]==[1,1,1],
            "Soleiras autorais ou continuidades secas mudaram.")
    REQUIRE(not any(x==c.width-1 for x,_ in g.walk(c,HOME)) and
            not any(x in (0,p.width-1) for x,_ in g.walk(p,RP)),
            "Setores não podem contornar a portaria nem alcançar Mahogany a seco.")
    return []

def mount(game,stage,rows,serialize):
    payload,before,old,widths=gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)
    orig=loads(a.o.read(game,a.o.INFOS)); manifest=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    REQUIRE(not any(x["symbol"]=="JOHTO_ROUTE_42_GATE" for x in manifest["maps"]),"Revisar interior autoral novo.")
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
        maps[n].attrs["@events"][i]=ruby("RPG::Event",id=i,name=f"JH_R42_GATE_QA_{i}".encode(),
                                            x=p[0],y=p[1],pages=[pg])
    for n,i,p,dst,arr,facing in ((c,1,CD,g,WL,6),(g,1,EAST,rid,RP,6),
                                 (rid,1,RD,g,EL,4),(g,2,WEST,c,CP,4)):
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
                     (PRIOR_V25,PRIOR["ecruteak_arrival"]["harness_git_blob"]),
                     (PRIOR_V71,PRIOR["regional_mineral"]["harness_git_blob"])):
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{path}")==sha,"Fonte/recibo fora da revisão: "+path)
    REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{ART}")==ART_BLOB and
            a.ci.run_git(game,"hash-object","--no-filters",ART)==ART_BLOB,"Arte stock da portaria divergiu.")
    data=subprocess.run(["git","cat-file","blob",STORY_BLOB],cwd=a.ci.ROOT,check=True,capture_output=True,timeout=10).stdout
    REQUIRE(b"def self.route42" in data and len(data)<16000,"Roteiro original não encontrado.")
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
    return ("JOHTO_ECR_R42_GATE_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1500 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==11 and ls[:2]==["JOHTO_ECR_R42_GATE_RESULT_V1",token] and
      all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    c,rid,g=ids
    expected=[[c,*HOME],LEGS,
      [c,*CD,0,c,*CD,0,c,*CD,0],[c,*CD,g,*WL],[g,*EAST,rid,*RP],
      [rid,*MARK,1,1,1,2],[rid,*RD,g,*EL],[g,*WEST,c,*CP],[c,*HOME,STEPS,STEPS,0,0]]
    REQUIRE([list(map(int,s.split(","))) for s in ls[2:]]==expected,"Recibo não comprovou ida, volta e guardas nativas.")
    return {"cold_both_prerequisites_and_each_single_prerequisite_refused":True,"native_player_touch_transfers":4,
            "native_route42_original_callback_once":True,"native_walk_steps":STEPS,"synthetic_autosaves":0,
            "candidate_gatehouse_not_release":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as x:
        print("Johto Ecruteak/R42 não completou: "+str(x),file=sys.stderr)
        sys.exit(1)
