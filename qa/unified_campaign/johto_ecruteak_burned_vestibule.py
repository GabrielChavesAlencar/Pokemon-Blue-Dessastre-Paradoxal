"""Native exterior and bounded clean-room Burned Tower entrance; no rival installed."""
from copy import deepcopy
import json
import re
import struct
import subprocess
import sys

from qa.unified_campaign import johto_r37_ecruteak_native as prev
from server.ruby_marshal import RubyData, RubyObject, loads, text

gold=prev.gold
a=prev.a
REQUIRE=a.REQUIRE
CITY=prev.CITY
SPEC=(prev.SPEC[1],)
CONNECTION_COUNT=0
SOURCE_ROW=None
HOME=prev.WAY
DOOR,STREET=(25,32),(25,33)
EXIT,LAND,INTRO,INNER=(15,26),(15,25),(15,24),(15,23)
LEGS=[40,1,1,1,1,1,1,2,40]
STEPS=sum(LEGS)
ROOM="Burned Tower Entrance Vestibule QA"
DIM=(21,28)
TILESET=13
STOCK_ART="Graphics/Tilesets/Graveyard tower interior.png"
STOCK_ART_BLOB="a1111c5b417b9e395c9fd20ed5fe98efcac6035d"
ENTRY_GUARD='BlueJohtoEcruteak.progress&.fetch("ecruteak_visited",false)==true'
INTRO_CB="BlueJohtoEcruteak.burned_tower"
V25_BLOB="5d8fb917f26ee7ba5657ad43eb8da2cc64f55062"
PHASES=("BURNED_TOWER_EXACT_CITY_FACADE","BURNED_TOWER_BEFORE_ARRIVAL_REFUSAL",
        "BURNED_TOWER_NATIVE_VESTIBULE_ENTRY","BURNED_TOWER_FIRST_ORIGINAL_TOUCH",
        "BURNED_TOWER_BACKEND_STAYS_FAIL_CLOSED","BURNED_TOWER_TOUCH_DOES_NOT_REPEAT",
        "BURNED_TOWER_EXACT_EXIT_AND_RETURN")
HARNESS="Data/blue-johto-ecruteak-burned-vestibule.rb"
RUBY="qa/unified_campaign/JohtoEcruteakBurnedVestibuleCheck.rb"
MODULE="JohtoEcruteakBurnedVestibuleCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_BURNED_TOWER_NATIVE_VESTIBULE_INTRO_AND_RETURN_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=26
PREV=prev.prev
PRIOR={"native_ecruteak_arrival":{"run":46723233667,"job":142914046309,
       "commit":"1f9751edb119e4a6352716f05670be4c8a782ff5","harness_git_blob":V25_BLOB,"marker":prev.STATUS},
       "native_plain":{"run":46694568613,"commit":"c23d422aa980786de507ca39366eef11175747ac"}}
SCOPE={"source_topology_references":{
       PREV.ORIGIN+"files/fielddata/eventdata/zone_event/075_T27.json":"8f6fae4c4491b5611057f866564c010d09cd04b2",
       PREV.ORIGIN+"files/fielddata/eventdata/zone_event/005_D18R0101.json":"7a51dbca1dd77c7beff42225bce21b67f3229223"},
       "route34_started_on_previously_verified_apron":False,"starts_from_verified_ecruteak_south_road":True,
       "tower_entrance_clean_room_vestibule_not_imported_room":True,
       "stock_tiles_png_git_blob":STOCK_ART_BLOB,
       "only_hgss_canonical_return_threshold_used_not_canonical_room_geometry":list(EXIT),
       "rival_backend_probe_direct_not_physical_actor_or_battle":True,
       "ecruteak_or_tower_complete":False,"no_tower_full_1f_or_b1f_mounted":True,
       "no_beasts_gym_fog_surf_bill_or_healing":True}


