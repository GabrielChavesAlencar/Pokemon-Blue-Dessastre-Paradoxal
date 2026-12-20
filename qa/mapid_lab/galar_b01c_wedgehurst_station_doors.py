"""Validate an inert Wedgehurst hall door pair; never build or mount event files."""
from hashlib import sha256
import json

import galar_b01c_corridor as c

PAIRS = ((7001,7023),(7023,7001))
FACING_COMPONENT = {2:(0,1),8:(0,-1)}
DIRECTIONS_INTO_LANDING = {7001:2,7023:8}
READY_FROM = {"exterior_windows_run":47310352585,"station_windows_run":47310352585,
              "layout_contract_commit":"5afd9678507feb08b43205af4a730eb8150f8a86"}
SEALED = [[7000,0,18],[7000,25,0],[7011,14,25],[7011,17,0],
          [7001,16,29],[7001,19,0],[7023,14,3],[7023,4,8],[7023,22,8]]
MARKER = "MAPID_GALAR_B01C_WEDGEHURST_STATION_DOORS_SOURCE_ONLY_OK"


def verify(plan,layouts=None,registry=None,catalog=None):
    c.p.check(set(plan) == {"schema","scope","approved_sources","product_active","rail_service","doors","keep_blocked"}
              and plan["schema"] == "blue-mapid-galar-b01c-station-door-candidate-v1"
              and plan["scope"] == "source_only_never_mount" and plan["approved_sources"] == READY_FROM
              and plan["product_active"] is False and plan["rail_service"] is False
              and plan["keep_blocked"] == SEALED,
              "not an inert station-door candidate or approved source revision")
    grid = c.layouts() if layouts is None else layouts
    c.s.validate_ids(c.read_doc("extended_registry.json") if registry is None else registry,
                     c.read_doc("galar_lab_candidate.json") if catalog is None else catalog)
    combined = c.verify(c.read_doc("galar_b01c_corridor_plan.json"),grid,registry,catalog)
    c.p.check(combined["active_edge_pairs"] == 0 and not combined["game_files_written"],
              "opening topology has active edges")
    fixtures,coords = c.fixtures(grid)
    proposals = plan["doors"]
    c.p.check(len(proposals) == len(PAIRS),"exactly two reciprocal door descriptors required")
    points = set()
    for row,(source,destination) in zip(proposals,PAIRS,strict=True):
        c.p.check(set(row) == {"from","approach","cap","look","id_local_proposed","mode","commands","enabled"}
                  and row["from"] == source and row["enabled"] is False
                  and row["mode"] == "action_button" and type(row["id_local_proposed"]) is int
                  and row["id_local_proposed"] == 1,"unexpected map, activation or trigger mode")
        # No transfer is issued. This verifies an eventual command-201 data
        # record will target the opposite walk anchor and only that anchor.
        origin,cap,d = coords[(source,destination)]
        arrival,a_cap,_ = coords[(destination,source)]
        c.p.check((tuple(row["approach"]),tuple(row["cap"]),row["look"]) == (origin,cap,d),
                  "wrong authored station cap or approach")
        c.p.check(row["commands"] == [[201,[0,destination,*arrival,DIRECTIONS_INTO_LANDING[destination],0]],[0,[]]],
                  "transfer destination, facing, or allowed command list differs")
        dx,dy = FACING_COMPONENT[d]
        g,h = fixtures[source],fixtures[destination]
        c.p.check(origin in g[3] and (origin[0]+dx,origin[1]+dy) == cap and cap in g[4]
                  and arrival in h[3] and a_cap in h[4] and (source,cap) not in points,
                  "the source would require walking through a blocked threshold, or landing is invalid")
        points.add((source,cap))
    for mid,x,y in SEALED:
        c.p.check((x,y) in fixtures[mid][4] and (x,y) not in fixtures[mid][3] and
                  (mid,(x,y)) not in points,
                  "rail, shop counter, or an unrelated edge was opened")
    # Marshal just the existing sealed layouts from the authored geometry for
    # evidence. Never construct RPG::Event or add any command to these bytes.
    raw_shas = {}
    for mid in (7001,7023):
        w,h,cells,_,_,palette = fixtures[mid]
        raw = c.p.map_bytes(w,h,cells,palette)
        attrs = c.p.loads(raw).attrs
        c.p.check(attrs["@events"] == {} and attrs["@encounter_list"] == [],
                  "an active event escaped into the sealed map")
        raw_shas[mid] = sha256(raw).hexdigest()
    c.p.check(all(combined["synthetic_fixtures"][mid]["sha256_fixture"] == value
                  for mid,value in raw_shas.items()), "sealed source was rewritten")
    return {"marker":MARKER,"candidate_directional_records":2,"sealed_source_fixture_sha256":raw_shas,
            "independent_caps_checked":len(SEALED),"active_events":0,"active_warps":0,
            "active_rail_service":False,"compiled_map_files_written":False,"windows_native":False}


if __name__ == "__main__":
    print(json.dumps(verify(c.read_doc("galar_b01c_wedgehurst_station_doors.json")),indent=2))
