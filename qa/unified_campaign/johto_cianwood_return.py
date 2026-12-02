"""Native Cianwood→R41→R40→Olivine with the original return-with-medicine callback."""
import re,subprocess,sys
from qa.unified_campaign import johto_cianwood_medicine as prev
from qa.unified_campaign import johto_cianwood_r41_dock as dock
from qa.unified_campaign import johto_r41_story_surf as r41
from server.ruby_marshal import text

a,gold,REQUIRE=dock.a,dock.gold,dock.REQUIRE
ocean,shore=dock.prev,dock.prev.prev.shore
C,R41,R40,O=dock.CITY,ocean.R41,ocean.R40,shore.OLIVINE
SPEC=(dock.SPEC[0],ocean.SPEC[1],shore.SPEC[1],shore.SPEC[0])
SOURCE_ROW=[dock.SOURCE_ROW,ocean.SOURCE_ROW,shore.SOURCE_ROW]
CONNECTION_COUNT=3
HOME,BOARD,C_EDGE,D_EDGE=dock.SHORE,dock.BOARD,dock.CITY_EDGE,dock.R41_EDGE
N_EDGE,S_EDGE=ocean.R41_EDGE,ocean.R40_EDGE
MARGIN,OE,LAND=shore.SHORE,shore.RE,shore.CE
PLAN=((6,17),(8,4),(6,1),(8,1),(6,1),(8,1),(6,20),(8,10),(6,1),(8,2),(6,1),
      (8,1),(6,2),(8,1),(6,5),(8,1),(6,3),(8,4),(6,2),(8,12),(6,2),(8,6))
RUBY="qa/unified_campaign/JohtoCianwoodReturnCheck.rb"
HARNESS="Data/blue-johto-cianwood-return.rb"
MODULE="JohtoCianwoodReturnCheck"
SCHEMA=65
STATUS="WINDOWS_REGIONAL_JOHTO_CIANWOOD_OLIVINE_NATIVE_MEDICINE_RETURN_ONCE_PASSED_NOT_RELEASE_APPROVED"
PHASES=("CIANWOOD_RETURN_READY_AND_NATIVE_CONTROLS","CIANWOOD_RETURN_NATIVE_WATER_TO_R41",
        "CIANWOOD_RETURN_NATIVE_R41_98_WATER_STEPS","CIANWOOD_RETURN_NATIVE_R40_LANDING",
        "CIANWOOD_RETURN_OLIVINE_AUTHORED_ARRIVAL_ONCE")
PRIOR={"native_v64_one_canonical_key":{"run":46835814433,"job":143303865478,
        "commit":"c4044842d22810f1c827e9db2e8718559f75a2df","harness":prev.RUBY,
        "harness_git_blob":"d4f0938ae6ed4347ae277a7929831b4680e077dc","marker":prev.STATUS},
       "native_v53_route41_only":{"run":46811185236,"job":143221511768,
        "commit":"6a3d5febf42a89d0d8f1e89cf03743a3d118fc6e","harness":r41.RUBY,
        "harness_git_blob":"1988f6a03c5b4b0729bf34b35be74e416f25f134","marker":r41.STATUS},
       "actual_dock_native_surf_helper":{**prev.prev.PRIOR["only_reconstituted_cianwood_arrival"]},
       "hm03":r41.PRIOR["hm03_item_only"],"fog":r41.PRIOR["fog"],
       "native_v48_cianwood_geometry":{"run":46799152601,"job":143180820864,
        "commit":"f5e7a576a9d7bfa9d43ccbc6eb0e027b65d4dc48","harness":dock.RUBY,
        "harness_git_blob":"3bd66890e784f773b7711d6141fda9277832444a","marker":dock.STATUS}}
SCOPE={"route34_started_on_previously_verified_apron":False,
       "start_at_native_cianwood_dock_after_independent_v64":HOME,
       "three_exact_unchanged_original_connections_no_extra_edges":SOURCE_ROW,
       "r41_verified_98_step_awake_original_water_corridor":PLAN,
       "only_reconstituted_predecessors":["cianwood_visited","route41_visited",
        "cianwood_medicine_received","bag.SECRETPOTION_one","bag.HM03_one","FOG"],
       "hm03_taught_natively_again_local_gates":True,"native_dry_mapfactory_arrival_then_qa_bound_original_return":True,
       "callback_does_not_itself_check_coordinates_binding_enforces":True,
       "no_lighthouse_heal_chuck_or_delivery":True,"stock_catalog_restored_and_no_item_use":True}

