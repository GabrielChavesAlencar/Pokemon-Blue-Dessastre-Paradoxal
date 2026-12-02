"""Original Mahogany–R43 boundary and genuine once-only route arrival."""
import re,subprocess,sys
from qa.unified_campaign import johto_r42_mahogany_arrival as prev
from qa.unified_campaign import johto_ecruteak_r42_gate as access
from qa.unified_campaign import johto_r39_olivine_native as stock
from server.ruby_marshal import text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
CITY,R43=87,131
SPEC=(prev.SPEC[1],(131,"JOHTO_ROUTE_43","Route 43 Original South Regional QA",(47,48),
      "d3d3cc070e22fe6a0f05dca6ae7cecdb3082b2e65ba132b35fd56bab32c8d3c8",
      "58ac6034354ac3eb7be9725488ddb7e5b4e8cab8a4b0c6ead65cd921d2e168f3"))
SOURCE_ROW=dict(from_id=87,from_edge="North",from_offset=0,to_id=131,to_edge="South",to_offset=0)
CONNECTION_COUNT=1
HOME,CEDGE,REDGE=(5,31),(22,0),(22,47)
WAY=(22,42)
LEGS=[62,5,5,62]
STEPS=sum(LEGS)+6
RUBY="qa/unified_campaign/JohtoMahoganyR43ArrivalCheck.rb"
HARNESS="Data/blue-johto-mahogany-r43-arrival.rb"
MODULE="JohtoMahoganyR43ArrivalCheck"
SCHEMA=78
STATUS="WINDOWS_REGIONAL_JOHTO_MAHOGANY_R43_NATIVE_DRY_BORDER_AND_ARRIVAL_ONCE_PASSED_NOT_RELEASE_APPROVED"
PHASES=("MAHOGANY_R43_NATIVE_ORIGINAL_APPROACH","MAHOGANY_R43_NATIVE_COLD_STORY_REFUSAL",
        "MAHOGANY_R43_NATIVE_AUTHORED_ARRIVAL","MAHOGANY_R43_NATIVE_REPEAT_AND_RETURN")
PRIOR={"native_mahogany_original_first_arrival":{"run":46861357645,"job":143391200555,
       "commit":"74a647bd0e7aa295da25047082118634c8ca7863","marker":prev.STATUS,
       "harness":prev.RUBY,"harness_git_blob":"80e222e31e73c2819a39f1e9ff4862ce7885f19a"}}
SCOPE={"route34_started_on_previously_verified_apron":False,
       "starts_at_exact_mahogany_road_after_v77_not_later_city_event":HOME,
       "only_mahogany_visited_reconstituted_from_v77":True,
       "no_altered_terrain_no_added_events_one_exact_author_seam":SOURCE_ROW,
       "chosen_reciprocal_dry_lane":[CEDGE,REDGE],"south_route_waypoint":WAY,
       "arrival_binding_QA_only_exact_native_map_factory_no_fake_state":True,
       "control_cold_physical_boundary_open_story_flag_denied":True,
       "canonical_hgss_gatehouse_not_mounted_no_toll_or_lake":True,
       "hgss_refs":{access.ORIGIN+"files/fielddata/eventdata/zone_event/"+k:v for k,v in
          (("084_T28.json","eab21558dd2407c3938de1eb9e24ba9c5fb69cd3"),
           ("042_R43.json","64f45e99351866089a523fb532efd3d68bf98a36"),
           ("138_R43R0101.json","a40a67d5fc78d96a4d75e2383a3d12b079e38484"))},
       "original_story_only_route43_no_lake_arrive":access.STORY_BLOB}

