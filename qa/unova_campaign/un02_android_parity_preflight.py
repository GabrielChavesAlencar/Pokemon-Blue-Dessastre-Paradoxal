"""Offline manifest/path parity for a fictional Android copy of the Unova QA index.

No package writer, update call, gameplay, downloads or writes to a local game.
"""
import json
from source_inventory import require
from scripts.android import update_client as updater

BASE_UNOVA={f"Data/Map{num}.rxdata" for num in range(4000,4007)}
OVERLAY_UNOVA={"Data/Map4047.rxdata","Data/Map4078.rxdata"}
INDEX="Data/MapInfos.rxdata"
ALLOW=BASE_UNOVA|OVERLAY_UNOVA|{INDEX}
PROTECTED=("Game.exe", "Game.ini", "mkxp.json", "Data/File A.rxdata",
           "Saves/1.sav", "Data/Save001.rxdata", "Data/Game_01.rxdata",
           "Data/blue-update.json", "Data/../Saves/File A.sav")

def is_map(name):
    return name!=INDEX and name.startswith("Data/Map") and name.endswith(".rxdata") and name[8:-7].isdigit()

def proof(old, new, changes, old_immutable, new_immutable):
    require(set(updater.CHANNELS)=={"decades","kanto","multiregion"},"new release channel requires a different gate")
    require(not any(updater.safe_path(path) for path in PROTECTED),"Android game or save protection changed")
    require(old_immutable==new_immutable and updater._patchable_immutables(old_immutable,new_immutable),
            "JoiPlay profile or runtime may not change in this candidate")
    require({path for path in old if is_map(path)}.issuperset(BASE_UNOVA) and
            sum(is_map(path) for path in old)==990 and sum(is_map(path) for path in new)==992,
            "fictional old/new map counts differ")
    require(INDEX in old and INDEX in new and new[INDEX]!=old[INDEX] and
            set(old)<=set(new) and set(new)-set(old)==OVERLAY_UNOVA,
            "requires intact old scope and exactly the two expected QA additions")
    declared,removals=updater._verify_paths(old,new,changes)
    require(not removals and INDEX in declared and OVERLAY_UNOVA<=set(declared) and set(declared)<=ALLOW,
            "would alter a file outside the Unova QA overlay")
    require(all(new.get(path)==value for path,value in old.items() if path not in ALLOW),
            "non-Unova data changed")
    return {"baseline_fixture_maps":990,"candidate_fixture_maps":992,
            "non_unova_map_rows_preserved":983,"two_candidate_files":sorted(OVERLAY_UNOVA),
            "real_android_path_and_delta_helpers":True,"the_fixture_contains_no_game_bytes":True,
            "joiplay_executed":False,"new_install_channel":False,"package_created":False,
            "android_compatible":False,"can_install":False,"published":False}

def fixture():
    def metadata(tag):
        raw=("fictional-unova-parity:"+tag).encode()
        return {"sha256":updater.sha256_bytes(raw),"size":len(raw)}
    old={f"Data/Map{n:03d}.rxdata":metadata(f"base-{n}") for n in range(1,984)}
    old.update({path:metadata(path) for path in BASE_UNOVA})
    old[INDEX]=metadata("base-index")
    old["Data/blue-sinnoh-shared.txt"]=metadata("other-region-marker")
    old["Data/blue-sinnoh-shared.json"]=metadata("other-region-data")
    new=dict(old)
    new.update({path:metadata("candidate:"+path) for path in ALLOW})
    patch={"changed":{path:new[path] for path in ALLOW},"removed":[]}
    protected={"Game.exe":metadata("runtime"),"mkxp.json":metadata("joiplay")}
    return old,new,patch,protected,dict(protected)

if __name__=="__main__":
    print("UNOVA_IB02_ANDROID_DELTA_SCOPE_SOURCE_ONLY",json.dumps(proof(*fixture()),sort_keys=True))
