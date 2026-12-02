"""Original Route 39/Olivine dry route, native MapFactory callback, no story."""
import re
import subprocess
import sys

from qa.unified_campaign import johto_r38_r39_native as prev
from server.ruby_marshal import text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
R39,OLIVINE=119,85  # Source IDs only.
SOURCE_ROW=dict(from_id=R39,from_edge="South",from_offset=0,to_id=OLIVINE,to_edge="North",to_offset=0)
EXCLUDED=(prev.SOURCE_ROW,
          dict(from_id=120,from_edge="East",from_offset=0,to_id=OLIVINE,to_edge="West",to_offset=0),
          prev.EXCLUDED[1])
SPEC=(prev.SPEC[1],(OLIVINE,"JOHTO_OLIVINE_CITY","Olivine North Regional QA",(72,70),
       "df9a4077ad3b2a82e0c3016320c1ae98d166a8e31752288c4ac55815b1c99962",
       "96cbd87584adb3b45ace7a2405b7d74012271bde5f67aef3c5d6aadf3ad07532"))
APRON,R_EDGE,O_EDGE,WAY=prev.WAY,(22,33),(22,0),(22,16)
LEGS=[27,16,16,27]
STEPS=88
RUBY="qa/unified_campaign/JohtoR39OlivineNativeCheck.rb"
HARNESS="Data/blue-johto-r39-olivine-native.rb"
MODULE="JohtoR39OlivineNativeCheck"
CONNECTION_COUNT=1
SCHEMA=40
STATUS="WINDOWS_REGIONAL_JOHTO_NATIVE_R39_OLIVINE_DRY_SEAM_AND_MAP_CALLBACKS_PASSED_NOT_RELEASE_APPROVED"
PHASES=("R39_AUTHORED_APRON","R39_NATIVE_SOUTH_APPROACH","R39_OLIVINE_NATIVE_ENTRY_CALLBACK",
        "OLIVINE_NATIVE_NORTH_WAYPOINT","OLIVINE_R39_NATIVE_RETURN_CALLBACK")
SCRIPT_BLOB="0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35"
PRIOR={"native_r39_north_waypoint_not_replayed":{"run":46781563284,"job":143125275170,
       "attempt":2,"commit":"4679a3c66154cde0dee6439b1846506716a8c06c",
       "harness_git_blob":"1fe5f90418ddee8a128a78ed9d03f3c9925c5603","marker":prev.STATUS}}
SCOPE={"route34_started_on_previously_verified_apron":False,"starts_on_v39_r39_waypoint_no_r38_replay":True,
       "dry_original_five_x_lanes_from_20_to_24":True,"excluded_author_edges":EXCLUDED,
       "native_callbacks_observed_no_story_events_or_flags":True,"native_core_git_blob":SCRIPT_BLOB,
       "no_ecruteak_fog_surf_lighthouse_hm_or_route40_claim":True}

def audit(grids,rows):
    g=a.g
    found=[p for p in rows if {R39,OLIVINE}&{p["from_id"],p["to_id"]}]
    REQUIRE(found==[EXCLUDED[0],SOURCE_ROW,*EXCLUDED[1:]],"Inventário R39/Olivine mudou.")
    r,o=grids[R39],grids[OLIVINE]
    lanes=[(p,q) for p,q in g.edge_pairs(grids,SOURCE_ROW) if g.allows(r,p,1) and g.allows(o,q,8)]
    REQUIRE((r.shape,o.shape)==(SPEC[0][3],SPEC[1][3]) and
            lanes==[((x,33),(x,0)) for x in range(20,25)] and (R_EDGE,O_EDGE) in lanes,
            "As cinco passagens originais da estrada divergiram.")
    REQUIRE([g.tile_stack(k,p) for k,p in ((r,APRON),(r,R_EDGE),(o,O_EDGE),(o,WAY))]
            ==[(396,),(396,),(577,2679),(2687,)] and
            [g.walk(k,p).get(q) for k,p,q in ((r,APRON,R_EDGE),(o,O_EDGE,WAY),
                (o,WAY,O_EDGE),(r,R_EDGE,APRON))]==LEGS and
             all(not g.allows(k,p,d) for k,p,d in ((r,(19,33),1),(r,(25,33),1),
                                            (o,(19,0),8),(o,(25,0),8),(o,(22,17),8))),
            "Trecho seco ou sua fronteira não são os do doador.")
    return [p[0] for p,_ in lanes]

def mount(game,stage,rows,serialize):
    return gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=APRON)

def additional_files(game):
    rel="Data/Scripts.rxdata"
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==PRIOR[
               "native_r39_north_waypoint_not_replayed"]["harness_git_blob"] and
            a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==SCRIPT_BLOB and
            a.ci.run_git(game,"hash-object","--no-filters",rel)==SCRIPT_BLOB,
            "Recibo R39 ou MapFactory original fora da revisão.")
    return {}

def regional_pbs(ids):
    c,o=ids
    return {a.LOCAL_PBS_CONNECTIONS:f"{c},South,0,{o},North,0\n".encode(),
            a.LOCAL_PBS_METADATA:"".join(f"[{i:03d}]\nName = {spec[2]}\nOutdoor = true\n"
                                        for i,spec in zip(ids,SPEC,strict=True)).encode()}

def preserve_tables(old,new,om,nm,ids):
    r,o=ids
    REQUIRE(isinstance(old,list) and isinstance(new,list) and len(new)==len(old)+1 and
        new[:-1]==old and not any({p[0],p[3]}&set(ids) for p in old) and len(new[-1])==6 and
        [new[-1][0],text(new[-1][1]),new[-1][2],new[-1][3],text(new[-1][4]),new[-1][5]]==[r,"S",0,o,"N",0],
        "Só a costura autoral R39/Olivine podia ser adicionada.")
    REQUIRE(set(nm)==set(om)|set(ids) and all(nm.get(i)==row for i,row in om.items()) and
        all(text(nm[i].attrs["@real_name"])==spec[2] and nm[i].attrs["@outdoor_map"] is True
            for i,spec in zip(ids,SPEC,strict=True)),"Metadados originais não foram preservados.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_R39_OLIVINE_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1200 and raw.endswith(b"\n"),"Recibo inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==10 and lines[:2]==["JOHTO_R39_OLIVINE_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),"Wire inválido.")
    r,o=ids
    REQUIRE([list(map(int,row.split(","))) for row in lines[2:]]==
        [[r,*APRON],LEGS,[r,*R_EDGE,2,o,*O_EDGE],[o,*WAY],[o,*O_EDGE,8,r,*R_EDGE],
         [r,*APRON],[STEPS,STEPS,0,0],[r,o,*O_EDGE,o,r,*R_EDGE]],
         "Não provou 88 passos nativos, duas chegadas stock e retorno.")
    return {"native_map_factory_border_crossings":2,"native_map_factory_entry_callbacks":
        [[r,o,*O_EDGE],[o,r,*R_EDGE]],"physical_walk_legs":LEGS,"native_walk_callbacks":STEPS,
        "native_walk_stat_delta":STEPS,"native_autosaves":0,"native_olivine_north_waypoint":WAY,
        "new_warps":0,"synthetic_prior_story_flags":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto R39/Olivine não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
