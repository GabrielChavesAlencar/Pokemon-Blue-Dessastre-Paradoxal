"""Project exact map-bearing fields from the sanitized Kanto pilot; no game writes."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from kanto_remap_audit import need, pbs_sections
from kanto_overlay_projection import MARKER as MAP_AUDIT, typed
from server.ruby_marshal import loads

MARKER="MAPID_KANTO_KR02C_PBS_AND_RUNTIME_TYPED_REFERENCES_OK"
HEADER=re.compile(r"\[([1-9][0-9]*|0[0-9]{2})([,_][0-9]+)?\]\Z",re.ASCII)
START="BLUE_KANTO_START_V1"
RUBY_FIELDS={"league_route_gate":0,"league_begin":0,"league_finalize":0,
             "viridian_gym_gate":0,"cinnabar_gym_gate":0,"safari_admission":0,
             "harbor_gate":0,"league_advance":1,"prepare_viridian_mart_visit":0}
# Only generated calls consisting of literals in these reviewed signatures.
CALL=re.compile(r'BlueKantoPilot\.([a-z0-9_]+)\(([^()\r\n]*)\)\Z',re.ASCII)
TOKEN=re.compile(r'(?:[0-9]+|"(?:[A-Za-z0-9_ -]+)")\Z',re.ASCII)

def section(line):
    m=HEADER.fullmatch(line)
    need(m is not None,"Cabeçalho PBS inesperado")
    return int(m[1]),m[2] or ""

def callback(line):
    m=CALL.fullmatch(line.strip())
    if not m or m[1] not in RUBY_FIELDS:
        return None
    args=[a.strip() for a in m[2].split(",")]
    field=RUBY_FIELDS[m[1]]
    if len(args)<=field or not all(TOKEN.fullmatch(a) for a in args) or not args[field].isdigit():
        return None
    return m[1],field,int(args[field])

def run(base,pilot,prior,receipt):
    a=json.loads(prior.read_text(encoding="utf-8"))
    need(a["marker"]==MAP_AUDIT and len(a["maps"])==178 and not a["pending_active_transfers"],
        "Projeção anterior do piloto ainda não conferiu")
    need(not receipt.resolve().is_relative_to(pilot.resolve()) and not receipt.exists(),"Saída fora do piloto obrigatória")
    legacy={r["legacy_pilot_id"]:r["candidate_id"] for r in a["maps"]}
    stock=set(loads((base/"Data/MapInfos.rxdata").read_bytes()))
    need(len(legacy)==len(set(legacy.values()))==178 and not (legacy.keys()&stock) and
         not (set(legacy.values())&stock),"Sobreposição de IDs entre donos")
    refs=[]; pending=[]; counts=Counter()
    def add(file,line,role,old,**more):
        refs.append({"file":file,"line":line,"role":role,"old":old,"new":typed(old,legacy,stock),**more})
        counts[role]+=1
    for file,role in [("PBS/encounters_kanto.txt","encounters"),("PBS/map_metadata_kanto.txt","map_metadata")]:
        for n,line in pbs_sections(pilot/file):
            if line.startswith("["):
                old,suffix=section(line)
                need(old in legacy,"PBS Kanto contém mapa externo")
                add(file,n,role,old,suffix=suffix)
            elif role=="map_metadata" and "=" in line:
                key,value=map(str.strip,line.split("=",1))
                if key in {"HealingSpot","DiveMap","DiveMapID"}:
                    ids=[int(x.strip()) for x in value.split(",")]
                    add(file,n,key,ids[0],tail=ids[1:])
    f="PBS/map_connections_kanto.txt"
    for n,line in pbs_sections(pilot/f):
        x,s1,o1,y,s2,o2=map(str.strip,line.split(","))
        add(f,n,"connection_start",int(x),side=s1,offset=int(o1))
        add(f,n,"connection_end",int(y),side=s2,offset=int(o2))
    f="Data/System.rxdata"
    v=loads((pilot/f).read_bytes()).attrs
    add(f,0,"system_start",v["@start_map_id"],x=v["@start_x"],y=v["@start_y"])
    f="Data/blue-kanto-start.txt"
    version,region,id_,x,y=(pilot/f).read_text(encoding="utf-8-sig").strip().split(",")
    need((version,region,int(id_),int(x),int(y))==(START,"KANTO",v["@start_map_id"],v["@start_x"],v["@start_y"]),
         "Início nativo e registro de entrada divergem")
    add(f,1,"regional_start",int(id_),x=int(x),y=int(y))
    for f,label,idx,size in [("Data/blue-kanto-experimental-stops.txt","travel_stop",2,6),
                             ("Data/blue-kanto-silph-floors.txt","silph_landing",1,5)]:
        for n,line in enumerate((pilot/f).read_text(encoding="utf-8-sig").splitlines(),1):
            vals=line.split("|")
            need(len(vals)==size and int(vals[idx]) in legacy,"Destino de viagem inválido")
            add(f,n,label,int(vals[idx]),tail=[int(s) for s in vals[idx+1:]])
    for row in a["maps"]:
        old=row["legacy_pilot_id"]; f=f"Data/Map{old:03d}.rxdata"
        m=loads((pilot/f).read_bytes()).attrs
        for eid,ev in sorted(m["@events"].items()):
            for ip,page in enumerate(ev.attrs["@pages"],1):
                for ic,n in enumerate(page.attrs["@list"],1):
                    b=n.attrs; params=b["@parameters"]
                    if b["@code"]!=355 or not params or not isinstance(params[0],bytes):
                        continue
                    addr=[eid,ip,ic]
                    line=params[0].decode("utf-8",errors="replace")
                    if c:=callback(line):
                        method,position,map_id=c
                        add(f,0,"known_ruby_call",map_id,at=addr,method=method,arg=position)
                    else:
                        pending.append({"file":f,"at":addr})
    need(counts["map_metadata"]==178 and counts["regional_start"]==counts["system_start"]==1 and
         counts["known_ruby_call"]>0,"Faltam consumidores essenciais em Kanto")
    result={"marker":MARKER,"status":"typed-plan-not-playable","counts":dict(counts),
            "references":refs,"other_ruby_calls_requiring_review":pending,
            "not_verified":["all Ruby callbacks/runtime code","music, field and NPC data","self switches/saves","native runtime","Android"]}
    with receipt.open("x",encoding="utf-8") as out:
        json.dump(result,out,sort_keys=True,indent=2,ensure_ascii=False);out.write("\n")
    print(f"{len(refs)} typed PBS/runtime references; {len(pending)} other Ruby command sites")
    print(MARKER)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","pilot","prior","receipt"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    run(a.base,a.pilot,a.prior,a.receipt)
