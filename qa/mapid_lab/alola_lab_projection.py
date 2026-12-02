"""Validate scoped Alola reservations only; this never creates terrain."""
from pathlib import Path
import json
import re
import subprocess
from registry import need, reserve, validate

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PLAN="docs/ALOLA_AD02_INVENTARIO_E_PROGRESSAO.md"
BLOB="1a11c12beab3e7702ce9b6c10f6960e5791c7a75"

def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))

def main():
    catalog=read("alola_lab_candidate.json")
    need(catalog["schema"]=="blue-mapid-alola-usum-candidate-v1" and catalog["plan"]=={"path":PLAN,"blob":BLOB},
         "wrong candidate or plan")
    actual=subprocess.check_output(["git","rev-parse","HEAD:"+PLAN],cwd=ROOT,text=True).strip()
    need(actual==BLOB, "source findings changed; review map identities before reserving")
    text=(ROOT/PLAN).read_text(encoding="utf-8")
    source_rows={m[1]:(m[2],m[3]) for m in re.finditer(r"^\| ([CR]\d{2}) \| ([^|]+?) \| ([^|]+?) \|",text,re.M)}
    islands={"Melemele":"melemele","Akala":"akala","Ula'ula":"ulaula","Poni":"poni"}
    source_codes=[r["source_code"] for r in catalog["maps"] if r["source_code"]!="AD02_AREAS"]
    need(len(source_codes)==len(source_rows)==27 and set(source_codes)==set(source_rows), "missing cities or routes")
    data=read("extended_registry.json")
    validate(data)
    fresh=dict(data,maps={k:v for k,v in data["maps"].items() if v["owner"]!="alola"})
    indexed={r["key"]:r for r in catalog["maps"]}
    need(len(indexed)==len(catalog["maps"])==94 and
         [r["id"] for r in catalog["maps"]]==list(range(6000,6094)), "invalid fixed block")
    for key,row in indexed.items():
        need(key.startswith("alola:usum:") and row["state"]=="reference_only" and row["name"],
             "not a plan-only Alola row")
        need(reserve(fresh,key,"ap01:ad02:"+BLOB)==row["id"],"reservation conflicts with current owners")
        code=row["source_code"]
        if code in source_rows:
            area,name=source_rows[code]
            need(row["area"]==islands[area] and (code.startswith("R") or row["name"]==name),
                 "source city or route mismatch")
    need(fresh==data,"registry does not match the independently projected reservations")
    roles={r["role"]:r for r in catalog["roles"]}
    need(len(roles)==len(catalog["roles"])==9 and
         all(r["position"] is None and r["map"] in indexed for r in roles.values()),
         "role has no reservation or implies verified coordinates")
    need(roles["regional_agent_arrival"]["map"]==roles["route_01_starter_choice"]["map"]=="alola:usum:route_01"
         and roles["regional_agent_arrival"]["scope"]=="regional"
         and roles["route_01_starter_choice"]["scope"]=="story"
         and roles["new_game_start"]["map"]=="alola:usum:player_home"
         and len([v for v in roles.values() if v["scope"]=="local"])==6,
         "regional arrival must stay separate from new game and local transport")
    print("MAPID_ALOLA_AP01_REFERENCE_RESERVATIONS_OK reserved=94 reference_only=94 mounted=0 transport_roles=9")

if __name__=="__main__":
    main()
