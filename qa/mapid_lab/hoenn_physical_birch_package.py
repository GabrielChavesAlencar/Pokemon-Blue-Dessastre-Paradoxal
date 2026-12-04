"""Stable Hoenn internal package contract. It returns bytes in memory, never installs them."""
from dataclasses import dataclass
import json
from pathlib import PurePosixPath
from types import MappingProxyType
from typing import Mapping
from urllib.parse import quote

from hoenn_physical_birch_source import ROOT, REV, STOCK, authored_scope, need, read_ball, sha, verify_ball
from hoenn_physical_birch_home import MAP_PATHS, compose_candidate_maps, empty_source_projection_for_test, mom_art
from server.ruby_marshal import loads

SCHEMA="BLUE_MAPID_HOENN_PHYSICAL_OPENING_CANDIDATE_V1"
BRIDGE="qa/mapid_lab/hoenn_physical_birch_bridge.rb"
PROVIDER="scripts/regions/HoennPilot.rb"
START_API=("prologue_pending?","prologue_in_progress?","record_prologue_starter!","finish_prologue!")
# Published by report artifact 15656633292 of integrated native run 46975784008.
# Historical profile only: never bless a new integration or erase an occupied terrain.
IB02_PREIMAGES=MappingProxyType({
    "Data/Map2000.rxdata":("9b744feaad867ae84dedbed7c9a975766c68aea6d28865a1c656704c6fb6122e",48),
    "Data/Map2001.rxdata":("74050605f758ba41c3bb0a06184e69bee679fb8b6328adb9d23f663ca1ddc482",48),
    "Data/Map2004.rxdata":("d66b6d47d2396ee98702b4618b870415a8fbfa74b328c04c634c6b8c3fe222fa",51),
})


@dataclass(frozen=True)
class HoennOpeningCandidate:
    # Relative internal path -> immutable Ruby Marshal bytes. No path writer exists here.
    map_bytes: Mapping[str,bytes]
    # Compact stable JSON snapshot. This can never satisfy a native runtime receipt.
    manifest_json: str

    def manifest(self):
        return json.loads(self.manifest_json)


def inventory_file(path:str, role:str):
    p=PurePosixPath(path)
    need(not p.is_absolute() and ".." not in p.parts,"non-relative provider path")
    raw=(ROOT/path).read_bytes()
    return dict(path=path,role=role,source="project_checkout",sha256=sha(raw),size=len(raw))


def build_hoenn_opening_candidate(projected:Mapping[str,bytes]) -> HoennOpeningCandidate:
    """Compose against exactly three authenticated, event-free Hoenn projected map preimages."""
    need(isinstance(projected,Mapping),"expected a mapping of three relative map paths")
    need(set(projected)==set(MAP_PATHS),"wrong Hoenn-only byte paths")
    maps,tiles,_=authored_scope()
    mom=mom_art(maps[8].attrs["@events"])
    need(mom["verified"],"authentic Hoenn Mom unavailable: no complete package candidate")
    ball=verify_ball(read_ball())
    return _build_from_authorized_inputs(projected,maps,tiles,mom,ball)


def assert_historical_ib02_preimages(projected:Mapping[str,bytes]):
    """Refuse a standalone or different/new profile before any network or byte composition."""
    need(isinstance(projected,Mapping) and set(projected)==set(IB02_PREIMAGES),"not exact historical IB02 Hoenn paths")
    for path,(digest,slot) in IB02_PREIMAGES.items():
        raw=projected[path]
        need(type(raw) is bytes and sha(raw)==digest,
             f"{path}: does not have the real historical integrated preimage")
        need(loads(raw).attrs["@tileset_id"]==slot,f"{path}: wrong integrated tileset slot")


def build_historical_ib02_opening_candidate(projected:Mapping[str,bytes]) -> HoennOpeningCandidate:
    """Build detached Hoenn events from the exact already-validated 990-map preimages."""
    assert_historical_ib02_preimages(projected)
    return build_hoenn_opening_candidate(projected)


