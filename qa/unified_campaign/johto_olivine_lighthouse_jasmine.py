"""Regional QA: original Jasmine request after all six physical Lighthouse arrivals."""
from copy import deepcopy
import re,struct,subprocess,sys
from qa.unified_campaign import johto_olivine_lighthouse_light_room as prev
from server.ruby_marshal import loads

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC,CONNECTION_COUNT,SOURCE_ROW=prev.SPEC,0,None
RUBY="qa/unified_campaign/JohtoOlivineLighthouseJasmineCheck.rb"
HARNESS="Data/blue-johto-olivine-lighthouse-jasmine.rb"
MODULE="JohtoOlivineLighthouseJasmineCheck"
SCHEMA=62
STATUS="WINDOWS_REGIONAL_JOHTO_OLIVINE_LIGHTHOUSE_NATIVE_SIX_FLOORS_AND_JASMINE_REQUEST_ONCE_PASSED_NOT_RELEASE_APPROVED"
PHASES=("LIGHTHOUSE_JASMINE_COLD_GUARDS",*(f"LIGHTHOUSE_JASMINE_PHYSICAL_ASCENT_FROM_{k}" for k in range(6)),
        "LIGHTHOUSE_JASMINE_NATIVE_ACTION_AND_REPEAT","LIGHTHOUSE_JASMINE_NATIVE_RETURN_5F")
SOURCE="scripts/regions/JohtoOlivineCianwood.rb"
SOURCE_BLOB="695c2bc623eed2cb3458f2839834bb4c7c3547a0"
STORY="Data/blue-johto-lighthouse-jasmine-source.rb"
SPRITES={"NPC_HGSS_Jasmine":"0f5f0258759aa57887107c7cc5babb84681a6d57",
         "object_AMPHAROS":"c3d2ffb729186c9394a54c3c5662f9455bb8f1db"}
JASMINE,AMPHAROS=prev.VACANT
STAND=(7,9)
HOME=(38,36)
# Each leg starts on the previous native arrival; (index, event, threshold, adjacent landing, face).
ROUTE=((0,1,(38,35),(8,16),8),(1,2,(2,3),(5,4),2),(2,2,(13,6),(13,8),2),
       (3,2,(10,7),(10,8),2),(4,2,(3,5),(4,6),2),(5,2,(10,10),(9,11),2),
       (6,1,(9,10),(10,11),2))
LEGS=[1,19,10,4,10,10,4,3]
PRIOR={"native_v61_room_geometry":{"run":46829722238,"job":143283489163,
        "commit":"a2287db1723c822b7e405f645f391c35260c2794","marker":prev.STATUS,
        "harness":prev.RUBY,"harness_git_blob":"61f17bf35a060002cc6260fe26ef234abab005fa"},
       "only_seed_exact_v51_1_olivine_visited":{"run":46807712727,"job":143209811246,
        "commit":"53f52c5f2a3768f64b617cd251aa465818185179",
        "harness":"qa/unified_campaign/JohtoR39OlivineStoryCheck.rb",
        "harness_git_blob":"4119fb3d8843737dcd5a4c064e728fd821ee7bcb",
        "marker":"WINDOWS_REGIONAL_JOHTO_R39_OLIVINE_AUTHORED_NATIVE_ARRIVALS_PASSED_NOT_RELEASE_APPROVED"}}
SCOPE={"start_at_previous_native_porch_not_city_stair_replay":HOME,
       "only_reconstituted_prior_flag":"olivine_visited",
       "physical_stock_transfers_followed_by_qa_bindings_to_authored_callbacks":True,
       "top_clean_room_not_original_dm_or_choreography":True,
       "hgss_top_event_position_reference":"f13bdcd507edd8a1532d26aad72a318afffa4f11",
       "only_actor_action_calls_authored_request":JASMINE,"ampharos_visual_only":AMPHAROS,
       "authorized_unchanged_stock_sprites":SPRITES,"story_git_blob":SOURCE_BLOB,
       "not_mounted_pharmacy_secretpotion_healing_chuck_lift_or_eusine":True}
ACT="JohtoOlivineLighthouseJasmineCheck.native_request"

