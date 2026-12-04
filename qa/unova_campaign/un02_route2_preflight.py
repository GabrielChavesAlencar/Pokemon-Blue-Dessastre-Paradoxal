"""Read-only boundaries for the White BW1 passage from Accumula to Route 2."""
import json
import re
from urllib.request import urlopen

from source_inventory import (CANDIDATE, CATALOG, REGISTRY, ROOT, STARTERS, git_blob,
                              inspect_snapshot, loads, opening, require, source_json)

REVISION="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
INDEX_URL=f"https://raw.githubusercontent.com/HazyCrazy/Pokemon-Decades/{REVISION}/Data/MapInfos.rxdata"
INDEX_BLOB="6901f5fa54bcb3ee7d4fe98d40b2912185501b30"
INDEX_BYTES=10343
ROUTE="UNOVA_ROUTE_02"
PASS="UNOVA_U07_ROUTE2_PASSAGE"
N="UNOVA_U07_N_FIRST_BATTLE"

def read_donor_index():
    with urlopen(INDEX_URL,timeout=30) as response:
        require(response.geturl()==INDEX_URL,"unexpected donor index redirect")
        return response.read(INDEX_BYTES+1)

def donor_names(raw):
    require(len(raw)==INDEX_BYTES and git_blob(raw)==INDEX_BLOB,"donor index bytes changed")
    infos=loads(raw)
    require(type(infos) is dict and len(infos)==207 and 4047 not in infos
            and all(type(i) is int and v.name=="RPG::MapInfo" for i,v in infos.items()),
            "donor index drift")
    def name(i):
        value=infos[i].attrs["@name"]
        return value.decode("utf-8",errors="replace") if isinstance(value,bytes) else str(value)
    def ancestors(i):
        result=[]
        ids={i}
        while (parent:=infos[i].attrs["@parent_id"]) in infos:
            require(parent not in ids,"cycle in donor map hierarchy")
            ids.add(parent)
            result.append({"id":parent,"name":name(parent)})
            i=parent
        return result
    pattern=re.compile(r"\b(?:unova|isshu|accumula|striaton|dreamyard)\b|\b(?:(?:route|rota)\s*0?2)(?!\d)",re.I)
    return [{"id":i,"name":name(i),"parents":ancestors(i),"verified_bw1_geometry":False}
            for i in sorted(infos) if pattern.search(name(i))]

def boundary(read=None):
    read=read or (lambda p:(ROOT/p).read_bytes())
    index=source_json(read(REGISTRY))["maps"]
    by_symbol={m["symbol"]:m for m in source_json(read(CANDIDATE))["maps"]}
    route=by_symbol[ROUTE]
    require(route["source"]=="reference_only" and route["id"]==4047,"Route 2 must stay reference-only")
    owner=index[route["key"]]
    require((owner["owner"],owner["id"],owner["state"])==("unova",4047,"reserved"),"4047 registry drift")
    require(by_symbol[opening.ACCUMULA]["id"]==4005 and by_symbol[opening.NUVEMA]["id"]==4002,
            "opening identity drift")
    catalog={a["key"]:a for a in source_json(read(CATALOG))["areas"]}
    area=catalog[ROUTE]
    require(area["phase"]=="U08" and area["source_map_id"] is None and area["destination_map_id"] is None,
            "Route 2 canonical source must not be inferred")
    events={e["key"]:e for e in source_json(read(STARTERS))["events"]}
    passage=events[PASS]
    require(passage["requires"]==[N] and passage["kind"]=="milestone"
            and passage["area_key"]==opening.ACCUMULA and not passage["installed"]
            and passage["map_id"] is None and passage["coordinates"] is None
            and passage["grants_once"]==[{"category":"STORY_TOKEN","token":"ROUTE_2_PASSAGE_READY","amount":1}]
            and events[N]["battle_policy"]=="WIN_REQUIRED","post-N gate is not a physical portal")
    north=opening.accumula()
    width=north["width"]
    north_trees=sum(t==opening.TREE for t in north["layers"][1][:width])
    links={b[0] if a[0]==opening.ACCUMULA else a[0] for a,b in opening.LINKS if opening.ACCUMULA in {a[0],b[0]}}
    require(width==32 and north_trees==width and links=={opening.ROUTE,opening.CENTER},
            "existing Accumula geometry or door graph changed; review the gate")
    return {"from_map":4005,"target_reference":4047,"source_map_id":None,
            "accumula_north_closed_tiles":north_trees,"current_accumula_neighbors":sorted(links),
            "required_n_outcome":"WIN","route_2_mounted":False,
            "return_destination_and_coordinates_verified":False,"native_tested":False,"can_install":False}

if __name__=="__main__":
    baseline=inspect_snapshot()
    report=boundary()
    report.update(donor_revision=REVISION,donor_index_blob=INDEX_BLOB,
                  donor_label_candidates=donor_names(read_donor_index()),
                  preserved_opening_doors=baseline["opening_doors"],
                  castle_reference=baseline["castle_reference_id"])
    print("UNOVA_UN02_ROUTE2_SOURCE_PREFLIGHT_ONLY",json.dumps(report,sort_keys=True))
