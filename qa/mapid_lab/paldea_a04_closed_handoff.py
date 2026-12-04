"""Audit only the closed candidates linking Paldea's Los Platos to Area One."""
import argparse
import json
from pathlib import Path

import paldea_cabo_poco as cabo
import paldea_los_platos as town
import paldea_area_one as area

SPEC="paldea_area_one_los_platos_closed_handoff.json"
MARKER="MAPID_PALDEA_A04_AREA_ONE_LOS_PLATOS_3_CLOSED_PAIRS_OK"
SCHEMA="blue-mapid-paldea-a04-closed-los-platos-handoff-v1"
MODE="source_only_all_caps_closed"
PAIRS=(
    ("southern_town_entry","los_platos_south","lower","toward_poco_path_via_south_province"),
    ("west_road","los_platos_west","upper","mesagoza_via_west_road"),
    ("north_road","los_platos_north","upper","mesagoza_via_north_road"),
)
PINS={
 "area_one":{"id":8012,"key":"paldea:sv:province_01","terrain_commit":"79e48b5d55ceeafc8822306b31dfce5a0c1b4639",
             "source_mode_rxdata_sha256":"4193f2da006d8e75637568c2b47090e5fe70c9e2523afe86dd059dc29fcf8fd0"},
 "los_platos":{"id":8001,"key":"paldea:sv:los_platos","terrain_commit":"630f5c1a39d642a4b1f60668fce6994026e55a66",
               "source_mode_rxdata_sha256":"abf45916be87f24980caccee9d57ccedb114674d2f2af9a3fa94b148fdd59427"},
}
ZONE_ROLE={"los_platos_south":"los_platos_from_south","los_platos_west":"los_platos_from_west",
           "los_platos_north":"los_platos_from_north"}
BANNED=["paldea:sv:mesagoza","paldea:sv:poco_path","paldea:sv:inlet_grotto"]
INDEX="Data/MapInfos.rxdata"
IDS={8001,8012}


def inspect_roles(spec,town_doc,area_doc):
    cabo.need(spec["schema"]==SCHEMA and spec["configuration"]==MODE and
         spec["confirmed_origins"]==PINS and spec["banned_destinations"]==BANNED,
         "unreviewed map pins or handoff scope")
    allowed=[dict(role=role,area_one_role=ar,area_one_zone=zone,town_role=tr,state="closed")
             for role,ar,zone,tr in PAIRS]
    cabo.need(spec["pairs"]==allowed,"unknown, duplicated or activated handoff pair")
    area_edges={row["role"]:row for row in area_doc["edges"]}
    town_edges={row["role"]:row for row in town_doc["edges"]}
    cabo.need(len(area_edges)==len(area.EDGES) and len(town_edges)==len(town.EDGES),
              "ambiguous map approach inventory")
    evidence=[]
    for role,ar,zone,tr in PAIRS:
        a,t=area_edges[ar],town_edges[tr]
        tcap=t["cap"]
        acap=a["blocked"]
        amark=ZONE_ROLE[ar]
        cabo.need(a["target"]==town.KEY and t["target"]==area.KEY,"nonreciprocal destination or bypass")
        cabo.need(amark in area_doc["zones"][zone] and area_doc["landmarks"][amark]==a["approach"]
             and t["approach"] in town_doc["landmarks"].values(),"candidate divorced from its authored approach")
        for entry,cap in ((a["approach"],acap),(t["approach"],tcap)):
            cabo.need(sum(abs(x-y) for x,y in zip(entry,cap))==1 and len(entry)==len(cap)==2,
                      "candidate cap is not physically adjacent")
        evidence.append({
          "role":role,"area_one":{"id":area.ID,"zone":zone,"approach":a["approach"],"cap":acap},
          "los_platos":{"id":town.ID,"approach":t["approach"],"cap":tcap},"state":"closed",
        })
    for region in ("area_one","los_platos"):
        edges=evidence
        for label in ("approach","cap"):
            cabo.need(len({tuple(x[region][label]) for x in edges})==3, "distinct routes share a physical cap or approach")
    return evidence


def verify(read_file,mode,spec,town_doc,area_doc,reg,catalog):
    rows=inspect_roles(spec,town_doc,area_doc)
    prior=cabo.loads(read_file(INDEX))
    cabo.need(not IDS & prior.keys(),"target map already installed in this read-only fixture")
    scratch, town_proof=town.prepare(read_file,mode,town_doc,reg,catalog)
    lookup=lambda name:scratch[name] if name in scratch else read_file(name)
    next_stage, area_proof=area.prepare(lookup,mode,area_doc,reg,catalog)
    scratch.update(next_stage)
    if mode=="source":
        for q,key in ((town_proof,"los_platos"),(area_proof,"area_one")):
            cabo.need(q["map_sha256"]==PINS[key]["source_mode_rxdata_sha256"],"source geometry identity drift")
    index=cabo.loads(scratch[INDEX])
    cabo.need(set(index)==set(prior)|IDS and all(index[k]==v for k,v in prior.items()),
              "unrelated index changes in the detached audit")
    for ident in IDS:
        m=cabo.loads(scratch[f"Data/Map{ident}.rxdata"]).attrs
        cabo.need(m["@events"]=={} and m["@encounter_list"]==[],"closed proof gained an active transfer or encounter")
    cabo.need(town_proof["palette"]==area_proof["palette"] and not area_proof["los_platos_bypass"],
              "candidate no longer shares the exact Kanto palette or lower and upper sectors mixed")
    return {
      "marker":MARKER,"paired_caps":rows,"previous_index_entries_preserved":len(prior),
      "area_one_components":area_proof["static_components"],"town_cells":town_proof["walkable_cells_static"],
      "native_walk_or_return_verified":False,"direct_mesagoza_warp":False,
      "transfers_activated":0,"write_files":0,
    }


def local_inputs():
    return [cabo.json_read(cabo.HERE/n) for n in (SPEC,"paldea_los_platos_layout.json",
        "paldea_area_one_layout.json","extended_registry.json","paldea_lab_candidate.json")]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kanto-root",type=Path,required=True)
    p.add_argument("--mode",choices=("source","installed"),required=True)
    a=p.parse_args()
    root=a.kanto_root.resolve(strict=True)
    cabo.need(all(not (root/f"Data/Map{i}.rxdata").exists() and not (root/f"Data/Map{i}.rxdata").is_symlink()
                   for i in IDS),"physical handoff slot occupied")
    print(json.dumps(verify(lambda n:cabo.read(root,n),a.mode,*local_inputs()),
        sort_keys=True,indent=2))


if __name__=="__main__":
    main()
