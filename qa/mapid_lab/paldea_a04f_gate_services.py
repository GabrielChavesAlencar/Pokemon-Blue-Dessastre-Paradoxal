"""A04f in-memory audit only: exact closed south gate and inert service poses."""
from copy import deepcopy
import hashlib

import paldea_a04_closed_handoff as closed
import paldea_a04_reciprocal_scratch as mirror
import paldea_cabo_poco as cabo
import paldea_mesagoza as mesa

MARKER="MAPID_PALDEA_A04F_LOCKED_SOUTH_GATE_SERVICE_POSES_OK"
SPEC="paldea_a04f_gate_services.json"
INDEX=closed.INDEX
PINS={
  8001:closed.PINS["los_platos"]["source_mode_rxdata_sha256"],
  8012:closed.PINS["area_one"]["source_mode_rxdata_sha256"],
  8002:"b2c7b134a8134ddbd0f5ab7bc25982633b4e76c1571b573e0256d4b864ad7c34",
}
BOUNDARY={"exterior":(8012,"mesagoza_south_gate",(28,1),(28,0),8,2),
          "interior":(8002,"south_gate",(26,42),(26,43),2,8)}
SERVICES=(
    ("tm_machine","tm_front",25,11,1369),
    ("healing","healing_front",27,11,1430),
    ("poke_mart","shop_front",29,11,1370),
)
STORY=["native_mesagoza_closed_terrain","exact_nemona_actor_and_native_tera_battle",
       "review_victory_defeat_and_revisit","native_physical_roundtrip"]
SOURCE_URLS={"geography":"https://www.pokemon.com/uk/features/reminisce-on-pokemon-scarlet-and-violet-with-the-pokemon-tcg","gate_sequence":"https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Scarlet_and_Violet/Part_2#The_Price_of_Admission","city_entry":"https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Scarlet_and_Violet/Part_3","tm_machine":"https://press.pokemon.com/pt-BR/NEW-POKEMON-PICNICS-AND-MORE-REVEALED-FOR-THE-POKEMON-SCARLET-AND-POKE"}


def validate(spec,town,area,city):
    cabo.need(set(spec)=={"schema","configuration","source","gate","service","policy"} and spec["schema"]=="blue-mapid-paldea-a04f-south-gate-and-services-v1" and
         spec["configuration"]=="source_only_locked_before_scene" and spec["source"]==SOURCE_URLS,
         "not the exact source-only policy contract")
    gate=spec["gate"]
    cabo.need(set(gate)=={"exterior","interior","required_before_native_crossing",
                         "commissioned_doors","quest_gate_receipt"} and
         gate["required_before_native_crossing"]==STORY and gate["commissioned_doors"]==0 and
         gate["quest_gate_receipt"] is None,"no story authorization or active door in A04f")
    for side,(ident,role,at,cap,d,facing) in BOUNDARY.items():
        want=dict(id=ident,role=role,approach=list(at),cap=list(cap),toward_cap=d,return_facing=facing)
        cabo.need(gate[side]==want and mirror.direction(at,cap)==d and mirror.OPPOSITE[d]==facing,
                  "gate must preserve the frozen reciprocal approach and safe facing")
        shape,field,target=(area,"blocked",mesa.KEY) if side=="exterior" else (city,"cap",closed.area.KEY)
        row=[x for x in shape["edges"] if x["role"]==role]
        cabo.need(len(row)==1 and row[0]["approach"]==want["approach"] and row[0][field]==want["cap"] and
                  row[0]["target"]==target,"new or mismatched geographic gate")
    expected=[]
    for role,landmark,x,y,tile in SERVICES:
        cabo.need(town["landmarks"][landmark]==[x,y],"service moved off its authored mark")
        expected.append(dict(id=8001,role=role,player_pose=[x,y,8],counter_tile=[x,y-1,tile],
                             status="source_only"))
    cabo.need(area["landmarks"]["mesagoza_south_center_front"]==[40,8] and
        "mesagoza_south_center_front" in area["zones"]["upper"],"exterior center is outside audited ground")
    expected.append(dict(id=8012,role="outside_center_approach",player_pose=None,approach=[40,8],status="geometry_only"))
    cabo.need(spec["service"]==expected,"unreviewed or duplicate service position")
    restrictions={"trigger":"future_action_button_only","healing":"use regional native center service once confirmed; never unlock travel","poke_mart":"use reviewed native inventory and badge policy; no fabricated prices or stock","tm_machine":"source documents crafting; no fallback free TM or fabricated recipes","respawn":"not selected; reach and reload still require dedicated approval and proof","league_representative":"out of scope; not a guard, heal callback or warp","mesagoza_city_centers":"not drawn or posed in A04e"}
    cabo.need(spec["policy"]==restrictions,"an unverified callback, respawn or shop policy was added")
    return expected


