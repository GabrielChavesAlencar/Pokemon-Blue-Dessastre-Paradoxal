"""Mt. Mortar original 1F ↔ Back, native dry passage to east exit lip."""
from copy import deepcopy
import re,subprocess,sys
from qa.unified_campaign import johto_r42_mortar_west as prev
from server.ruby_marshal import loads,text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
CAVE,BACK=128,129
SPEC=(prev.SPEC[1],(129,"JOHTO_MT_MORTAR_B1F","Mt. Mortar Original Back 1F Regional QA",(110,100),
       "312a67fc56709d8a606e7486bf449b3ad3dc3f9783a42a75f6fad666e180873e",
       "6deec04e854222605cba75635bfd6373d65f6ad291596e04d57e00c060b204b4"))
CONNECTION_COUNT,SOURCE_ROW=0,None
HOME,WEST,CENTER,CENTER_LAND,EAST_LIP=(40,53),(40,52),(62,52),(62,53),(76,66)
BACK_LAND_W,BACK_LIP_W,BACK_LAND_C,BACK_LIP_C=(36,87),(36,88),(58,87),(58,88)
BACK_DS=((35,81),(57,81),(82,81))
BACK_SHIFT=(1,8)
LEGS=[1,23,27,28,23]
STEPS=sum(LEGS)
RUBY="qa/unified_campaign/JohtoMortarBackPassageCheck.rb"
HARNESS="Data/blue-johto-mortar-back-passage.rb"
MODULE="JohtoMortarBackPassageCheck"
SCHEMA=75
STATUS="WINDOWS_REGIONAL_JOHTO_MORTAR_NATIVE_BACK_PASSAGE_TO_EAST_LIP_AND_RETURN_PASSED_NOT_RELEASE_APPROVED"
PHASES=("MORTAR_BACK_NATIVE_FIRST_ARCH_ENTRY","MORTAR_BACK_NATIVE_DRY_WEST_TO_CENTER",
        "MORTAR_ENTRANCE_NATIVE_APPROACH_EAST_EXIT_LIP","MORTAR_BACK_NATIVE_RECIPROCAL_RETURN")
PRIOR={**prev.PRIOR,"v74_native_west_and_first_back_arch":{"run":46857063238,"job":143376243667,
       "commit":"f99c534d8d0bbd44d09d4cd90b86a59379f4a892","marker":prev.STATUS,
       "harness_git_blob":"5f1d478f41df662dbebebdafe87337bca6d0d320"}}
SCOPE={"route34_started_on_previously_verified_apron":False,
       "start_one_step_south_of_actual_v74_verified_back_arch":HOME,
       "unchanged_donor_maps_original_entrance_and_back":True,
       "author_manifest_incorrectly_names_back_donor_B1F_preserved_source_symbol":SPEC[1][1],
       "hgss_1f_back_reciprocal_arch_exit_anchor_pairs":[[4,0],[5,1]],
       "back_coordinate_translation_from_three_original_return_frames":BACK_SHIFT,
       "native_west_center_open_dry_component":[BACK_LIP_W,BACK_LIP_C],
       "third_back_portal_not_on_reachable_west_center_component":True,
       "reach_original_east_entrance_lip_only_not_r42_or_mahogany":EAST_LIP,
       "all_four_test_portals_qa_only_no_story":True,
       "hgss_source_refs":{**prev.SCOPE["hgss_geometry_references"],
         prev.prev.prev.ORIGIN+"files/fielddata/eventdata/zone_event/236_D38R0102.json":"c1f07666d498196ae5824e33fa671d854a072c62"}}

def audit(grids,rows):
    front,back=(grids[i] for i in (CAVE,BACK)); g=a.g
    REQUIRE(not any({CAVE,BACK}&{r["from_id"],r["to_id"]} for r in rows),
            "Não presumir costura exterior nativa.")
    frames=[(x+BACK_SHIFT[0],y+BACK_SHIFT[1]) for x,y in BACK_DS]
    REQUIRE(frames==[(36,89),(58,89),(83,89)] and
            [g.tile_stack(back,p) for p in frames]==[(705,433,918),(705,433,918),(705,433,385)] and
            all(not g.allows(back,p,0) for p in frames) and
            [g.tile_stack(back,p) for p in (BACK_LAND_W,BACK_LIP_W,BACK_LAND_C,BACK_LIP_C,(83,88))]==
              [(919,),(697,927),(919,),(697,927),(697,393)],"Saídas internas mapeadas não correspondem.")
    wd=g.walk(back,BACK_LAND_W,(BACK_LIP_W,)); cd=g.walk(back,BACK_LAND_C,(BACK_LIP_C,))
    f=g.walk(front,CENTER_LAND,(CENTER,))
    REQUIRE(len(wd)==len(cd)==645 and not any(x in wd or x in cd for x in ((83,87),(83,88))) and
          [g.tile_stack(front,p) for p in (HOME,WEST,CENTER,CENTER_LAND,EAST_LIP,(76,67))]==
            [(532,),(590,392),(590,393),(532,),(697,392),(705,433,384)] and
          not g.allows(front,(76,67),0) and not any(x in f for x in ((26,66),(51,70),(65,73),(87,52))) and
          [g.walk(front,HOME).get(WEST),wd.get(BACK_LIP_C),f.get(EAST_LIP),
           g.walk(front,EAST_LIP).get(CENTER),cd.get(BACK_LIP_W)]==LEGS,
          "Os dois bolsões secos ou o lábio leste mudaram.")
    return []

