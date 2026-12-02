"""Original Lighthouse handover via the stock Bag removal, disposable only."""
import re,subprocess,sys
from qa.unified_campaign import johto_olivine_lighthouse_jasmine as hall
from qa.unified_campaign import johto_cianwood_medicine as medicine
from server.ruby_marshal import loads

a,gold,REQUIRE=hall.a,hall.gold,hall.REQUIRE
SPEC,CONNECTION_COUNT,SOURCE_ROW=hall.SPEC,0,None
RUBY="qa/unified_campaign/JohtoOlivineAmpharosCureCheck.rb"
HARNESS="Data/blue-johto-olivine-ampharos-cure.rb"
MODULE="JohtoOlivineAmpharosCureCheck"
SCHEMA=66
STATUS="WINDOWS_REGIONAL_JOHTO_LIGHTHOUSE_NATIVE_MEDICINE_CONSUMED_AND_AMPHAROS_CURE_ONCE_PASSED_NOT_RELEASE_APPROVED"
PHASES=("AMPHAROS_CURE_LIGHT_ROOM_ACTION","AMPHAROS_CURE_NO_RETURN_REFUSED",
        "AMPHAROS_CURE_NATIVE_ONE_ITEM_REMOVED","AMPHAROS_CURE_NO_DUPLICATE_NATIVE_5F_RETURN")
SOURCE="scripts/regions/JohtoJasmine.rb"
SOURCE_BLOB="38342562ff99802261e2b9b36eaf3052ef697b28"
STORY="Data/blue-johto-ampharos-cure-source.rb"
READY="Data/blue-johto-ampharos-cure-ready.txt"
READY_VALUE=b"BLUE_JOHTO_AMPHAROS_CURE_V1_READY\n"
CALL="JohtoOlivineAmpharosCureCheck.native_delivery"
HOME=hall.prev.LAND
PRIOR={"native_v62_request_and_top_floor":{
        "run":46831588682,"job":143289729003,"commit":"68deec2294b622fc74a57a67862b074166243b9f",
        "harness":hall.RUBY,"harness_git_blob":"5e989d6c47f920bafb51d027cab28beff7208ad6","marker":hall.STATUS},
       "native_v64_one_exact_key":{
        "run":46835814433,"job":143303865478,"commit":"c4044842d22810f1c827e9db2e8718559f75a2df",
        "harness":medicine.RUBY,"harness_git_blob":"d4f0938ae6ed4347ae277a7929831b4680e077dc","marker":medicine.STATUS},
       "native_v65_return_flag_only_restored_after_refusal":{
        "run":46837163382,"job":143308362972,"commit":"d34e2e037fd4580634e6a108dca28aaee91a1e99",
        "harness":"qa/unified_campaign/JohtoCianwoodReturnCheck.rb",
        "harness_git_blob":"efd47dceb5b7560349a7080302e181bac477bc05",
        "marker":"WINDOWS_REGIONAL_JOHTO_CIANWOOD_OLIVINE_NATIVE_MEDICINE_RETURN_ONCE_PASSED_NOT_RELEASE_APPROVED"}}
SCOPE={"route34_started_on_previously_verified_apron":False,
       "starts_in_prior_verified_top_arrival_not_replay_full_lighthouse":HOME,
       "only_exact_previous_qa_flags_and_item_reconstituted":True,
       "same_clean_room_stock_actors_no_animations_or_disappearance":True,
       "only_top_jasmine_action_command_replaces_test_handler":True,
       "project_unchanged_jasmine_cure_source_git_blob":SOURCE_BLOB,
       "ready_marker_disposable_manual_compatibility_proof_only":True,
       "single_native_bag_remove_traced_not_replaced":True,
       "only_logical_cure_not_canonical_cutscene_or_gym_or_chuck":True,
       "preserve_stock_disk_table_no_real_save_or_release":True}

def mount(game,stage,rows,serialize):
    data,before,ids,widths=hall.mount(game,stage,rows,serialize)
    z=ids[-1]
    path=f"Data/Map{z:03d}.rxdata"
    top=loads(data[path]); ev=top.attrs["@events"][2].attrs
    p=ev["@pages"][0].attrs
    commands=p["@list"]
    REQUIRE((ev["@x"],ev["@y"])==hall.JASMINE and p["@trigger"]==0 and
            [c.attrs["@code"] for c in commands]==[355,0] and
            commands[0].attrs["@parameters"]==[hall.ACT.encode()],"Evento V62 divergiu.")
    commands[0].attrs["@parameters"]=[CALL.encode()]
    classes,_,_,_,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    data[path]=marshal(top,classes)
    REQUIRE(loads(data[path])==top,"Sala com evento candidato não serializou.")
    system=loads(data[a.o.SYSTEM])
    system.attrs.update({"@start_map_id":z,"@start_x":HOME[0],"@start_y":HOME[1]})
    data[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    return data,before,ids,widths

def additional_files(game):
    for p in PRIOR.values():
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{p['harness']}")==p["harness_git_blob"],
                "Recibo do pedido, farmácia ou retorno mudou.")
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{SOURCE}")==SOURCE_BLOB and
            a.o.read(game,READY,optional=True) is None,"Fonte ou marcador stock não correspondem.")
    local=lambda sha: subprocess.run(["git","cat-file","blob",sha],cwd=a.ci.ROOT,
                          capture_output=True,check=True,timeout=10).stdout
    src=local(SOURCE_BLOB); item=local(PRIOR["native_v64_one_exact_key"]["harness_git_blob"])
    REQUIRE(0<len(src)<8000 and b"def self.deliver_medicine" in src and
            0<len(item)<12000 and b"def self.register_runtime_item" in item,"Fonte original inválida.")
    floor=hall.additional_files(game); key=medicine.additional_files(game)
    helper="Data/blue-johto-lighthouse-2f-v57-verified.rb"
    # V62 reads the exact Git blob; V63 read the same pin through a Windows checkout.
    REQUIRE(helper in floor and helper in key and key[helper].replace(b"\r\n",b"\n")==floor[helper] and
            all(floor[k]==key[k] for k in (floor.keys()&key.keys())-{helper}) and
            READY not in floor and READY not in key,"Predecessores não concordam ou marcador pré-existe.")
    return {**key,**floor,STORY:src,READY:READY_VALUE,"Data/blue-johto-cianwood-v64-verified.rb":item}

regional_pbs=hall.regional_pbs
preserve_tables=hall.preserve_tables

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_AMPHAROS_CURE_CONFIG_V1\n{token}\n{','.join(map(str,ids))}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1300 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines(); *_,v,z=ids
    REQUIRE(len(ls)==12 and ls[:2]==["JOHTO_AMPHAROS_CURE_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    expected=[[z,*HOME],[4,3],[z,*hall.STAND,8,*hall.JASMINE],[0,1,0],[1,1,0,0],
              [1,1,1,0],[1,1,0,0,0,3],[z,*hall.prev.BACK,v,*hall.prev.RETURN],
              [1179,1180,1179,0],[7,7,0,0,0]]
    REQUIRE([list(map(int,row.split(","))) for row in ls[2:]]==expected,"Entrega, cura, item ou isolamento não comprovados.")
    return {"authored_no_return_delivery_refused":True,"native_key_removed_once":True,"quantity_before_after_repeat":[1,0,0],
            "original_ampharos_cured_flag_once":True,"no_visual_cure_or_gym_claim":True,
            "stock_disk_item_table_unchanged":True,"runtime_catalog_restored":True,"native_steps":7,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto entrega da medicina não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
