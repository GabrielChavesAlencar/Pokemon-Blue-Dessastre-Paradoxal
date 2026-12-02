"""Native StillWater and the original western Mt. Mortar entrance approach (QA only)."""
from collections import deque
import re,subprocess,sys
from qa.unified_campaign import johto_ecruteak_r42_gate as prev
from qa.unified_campaign import johto_r40_r41_wet as wet
from server.ruby_marshal import text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC=(prev.SPEC[1],)
CONNECTION_COUNT,SOURCE_ROW=0,None
HOME,SHORE,BOARD,LAND,MOUTH=(15,26),(31,29),(32,29),(31,24),(29,23)
WATER=((32,29),(33,29),(34,29),(34,28),(34,27),(34,26),(34,25),(34,24),(33,24),(32,24))
LEGS=[19,9,3,17]
RUBY="qa/unified_campaign/JohtoRoute42MortarApproachCheck.rb"
HARNESS="Data/blue-johto-r42-mortar-approach.rb"
MODULE="JohtoRoute42MortarApproachCheck"
SCHEMA=73
STATUS="WINDOWS_REGIONAL_JOHTO_R42_NATIVE_STILLWATER_AND_MORTAR_WEST_MOUTH_PASSED_NOT_RELEASE_APPROVED"
PHASES=("R42_NATIVE_ORIGINAL_SOUTH_BANK","R42_NATIVE_STILLWATER_REFUSALS",
        "R42_NATIVE_STILLWATER_CROSS_TO_DISTINCT_LANDING","R42_NATIVE_MORTAR_WEST_MOUTH_AND_RETURN")
PRIOR={**wet.PRIOR,**prev.PRIOR,"v72_native_route42_west_arrival":{
       "run":46854070622,"job":143365940332,"commit":"848f8118afea2fee113827673bcb58edf7851370","marker":prev.STATUS,
       "harness_git_blob":"f4402dac5ca438e19ac4ca50d73a63cf2c7eb100"}}
SCOPE={"route34_started_on_previously_verified_apron":False,"exact_source_map_unmodified":True,
       "start_at_certified_v72_native_route42_callback_position":HOME,"native_still_water_only":WATER,
       "new_dry_landing_before_original_west_cave_mouth":[LAND,MOUTH],
       "no_crossing_to_eastern_lake_mahogany_or_interior_warp":True,
       "closed_graph_upper_bound_land_and_water_cells":[124,164],
       "cave_source_references":{
        prev.ORIGIN+"files/fielddata/eventdata/zone_event/041_R42.json":"a01bbca589b04a186e37b85bf85ccde9b0f230ec",
        prev.ORIGIN+"files/fielddata/eventdata/zone_event/116_D38R0101.json":"f2ec17bb6e2d28181609524de89f4ef18bc5403a"},
       "hgss_west_site_pair_not_wire_installed":[[436,171],[20,46]],
       "source_mortar_interior_128_requires_entrance_mapping":"fadc0511e418c2866d649a78223f76004e6ba9c96cf55dad3729e892a0460961",
       "stock_qa_hm03_and_fog_reconstituted_no_fresh_story_progress":True}

def audit(grids,rows):
    g=a.g; area=grids[prev.ROUTE]
    source=[p for p in rows if prev.ROUTE in (p["from_id"],p["to_id"])]
    REQUIRE(source==[dict(from_id=131,from_edge="West",from_offset=48,to_id=127,to_edge="East",to_offset=0),
                     dict(from_id=87,from_edge="West",from_offset=0,to_id=127,to_edge="East",to_offset=0)],
            "As costuras orientais originais mudaram.")
    denied=(prev.RD,)
    land=[g.walk(area,x,denied).get(y) for x,y in ((HOME,SHORE),(LAND,MOUTH),(MOUTH,HOME))]
    REQUIRE(land==[19,3,17] and len(g.walk(area,HOME,denied))==124 and
        g.tile_stack(area,MOUTH)==(838,396) and g.tile_stack(area,(29,24))==(116,) and
        g.tile_stack(area,LAND)==(416,) and all(g.surface(area,x)==6 and
        g.tile_stack(area,x)==((160,) if x[0]==32 else (144,)) for x in WATER) and
        g.allows(area,SHORE,4) and g.allows(area,LAND,4),"Aproximação ocidental da caverna mudou.")
    whole=[SHORE,*WATER,LAND]
    REQUIRE(all(abs(x-u)+abs(y-v)==1 for (x,y),(u,v) in zip(whole,whole[1:])),"Rota de água não cardinal.")
    # Optimistic overestimate: allow every StillWater tile irrespective of overlays. Even
    # that cannot reach a separate bank or the original external map seams.
    REQUIRE({g.surface(area,(x,y)) for x in range(area.width) for y in range(area.height)}=={0,2,6},
            "Revisar todos os tipos de terreno, incluindo ledges.")
    seen={HOME}; queue=deque([HOME])
    while queue:
        x,y=xy=queue.popleft()
        for dx,dy,bit in g.MOVEMENT:
            target=(x+dx,y+dy)
            if not (0<=target[0]<area.width and 0<=target[1]<area.height) or target in seen or target in denied:
                continue
            if (g.surface(area,xy)==6 or g.allows(area,xy,bit)) and (
               g.surface(area,target)==6 or g.allows(area,target,8//bit)):
                seen.add(target); queue.append(target)
    REQUIRE(len(seen)==288 and len([p for p in seen if g.surface(area,p)==6])==164 and
            max(x for x,y in seen)==44 and not any(x in (0,81) for x,y in seen),
            "Componente ocidental alcança novos terrenos: auditar antes de atribuir passagem.")
    return []

def mount(game,stage,rows,serialize):
    return gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)

def additional_files(game):
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==
          PRIOR["v72_native_route42_west_arrival"]["harness_git_blob"],"Recibo da entrada R42 mudou.")
    return wet.additional_files(game)

def regional_pbs(ids):
    return {a.LOCAL_PBS_METADATA:f"[{ids[0]:03d}]\nName = {SPEC[0][2]}\nOutdoor = true\n".encode("ascii")}

def preserve_tables(old,new,om,nm,ids):
    REQUIRE(new==old and not any(set(ids)&{row[0],row[3]} for row in old) and
            set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
            text(nm[ids[0]].attrs["@real_name"])==SPEC[0][2] and nm[ids[0]].attrs["@outdoor_map"] is True,
            "Caminhada local não permite alterações em costuras nativas.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_R42_MORTAR_APPROACH_CONFIG_V1\n{token}\n{ids[0]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<=1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines(); area=ids[0]
    REQUIRE(len(ls)==11 and ls[:2]==["JOHTO_R42_MORTAR_APPROACH_RESULT_V1",token] and
       all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    expected=[[area,*HOME],LEGS,[1,2,3,0],[1,1,2,1],[area,*BOARD,1,area,*LAND,0],
              [area,*MOUTH,838,396],[area,*HOME],[39,11,1,50,0,0]]
    # The wire also retains the exact count of visited water cells; 10 includes boarding.
    expected.insert(5,[10,6])
    REQUIRE([list(map(int,row.split(","))) for row in ls[2:]]==expected,"Banco, água ou entrada ocidental divergiram.")
    return {"native_still_water":True,"native_board_and_different_landing":True,"native_walk_units":39,
            "native_surf_units":11,"native_west_mortar_mouth_no_interior":MOUTH,
            "synthetic_saves":0,"mahogany_not_reached":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto R42 StillWater/Mt. Mortar não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
