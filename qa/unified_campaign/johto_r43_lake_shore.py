"""Original R43/Lake of Rage offset dry seam, lake shore and back, no story."""
import re,sys,subprocess
from qa.unified_campaign import johto_mahogany_r43_arrival as prev
from qa.unified_campaign import johto_r39_olivine_native as stock
from server.ruby_marshal import text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
R43,LAKE=131,132
SOURCE_ROW=dict(from_id=R43,from_edge="North",from_offset=0,to_id=LAKE,to_edge="South",to_offset=21)
CONNECTION_COUNT=1
SPEC=(prev.SPEC[1],(132,"JOHTO_LAKE_OF_RAGE","Lake of Rage Original South Regional QA",(96,70),
       "9dfcffc4b9832db8878f2b87c7a6376a150bd4f0ba8b2562fad3c47f31b9d820",
       "a3a35544099c54a3ca66c65762cab16a33cdf19ad603f1ad64307bc6f84aa009"))
HOME,REDGE,LEDGE,SHORE,WATER=(22,42),(25,0),(46,69),(47,50),(47,49)
LEGS=[59,20,20,59]
STEPS=sum(LEGS)+2
RUBY="qa/unified_campaign/JohtoR43LakeShoreCheck.rb"
HARNESS="Data/blue-johto-r43-lake-shore.rb"
MODULE="JohtoR43LakeShoreCheck"
SCHEMA=79
STATUS="WINDOWS_REGIONAL_JOHTO_R43_LAKE_NATIVE_DRY_SHORE_AND_RETURN_PASSED_NOT_RELEASE_APPROVED"
PHASES=("R43_LAKE_NATIVE_ORIGINAL_APPROACH","R43_LAKE_NATIVE_OFFSET_BORDER",
        "LAKE_NATIVE_DRY_BANK_STILLWATER_VIEW","LAKE_R43_NATIVE_RECIPROCAL_RETURN")
SCRIPT_BLOB=stock.SCRIPT_BLOB
PRIOR={"native_v78_route43_south_waypoint_not_replayed":{"run":46862404579,"job":143394834172,
       "commit":"c148beca7b3d82497ae5b7a3e019c3303d5ab181","marker":prev.STATUS,
       "harness_git_blob":"c30882aa1068f91bd235d578f89c45d7badbb4db"}}
SCOPE={"route34_started_on_previously_verified_apron":False,
       "v78_geographic_waypoint_only_no_prior_story_state":HOME,
       "native_dry_lanes":((14,35),(15,36),(24,45),(25,46),(26,47),(27,48)),
       "selected_original_tile396_lane":[REDGE,LEDGE],"single_author_seam":SOURCE_ROW,
       "natural_dry_lake_bank_and_stillwater_facing_only":[SHORE,WATER],
       "zero_new_events_no_lake_arrive_no_gyarados_no_wild_battle_no_save_or_surf":True}

def audit(grids,rows):
    r,l=(grids[k] for k in (R43,LAKE)); g=a.g
    related=[x for x in rows if {R43,LAKE}&{x["from_id"],x["to_id"]}]
    REQUIRE(related==[SOURCE_ROW,
       dict(from_id=131,from_edge="West",from_offset=48,to_id=127,to_edge="East",to_offset=0),
       dict(from_id=131,from_edge="East",from_offset=56,to_id=133,to_edge="West",to_offset=0),
       prev.SOURCE_ROW],"Costuras fonte R43/Lake mudaram.")
    comp=g.walk(r,HOME)
    lanes=[(p,q) for p,q in g.edge_pairs(grids,SOURCE_ROW) if p in comp and
          all(g.allows(r,p,b) and g.allows(l,q,8//b) for b in (1,8))]
    REQUIRE(lanes==[((x,0),(x+21,69)) for x in (14,15,24,25,26,27)] and
        g.tile_stack(r,REDGE)==g.tile_stack(l,LEDGE)==g.tile_stack(l,SHORE)==(396,) and
        len(comp)==443 and len(g.walk(l,LEDGE))==321 and g.surface(l,WATER)==6 and
        g.tile_stack(l,WATER)==(316,) and g.allows(l,SHORE,8) and
        [comp.get(REDGE),g.walk(l,LEDGE).get(SHORE),g.walk(l,SHORE).get(LEDGE),
         g.walk(r,REDGE).get(HOME)]==LEGS,"A margem seca real não corresponde.")
    return [p[0] for p,_ in lanes]

def mount(game,stage,rows,serialize):
    return gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)

def additional_files(game):
    rel="Data/Scripts.rxdata"
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==PRIOR[
               "native_v78_route43_south_waypoint_not_replayed"]["harness_git_blob"] and
            a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==SCRIPT_BLOB and
            a.ci.run_git(game,"hash-object","--no-filters",rel)==SCRIPT_BLOB,
            "Recibo R43 ou MapFactory original fora da revisão.")
    return {}

def regional_pbs(ids):
    c,o=ids
    return {a.LOCAL_PBS_CONNECTIONS:f"{c},North,0,{o},South,21\n".encode(),
            a.LOCAL_PBS_METADATA:"".join(f"[{i:03d}]\nName = {spec[2]}\nOutdoor = true\n"
                                        for i,spec in zip(ids,SPEC,strict=True)).encode()}

def preserve_tables(old,new,om,nm,ids):
    r,o=ids
    REQUIRE(isinstance(old,list) and isinstance(new,list) and len(new)==len(old)+1 and
        new[:-1]==old and not any({p[0],p[3]}&set(ids) for p in old) and len(new[-1])==6 and
        [new[-1][0],text(new[-1][1]),new[-1][2],new[-1][3],text(new[-1][4]),new[-1][5]]==[r,"N",0,o,"S",21],
        "Só a costura autoral R43/Lake of Rage podia ser adicionada.")
    REQUIRE(set(nm)==set(om)|set(ids) and all(nm.get(i)==row for i,row in om.items()) and
        all(text(nm[i].attrs["@real_name"])==spec[2] and nm[i].attrs["@outdoor_map"] is True
            for i,spec in zip(ids,SPEC,strict=True)),"Metadados originais não foram preservados.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_R43_LAKE_SHORE_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()


def proof(raw,token,ids):
    r,l=ids
    REQUIRE(len(raw)<1200 and raw.endswith(b"\n"),"Recibo inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==10 and lines[:2]==["JOHTO_R43_LAKE_SHORE_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),"Wire inválido.")
    expected=[[r,*HOME],LEGS,[r,*REDGE,8,l,*LEDGE],[l,*SHORE,8,*WATER,6],
         [l,*LEDGE,2,r,*REDGE],[r,*HOME],[STEPS,STEPS,0,0],[r,l,*LEDGE,l,r,*REDGE]]
    REQUIRE([list(map(int,row.split(","))) for row in lines[2:]]==expected,"Margem seca, costura ou retorno divergiram.")
    return {"native_reciprocal_dry_transitions":2,"native_lake_dry_shore":SHORE,
       "native_stillwater_only_observed":WATER,"native_steps":STEPS,"synthetic_saves":0,
       "no_lake_story_gyarados_battle_or_release":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto margem Lake of Rage não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