def mount(game,stage,rows,serialize):
    data,before,ids,widths=prev.mount(game,stage,rows,serialize)
    paths=[f"Data/Map{i:03d}.rxdata" for i in ids]
    maps=[loads(data[path]) for path in paths]
    g=a.g; tiles=loads(data[a.o.TILES])
    def grid(world):
        m=deepcopy(world);m.attrs["@events"]={}
        return g.Ground(m,tiles)
    actual=[]; pos=HOME
    for idx,event,threshold,landing,face in ROUTE:
        m=maps[idx]; page=m.attrs["@events"][event].attrs["@pages"][0].attrs
        dst=idx+1 if idx<6 else 5
        REQUIRE(page["@trigger"]==1 and page["@list"][0].attrs["@parameters"]==
                [0,ids[dst],*landing,face,0],"Transferência já verificada foi alterada.")
        blocked=tuple((e.attrs["@x"],e.attrs["@y"]) for i,e in m.attrs["@events"].items() if i!=event)
        if idx==6:
            actual.append(g.walk(grid(m),pos,(prev.BACK,JASMINE,AMPHAROS)).get(STAND))
            pos=STAND
            blocked+=JASMINE,AMPHAROS
        actual.append(g.walk(grid(m),pos,blocked).get(threshold))
        pos=landing
    REQUIRE(actual==LEGS,"Percurso físico divergiu: "+repr(actual))
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    top=maps[-1]; old=deepcopy(top)
    REQUIRE(set(top.attrs["@events"])=={1} and not g.allows(grid(top),prev.LIFT,0)
       and not g.allows(grid(maps[5]),prev.ALT,0) and
       all(g.allows(grid(top),p,0) for p in (JASMINE,AMPHAROS,STAND)),"Sala não é a versão geométrica fixada.")
    for i,(xy,sprite,script) in enumerate(((JASMINE,"NPC_HGSS_Jasmine",ACT),
                                           (AMPHAROS,"object_AMPHAROS",None)),2):
        p=page(sprite=sprite,script=script or ACT)
        if script is None:
            p.attrs["@list"]=p.attrs["@list"][-1:]
        REQUIRE(p.attrs["@through"] is False and p.attrs["@trigger"]==0,"Ator de QA fora de ação.")
        top.attrs["@events"][i]=ruby("RPG::Event",id=i,name=("JH_LIGHTHOUSE_QA_ACTOR_"+str(i)).encode(),
                                    x=xy[0],y=xy[1],pages=[p])
    REQUIRE(all(top.attrs[k]==v for k,v in old.attrs.items() if k!="@events") and
            top.attrs["@events"][1]==old.attrs["@events"][1],"A geometria/porta do topo foi alterada.")
    data[paths[-1]]=marshal(top,classes)
    REQUIRE(loads(data[paths[-1]])==top,"Atores de QA não serializaram.")
    system=loads(data[a.o.SYSTEM])
    system.attrs.update({"@start_map_id":ids[0],"@start_x":HOME[0],"@start_y":HOME[1]})
    data[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(data[a.o.SYSTEM])==system,"Spawn de QA não serializou.")
    return data,before,ids,widths

def additional_files(game):
    for p in PRIOR.values():
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{p['harness']}")==p["harness_git_blob"],
                "Recibo de Olivine ou da sala do farol mudou.")
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{SOURCE}")==SOURCE_BLOB,
            "Progressão original mudou; recuse a ligação temporária.")
    src=subprocess.run(["git","cat-file","blob",SOURCE_BLOB],cwd=a.ci.ROOT,
                       capture_output=True,check=True,timeout=10).stdout
    REQUIRE(0<len(src)<16_000 and all(f"def self.{m}".encode() in src for m in
            ("lighthouse_entrance","lighthouse_floor","jasmine_request")),"Progressão original ausente.")
    for sprite,sha in SPRITES.items():
        path=f"Graphics/Characters/{sprite}.png"
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{path}")==sha and
                a.ci.run_git(game,"hash-object","--no-filters",path)==sha and
                struct.unpack(">2I",a.o.read(game,path,limit=100_000)[16:24])==(256,256),
                "Arte nativa divergiu, sem substituição.")
    # Read inherited geom assets, but only mount the stock region registry/pilot and exact coast callbacks.
    out=a.story.checked_story(a.ci.ROOT,a.ci.run_git)
    del out["Data/blue-johto-well-azalea.rb"]
    return {**prev.additional_files(game),**out,STORY:src}

regional_pbs=prev.regional_pbs
preserve_tables=prev.preserve_tables

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_LIGHTHOUSE_JASMINE_CONFIG_V1\n{token}\n{','.join(map(str,ids))}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==12 and ls[:2]==["JOHTO_LIGHTHOUSE_JASMINE_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    crosses=[n for idx,e,door,land,d in ROUTE for n in
             (ids[idx],*door,ids[idx+1 if idx<6 else 5],*land)]
    steps=sum(LEGS)
    expected=[[ids[0],*HOME],LEGS,crosses,[0,0,0,0,0,0],[1,2,3,4,5,6],
              [ids[-1],*STAND,8,*JASMINE],[1,0],[1,1,6,1,0,0,0,9],
              [ids[5],*prev.RETURN],[steps,steps,0,0,0]]
    REQUIRE([list(map(int,row.split(","))) for row in ls[2:]]==expected,
           "Subida, ação original, recusas, estado ou volta não comprovados.")
    return {"native_stair_transfers":7,"checkpoint_floors_in_native_order":[1,2,3,4,5,6],
            "authored_jasmine_request_once_via_native_action":True,"native_repeat_only_dialogue":True,
            "medicine_received":False,"synthetic_autosaves":0,"native_steps":steps}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto Jasmine no farol não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
