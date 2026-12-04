"""Audit exact Decades symbol/price inputs; never infer live shop compatibility."""
import hashlib
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
CAT=HERE/"paldea_a04s_los_platos_mart_catalog.json"
BLOB="60a775df6b53c673a63b01bf662e86c27c91504e"
COUNTS=[9,12,13,15,17,19,20,23,25]
KEY_FLAGS={"FULLRESTORE","POKEDOLL"}

def need(ok,message):
    if not ok:
        raise ValueError(message)

def plan(rows):
    need(len(rows)==25 and len({e["id"] for e in rows})==25,"wrong exact retailer inventory")
    need(all(set(e)=={"id","name","cost","min_badges"} and type(e["cost"]) is int and e["cost"]>0
             and type(e["min_badges"]) is int and 0<=e["min_badges"]<=8 for e in rows),"bad source shape")
    counts=[sum(e["min_badges"]<=b for e in rows) for b in range(9)]
    need(counts==COUNTS,"badge thresholds drifted")
    return counts

def parse_pbs(raw):
    source=raw.decode("utf-8-sig")
    labels=list(re.finditer(r"(?m)^\[([A-Z0-9_]+)\][ \t]*\r?$",source))
    result={}
    for i,section in enumerate(labels):
        key=section[1]
        need(key not in result,"duplicate stock item ID "+key)
        end=labels[i+1].start() if i+1<len(labels) else len(source)
        fields={}
        for row in source[section.end():end].splitlines():
            match=re.match(r"\s*(Name|Price|Flags|Pocket|Consumable)\s*=\s*(.+)", row)
            if match:
                need(match[1] not in fields,"duplicate stock item field")
                fields[match[1]]=match[2].split("#",1)[0].strip()
        result[key]=fields
    return result

def audit(catalog,raw):
    need(catalog.get("stock_git_blob")==BLOB and
         hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==BLOB,
         "stock data differs from the immutable Decades revision")
    counts=plan(catalog["stock"])
    need(catalog["front"]==[29,11,8] and catalog["map"]==8001 and
         catalog["currencies"]==["money","LP"],"another counter or payment rule")
    table=parse_pbs(raw)
    invalid=[]
    for row in catalog["stock"]:
        item=table[row["id"]]
        need(item["Name"]==row["name"] and int(item["Price"])==row["cost"],"divergent stock record "+row["id"])
        if "KeyItem" in item.get("Flags","").split(",") or item.get("Consumable")=="false":
            invalid.append(row["id"])
    need(set(invalid)==KEY_FLAGS==set(catalog["stock_conflicts"]),"stock key/consumable divergence changed")
    return dict(marker="MAPID_PALDEA_A04S_STOCK_25_IDS_9_BADGE_TIERS",stock_bound=25,
                counts_by_local_badges=counts,raw_conflicts=invalid,native_mart_enabled=False,
                quote_writes=0,lp_ledger_bound=False,clerk_art_verified=False)

if __name__=="__main__":
    raw_catalog=CAT.read_bytes()
    need(hashlib.sha256(raw_catalog).hexdigest()=="62859f55edd72cbb918421a76ac15659138537cfaf5b0c470a946cd6981e937d",
         "authored source inventory drifted")
    print(json.dumps(audit(json.loads(raw_catalog),Path(sys.argv[1]).read_bytes())))