def audit(read_file,mode,spec,town,area,city,registry,catalog):
    offers=validate(spec,town,area,city)
    before,_,passage,palette=cabo.anchor_pallet(read_file,mode,expected_open_id=8002)
    stages={}
    lookup=lambda name:stages[name] if name in stages else read_file(name)
    for m,d in ((closed.town,town),(closed.area,area),(mesa,city)):
        data,_=m.prepare(lookup,mode,d,registry,catalog)
        stages.update(data)
    after=cabo.loads(stages[INDEX])
    cabo.need(set(after)==set(before)|set(PINS) and all(after[i]==prior for i,prior in before.items()),
              "introduced a neighbor map or overwrote protected index records")
    actual={}
    for i,expected_sha in PINS.items():
        raw=stages[f"Data/Map{i}.rxdata"]
        m,shape,values=mirror.engine.unpack_map(raw)
        n=deepcopy(m)
        n.attrs["@tileset_id"]=1
        cabo.need(hashlib.sha256(cabo.serialize(n)).hexdigest()==expected_sha and
             m.attrs["@events"]=={} and m.attrs["@encounter_list"]==[],
             f"approved sealed geometry drift or active events on {i}")
        actual[i]=(shape,values)
    for ident,role,at,cap,d,facing in BOUNDARY.values():
        sh,tiles=actual[ident]
        cabo.need(not mirror.engine.can_step(tiles,sh,passage,at,d) and
                  mirror.engine.can_step(tiles,sh,passage,at,facing),"south gate leak or trapped landing")
    ash,acells=actual[8012]
    upper=mirror.flood(acells,ash,passage,(40,8))
    cabo.need((28,1) in upper and (28,50) not in upper and (50,47) not in upper,
              "upper service approach lacks gate return or bypasses the full corridor")
    tsh,tcells=actual[8001]
    public=mirror.flood(tcells,tsh,passage,(17,16))
    for s in offers[:3]:
        x,y,facing=s["player_pose"]
        cx,cy,tile=s["counter_tile"]
        j=mirror.engine.point(tsh,cx,cy)
        cabo.need((x,y) in public and tcells[j+tsh[0]*tsh[1]]==tile and facing==8 and
              not mirror.engine.can_step(tcells,tsh,passage,(x,y),facing),
              "counter is not the original authored artwork or approach is unreachable")
    return {"marker":MARKER,"protected_index_entries":len(before),"palette":palette,
        "gate_candidate":spec["gate"],"service_poses":offers,"terrain_source_sha256":PINS,
        "files_written":0,"active_services":0,"active_warps":0,"respawn_activated":False,
        "native_gate_or_service_tested":False,"named_neighbors_mounted":False}


def local_inputs():
    return [cabo.json_read(cabo.HERE/name) for name in
        (SPEC,"paldea_los_platos_layout.json","paldea_area_one_layout.json","paldea_mesagoza_layout.json",
         "extended_registry.json","paldea_lab_candidate.json")]
