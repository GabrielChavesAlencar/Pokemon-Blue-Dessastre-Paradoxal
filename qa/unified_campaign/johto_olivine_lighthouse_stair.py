"""Isolated two-corner Olivine stair repair to the original exterior lighthouse porch."""
import re,struct,subprocess,sys
from copy import copy
from qa.unified_campaign import johto_olivine_center_native as center
from server.ruby_marshal import RubyData,loads,text

a,gold,REQUIRE=center.a,center.gold,center.REQUIRE
CITY,SPEC=center.CITY,center.SPEC
SOURCE_ROW=None
CONNECTION_COUNT=0
HOME,DOOR,PORCH=center.HOME,center.LIGHT_DOOR,center.LIGHT_STREET
WEST,MID,EAST=(30,32),(32,32),(34,32)
CELLS=((31,32,767),(33,32,783))
TOP=775
LEGS=[46,1,1,1,1,8,8,1,1,1,1,46]
RUBY="qa/unified_campaign/JohtoOlivineLighthouseStairCheck.rb"
HARNESS="Data/blue-johto-olivine-lighthouse-stair.rb"
MODULE="JohtoOlivineLighthouseStairCheck"
SCHEMA=55
STATUS="WINDOWS_REGIONAL_JOHTO_OLIVINE_LIGHTHOUSE_EXTERIOR_TWO_TILE_STAIR_TRIAL_PASSED_NOT_RELEASE_APPROVED"
PHASES=("OLIVINE_LIGHTHOUSE_STAIR_CANDIDATE_SPAWN","OLIVINE_LIGHTHOUSE_NATIVE_STAIR_EAST",
        "OLIVINE_LIGHTHOUSE_NATIVE_ORIGINAL_PORCH","OLIVINE_LIGHTHOUSE_NATIVE_STAIR_WEST")
PRIOR={"actual_olivine_waypoint":{"run":46784663795,"job":143131433534,
       "commit":"fac9325ec24b6988b78a375caefe1cda4188b227","harness":center.prev.RUBY,
       "harness_git_blob":"493312ab617f5930ff2add4d1b03836d0bb15044"},
       "olivine_original_center_not_replayed":{"run":46786496497,"job":143137701865,
       "commit":"02fa03fd512639f59b5cf2e44762f88705403a82","harness":center.RUBY,
       "harness_git_blob":"0e5f5b5f194daab3c3a96cdb802f9192463012d1"}}
SCOPE={"route34_started_on_previously_verified_apron":False,"qa_only_candidate_not_original_access":True,
       "original_disconnected_ground_components":[584,117],"even_if_granting_all_ledge_jumps":True,
       "each_single_corner_candidate_still_disconnected":True,"replacement_exact_existing_donor_tread":TOP,
       "changed_top_layer_only":CELLS,"original_lighthouse_threshold":DOOR,"original_lighthouse_porch":PORCH,
       "starts_and_returns_actual_olivine":HOME,"no_warp_or_action_interior_or_story":True,
       "lighthouse_1f_exit_stair_lift_reference":{"git_blob":"380f6c22b55f61b350fc13d754e13bad3de6318b",
            "exit":[8,17],"actual_stair_to_2F":[2,3],"elevator":[8,4]},
       "top_floor_reference":{"git_blob":"f13bdcd507edd8a1532d26aad72a318afffa4f11",
            "jasmine":[7,8],"ampharos":[8,8],"stairs_to_5F":[9,10]},
       "remaining_jasmine_required":"authorized runtime interiors, reciprocal connected 1F through 6F (or separately verified lift) and real original actor binding; no direct jump to 6F",
       "remaining_chuck_required":"authorized native gym room with canonical winch (10,2), Chuck (13,10), exit (13,19), demonstrated collision before/after; no story badge/item before battle"}

def index(g,x,y):
    return x + g.width*y + 2*g.width*g.height

def candidate(g,edits):
    revised=copy(g); cells=list(g.cells)
    for x,y,old in edits:
        at=index(g,x,y)
        REQUIRE(cells[at]==old,"Pré-imagem da escada mudou.")
        cells[at]=TOP
    revised.cells=tuple(cells)
    return revised

