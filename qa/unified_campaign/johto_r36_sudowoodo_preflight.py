"""Prove the untouched Sudowoodo callback refuses to clear the native west choke."""
from copy import deepcopy
import re
import subprocess
import sys

from qa.unified_campaign import johto_national_park_east as east
from server.ruby_marshal import loads, text

gold=east.gold
a=east.a
flower=east.south.r35.flower
REQUIRE=a.REQUIRE
SPEC=(east.SPEC[1],)
SOURCE_ROW=None
CONNECTION_COUNT=0
HOME=east.ROUTE_APRON
STANCE,OTHER_STANCE=east.CLOSE_FROM
ACTOR=east.HOLD[1]
FENCE=east.HOLD[0]
SPRITE="Followers/SUDOWOODO"
GRAPHIC="Graphics/Characters/"+SPRITE+".png"
ART_BLOB="5486699d9e0820ffb7db963370043a2afab65630"
STOCK_SCRIPTS_BLOB="0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35"
SCRIPT="BlueJohtoGoldenrod.sudowoodo"
LEGS=[25,1,26]
STEPS=sum(LEGS)
HARNESS="Data/blue-johto-r36-sudowoodo-preflight.rb"
RUBY="qa/unified_campaign/JohtoR36SudowoodoPreflightCheck.rb"
MODULE="JohtoR36SudowoodoPreflightCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_SUDOWOODO_ORIGINAL_CALLBACK_FAIL_CLOSED_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=22
PRIOR={"protected_route36_west":{"run":46705856792,"commit":"35874e2342bda55d7ba6bc3b35398f0425e0ee94"},
       "flower_reward":{"run":46697161211,"attempt":2,"commit":"3a50b42eaefb7eb7570922f4a658cf65a1836c8a"}}
PHASES=("R36_SUDOWOODO_PHYSICAL_APPROACH","R36_SUDOWOODO_DENY_WITHOUT_PLAIN",
        "R36_SUDOWOODO_DENY_WITHOUT_FLOWER_FLAG","R36_SUDOWOODO_NATIVE_ITEM_SETUP",
        "R36_SUDOWOODO_DENY_WITHOUT_READY_MARKER","R36_SUDOWOODO_LEGACY_API_MISSING",
        "R36_SUDOWOODO_BOTH_ROAD_LANES_STAY_CLOSED","R36_SUDOWOODO_WEST_RETURN")
SCOPE={"source_topology_references":{
        east.ORIGIN+"files/fielddata/eventdata/zone_event/037_R36.json":"3671dfed9cbf8dba4e1bc28b6dc60665d7b109c3",
        east.ORIGIN+"files/fielddata/script/scr_seq/scr_seq_0243_R36.s":"c81e5627b527e5e5690011cabb93ff4948defcaa"},
       "route34_started_on_previously_verified_apron":False,
       "starts_at_previously_verified_route36_west_apron":True,
       "stock_route36_uses_proposed_sudowoodo_position_not_hgss_geometry":True,
       "stock_decades_sudowoodo_overworld_sprite_git_blob":ART_BLOB,
       "stock_decades_scripts_git_blob":STOCK_SCRIPTS_BLOB,
       "escaped_or_lost_native_battle_tested":False,"sudowoodo_watering_battle_or_capture_tested":False,
       "readiness_marker_and_plain_are_only_fixture_inputs":True,
       "flower_item_setup_calls_original_reward_not_flower_map_replay":True,
       "route36_east_side_or_ecruteak_playability_validated":False}


def audit(grids,rows):
    r=grids[east.R36]
    g=a.g
    links=[p for p in rows if east.R36 in (p["from_id"],p["to_id"])]
    REQUIRE(len(links)==2 and all(p in links for p in east.SOURCE_EXCLUDED),"Arestas originais da R36 mudaram.")
    REQUIRE(r.shape==SPEC[0][3] and [g.tile_stack(r,p) for p in
            (HOME,STANCE,OTHER_STANCE,ACTOR,FENCE,(46,12))]==
            [(670,124),(669,100),(98,),(678,124),(670,116),(1019,96)],
            "Pátio, gargalo ou grade pinada divergiu.")
    hold=[ACTOR,FENCE]
    REQUIRE([g.walk(r,HOME,hold).get(STANCE),g.walk(r,STANCE,hold).get(OTHER_STANCE),
             g.walk(r,OTHER_STANCE,hold).get(HOME)]==LEGS and
            east.FAR in g.walk(r,HOME) and east.FAR not in g.walk(r,HOME,hold),
            "Percurso verdadeiro contornaria o bloqueio de duas faixas.")
    return []


