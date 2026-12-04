"""Inspect the exact three SV TM outputs and missing materials in the pinned stock base.
No download on import, no Ruby execution, craft, map or game writes.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.request import urlopen

from paldea_a04s_los_platos_mart_audit import need,parse_pbs
from paldea_a04t_los_platos_compiled_stock import BLOB,SIZE,loads,RubyObject,text

HERE=Path(__file__).resolve().parent
CONF=HERE/"paldea_a04u_tm_machine_source.json"
REV="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
BASE=f"https://raw.githubusercontent.com/HazyCrazy/Pokemon-Decades/{REV}/PBS/"
MATERIALS={"WOOPERSLIME","MANKEYFUR","RALTSDUST"}
TARGETS=[("005","TM005","MUDSLAP",400,"WOOPER_SLIME",3),
         ("012","TM012","LOWKICK",400,"MANKEY_FUR",3),
         ("019","TM019","DISARMINGVOICE",200,"RALTS_DUST",3)]

def token(s):
    return re.sub(r"[^A-Z0-9]","",s.upper())

def check_blob(raw,stamp):
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==stamp

def read_pbs(name,sha):
    need(re.fullmatch(r"items[A-Za-z_0-9]*\.txt",name) is not None and re.fullmatch("[a-f0-9]{40}",sha),
         "unapproved stock path or hash")
    uri=BASE+name
    with urlopen(uri,timeout=20) as resp:
        need(resp.geturl()==uri,"unexpected stock redirect")
        raw=resp.read(400000)
    need(check_blob(raw,sha),"stock item source changed: "+name)
    return raw

def audit(spec,raw,getter):
    need(spec["map"]==8001 and spec["front"]==[25,11,8] and spec["counter_tile"]==1369 and
         spec["stock_rev"]==REV and spec["stock_pbs_tree"]=="b9014597ebe6fc70ad6a89ea4b45cf917a27300f" and
         spec["runtime"]==dict(lp_wallet=None,material_provider=None,recipe_unlock_provider=None,
             actor_or_device_art=None,activates_crafting=False),"wrong sealed TM machine scope")
    tests=[tuple(r[k] for k in ("number","id","move","lp","material","units")) for r in spec["recipes"]]
    need(tests==TARGETS,"exact sampled recipes drifted")
    need(len(raw)==SIZE and check_blob(raw,BLOB),"unverified compiled stock data")
    need(len(spec["stock_item_files"])==25 and
         spec["stock_item_files"]["items_Gen_9_Pack_TM.txt"]=="1da97d64c2afc8657ae641acabe98350fdec8bcd",
         "unexpected stock source breadth")
    receipts=[]
    with ThreadPoolExecutor(max_workers=5) as pool:
        source=list(pool.map(lambda x:(x[0],getter(*x)),spec["stock_item_files"].items()))
    missing_source=set(MATERIALS)
    for name,body in source:
        fields=parse_pbs(body)
        for k,v in fields.items():
            missing_source.discard(token(k))
            missing_source.discard(token(v.get("Name","")))
        if name=="items_Gen_9_Pack_TM.txt":
            packed=fields
    table=loads(raw)
    need(isinstance(table,dict),"wrong compiled stock table")
    missing_compiled=set(MATERIALS)
    for k,row in table.items():
        missing_compiled.discard(token(text(k)))
        if isinstance(row,RubyObject):
            missing_compiled.discard(token(text(row.attrs.get("@real_name"))))
    for num,id,move,lp,material,units in tests:
        actual=table.get(id) or table.get(id.encode("ascii"))
        need(isinstance(actual,RubyObject) and actual.name=="GameData::Item" and text(actual.attrs["@id"])==id
             and id in packed,"nonexistent or unsupported compiled TM identity "+id)
        a=actual.attrs
        need(text(a["@move"])==move and a["@field_use"]==5 and a["@consumable"] is True,
             "wrong move or reusable machine in compiled stock: "+id)
        receipts.append(dict(tm=id,move=move,compiled_field_use="TR",compiled_consumable=True,
                             lp=lp,material=material,units=units))
    return dict(marker="MAPID_PALDEA_A04U_THREE_TM_OUTPUTS_SOURCE_AND_COMPILED_ONLY",
        stock_pbs_item_files=len(source),verified_outputs=receipts,missing_stock_recipe_materials=sorted(missing_source),
        missing_compiled_recipe_materials=sorted(missing_compiled),stock_blob=BLOB,
        native_blue_crafting_bound=False,lp_created_or_spent=0,items_written=0,maps_written=0,service_activated=False)

if __name__=="__main__":
    print(json.dumps(audit(json.loads(CONF.read_text(encoding="utf8")),Path(sys.argv[1]).read_bytes(),read_pbs)))