def audit(grids,rows):
    g=a.g;r=grids[CITY]
    edges=[p for p in rows if CITY in (p["from_id"],p["to_id"])]
    REQUIRE(len(edges)==3 and prev.SOURCE_ROW in edges and all(p in edges for p in prev.EXCLUDED[1:]),
            "Saídas documentadas da cidade mudaram.")
    REQUIRE([g.tile_stack(r,p) for p in (HOME,DOOR,STREET,(26,32),(25,31),(25,35))]==
            [(130,),(396,),(1740,396),(1733,396),(1724,396),(711,449,396)] and
            not g.allows(r,(26,32),0) and not g.allows(r,(25,31),0),"Fachada e escada donadoras divergiram.")
    REQUIRE([g.walk(r,HOME,(DOOR,)).get(STREET),g.walk(r,STREET).get(DOOR),
             g.walk(r,STREET,(DOOR,)).get(HOME)]==[40,1,40],"Caminho original da fachada mudou.")
    return []


def interior(flags):
    w,h=DIM
    REQUIRE(tuple(flags[t]&15 for t in (384,408,409))==(15,0,0),"Tiles do vestíbulo não colidem.")
    floor=(408,409)
    cells=[floor[(x+y)%2] if 12<=x<=18 and 22<=y<=26 else 384 for y in range(h) for x in range(w)]
    cells+=[0]*(2*w*h)
    return struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells)


def mount(game,stage,rows,serialize):
    payload,before,old,widths=gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)
    manifest=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    orig=loads(a.o.read(game,a.o.INFOS))
    ids=a.select_pair(a.o.native_claims(game,orig),{row["destination_id"] for row in manifest["maps"]})
    REQUIRE(ids[:1]==old,"Slot da cidade mudou.")
    city,room=ids
    city_path,room_path=[f"Data/Map{x:03d}.rxdata" for x in ids]
    model=loads(payload[city_path]); original=deepcopy(model.attrs)
    tower=deepcopy(model)
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import table_values
    finally:
        sys.path.pop(0)
    tiles=loads(payload[a.o.TILES])
    REQUIRE(text(tiles[TILESET].attrs["@tileset_name"])=="Graveyard tower interior","Arte stock da torre mudou.")
    _,flags=table_values(tiles[TILESET].attrs["@passages"].data,dimension=1)
    tower.attrs.update({"@width":DIM[0],"@height":DIM[1],"@tileset_id":TILESET,"@events":{},
                        "@data":RubyData("Table",interior(flags))})
    for sound in ("@bgm","@bgs"):
        if isinstance(tower.attrs.get(sound),RubyObject):
            tower.attrs[sound].attrs["@name"]=b""
    g=a.g
    ground=g.Ground(tower,tiles)
    REQUIRE([g.walk(ground,p).get(q) for p,q in ((LAND,INTRO),(INTRO,INNER),(INNER,INTRO),(INTRO,EXIT))]==
            [1,1,1,2] and not g.allows(ground,(15,21),0),"Vestíbulo ou limite interno mudou.")
    def op(code,depth,*args):
        return ruby("RPG::EventCommand",code=code,indent=depth,parameters=list(args))
    def add(m,i,xy,p,label):
        m.attrs["@events"][i]=ruby("RPG::Event",id=i,name=label.encode(),x=xy[0],y=xy[1],pages=[p])
    door=page(warp=(room,*LAND),touch=True)
    door.attrs["@list"]=[op(111,0,12,ENTRY_GUARD.encode()),op(201,1,0,room,*LAND,8,0),op(0,1),op(412,0),op(0,0)]
    add(model,1,DOOR,door,"JH_ECR_BURNED_QA_ENTRY")
    add(tower,1,EXIT,page(warp=(city,*STREET),touch=True),"JH_ECR_BURNED_QA_EXIT")
    add(tower,2,INTRO,page(script=INTRO_CB,touch=True),"JH_ECR_BURNED_QA_INTRO")
    REQUIRE(all(v==model.attrs[k] for k,v in original.items() if k!="@events") and
            a.o.read(game,room_path,optional=True) is None,"Sala/porta alterou dados nativos.")
    before[room_path]=None
    for rel,n in ((city_path,model),(room_path,tower)):
        payload[rel]=marshal(n,classes)
        REQUIRE(loads(payload[rel])==n,"Sala QA não serializou.")
    info=loads(payload[a.o.INFOS])
    REQUIRE(set(info)-set(orig)=={city},"Índice de mapas incompatível.")
    row=deepcopy(info[city]); row.attrs.update({"@name":ROOM.encode(),"@parent_id":city})
    info[room]=row; payload[a.o.INFOS]=serialize(info)
    REQUIRE(loads(payload[a.o.INFOS])==info,"Índice QA não serializou.")
    return payload,before,ids,widths


