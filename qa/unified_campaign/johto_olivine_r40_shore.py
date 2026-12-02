"""Author Olivine-R40 dry boundary and fixed shoreline, no Surf or story."""
import re,subprocess,sys
from qa.unified_campaign import johto_r39_olivine_native as prev
from server.ruby_marshal import text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
OLIVINE,R40=85,120
SOURCE_ROW=dict(from_id=R40,from_edge="East",from_offset=0,to_id=OLIVINE,to_edge="West",to_offset=0)
EXCLUDED=(dict(from_id=R40,from_edge="South",from_offset=0,to_id=122,to_edge="North",to_offset=21),
          prev.SOURCE_ROW,prev.EXCLUDED[2])
SPEC=(prev.SPEC[1],(R40,"JOHTO_ROUTE_40","Route 40 Dry Shore Regional QA",(48,78),
       "f2bc05f17fbb7ae7c96ae33f1e57f3d100d4d9431c3dcddf5086e0de056e3678",
       "0187279d80bb456577cacabcba48ccc7de4eca632e5ba0cebdae0b1d1165e32c"))
HOME,CE,RE,SHORE,WATER=prev.WAY,(0,32),(47,32),(47,35),(47,36)
LEGS=[56,3,3,56]
STEPS=120
RUBY="qa/unified_campaign/JohtoOlivineR40ShoreCheck.rb"
HARNESS="Data/blue-johto-olivine-r40-shore.rb"
MODULE="JohtoOlivineR40ShoreCheck"
CONNECTION_COUNT=1
SCHEMA=45
STATUS="WINDOWS_REGIONAL_JOHTO_OLIVINE_R40_NATIVE_DRY_SEAM_SHORE_AND_RETURN_PASSED_NOT_RELEASE_APPROVED"
PHASES=("OLIVINE_R40_AUTHORED_WAYPOINT","OLIVINE_R40_DRY_APPROACH","OLIVINE_R40_NATIVE_DRY_CROSS",
        "R40_NATIVE_DRY_FACING_WATER","R40_OLIVINE_NATIVE_DRY_RETURN")
PREV_RB="qa/unified_campaign/JohtoEcruteakR38GateCheck.rb"
PRIOR={"prior_olivine_waypoint_not_replayed":prev.PRIOR,
       "independent_regional_latest_green":{"run":46791544552,"job":143154975065,
       "commit":"50def7234409a8916fdde727dec3e71da2d96202","harness_git_blob":"82453f06ba0c19368f61ff60acd805c4d6ab1915"}}
SCOPE={"route34_started_on_previously_verified_apron":False,"only_original_city_shore_two_donors":True,
       "all_static_eight_dry_overlaps":[5,28,29,31,32,33,34,35],"five_overlaps_reachable_from_olivine_city":[31,32,33,34,35],
       "chosen_real_author_seam_exits":[CE,RE],"dry_r40_south_facing_no_board":[SHORE,WATER],
       "no_surf_water_movement_lighthouse_route41_cianwood_or_story":True,"excluded_author_edges":EXCLUDED,
       "no_events_new_portals_or_badge_flags":True}

def audit(grids,rows):
    g=a.g; c,r=(grids[i] for i in (OLIVINE,R40))
    relevant=[p for p in rows if {OLIVINE,R40}&{p["from_id"],p["to_id"]}]
    REQUIRE(relevant==[*EXCLUDED[:2],SOURCE_ROW,EXCLUDED[2]],"Conexões fonte mudaram.")
    lanes=[(p,q) for p,q in g.edge_pairs(grids,SOURCE_ROW) if g.allows(r,p,4) and g.allows(c,q,2)]
    y=[5,28,29,31,32,33,34,35]
    reachable=g.walk(c,HOME)
    REQUIRE(lanes==[((47,i),(0,i)) for i in y] and [q[1] for _,q in lanes if q in reachable]==y[3:],
            "As cinco passagens principais ou três faixas isoladas mudaram.")
    REQUIRE([g.tile_stack(k,p) for k,p in ((c,HOME),(c,CE),(r,RE),(r,SHORE),(r,WATER))]==
      [(2687,),(584,2670),(396,),(513,),(212,)] and
      [g.surface(k,p) for k,p in ((c,CE),(r,RE),(r,SHORE),(r,WATER))]==[0,0,0,7] and
      not g.allows(r,WATER,8) and g.allows(r,SHORE,1) and
      [g.walk(k,p).get(q) for k,p,q in ((c,HOME,CE),(r,RE,SHORE),(r,SHORE,RE),(c,CE,HOME))]==LEGS,
      "Margem, continuação seca ou retorno mudaram.")
    return []

def mount(game,stage,rows,serialize):
    return gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)

def additional_files(game):
    native="Data/Scripts.rxdata"
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{PREV_RB}")==
       PRIOR["independent_regional_latest_green"]["harness_git_blob"] and
       a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{native}")==prev.SCRIPT_BLOB and
       a.ci.run_git(game,"hash-object","--no-filters",native)==prev.SCRIPT_BLOB,
       "Recibo ou fonte nativa divergiu.")
    return {}

def regional_pbs(ids):
    c,r=ids
    return {a.LOCAL_PBS_CONNECTIONS:f"{r},East,0,{c},West,0\n".encode(),
            a.LOCAL_PBS_METADATA:"".join(f"[{i:03d}]\nName = {s[2]}\nOutdoor = true\n"
            for i,s in zip(ids,SPEC,strict=True)).encode()}

def preserve_tables(old,new,om,nm,ids):
    c,r=ids
    REQUIRE(isinstance(old,list) and isinstance(new,list) and len(new)==len(old)+1 and new[:-1]==old and
            not any({p[0],p[3]}&set(ids) for p in old) and len(new[-1])==6 and
            [new[-1][0],text(new[-1][1]),new[-1][2],new[-1][3],text(new[-1][4]),new[-1][5]]==[r,"E",0,c,"W",0],
            "Só era permitida a conexão autoral leste/oeste.")
    REQUIRE(set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
      all(text(nm[i].attrs["@real_name"])==s[2] and nm[i].attrs["@outdoor_map"] is True for i,s in zip(ids,SPEC,strict=True)),
      "Metadados originais ou novos mapas divergem.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_OLIVINE_R40_SHORE_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==11 and ls[:2]==["JOHTO_OLIVINE_R40_SHORE_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    c,r=ids
    expected=[[c,*HOME],LEGS,[c,*CE,4,r,*RE],[r,*SHORE,2,*WATER,1,0],
      [r,*RE,6,c,*CE],[c,*HOME],[STEPS,STEPS,0,0],[c,r,*RE,r,c,*CE],[0,0]]
    REQUIRE([list(map(int,s.split(","))) for s in ls[2:]]==expected,"Recibo não comprova caminhada, orientação e retorno secos.")
    return {"native_map_factory_border_crossings":2,"native_map_factory_entry_callbacks":[[c,r,*RE],[r,c,*CE]],
       "native_walk_steps":STEPS,"directional_shore_witness":[SHORE,2,WATER],"water_touched":False,
       "native_surf_count_delta":0,"adapters_activated":0,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as x:
        print("Johto Olivine/R40 não completou: "+str(x),file=sys.stderr)
        sys.exit(1)