def audit(grids,rows):
    c,r=(grids[i] for i in (CITY,R43)); g=a.g
    linked=[row for row in rows if {CITY,R43}&{row["from_id"],row["to_id"]}]
    REQUIRE(linked==[dict(from_id=131,from_edge="North",from_offset=0,to_id=132,to_edge="South",to_offset=21),
       dict(from_id=131,from_edge="West",from_offset=48,to_id=127,to_edge="East",to_offset=0),
       prev.SOURCE_ROW,dict(from_id=131,from_edge="East",from_offset=56,to_id=133,to_edge="West",to_offset=0),
       dict(from_id=87,from_edge="East",from_offset=8,to_id=133,to_edge="West",to_offset=0),SOURCE_ROW],
       "As ligações originais não correspondem.")
    city=g.walk(c,HOME)
    pairs=g.edge_pairs(grids,SOURCE_ROW)
    dry=[(from_,to_) for from_,to_ in pairs if from_ in city and
         all(g.allows(c,from_,bit) and g.allows(r,to_,8//bit) for bit in (1,8))]
    REQUIRE(dry==[((x,0),(x,47)) for x in range(19,25)] and len(city)==534 and
       g.tile_stack(c,CEDGE)==g.tile_stack(r,REDGE)==(96,) and
       g.tile_stack(r,WAY)==(116,) and len(g.walk(r,REDGE))==443 and
       [city.get(CEDGE),g.walk(r,REDGE).get(WAY),g.walk(r,WAY).get(REDGE),
        g.walk(c,CEDGE).get(HOME)]==LEGS,"Não é o mesmo corredor N/S do autor.")
    return list(range(19,25))

def mount(game,stage,rows,serialize):
    return gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)

def additional_files(game):
    for p in PRIOR.values():
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{p['harness']}")==p["harness_git_blob"],
                "Recibo de chegada fora das fontes fixadas.")
    rel="Data/Scripts.rxdata"
    REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==stock.SCRIPT_BLOB and
            a.ci.run_git(game,"hash-object","--no-filters",rel)==stock.SCRIPT_BLOB,
            "MapFactory stock mudou.")
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{access.STORY}")==access.STORY_BLOB,
            "Callback original mudou.")
    story=subprocess.run(["git","cat-file","blob",access.STORY_BLOB],cwd=a.ci.ROOT,capture_output=True,
                         check=True,timeout=10).stdout
    REQUIRE(0<len(story)<16000 and b"def self.route43" in story,"Fonte de chegada inválida.")
    out=a.story.checked_story(a.ci.ROOT,a.ci.run_git)
    del out["Data/blue-johto-well-azalea.rb"]
    return {**out,access.SCRIPT:story}

def regional_pbs(ids):
    r,c=ids
    return {a.LOCAL_PBS_CONNECTIONS:f"{r},North,0,{c},South,0\n".encode("ascii"),
            a.LOCAL_PBS_METADATA:"".join(f"[{i:03d}]\nName = {sp[2]}\nOutdoor = true\n"
                                       for i,sp in zip(ids,SPEC,strict=True)).encode("ascii")}

def preserve_tables(old,new,om,nm,ids):
    r,c=ids
    REQUIRE(isinstance(old,list) and isinstance(new,list) and new[:-1]==old and
            len(new)==len(old)+1 and not any({l[0],l[3]}&set(ids) for l in old) and len(new[-1])==6 and
            [new[-1][0],text(new[-1][1]),new[-1][2],new[-1][3],text(new[-1][4]),new[-1][5]]==
                [r,"N",0,c,"S",0],"Não alterar costuras globais.")
    REQUIRE(set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
            all(text(nm[i].attrs["@real_name"])==sp[2] and nm[i].attrs["@outdoor_map"] is True
                for i,sp in zip(ids,SPEC,strict=True)),"Metadados originais alterados.")


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_MAHOGANY_R43_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    c,r=ids
    REQUIRE(len(raw)<1300 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==11 and ls[:2]==["JOHTO_MAHOGANY_R43_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    expect=[[c,*HOME],LEGS,[r,*WAY],[c,r,*REDGE,r,c,*CEDGE]*3,[0,1,0],[1,1,0],[1,0],
            [c,*HOME],[STEPS,STEPS,0,0,0]]
    REQUIRE([list(map(int,x.split(","))) for x in ls[2:]]==expect,"Borda, estado ou volta não corresponde.")
    return {"native_reciprocal_author_crossings":6,"route43_original_first_arrival_once":True,
            "physical_cold_visit_no_story":True,"native_route43_south_road":WAY,"native_steps":STEPS,
            "synthetic_saves":0,"no_lake_or_release":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto chegada R43 não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