def audit(grids,rows):
    center.audit(grids,rows)
    g=a.g; d=grids[CITY]
    REQUIRE(g.tile_stack(d,WEST)==(2670,) and g.tile_stack(d,EAST)==(418,) and
        g.tile_stack(d,MID)==(775,440,441) and all(
        g.tile_stack(d,(x,y))==(old,440,441) and not any(g.allows(d,(x,y),b) for b in (1,2,4,8))
        for x,y,old in CELLS),"A escada visível não contém os dois cantos sólidos fixados.")
    for edit in CELLS:
        g1=candidate(d,(edit,))
        REQUIRE(g.walk(g1,HOME,overestimate_ledge_jumps=True).get(PORCH) is None and
            g.walk(g1,PORCH,overestimate_ledge_jumps=True).get(HOME) is None,
            "Um único canto agora basta; reavaliar intervenção mínima.")
    patched=candidate(d,CELLS)
    REQUIRE([g.walk(patched,p).get(q) for p,q in ((HOME,WEST),(EAST,PORCH),(PORCH,EAST),(WEST,HOME))]==[46,8,8,46]
      and g.walk(patched,HOME).get(PORCH)==g.walk(patched,PORCH).get(HOME)==58
      and all(g.allows(patched,(x,32),b) for x in range(30,35) for b in (2,4)),
      "O candidato não possui o degrau cardinal bidirecional exato.")
    return []

def mount(game,stage,rows,serialize):
    payload,before,ids,w=gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)
    c,=ids; rel=f"Data/Map{c:03d}.rxdata"
    raw=loads(payload[rel])
    tiles=loads(payload[a.o.TILES])
    grid=a.g.Ground(raw,tiles)
    amended=candidate(grid,CELLS)
    orig=raw.attrs["@data"].data
    updates=bytearray(orig)
    for x,y,old in CELLS:
        off=20+2*index(grid,x,y)
        REQUIRE(struct.unpack_from("<H",orig,off)==(old,),"Byte da geometria antiga divergiu.")
        struct.pack_into("<H",updates,off,TOP)
    classes,_,_,_,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    preserved={k:v for k,v in raw.attrs.items() if k!="@data"}
    raw.attrs["@data"]=RubyData("Table",bytes(updates))
    payload[rel]=marshal(raw,classes)
    final=loads(payload[rel])
    REQUIRE(final==raw and {k:v for k,v in final.attrs.items() if k!="@data"}==preserved and
        a.g.Ground(final,tiles).cells==amended.cells and
        [i for i,(x,y) in enumerate(zip(grid.cells,amended.cells,strict=True)) if x!=y]==
            [index(grid,x,y) for x,y,_ in CELLS],
        "Algo além dos dois tiles superiores mudou.")
    return payload,before,ids,w

def additional_files(game):
    for p in PRIOR.values():
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{p['harness']}")==p["harness_git_blob"],
                "Prova anterior de Olivine fora da revisão.")
    rel="Data/Scripts.rxdata"
    REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==center.prev.SCRIPT_BLOB and
            a.ci.run_git(game,"hash-object","--no-filters",rel)==center.prev.SCRIPT_BLOB,
            "Passabilidade nativa não está pinada.")
    return {}

def regional_pbs(ids):
    c,=ids
    return {a.LOCAL_PBS_METADATA:f"[{c:03d}]\nName = {SPEC[0][2]}\nOutdoor = true\n".encode()}

def preserve_tables(old,new,om,nm,ids):
    c,=ids
    REQUIRE(isinstance(old,list) and new==old and not any(c in (r[0],r[3]) for r in old) and
       set(nm)==set(om)|{c} and all(nm.get(k)==v for k,v in om.items()) and
       text(nm[c].attrs["@real_name"])==SPEC[0][2] and nm[c].attrs["@outdoor_map"] is True,
       "O candidato precisa preservar as tabelas do jogo.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_OLIVINE_LIGHTHOUSE_STAIR_CONFIG_V1\n{token}\n{ids[0]}\n".encode()

def proof(raw,token,ids):
    c,=ids
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==9 and ls[:2]==["JOHTO_OLIVINE_LIGHTHOUSE_STAIR_RESULT_V1",token] and
       all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    positions=[x for tile in [(31,32),(32,32),(33,32),EAST,(33,32),(32,32),(31,32),WEST] for x in (c,*tile)]
    expect=[[c,*HOME],LEGS,positions,[c,*PORCH,8,*DOOR],[c,*HOME],
           [775,440,441,775,440,441],[116,116,0,0]]
    REQUIRE([list(map(int,x.split(","))) for x in ls[2:]]==expect,"Escada e retorno físico não comprovados.")
    return {"qa_two_tile_candidate_native":True,"not_original_passability":True,
       "original_baseline_statically_disconnected":True,"actual_native_steps":116,
       "original_lighthouse_porch_reached":PORCH,"no_door_entry_or_story":True,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto escada do Farol não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
