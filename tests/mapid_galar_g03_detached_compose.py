"""Structural test of the detached assembly; never uses a real game or save."""
import json
import sys
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"qa/mapid_lab"))
from galar_g03_first_mine_compose import assemble, MAPS, RESERVATIONS
from galar_g03_first_mine_pages import PAIR

def must(ok,why):
    if not ok:raise ValueError(why)
def dumps(obj):return json.dumps(obj,sort_keys=True,separators=(",",":")).encode("utf8")
def loads(body):
    raw=json.loads(body)
    raw["@events"]={int(k):v for k,v in raw["@events"].items()}
    return SimpleNamespace(attrs=raw)
class P:
    @staticmethod
    def action(event,x,y,name,bodies,*sprite):
        return {"id":event,"name":name,"xy":[x,y],"program":bodies,"sprite":list(sprite)}
    @staticmethod
    def cmd(code,indent,*args):
        return [code,indent,[v.decode() if isinstance(v,bytes) else v for v in args]]
    @staticmethod
    def mount_only_pages(raw,new):
        row=loads(raw).attrs
        row["@events"].update(new)
        return dumps(row)

protected_city={45:{"name":"old city sign"},7336:{"name":"wild-area-return"},
  7344:{"name":"post-ceremony Hop"},7345:{"name":"lower lift"},7346:{"name":"upper lift"},
  7347:{"name":"first city Sonia"},7348:{"name":"first city Leon"},7350:{"name":"stadium lobby"},7352:{"name":"Budew hotel"}}
raw={k:dumps({"@events":protected_city if k=="city" else {},
              "@encounter_list":[99] if k=="city" else [],"@tileset_id":7,"@width":50})
     for k in MAPS}
dir_=dict(ctx=SimpleNamespace(check=must,loads=loads),pages=P,probe=lambda *_:None,actor_probe=lambda *_:True,
          raw=raw,roles={k:None for k in MAPS},
          archive={k:{"id":mid,"map_hash":sha256(raw[k]).hexdigest()} for k,mid in MAPS.items()},
          actors={"route3_sonia":((28,20),(28,21),8,"SoniaFixture"),
                  "first_mine_bede":((16,3),(16,4),8,"BedeFixture")},
          registry={"maps":{t:{"id":MAPS[k],"owner":"galar","state":"reserved"} for k,t in RESERVATIONS.items()}},
          live_ids={7002},files_for_new_ids=set(),fixed_targets=set(),pbs_targets=set())
out,receipt=assemble(**dir_)
assert sum(len(row["authored_events"]) for row in receipt["rooms"].values())==10
city=loads(out["city"]).attrs["@events"]
assert {k:city[k] for k in protected_city}==protected_city
door=PAIR["motostoke_to_r03"][1]
assert door==7360 and door not in protected_city and set(city)-set(protected_city)=={door}
assert city[door]["program"][1]==[201,1,[0,7013,56,28,4,0]]
assert loads(out["r03"]).attrs["@events"][PAIR["r03_to_motostoke"][1]]["program"][1]==[201,1,[0,7002,1,13,6,0]]
assert loads(out["city"]).attrs["@encounter_list"]==[99]
assert not receipt["native"] and not receipt["installer"]
def reject(mods,reason):
    try:assemble(**{**dir_,**mods})
    except ValueError as e:assert reason in str(e)
    else:raise AssertionError("accepted "+reason)
reject({"live_ids":{7002,7026}},"installed map")
reject({"fixed_targets":{7013}},"inbound reference")
reject({"pbs_targets":{7003}},"inbound reference")
occupied={**raw,"city":dumps({**loads(raw["city"]).attrs,"@events":{**protected_city,door:{"name":"unrelated actor"}}})}
reject({"raw":occupied,"archive":{**dir_["archive"],"city":{"id":7002,"map_hash":sha256(occupied["city"]).hexdigest()}}},
       "authenticated event slot is already occupied")
reject({"raw":{**raw,"r03":raw["r03"]+b" "}},"map contract mismatch")
class Mutant(P):
    @staticmethod
    def mount_only_pages(body,new):
        row=json.loads(P.mount_only_pages(body,new))
        row["@tileset_id"]=8
        return dumps(row)
reject({"pages":Mutant},"map geometry/catalog changed")
print("MAPID_GALAR_G03_DETACHED_ASSEMBLY_FIXTURE_OK native=false installer=false")
print("MAPID_GALAR_G03_MOTOSTOKE_GATE_NAMESPACE_OK west=7360 lobby=7350 hotel=7352 reciprocal=2 native=false")