def audit(grids,rows):
    dock.audit(grids,rows); ocean.audit(grids,rows); shore.audit(grids,rows)
    g,d=a.g,grids[R41]
    points=[D_EDGE]
    for dr,n in PLAN:
        dx,dy={6:(1,0),8:(0,-1)}[dr]
        for _ in range(n):
            x,y=points[-1];points.append((x+dx,y+dy))
    REQUIRE(len(points)==len(set(points))==99 and points[-1]==N_EDGE and
      all(g.surface(d,p)==7 and len(g.tile_stack(d,p))==1 for p in points) and
      D_EDGE in {q for _,q in g.edge_pairs(grids,SOURCE_ROW[0])} and
      N_EDGE in {q for _,q in g.edge_pairs(grids,SOURCE_ROW[1])},
      "Corredor original R41 ou tiles de água mudaram.")
    return []

def mount(game,stage,rows,serialize):
    return gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)

def additional_files(game):
    for p in PRIOR.values():
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{p['harness']}")==p["harness_git_blob"],
                "Recibo de travessia, HM03, Fog ou medicina mudou.")
    base=prev.additional_files(game); surf=dock.additional_files(game)
    REQUIRE(all(base[k]==surf[k] for k in base.keys()&surf.keys()),"Fontes herdadas divergiram.")
    both={**base,**surf}
    for key,path in (("native_v64_one_canonical_key","Data/blue-johto-cianwood-v64-verified.rb"),
                     ("native_v48_cianwood_geometry","Data/blue-johto-cianwood-r41-v48-verified.rb")):
        raw=subprocess.run(["git","cat-file","blob",PRIOR[key]["harness_git_blob"]],cwd=a.ci.ROOT,
                           capture_output=True,check=True,timeout=10).stdout
        REQUIRE(path not in both and 0<len(raw)<12000,"Helper histórico inválido.")
        both[path]=raw
    return both

def regional_pbs(ids):
    c,s,r,o=ids
    lines=f"{c},East,0,{s},West,6\n{r},South,0,{s},North,21\n{r},East,0,{o},West,0\n"
    return {a.LOCAL_PBS_CONNECTIONS:lines.encode(),
      a.LOCAL_PBS_METADATA:"".join(f"[{i:03d}]\nName = {sp[2]}\nOutdoor = true\n"
        for i,sp in zip(ids,SPEC,strict=True)).encode()}

def preserve_tables(old,new,om,nm,ids):
    c,s,r,o=ids
    REQUIRE(isinstance(old,list) and len(new)==len(old)+3 and new[:-3]==old and
      not any({p[0],p[3]}&set(ids) for p in old) and all(len(p)==6 for p in new[-3:]) and
      [[i,text(e),x,j,text(f),y] for i,e,x,j,f,y in new[-3:]]==
      [[c,"E",0,s,"W",6],[r,"S",0,s,"N",21],[r,"E",0,o,"W",0]],
      "Alterou conexões fora das três originais.")
    REQUIRE(set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
      all(text(nm[i].attrs["@real_name"])==sp[2] and nm[i].attrs["@outdoor_map"] is True
          for i,sp in zip(ids,SPEC,strict=True)),"Metadados stock mudaram.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_CIANWOOD_RETURN_CONFIG_V1\n{token}\n{','.join(map(str,ids))}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1500 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines();c,s,r,o=ids
    REQUIRE(len(ls)==15 and ls[:2]==["JOHTO_CIANWOOD_RETURN_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    expected=[[c,*HOME],[2,98,56,3],[1,2,3,0],[1,1,2,1],
        [c,*C_EDGE,6,s,*D_EDGE],[s,*N_EDGE,8,r,*S_EDGE],[r,*MARGIN,0],
        [r,*OE,6,o,*LAND],[c,s,*D_EDGE,s,r,*S_EDGE,r,o,*LAND],
        [0,0,0,1,0],[1,1,1,0,0],[o,*LAND],[4,160,1,164,0,0]]
    REQUIRE([list(map(int,row.split(","))) for row in ls[2:]]==expected,
        "Mar, chegada original, estado ou isolamento não comprovados.")
    return {"native_original_map_seams":3,"native_route41_water_steps":98,"native_surf_distance":160,
            "native_steps":164,"medicine_carried_without_consumption":True,"original_return_flag_once":True,
            "runtime_catalog_restored":True,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto retorno com medicina não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
