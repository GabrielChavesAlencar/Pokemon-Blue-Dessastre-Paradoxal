"""One unchanged author PBS connection: Route 38 south to Route 39 north."""
import re
import subprocess
import sys

from qa.unified_campaign import johto_r34_goldenrod as gold
from server.ruby_marshal import text

a,REQUIRE=gold.a,gold.a_REQUIRE
R38,R39=118,119  # source IDs, never runtime or integration reservations
SOURCE_ROW=dict(from_id=R39,from_edge="North",from_offset=3,to_id=R38,to_edge="South",to_offset=0)
EXCLUDED=(dict(from_id=R39,from_edge="South",from_offset=0,to_id=85,to_edge="North",to_offset=0),
          dict(from_id=120,from_edge="North",from_offset=48,to_id=R39,to_edge="South",to_offset=0))
SPEC=(
    (R38,"JOHTO_ROUTE_38","Route 38 Regional QA",(98,39),
     "f72eb48482747f69546d6513375c82813f11456670f56f51d4edecf899bad997",
     "1276eeea303c1bffcc306682ebdbd651a1ed32bda2860c58b2de014d818054e6"),
    (R39,"JOHTO_ROUTE_39","Route 39 Regional QA",(46,34),
     "1dc467aa99bba91a07589cd334fbb7ca285023689a637029e73cc8ee6cdab927",
     "c7d87f66628b6b061392b921eec8227707cf55ddf23d806ad9cc9f0fb771cb3f"),
)
APRON,E38,E39,WAY=(24,20),(21,38),(24,0),(24,8)
LEGS=[21,12,12,21]
STEPS=68
RUBY="qa/unified_campaign/JohtoR38R39NativeCheck.rb"
HARNESS="Data/blue-johto-r38-r39-native.rb"
MODULE="JohtoR38R39NativeCheck"
CONNECTION_COUNT=1
SCHEMA=39
STATUS="WINDOWS_REGIONAL_JOHTO_NATIVE_R38_R39_SHIFTED_SEAM_AND_RETURN_PASSED_NOT_RELEASE_APPROVED"
PHASES=("R38_AUTHORED_APRON","R38_NATIVE_APPROACH","R38_R39_NATIVE_SHIFTED_CROSSING",
        "R39_NATIVE_DRY_WAYPOINT","R39_R38_NATIVE_SHIFTED_RETURN")
PREV_RB="qa/unified_campaign/JohtoEcruteakPondSurfCheck.rb"
PRIOR={"independent_ecruteak_pond_not_replayed":{"run":46778638276,"job":143110650351,
       "commit":"c24b010e2fdcbac9b1f5dc2d3415e8bcd7018543",
       "harness_git_blob":"796e280ee227cd0a666c1ab39a5756807c2a32df",
       "marker":"WINDOWS_REGIONAL_JOHTO_ECRUTEAK_NATIVE_POND_SURF_AND_DRY_RETURN_PASSED_NOT_RELEASE_APPROVED"}}
SCOPE={"route34_started_on_previously_verified_apron":False,"starts_directly_on_r38_authored_dry_apron":True,
       "no_ecruteak_to_route38_connection_in_pinned_author_pbs":True,
       "no_regional_story_callbacks_seeded_or_executed":True,"excluded_author_edges":EXCLUDED,
       "source_r39_to_r38_overlap_dry_x_21_through_27":True,"olivine_route40_or_surf_not_mounted":True}

def audit(grids,rows):
    g=a.g
    found=[p for p in rows if {R38,R39}&{p["from_id"],p["to_id"]}]
    REQUIRE(found==[SOURCE_ROW,*EXCLUDED],"Inventário de conexões R38/R39 mudou.")
    src,dst=grids[R39],grids[R38]
    overlap=[(p,q) for p,q in g.edge_pairs(grids,SOURCE_ROW)
             if g.allows(src,p,8) and g.allows(dst,q,1)]
    REQUIRE((dst.shape,src.shape)==(SPEC[0][3],SPEC[1][3]) and
            overlap==[((x,0),(x-3,38)) for x in range(21,28)] and (E39,E38) in overlap,
            "Sete passagens secas originais ou seu deslocamento mudaram.")
    REQUIRE([g.tile_stack(k,p) for k,p in ((dst,APRON),(dst,E38),(src,E39),(src,WAY))]
            ==[(96,),(112,),(97,),(396,)] and
            [g.walk(k,p).get(q) for k,p,q in ((dst,APRON,E38),(src,E39,WAY),
              (src,WAY,E39),(dst,E38,APRON))]==LEGS and
            all(not g.allows(k,p,d) for k,p,d in ((dst,(17,38),1),(dst,(25,38),1),
                                                  (src,(20,0),8),(src,(28,0),8))),
            "Trecho seco ou suas bordas não são do doador fixado.")
    return [p[0] for p,_ in overlap]

def mount(game,stage,rows,serialize):
    return gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=APRON)

def additional_files(_game):
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{PREV_RB}")==
        PRIOR["independent_ecruteak_pond_not_replayed"]["harness_git_blob"], "Recibo anterior mudou.")
    return {}

def regional_pbs(ids):
    r,s=ids
    return {a.LOCAL_PBS_CONNECTIONS:f"{s},North,3,{r},South,0\n".encode(),
            a.LOCAL_PBS_METADATA:"".join(f"[{i:03d}]\nName = {spec[2]}\nOutdoor = true\n"
                                       for i,spec in zip(ids,SPEC,strict=True)).encode()}

def preserve_tables(old,new,om,nm,ids):
    r,s=ids
    REQUIRE(isinstance(old,list) and isinstance(new,list) and len(new)==len(old)+1 and
        new[:-1]==old and not any({l[0],l[3]}&set(ids) for l in old) and
        len(new[-1])==6 and [new[-1][0],text(new[-1][1]),new[-1][2],
                            new[-1][3],text(new[-1][4]),new[-1][5]]==[s,"N",3,r,"S",0],
        "Só era permitido compilar a conexão deslocada original.")
    REQUIRE(set(nm)==set(om)|set(ids) and all(nm.get(i)==row for i,row in om.items()) and
        all(text(nm[i].attrs["@real_name"])==spec[2] and nm[i].attrs["@outdoor_map"] is True
            for i,spec in zip(ids,SPEC,strict=True)),"Metadados originais não foram preservados.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_R38_R39_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1200 and raw.endswith(b"\n"),"Recibo inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==9 and lines[:2]==["JOHTO_R38_R39_RESULT_V1",token] and
      all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),"Wire inválido.")
    r,s=ids
    REQUIRE([list(map(int,row.split(","))) for row in lines[2:]]==
      [[r,*APRON],LEGS,[r,*E38,2,s,*E39],[s,*WAY],[s,*E39,8,r,*E38],
       [r,*APRON],[STEPS,STEPS,0,0]],"Prova de caminhada nativa/deslocamento/retorno divergiu.")
    return {"native_map_factory_border_crossings":2,"physical_walk_legs":LEGS,
       "native_walk_callbacks":STEPS,"native_walk_stat_delta":STEPS,"native_autosaves":0,
       "actual_r39_north_waypoint":WAY,"new_warps":0,"synthetic_prior_story_flags":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto R38/R39 não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