def _build_from_authorized_inputs(projected,maps,tiles,mom,ball):
    """Internal seam used only with results of the authenticated read functions above."""
    need(mom["verified"] and mom["author_revision"]==REV,"missing verified Hoenn actor")
    data,events,audit=compose_candidate_maps(maps,tiles,projected,mom)
    need(audit["layout"]["start"]==[2004,25,6] and
         audit["owned_event_counts"]=={"2000":1,"2004":6,"2001":5},"incomplete home-aperture scope")
    map_entries={p:dict(source_projected_sha256=sha(projected[p]),candidate_sha256=sha(value),
                        size=len(value),actions=list(events[p].values()))
                 for p,value in data.items()}
    manifest=dict(schema=SCHEMA,installed=False,native_verified=False,can_activate=False,
        mapid_source_revision=REV,spawn=dict(map_id=2004,x=25,y=6,room="upstairs_littleroot_home"),
        map_entries=map_entries,
        dependencies=dict(ruby=[
            inventory_file(BRIDGE,"physical_ownership_and_exact_starter_record"),
            inventory_file(PROVIDER,"legacy_clock_mother_starter_and_battle_callbacks_only_after_runtime_scope_audit"),
        ],assets=[
            {**{k:v for k,v in mom.items() if k not in ("source_events","verified")},
             "url":f"https://raw.githubusercontent.com/SocomSeal/The-PMon-World-Project/{REV}/"
                   f"{quote('The Pokémon World Project - Hoenn')}/{mom['path']}"},
            {**ball,"author_revision":STOCK,
             "url":f"https://raw.githubusercontent.com/HazyCrazy/Pokemon-Decades/{STOCK}/{ball['path']}"},

        ],runtime_api=dict(owner="BlueMapIDLabRegionalStart",methods=list(START_API),
                requires_new_marker=True,existing_saves_are_not_changed=True)),
        north_gate="only new physical Hoenn prologue until actual Birch victory",
        actual_receipt_allowed=False)
    return HoennOpeningCandidate(MappingProxyType(dict(data)),
                                json.dumps(manifest,ensure_ascii=False,sort_keys=True,separators=(",",":")))


def test():
    from server.ruby_marshal import loads
    from hoenn_physical_birch_home import clean
    from pilot_hoenn import append_event, event_page, EVENT_CLASSES, serialize
    maps,tiles,_=authored_scope()
    inputs=empty_source_projection_for_test(maps)
    mom=mom_art(maps[8].attrs["@events"])
    ball=verify_ball(read_ball())
    product=_build_from_authorized_inputs(inputs,maps,tiles,mom,ball)
    spec=product.manifest()
    need(set(product.map_bytes)==set(inputs) and set(spec["map_entries"])==set(inputs),
         "unexpected candidate map set")
    need(spec["schema"]==SCHEMA and not spec["installed"] and not spec["can_activate"] and
         spec.get("marker") is None and not spec["actual_receipt_allowed"],"candidate leaked a native receipt")
    need(spec["spawn"]==dict(map_id=2004,x=25,y=6,room="upstairs_littleroot_home"),"room start moved")
    for p,after in product.map_bytes.items():
        row=spec["map_entries"][p]
        need(sha(after)==row["candidate_sha256"] and sha(inputs[p])==row["source_projected_sha256"],"hash mismatch")
        need(len(row["actions"])==len(loads(after).attrs["@events"]),"missing event action inventory")
    home=spec["map_entries"]["Data/Map2004.rxdata"]["actions"]
    need([a["name"] for a in home]==["HN_StairDown","HN_StairUp","HN_HomeExit_10",
                                     "HN_HomeExit_11","HN_Clock","HN_Mae"],"house links or people missing")
    route=spec["map_entries"]["Data/Map2001.rxdata"]["actions"]
    need([a["name"] for a in route]==["HN_BirchRescue_10","HN_BirchRescue_11",
                                      "HN_BirchBag_TREECKO","HN_BirchBag_TORCHIC","HN_BirchBag_MUDKIP"],
          "Birch events missing")
    parcel=spec["dependencies"]
    need({a["path"] for a in parcel["assets"]}=={"Graphics/Characters/NPC_RSE_Mom.png",
        "Graphics/Characters/Object_Ball.png"} and
        {a["path"] for a in parcel["ruby"]}=={BRIDGE,PROVIDER} and parcel["runtime_api"]["requires_new_marker"],
        "incomplete dependency list")
    def rejected(replacements):
        try:
            _build_from_authorized_inputs(replacements,maps,tiles,mom,ball)
        except ValueError:
            return
        raise ValueError("unexpected input accepted by detached package")
    rejected({**inputs,"Data/Map2002.rxdata":inputs["Data/Map2001.rxdata"]})
    touched=clean(maps[7])
    append_event(touched,"SharedForeignEvent",5,8,event_page(script="Unowned"))
    rejected({**inputs,"Data/Map2000.rxdata":serialize(touched,EVENT_CLASSES)})
    rejected({**inputs,"Data/Map2004.rxdata":inputs["Data/Map2000.rxdata"]})
    try:
        product.map_bytes["Data/Map2004.rxdata"]=b"tampered"
    except TypeError:
        pass
    else:
        raise ValueError("map mapping can be mutated")
    print(json.dumps(dict(marker="MAPID_HOENN_INTERNAL_PACKAGE_ONLY_OK",
       setup=spec["spawn"],map_entries={p:len(row["actions"]) for p,row in spec["map_entries"].items()},
       dependencies=parcel,negatives=4,installed=False,native_verified=False),ensure_ascii=False))


if __name__=="__main__":
    test()