def door_plan(ids):
    c,b=ids
    return ((c,1,WEST,b,BACK_LAND_W,8),(b,2,BACK_LIP_C,c,CENTER_LAND,2),
            (c,2,CENTER,b,BACK_LAND_C,8),(b,1,BACK_LIP_W,c,HOME,2))

def mount(game,stage,rows,serialize):
    payload,before,ids,widths=gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    for source,event,xy,dest,arrival,face in door_plan(ids):
        rel=f"Data/Map{source:03d}.rxdata"; m=loads(payload[rel]); stock=deepcopy(m.attrs)
        pg=page(warp=(dest,*arrival),touch=True)
        pg.attrs["@list"][0].attrs["@parameters"][4]=face
        REQUIRE(event not in m.attrs["@events"] and pg.attrs["@trigger"]==1 and
            [op.attrs["@code"] for op in pg.attrs["@list"]]==[201,0] and
            pg.attrs["@list"][0].attrs["@parameters"]==[0,dest,*arrival,face,0],
            "Somente Player Touch nativo permitido.")
        m.attrs["@events"][event]=ruby("RPG::Event",id=event,name=b"JH_MORTAR_BACK_PORTAL_QA",x=xy[0],y=xy[1],pages=[pg])
        REQUIRE(all(m.attrs[k]==v for k,v in stock.items() if k!="@events"),
                "Evento não pode editar terreno ou outro atributo.")
        payload[rel]=marshal(m,classes)
        REQUIRE(loads(payload[rel])==m,"Mapa não serializou.")
    return payload,before,ids,widths


def additional_files(game):
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==
        PRIOR["v74_native_west_and_first_back_arch"]["harness_git_blob"],"Recibo 1F anterior mudou.")
    return prev.additional_files(game)

def regional_pbs(ids):
    return {a.LOCAL_PBS_METADATA:"".join(f"[{i:03d}]\nName = {spec[2]}\nOutdoor = {o}\n"
                     for i,spec,o in zip(ids,SPEC,("false","false"),strict=True)).encode("ascii")}

def preserve_tables(old,new,om,nm,ids):
    REQUIRE(new==old and not any(set(ids)&{row[0],row[3]} for row in old) and
        set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
        [(text(nm[i].attrs["@real_name"]),nm[i].attrs["@outdoor_map"]) for i in ids]==
        [(SPEC[0][2],False),(SPEC[1][2],False)],"Não alterar conexões/metadados stock.")


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_MORTAR_BACK_PASSAGE_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines(); c,b=ids
    REQUIRE(len(ls)==11 and ls[:2]==["JOHTO_MORTAR_BACK_PASSAGE_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    expected=[[c,*HOME],LEGS,[c,*WEST,b,*BACK_LAND_W,8],[b,*BACK_LIP_C,c,*CENTER_LAND,2],
              [c,*EAST_LIP,697,392,705,433,384],[c,*CENTER,b,*BACK_LAND_C,8],
              [b,*BACK_LIP_W,c,*HOME,2],[c,*HOME],[STEPS,STEPS,0,0,0]]
    REQUIRE([list(map(int,s.split(","))) for s in ls[2:]]==expected,"Quatro passagens ou lábio leste divergiram.")
    return {"native_four_reciprocal_interior_doors":True,"native_reaches_actual_east_lip_no_exterior":EAST_LIP,
            "native_dry_steps":STEPS,"synthetic_saves":0,"no_mahogany_or_story":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as ex:
        print("Johto corredor interno Mt. Mortar não completou: "+str(ex),file=sys.stderr)
        sys.exit(1)