def mount(game,stage,rows,serialize):
    payload,before,ids,widths=gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)
    slot,=ids
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    rel=f"Data/Map{slot:03d}.rxdata"
    model=loads(payload[rel])
    pre=deepcopy(model.attrs)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import table_values
    finally:
        sys.path.pop(0)
    attrs=loads(payload[a.o.TILES])[model.attrs["@tileset_id"]].attrs
    REQUIRE(tuple(table_values(attrs[k].data,dimension=1)[1][east.FENCE]
            for k in ("@passages","@priorities","@terrain_tags"))==(15,0,0),"Grade provisória perdeu colisão.")
    tree=page(script=SCRIPT,sprite=SPRITE)
    tree.attrs.update({"@direction_fix":True,"@walk_anime":False})
    tree.attrs["@graphic"].attrs["@direction"]=4
    fence=page(script="nil")
    fence.attrs["@graphic"].attrs["@tile_id"]=east.FENCE
    fence.attrs["@list"]=fence.attrs["@list"][-1:]
    for n,xy,pg,name in ((1,ACTOR,tree,b"JH_R36_QA_SUDOWOODO"),(2,FENCE,fence,b"JH_R36_QA_TEMP_HOLD")):
        model.attrs["@events"][n]=ruby("RPG::Event",id=n,name=name,x=xy[0],y=xy[1],pages=[pg])
    REQUIRE(all(v==model.attrs[k] for k,v in pre.items() if k!="@events"),"Interação mudou terreno doador.")
    payload[rel]=marshal(model,classes)
    REQUIRE(loads(payload[rel])==model,"Evento regional fechado não serializou.")
    return payload,before,ids,widths


def additional_files(game):
    for rel,blob in {GRAPHIC:ART_BLOB,a.SCRIPTS:STOCK_SCRIPTS_BLOB,flower.NATIVE_ITEM:flower.ITEM_BLOB}.items():
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==blob and
                a.ci.run_git(game,"hash-object","--no-filters",rel)==blob,"Fonte nativa de Sudowoodo alterada.")
    REQUIRE(a.o.read(game,GRAPHIC,limit=100_000).startswith(b"\x89PNG\r\n\x1a\n"),"Arte nativa inválida.")
    flower.verify_item(a.o.read(game,flower.NATIVE_ITEM,limit=500_000))
    rel,sha=a.ilex.GOLDENROD,a.ilex.GOLDENROD_BLOB
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{rel}")==sha,"Roteiro de Sudowoodo alterado.")
    script=subprocess.run(["git","cat-file","blob",sha],cwd=a.ci.ROOT,capture_output=True,check=True,timeout=10).stdout
    REQUIRE(0<len(script)<24000 and b"pbWildBattle(:SUDOWOODO, 20) == true" in script,
            "Roteiro original não é o mesmo.")
    pinned=a.story.checked_story(a.ci.ROOT,a.ci.run_git)
    del pinned["Data/blue-johto-well-azalea.rb"]
    return {**pinned,a.ilex.GOLDENROD_TARGET:script}


def regional_pbs(ids):
    n,=ids
    return {a.LOCAL_PBS_METADATA:f"[{n:03d}]\nName = {SPEC[0][2]}\nOutdoor = true\n".encode()}


def preserve_tables(old,new,om,nm,ids):
    n,=ids
    REQUIRE(isinstance(old,list) and new==old and all(len(r)==6 and n not in (r[0],r[3]) for r in old),
            "A compilação abriu conexão fora do teste.")
    REQUIRE(isinstance(om,dict) and isinstance(nm,dict) and set(nm)-set(om)=={n} and
            all(nm.get(k)==v for k,v in om.items()) and text(nm[n].attrs["@real_name"])==SPEC[0][2] and
            nm[n].attrs["@outdoor_map"] is True,"Metadata da R36 fora do recorte.")


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token regional inválido.")
    return ("JOHTO_R36_SUDOWOODO_CONFIG_V1\n"+token+"\n"+str(ids[0])+"\n").encode("ascii")


def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo do bloqueio inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==10 and lines[:2]==["JOHTO_R36_SUDOWOODO_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),
            "Wire do bloqueio inválido.")
    n,=ids
    trials=[0,0,0,0,0, 1,0,0,0,0, 1,1,1,0,0, 1,1,1,1,0]
    exp=[[n,*HOME],LEGS,[n,*STANCE],trials,[0,1,1,1],[n,*STANCE,6,*ACTOR,n,*OTHER_STANCE,6,*FENCE],
         [n,*HOME,STEPS+2,STEPS,2,0],[0,0,1]]
    REQUIRE([list(map(int,row.split(","))) for row in lines[2:]]==exp,
            "Não comprovou API ausente, callback original fechado ou retorno.")
    return {"original_sudowoodo_callback_calls":4,"original_sudowoodo_callback_refusals":4,
            "legacy_pbWildBattle_available":False,"native_WildBattle_start_core_available":True,
            "original_flower_reward_granted_bottle_in_fixture":True,"exact_sudowoodo_marker_fixture_present":True,
            "native_walk_steps":STEPS,"native_step_callbacks":STEPS+2,"native_route36_east_hold_bumps":2,
            "native_sudowoodo_battles":0,"sudowoodo_progress_flag_set":False,"route36_east_opened":False,
            "synthetic_autosaves":0}


if __name__=="__main__":
    try:
        gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional Sudowoodo (fechado) não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
