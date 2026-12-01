"""Bounded Burned Tower ladder and B1F landing, no awakening or full floor."""
from copy import deepcopy
import json
import re
import struct
import subprocess
import sys
from qa.unified_campaign import johto_burned_rival_native as silver
from server.ruby_marshal import RubyData, loads, text

old=silver.old
gold=silver.gold
a=silver.a
REQUIRE=a.REQUIRE
SPEC=silver.SPEC
CONNECTION_COUNT=0
SOURCE_ROW=None
PREVIOUS_BLOB="f040308dc4e626ae162debbcf91fd42037de70b0"
GUARD='BlueJohtoEcruteak.progress&.fetch("burned_tower_rival_defeated",false)==true'
STAIR,UP,EXIT,LAND,WAY=(22,16),(23,16),(23,16),(23,17),(21,17)
DIM=(25,19)
ROOM="Burned Tower B1F Landing QA"
STEPS=10
LEGS=[1,1,1,1,2,3,1]
RUBY="qa/unified_campaign/JohtoBurnedB1FLandingCheck.rb"
HARNESS="Data/blue-johto-burned-b1f-landing.rb"
HELPER="Data/blue-johto-burned-b1f-helper.rb"
MODULE="JohtoBurnedB1FLandingCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_BURNED_TOWER_B1F_NATIVE_LANDING_AND_RETURN_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=28
PRIOR={"native_silver_v0":{"run":46733274522,"job":142950164206,
    "commit":"8751bd777264e447634b1e172722cce237c0380e","harness_git_blob":PREVIOUS_BLOB,"marker":silver.STATUS}}
PHASES=("BURNED_B1F_LADDER_BEFORE_SILVER_REFUSED","BURNED_B1F_NATIVE_DESCENT",
        "BURNED_B1F_LANDING_WALK","BURNED_B1F_NATIVE_RETURN")
SCOPE={"route34_started_on_previously_verified_apron":False,
   "bounded_clean_room_b1f_landing_not_imported_floor":True,
   "seeded_only_prior_v27_silver_actual_win_after_negative":True,
   "one_documented_b1f_exit_installed_second_exit_out_of_scope":True,
   "no_new_silver_battle_beasts_eusine_roaming_capture_or_morty":True,
   "source_topology_references":{old.PREV.ORIGIN+"files/fielddata/eventdata/zone_event/"+p:h for p,h in {
        "005_D18R0101.json":"7a51dbca1dd77c7beff42225bce21b67f3229223",
        "204_D18R0102.json":"150ac6c065b07b37e792c938509c13d80a9acf71"}.items()}}

