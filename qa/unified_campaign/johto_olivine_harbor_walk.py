"""Untouched Olivine donor promenade and blue-roof harbor exterior, dry only."""
import re
import subprocess
import sys

from qa.unified_campaign import johto_olivine_center_native as prev
from server.ruby_marshal import text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
CITY,SPEC=prev.CITY,prev.SPEC
SOURCE_ROW=None
CONNECTION_COUNT=0
RUBY="qa/unified_campaign/JohtoOlivineHarborWalkCheck.rb"
HARNESS="Data/blue-johto-olivine-harbor-walk.rb"
MODULE="JohtoOlivineHarborWalkCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_OLIVINE_NATIVE_DRY_HARBOR_EXTERIOR_AND_BLOCKS_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=42
HOME,QUAY,WATER,FRONT,ROOF=prev.HOME,(24,40),(25,40),(22,41),(22,42)
LEGS=[48,3,47]
STEPS=sum(LEGS)
BOUNDS=[(QUAY,6,WATER),(FRONT,2,ROOF)]
PHASES=("OLIVINE_HARBOR_NORTH_START","OLIVINE_HARBOR_DRY_PROMENADE",
        "OLIVINE_HARBOR_NATIVE_SEA_REFUSAL","OLIVINE_HARBOR_ORIGINAL_FACADE_STOP",
        "OLIVINE_HARBOR_NATIVE_DRY_RETURN")
PRIOR={"native_center_context_not_replayed":{"run":46786496497,"job":143137701865,
       "commit":"02fa03fd512639f59b5cf2e44762f88705403a82",
       "harness_git_blob":"0e5f5b5f194daab3c3a96cdb802f9192463012d1","marker":prev.STATUS}}
SCOPE={"route34_started_on_previously_verified_apron":False,"starts_on_v40_original_north_waypoint":True,
       "unmodified_single_olivine_map_and_stock_movement":True,"quay_and_blue_roof_apron":[QUAY,FRONT],
       "separate_native_no_surf_ocean_and_solid_facade_bumps":BOUNDS,
       "port_building_entrance_ss_aqua_and_mart_not_mounted":True,
       "campaign_landmarks_missing":{"ecruteak_to_r38_direct_author_edge":False,
           "lighthouse":prev.SCOPE["lighthouse_not_mounted"],
           "mart":{"canonical_hgss_has_mart":True,"donor_fully_identified_mart":False,
                   "generic_facade_pair_at_same_height":[[21,21],[7,21]],"no_relabeling":True},
           "route40_route41_surf_or_port_shipping_not_tested":True},
       "canonical_reference_only":{prev.center.ORIGIN+"files/fielddata/eventdata/zone_event/074_T26.json":
          "cd01a12eaa7fb6824db129e47dfb313bb15e8d5b",
          prev.center.ORIGIN+"files/fielddata/eventdata/zone_event/213_T26FS0101.json":
          "4566c8933940b37f39876f21d0db980d5b880f3b"}}

def audit(grids,rows):
    prev.audit(grids,rows)  # Recheck the same donor Lighthouse blocker and Center facade.
    g,d=a.g,grids[CITY]
    REQUIRE([g.tile_stack(d,p) for p in (HOME,QUAY,WATER,FRONT,ROOF)]==
        [(2687,),(2686,),(208,),(2291,2291,2671),(2299,2299,2679)] and
        [g.surface(d,p) for p in (HOME,QUAY,WATER,FRONT,ROOF)]==[0,0,7,0,0] and
        g.allows(d,QUAY,4) and g.allows(d,FRONT,1) and
        not g.allows(d,WATER,2) and not g.allows(d,ROOF,8) and
        [g.walk(d,p).get(q) for p,q in ((HOME,QUAY),(QUAY,FRONT),(FRONT,HOME))]==LEGS,
        "Percurso, mar, fachada ou percurso de retorno deixou de corresponder ao doador.")
    def front(cx):
        return [[g.tile_stack(d,(x,y))[0] for x in range(cx-1,cx+2)] for y in (20,21)]
    REQUIRE(front(7)==front(21)==[[1835,1836,1837],[1843,764,1845]],
        "Identidade das fachadas genéricas mudou; não atribuir Mart sem revisão.")
    return []

def mount(game,stage,rows,serialize):
    return gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)

def additional_files(game):
    prior=PRIOR["native_center_context_not_replayed"]
    native="Data/Scripts.rxdata"
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==prior["harness_git_blob"] and
       a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{native}")==prev.prev.SCRIPT_BLOB and
       a.ci.run_git(game,"hash-object","--no-filters",native)==prev.prev.SCRIPT_BLOB,
       "Recibo do Centro ou movimento/cadência stock mudou.")
    return {}

def regional_pbs(ids):
    c,=ids
    return {a.LOCAL_PBS_METADATA:f"[{c:03d}]\nName = {SPEC[0][2]}\nOutdoor = true\n".encode()}

def preserve_tables(old,new,om,nm,ids):
    c,=ids
    REQUIRE(isinstance(old,list) and new==old and not any(c in (r[0],r[3]) for r in old) and
       set(nm)==set(om)|{c} and all(nm.get(k)==v for k,v in om.items()) and
       text(nm[c].attrs["@real_name"])==SPEC[0][2] and nm[c].attrs["@outdoor_map"] is True,
       "O ensaio de Olivine não pode editar outras áreas.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_OLIVINE_HARBOR_CONFIG_V1\n{token}\n{ids[0]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1200 and raw.endswith(b"\n"),"Recibo inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==9 and lines[:2]==["JOHTO_OLIVINE_HARBOR_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),"Wire inválido.")
    c,=ids
    expected=[[c,*HOME],LEGS,[c,*QUAY,6,*WATER],[c,*FRONT,2,*ROOF],
             [c,*HOME],[STEPS+2,STEPS,2,0,0],[0,0,0]]
    REQUIRE([list(map(int,l.split(","))) for l in lines[2:]]==expected,
            "Recibo não comprovou caminhada, dois bumps nativos ou ausência de transferência.")
    return {"physical_walk_legs":LEGS,"native_walk_stat_delta":STEPS,"native_step_callbacks":STEPS+2,
       "native_blocked_sea_facing_bump":True,"native_blocked_roof_facing_bump":True,
       "no_harbor_warp_no_indoor_not_r40":True,"native_outdoor_return":HOME,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto calçadão de Olivine não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
