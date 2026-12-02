"""One native shore of the original Ecruteak donor, no other map/warp or release."""
import re
import subprocess
import sys

from qa.unified_campaign import johto_ecruteak_theater_surf as prev
from server.ruby_marshal import loads, text

v26=prev.v26
a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC=v26.SPEC
CONNECTION_COUNT=0
SOURCE_ROW=None
RUBY="qa/unified_campaign/JohtoEcruteakPondSurfCheck.rb"
HARNESS="Data/blue-johto-ecruteak-pond-surf.rb"
MODULE="JohtoEcruteakPondSurfCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_ECRUTEAK_NATIVE_POND_SURF_AND_DRY_RETURN_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=38
HOME,SHORE,WATER,INNER=prev.HOME,(41,36),(42,36),(43,36)
DIRECTIONS=(6,6,4,4)
PRIOR={**prev.PRIOR,"native_hm03":{"run":46774857492,"job":143097578198,
       "commit":"75201c3fe1dc6e2a873075e9395074c52873e3b1","marker":prev.STATUS,
       "harness_git_blob":"353e601e170389b8d6469b7e96540ce5ab4c4d90"}}
PINS={"Data/Scripts.rxdata":"0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35",
      "Data/PluginScripts.rxdata":"b3d777e59e766b6008cc1944873b39ca82fc5c27",
      "Data/items.dat":prev.PINS["Data/items.dat"],
      "Data/species.dat":"ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d"}
PHASES=("ECRUTEAK_POND_ORIGINAL_APPROACH","ECRUTEAK_POND_NATIVE_TEACH_HM03",
        "ECRUTEAK_POND_REGIONAL_FOG_HM03_AND_LEARNED_GATES",
        "ECRUTEAK_POND_NATIVE_BOARD_AND_WATER_STEPS","ECRUTEAK_POND_NATIVE_DRY_RETURN")
SCOPE={"route34_started_on_previously_verified_apron":False,"author_donor_pond_not_hgss_collision_import":True,
       "author_pond_exact_shore_water_and_inner":[SHORE,WATER,INNER],"one_city_map_no_installed_events":True,
       "isolated_candidate_field_interact_gate":True,"native_badges_not_touched":True,
       "native_stock_git_blobs":PINS,"route38_route40_or_surf_menu_not_tested":True,
       "morty_and_theater_not_replayed":True,"no_native_or_johto_badge_award_claim":True}

def audit(grids,rows):
    g,d=a.g,grids[v26.CITY]
    src=v26.prev
    edges=[p for p in rows if v26.CITY in (p["from_id"],p["to_id"])]
    REQUIRE(len(edges)==3 and all(p in edges for p in (src.SOURCE_ROW,*src.EXCLUDED[1:])),
            "Conexões autorais de Ecruteak mudaram; nenhuma será montada.")
    REQUIRE([g.tile_stack(d,p) for p in (HOME,SHORE,WATER,INNER)]==[(2227,),(398,),(184,),(172,)] and
        [g.surface(d,p) for p in (HOME,SHORE,WATER,INNER)]==[0,0,6,6] and
        d.flags[184]&15==15 and d.flags[172]&15==15 and g.allows(d,SHORE,4) and g.allows(d,SHORE,2) and
        [g.walk(d,s).get(t) for s,t in ((HOME,SHORE),(SHORE,HOME))]==[36,36] and
        len(g.walk(d,HOME))==778,"Margem, colisão de água ou ida/volta a pé diverge.")
    return []

def mount(game,stage,rows,serialize):
    return gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)

def additional_files(game):
    for name in ("native_morty_context_not_seeded","native_hm03"):
        prior=PRIOR[name]
        path=prev.prev.RUBY if name.startswith("native_morty") else prev.RUBY
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{path}")==prior["harness_git_blob"],
                "Harness do recibo anterior mudou.")
    for path,blob in PINS.items():
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{path}")==blob and
                a.ci.run_git(game,"hash-object","--no-filters",path)==blob,
                "Fonte nativa para Surf fora da revisão: "+path)
    item=loads(a.o.read(game,"Data/items.dat",limit=500_000))["HM03"].attrs
    species=loads(a.o.read(game,"Data/species.dat",limit=20_000_000))["TOTODILE"].attrs
    REQUIRE(item["@id"]=="HM03" and item["@move"]=="SURF" and item["@field_use"]==4 and
       item["@consumable"] is False and "SURF" in species["@egg_moves"] and
       all(move!="SURF" for _,move in species["@moves"]),"HM03 ou Totodile não correspondem.")
    pins=a.story.checked_story(a.ci.ROOT,a.ci.run_git)
    del pins["Data/blue-johto-well-azalea.rb"]
    anchor=v26.PREV
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{anchor.ECR_REL}")==anchor.ECR_BLOB,
            "Guarda regional original de Surf mudou.")
    pins[anchor.ECR_LOAD]=subprocess.run(["git","cat-file","blob",anchor.ECR_BLOB],
          cwd=a.ci.ROOT,capture_output=True,check=True,timeout=10).stdout
    return pins

def regional_pbs(ids):
    c,=ids
    return {a.LOCAL_PBS_METADATA:f"[{c:03d}]\nName = {SPEC[0][2]}\nOutdoor = true\n".encode()}

def preserve_tables(old,new,om,nm,ids):
    c,=ids
    REQUIRE(isinstance(old,list) and new==old and all(c not in (r[0],r[3]) for r in old) and
        set(nm)==set(om)|{c} and all(nm.get(k)==v for k,v in om.items()) and
        text(nm[c].attrs["@real_name"])==SPEC[0][2] and nm[c].attrs["@outdoor_map"] is True,
        "Recorte só da cidade alterou dados de outras áreas.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_ECR_POND_CONFIG_V1\n{token}\n{ids[0]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo da lagoa inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==10 and lines[:2]==["JOHTO_ECR_POND_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",p) for p in lines[2:]),
        "Wire da lagoa inválido.")
    c,=ids
    expect=[[c,*HOME],[36,36],[c,*SHORE], [1,2,3,0],
        [1,1,2,1],[c,*WATER,1,c,*INNER,1,c,*WATER,1,c,*SHORE,0],
        [72,4,1,76,0], [c,*HOME]]
    REQUIRE([list(map(int,l.split(","))) for l in lines[2:]]==expect,
       "Motor não comprovou recusa, HM03 nativa, banho, retorno seco e isolamento.")
    return {"native_field_surf_start_count":1,"stock_surf_distance_delta_including_both_jumps":4,
            "native_walk_distance":72,"stock_autosave_step_counter":76,"synthetic_autosaves":0,
            "native_hm03_taught_nonconsuming":True,"cold_no_item_denied":True,
            "with_hm03_and_learned_move_without_regional_fog_denied":True,
            "with_fog_and_hm03_without_learned_move_denied":True,
            "new_warps":0,"physical_water_cells_visited":2,"returned_to_stock_dry_shore":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto lagoa não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
