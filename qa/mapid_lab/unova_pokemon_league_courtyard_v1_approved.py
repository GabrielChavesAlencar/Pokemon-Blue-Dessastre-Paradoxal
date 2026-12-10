import sys,json
from pathlib import Path
from hashlib import sha1,sha256
b=Path(__file__).with_name("unova-pokemon-league-courtyard-v1-geometry.json").read_bytes()
assert sha256(b).hexdigest()=="8cf3f78111de7e5bd264e12c64ff5171456c020ed1c16d8024a787daf1cbbc82"
g=json.loads(b); a=g["geometry"]; h=g["registry"]; p=g["history_only_not_events"]
assert g["name"]=="Liga Pokémon de Unova / pátio externo V1"
assert a["grid"]==[48,44] and a["native_px"]==[1536,1408] and a["drawing_x_y_scale_identical"]==[4,4]
assert len(g["references"]["photos"])==5
ports=a["four_display_portals_only"]
assert {k:v["sector"] for k,v in ports.items()}=={"Shauntal":"southwest","Grimsley":"northwest","Caitlin":"northeast","Marshal":"southeast"}
x1,y1,x2,y2=a["entrance_stair"]["rect"]
assert (x1+x2)//2==a["engraved_ring_statue"]["center"][0]==192
assert a["service_door_and_tower"]["door"]==[43,225] and "olive green" in a["service_door_and_tower"]["roof"]
assert not a["engraved_ring_statue"]["elevator_activated"] and not any(g["activated"].values())
assert p["south_reference_from"]["reserved_mapid"]==4074
reg=(Path(sys.argv[1])/"qa/mapid_lab/extended_registry.json").read_bytes()
assert sha1(f"blob {len(reg)}\0".encode()+reg).hexdigest()==h["blob"]
m=json.loads(reg)["maps"]
assert m[h["key"]]["id"]==4045 and m[h["key"]]["state"]=="reserved" and m[h["key"]]["evidence"]==h["evidence"]
assert m["unova:bw:victory_road"]["id"]==4074
print("UNOVA_POKEMON_LEAGUE_COURTYARD_APPROVED_V1_GEOMETRY_QA_OK map=4045 grid=48x44 wings=4 source_only=true new_transfers=0")
print("approved_geometry_sha256=8cf3f78111de7e5bd264e12c64ff5171456c020ed1c16d8024a787daf1cbbc82")
