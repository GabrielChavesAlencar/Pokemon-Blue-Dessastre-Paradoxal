"""Audit two reference-only catalogs from pinned planning documents."""
from pathlib import Path
import json
import re
import subprocess
import sys
from registry import need, reserve, validate

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SPEC={
    "galar":("swsh",7000,98,21,"a08d7a25f9574a206556b867e2c89e88b94bfb62",
             "docs/GALAR_GD02_INVENTARIO_E_PROGRESSAO.md","postwick","GR01"),
    "paldea":("sv",8000,88,27,"6c9b3468ac42caf02382892f4627459843caf731",
              "docs/PALDEA_PD02_INVENTARIO_E_PROGRESSAO.md","cabo_poco","PR01"),
}

def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))

def main(owner):
    slug,first,count,sourced,blob,plan,arrival,suffix=SPEC[owner]
    c=read(owner+"_lab_candidate.json")
    need(c["schema"]=="blue-mapid-planned-regional-v1" and c["owner"]==owner and
         c["slug"]==slug and c["plan"]=={"path":plan,"blob":blob},"wrong catalog provenance")
    actual=subprocess.check_output(["git","rev-parse","HEAD:"+plan],cwd=ROOT,text=True).strip()
    need(actual==blob, "source plan changed; require a reviewed catalog")
    text=(ROOT/plan).read_text(encoding="utf-8")
    reference=dict(re.findall(r"^\| ([CRP]\d{2}) \| ([^|]+?) \|",text,re.M))
    rows=c["maps"]
    prefix=f"{owner}:{slug}:"
    keys={r["key"] for r in rows}
    need(len(rows)==len(keys)==count and [r["id"] for r in rows]==list(range(first,first+count)),
         "invalid fixed owner allocation")
    codes=[r["source_code"] for r in rows if r["source_code"]!="named_area"]
    need(len(codes)==len(reference)==sourced and set(codes)==set(reference),"missing numbered source area")
    current=read("extended_registry.json")
    validate(current)
    fresh=dict(current,maps={k:v for k,v in current["maps"].items() if v["owner"]!=owner})
    for r in rows:
        key,code=r["key"],r["source_code"]
        need(key.startswith(prefix) and r["state"]=="reference_only" and r["name"],"not a marker-only map")
        if code in reference:
            if code.startswith("R"):
                need(key==prefix+"route_"+code[1:],"route identity mismatch")
            else:
                need(r["name"]==reference[code],"named city or province differs from source")
                if code.startswith("P"):
                    need(key==prefix+"province_"+code[1:],"province identity mismatch")
        need(reserve(fresh,key,"regional:plan:"+blob)==r["id"],"allocation intersection")
    need(fresh==current,"registry does not independently reproduce the catalog")
    roles={r["role"]:r for r in c["roles"]}
    need(len(roles)==len(c["roles"])==6 and all(r["position"] is None and r["map"] in keys for r in roles.values()),
         "unverified transport position or absent map")
    need(roles["regional_agent_arrival"]["map"]==prefix+arrival and
         roles["regional_agent_arrival"]["scope"]=="regional" and
         roles["new_game_start"]["map"]==prefix+"player_home" and
         roles["new_game_start"]["scope"]=="story" and
         len([v for v in roles.values() if v["scope"]=="local"])==3,
         "regional travel must not bypass the campaign or local gates")
    print(f"MAPID_{owner.upper()}_{suffix}_REFERENCE_RESERVATIONS_OK reserved={count} reference_only={count} mounted=0")

if __name__=="__main__":
    main(sys.argv[1])
