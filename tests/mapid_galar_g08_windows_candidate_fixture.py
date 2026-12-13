"""Inert installer planning fixtures. No file access to a user install or save."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"qa/mapid_lab"))
from galar_g08_windows_candidate_gate import AUTHOR_PHASES,make_plan,verify_native_gate

programmed={phase:{"head":"a"*40,"source_sha256":"b"*64,"scope":"galar-windows"} for phase in AUTHOR_PHASES}
base={"platform":"MapID-Windows","revision":"c"*40,"sha256":"d"*64,
      "files":{"Data/MapInfos.rxdata":"1"*64,"Data/Map347.rxdata":"9"*64,"Data/Map7013.rxdata":"8"*64}}
req={"Data/Map7013.rxdata":{"phase":"G03","sha256":"2"*64,"bytes":10,"kind":"galar_map"},
     "Data/Map7014.rxdata":{"phase":"G03","sha256":"2"*64,"bytes":10,"kind":"galar_map"},
     "Data/MapInfos.rxdata":{"phase":"G01B","sha256":"3"*64,"bytes":20,"kind":"catalog_merge"}}
reg={7013:{"owner":"galar","state":"candidate"},7014:{"owner":"galar","state":"reserved"}}
guards={"Data/MapInfos.rxdata":{"base":"1"*64,"merged":"3"*64,
                            "protected_before":"e"*64,"protected_after":"e"*64,"only_galar_rows_added":True}}
args=dict(base=base,requested=req,programmed=programmed,map_registry=reg,catalog_assertion=guards,
          previous_owned={"Data/Map7013.rxdata":"8"*64},authenticate_previous=lambda base,prior:base=="d"*64 and len(prior)==1,
          cache={"2"*64:{"sha256":"2"*64,"bytes":10,"verified":True}})
plan=make_plan(**args)
assert plan["unavailable_digests"]==["3"*64]
assert plan["rollback"]["Data/Map7013.rxdata"]["restore_sha256"]=="8"*64
assert plan["rollback"]["Data/Map7014.rxdata"]["restore_sha256"] is None
assert not plan["install_enabled"] and not plan["save_files_touched"]
def reject(extra,expected):
    try:
        make_plan(**{**args,**extra})
    except ValueError as e:
        assert expected in str(e)
    else:
        raise AssertionError("accepted unsafe "+expected)
reject({"requested":{**req,"../Game.rxdata":req["Data/Map7014.rxdata"]}},"relative path")
reject({"requested":{**req,"data/map7013.rxdata":req["Data/Map7014.rxdata"]}},"ambiguous")
reject({"requested":{**req,"Data/Map347.rxdata":req["Data/Map7014.rxdata"]}},"owned namespaced")
reject({"previous_owned":{}},"installed")
reject({"authenticate_previous":lambda *_:False},"unauthenticated prior")
reject({"catalog_assertion":{}},"overwrite other content")
reject({"programmed":{k:v for k,v in programmed.items() if k!="G07"}},"authored package cohort")
checks={name:{"candidate":plan["plan_sha256"],"verified_native":True,"user_saves_touched":False}
        for name in ("installer","npc_roundtrip","new_game","disposable_continue","rollback","protected_base")}
assert verify_native_gate(plan,checks,lambda *_:True)["still_not_installed"]
try:
    verify_native_gate(plan,checks,lambda *_:False)
except ValueError:
    pass
else:
    raise AssertionError("accepted a fake validation")
print("MAPID_GALAR_G08_WINDOWS_CANDIDATE_GATE_SOURCE_OK native=false installer=false")