def mount(game,stage,rows,serialize):
    payload,before,pair,widths=silver.mount(game,stage,rows,serialize)
    manifest=json.loads(a.o.read(stage,"johto-stage.json",limit=500_000))
    orig=loads(a.o.read(game,a.o.INFOS))
    ids=a.select_pair(a.o.native_claims(game,orig),{p["destination_id"] for p in manifest["maps"]},count=3)
    REQUIRE(ids[:2]==pair,"Slots efêmeros mudaram.")
    town,top,basement=ids
    p,q=(f"Data/Map{n:03d}.rxdata" for n in (top,basement))
    up=loads(payload[p]); down=deepcopy(up)
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    # Open exactly the documented 1F threshold in the already proposed corridor.
    table=bytearray(up.attrs["@data"].data); at=20+2*(22+27*16)
    REQUIRE(struct.unpack_from("<H",table,at)==(384,),"Soleira anterior não é parede.")
    struct.pack_into("<H",table,at,408)
    up.attrs["@data"]=RubyData("Table",bytes(table))
    w,h=DIM
    cells=[408 if (y==17 and 21<=x<=23) or (x,y)==EXIT else 384
           for y in range(h) for x in range(w)]+[0]*(2*w*h)
    down.attrs.update({"@width":w,"@height":h,"@events":{},
        "@data":RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))})
    tiles=loads(payload[a.o.TILES]); blank=deepcopy(up); blank.attrs["@events"]={}
    g=a.g
    ga,gb=g.Ground(blank,tiles),g.Ground(down,tiles)
    REQUIRE(g.walk(ga,UP).get(STAIR)==1 and g.walk(gb,LAND).get(WAY)==2 and
        g.walk(gb,WAY).get(EXIT)==3 and not g.allows(gb,(23,15),0) and not g.allows(gb,(20,17),0),
        "Percurso de escada ou limite da futura cena mudou.")
    def op(code,i,*params):
        return ruby("RPG::EventCommand",code=code,indent=i,parameters=list(params))
    def event(i,pos,pg,name):
        return ruby("RPG::Event",id=i,name=name,x=pos[0],y=pos[1],pages=[pg])
    ent=page(warp=(basement,*LAND),touch=True)
    ent.attrs["@list"]=[op(111,0,12,GUARD.encode()),op(201,1,0,basement,*LAND,4,0),op(0,1),op(412,0),op(0,0)]
    up.attrs["@events"][4]=event(4,STAIR,ent,b"JH_BURNED_B1F_QA_DESCENT")
    ret=page(warp=(top,*UP),touch=True)
    ret.attrs["@list"][0].attrs["@parameters"][4]=6
    down.attrs["@events"][1]=event(1,EXIT,ret,b"JH_BURNED_B1F_QA_RETURN")
    REQUIRE(a.o.read(game,q,optional=True) is None,"Mapa nativo ocupado.")
    before[q]=None
    for rel,m in ((p,up),(q,down)):
        payload[rel]=marshal(m,classes)
        REQUIRE(loads(payload[rel])==m,"Escada não serializou.")
    infos=loads(payload[a.o.INFOS]); row=deepcopy(infos[top])
    row.attrs.update({"@name":ROOM.encode(),"@parent_id":top})
    infos[basement]=row; payload[a.o.INFOS]=serialize(infos)
    system=loads(payload[a.o.SYSTEM])
    system.attrs.update(dict(zip(("@start_map_id","@start_x","@start_y"),(top,*silver.STANCE),strict=True)))
    payload[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    return payload,before,ids,widths

def additional_files(game):
    result=old.additional_files(game)
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{silver.RUBY}")==PREVIOUS_BLOB,"Prova de Silver mudou.")
    raw=subprocess.run(["git","cat-file","blob",silver.V26_BLOB],cwd=a.ci.ROOT,capture_output=True,check=True,timeout=10).stdout
    REQUIRE(0<len(raw)<12000 and b"def self.interpret_without_transfer" in raw,"Helpers exatos indisponíveis.")
    return {**result,HELPER:raw}

def regional_pbs(ids):
    out=old.regional_pbs(ids[:2])
    out[a.LOCAL_PBS_METADATA]+=chr(10).join([f"[{ids[2]:03d}]",f"Name = {ROOM}","Outdoor = false",""]).encode()
    return out

def preserve_tables(oldc,new,om,nm,ids):
    b=ids[2]
    REQUIRE(b not in om and b in nm and text(nm[b].attrs["@real_name"])==ROOM and
            nm[b].attrs["@outdoor_map"] is False,"Metadados B1F fora do recorte.")
    old.preserve_tables(oldc,new,om,{k:v for k,v in nm.items() if k!=b},ids[:2])
    REQUIRE(not any(b in (r[0],r[3]) for r in oldc),"Slot do porão já tinha conexão.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return ("JOHTO_BURNED_B1F_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo B1F inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==10 and lines[:2]==["JOHTO_BURNED_B1F_RESULT_V1",token] and
       all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),"Wire inválido.")
    _,t,b=ids
    expected=[[t,*silver.STANCE],LEGS,[t,*STAIR,0],[t,*STAIR,b,*LAND],[b,*WAY],
              [b,*EXIT,t,*UP],[t,*silver.STANCE],[STEPS,STEPS,0]]
    REQUIRE([list(map(int,s.split(","))) for s in lines[2:]]==expected,"Não provou escadas e ida/volta.")
    return {"native_player_touch_transfers":2,"native_walk_steps":STEPS,
        "native_b1f_landing_reached":True,"native_b1f_access_denied_before_silver_win":True,
        "native_b1f_retreat_exact":True,"beasts_awakened":False,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto Burned Tower B1F não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