def additional_files(game):
    REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{STOCK_ART}")==STOCK_ART_BLOB and
            a.ci.run_git(game,"hash-object","--no-filters",STOCK_ART)==STOCK_ART_BLOB and
            a.o.read(game,STOCK_ART,limit=64_000).startswith(b"\x89PNG\r\n\x1a\n"),
            "Arte stock do vestíbulo ausente ou divergente.")
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{PREV.ECR_REL}")==PREV.ECR_BLOB and
            a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==V25_BLOB,"Roteiro/prova anterior divergiu.")
    original=subprocess.run(["git","cat-file","blob",PREV.ECR_BLOB],cwd=a.ci.ROOT,capture_output=True,
                            check=True,timeout=10).stdout
    REQUIRE(0<len(original)<24000 and b"def self.burned_tower" in original and b"def self.tower_rival" in original,
            "Roteiro original da torre não está disponível.")
    pinned=a.story.checked_story(a.ci.ROOT,a.ci.run_git)
    del pinned["Data/blue-johto-well-azalea.rb"]
    return {**pinned,PREV.ECR_LOAD:original}


def regional_pbs(ids):
    c,r=ids
    return {a.LOCAL_PBS_METADATA:f"[{c:03d}]\nName = {SPEC[0][2]}\nOutdoor = true\n[{r:03d}]\nName = {ROOM}\nOutdoor = false\n".encode()}


def preserve_tables(old,new,om,nm,ids):
    REQUIRE(isinstance(old,list) and new==old and all(len(row)==6 and not ({row[0],row[3]}&set(ids)) for row in old),
            "Conexão fora da proposta foi compilada.")
    REQUIRE(isinstance(om,dict) and isinstance(nm,dict) and set(nm)-set(om)==set(ids) and
            all(nm.get(n)==m for n,m in om.items()) and all(text(nm[n].attrs["@real_name"])==name and
            nm[n].attrs["@outdoor_map"] is outdoor for n,name,outdoor in zip(ids,(SPEC[0][2],ROOM),(True,False),strict=True)),
            "Metadata regional não corresponde.")


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return ("JOHTO_ECR_BURNED_VESTIBULE_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode()


def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo da torre inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==11 and ls[:2]==["JOHTO_ECR_BURNED_VESTIBULE_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),
            "Wire da torre inválido.")
    c,r=ids
    expect=[[c,*HOME],LEGS,[c,*DOOR,0],[c,*DOOR,r,*LAND],[r,*INNER],[1,1,0,1],[0,0,0,0],
            [r,*EXIT,c,*STREET],[c,*HOME,STEPS,STEPS,0]]
    REQUIRE([list(map(int,w.split(","))) for w in ls[2:]]==expect,"Não provou porta, visita única e recusa de backend.")
    return {"native_player_touch_transfers":2,"native_burned_tower_intro_touch_count":2,
            "native_burned_tower_intro_on_first_touch_only":True,"native_tower_backend_guard_refused":True,
            "rival_or_beasts_triggered":False,"native_walk_steps":STEPS,"ecruteak_exact_south_return":True,
            "synthetic_autosaves":0}


if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional vestíbulo Burned Tower não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
