"""Disposable only: native Cianwood receives the exact HGSS quest key once."""
import re,subprocess,sys
from qa.unified_campaign import johto_cianwood_pharmacy as prev

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC,CONNECTION_COUNT,SOURCE_ROW=prev.SPEC,0,None
RUBY="qa/unified_campaign/JohtoCianwoodMedicineCheck.rb"
HARNESS="Data/blue-johto-cianwood-medicine.rb"
# Keep V63 exact action-method ID so the native map/event does not change at all.
MODULE=prev.MODULE
SCHEMA=64
STATUS="WINDOWS_REGIONAL_JOHTO_CIANWOOD_NATIVE_SECRET_POTION_QA_KEY_ITEM_ONCE_PASSED_NOT_RELEASE_APPROVED"
PHASES=("CIANWOOD_MEDICINE_NATIVE_REGISTRATION","CIANWOOD_MEDICINE_READY_NO_REQUEST_REFUSED",
        "CIANWOOD_MEDICINE_AUTHORED_NATIVE_DEPOSIT","CIANWOOD_MEDICINE_NO_DUPLICATE_AND_RETURN")
READY="Data/blue-johto-medicine-ready.txt"
READY_VALUE=b"BLUE_JOHTO_MEDICINE_V1_READY\n"
PRIOR={**prev.PRIOR,"v63_native_geometry_and_unready_refusals":{
        "run":46834095614,"job":143298102204,"commit":"cfaa78305e5d96694a08dd2af4dfd9b0c3d62c91",
        "marker":prev.STATUS,"harness_git_blob":"1876e6a4905f2b9d2b51d03f1b3516546e1cc5c6"}}
SCOPE={**prev.SCOPE,"stock_item_missing_no_backend_marker_or_candidate_item":False,
       "stock_item_absent_on_disk_runtime_only_catalog_overlay":True,"v63_candidate_maps_and_actor_identical":True,
       "runtime_marker_exact_disposable_only_not_production_ready":True,
       "hgss_authoritative_item_reference":{
       "include/constants/items.h":"1464215e7cc735ca1ec630ef76793c3c9fb12128",
       "files/itemtool/itemdata/item_data.csv":"31bc621925074ed0d8e862108f8cc2733c92b473",
       "src/item.c":"7d25cec3473623947aa5036c1588a3c3f5a8e12b",
       "ITEM_SECRETPOTION":{"original_id":464,"use_functions":[0,0,0],"price":0,"prevent_toss":True,
                             "selectable":False,"pocket":"POCKET_KEY_ITEMS"}},
       "native_equivalent_stock_pocket":8,"native_equivalent_stock_template":"DEVONSCOPE",
       "request_from_exact_prior_receipt_after_physical_cold_refusal":True,
       "runtime_catalog_and_disposable_bag_cleanup_after_witness_only":True,
       "no_bag_use_pharmacy_shop_lift_delivery_cure_or_publication":True}
mount=prev.mount
regional_pbs=prev.regional_pbs
preserve_tables=prev.preserve_tables

def additional_files(game):
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==
       PRIOR["v63_native_geometry_and_unready_refusals"]["harness_git_blob"],"Recibo V63 mudou.")
    REQUIRE(a.o.read(game,READY,optional=True) is None,"O marcador já existe na base stock.")
    files=prev.additional_files(game)
    REQUIRE(READY not in files,"Marcador de preparação incorreto.")
    return {**files,READY:READY_VALUE}

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_CIANWOOD_MEDICINE_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines(); c,r=ids
    REQUIRE(len(ls)==13 and ls[:2]==["JOHTO_CIANWOOD_MEDICINE_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    expected=[[c,*prev.HOME],prev.LEGS,[c,*prev.DOOR,r,*prev.ARRIVAL],[r,*prev.STANCE,8,*prev.CLERK],
              [0,0,1,0],[0,0,1,1],[1,1,1,8,0,0],[1179,1180,1179,0],
              [r,*prev.EXIT,c,*prev.STREET],[c,*prev.HOME],[66,66,0,0,0]]
    REQUIRE([list(map(int,x.split(","))) for x in ls[2:]]==expected,"Concessão, retorno ou isolamento não comprovados.")
    return {"native_candidate_pharmacy_doors":2,"native_clerk_action_calls":3,
            "ready_item_refused_before_request":True,"authored_medicine_awards":1,"real_stock_pbReceiveItem_calls":1,
            "exact_symbol_item_deposited_in_key_pocket":True,"quantity_after_repeat":1,
            "stock_disk_item_table_unchanged":True,"runtime_catalog_restored":True,"runtime_only_proof":True,
            "native_steps":66,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto medicina candidata não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
