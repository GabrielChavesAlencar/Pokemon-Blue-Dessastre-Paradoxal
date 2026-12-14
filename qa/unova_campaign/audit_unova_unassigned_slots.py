"""Read-only exclusion audit for future Unova QA proposals; never allocates MapIDs."""
import argparse
import json
import re
import subprocess
from pathlib import Path

from un02_bianca_mount import DONOR, ROOT, loads, plain_read, require, static_transfer_targets

RANGE=set(range(4080,4100))
TABLES=re.compile(r"(?:map_?metadata|map_?connections|encounters)(?:_[a-z0-9_]+)?\.txt",re.I)
DIGITS=re.compile(r"\b(?:40[89][0-9])\b")
DYN=re.compile(r"^(?:HealingSpot|Respawn|Home|HomePosition)\s*=\s*(\d+)\s*,",re.I)

def git(folder,*args,allowed=(0,)):
    p=subprocess.run(["git","-C",str(folder),*args],capture_output=True,text=True,timeout=45)
    require(p.returncode in allowed, "Git input could not be inspected: "+str(args[0]))
    return p.stdout

def audit(stock,output):
    stock=stock.resolve(strict=True)
    data=stock/"Data"
    require(git(stock,"rev-parse","HEAD").strip()==DONOR and (stock/"PBS").is_dir() and
            not git(stock,"status","--porcelain","--untracked-files=all"),"Wrong or modified donor")
    registry=ROOT/"qa/mapid_lab/extended_registry.json"
    reg=json.loads(registry.read_bytes())
    require(reg["maps"]["unova:bw:ns_castle"]["id"]==4040 and
            reg["maps"]["unova:bw:ns_castle"]["state"]=="reserved","Castle ownership changed")
    exclude={i:set() for i in RANGE}
    def add(ids,reason):
        for i in set(ids)&RANGE:
            exclude[i].add(reason)
    add((x["id"] for x in reg["maps"].values()),"central_registry")
    add(map(int,DIGITS.findall(json.dumps(reg["quarantine"]))),"central_quarantine")
    for f in (ROOT/"qa/mapid_lab").glob("*_lab_candidate.json"):
        candidate=json.loads(f.read_bytes())
        add(map(int,DIGITS.findall(json.dumps(candidate))),"candidate:"+f.name)
    infos=loads(plain_read(data/"MapInfos.rxdata"))
    files={}
    for p in data.glob("Map[0-9]*.rxdata"):
        m=re.fullmatch(r"Map(\d+)\.rxdata",p.name)
        require(m is not None and not p.is_symlink(),"Unexpected map filename")
        i=int(m[1])
        require(i not in files and f"Map{i:03d}.rxdata"==p.name,"Duplicate or noncanonical map filename")
        files[i]=p
    require(isinstance(infos,dict) and set(infos)==set(files) and len(files)==207,
            "Pinned physical and indexed maps do not match")
    add(files,"stock_mapfile_or_mapinfo")
    variables=0
    for i,p in files.items():
        m=loads(plain_read(p))
        require(m.name=="RPG::Map","Invalid stock map")
        targets,dyn=static_transfer_targets(page for e in m.attrs["@events"].values() for page in e.attrs["@pages"])
        add(targets,f"stock_transfer_map:{i}")
        variables+=dyn
    common=loads(plain_read(data/"CommonEvents.rxdata"))
    targets,dyn=static_transfer_targets(e for e in common if e is not None)
    add(targets,"stock_common_event_transfer")
    variables+=dyn
    tables=0
    for f in sorted((stock/"PBS").glob("*.txt")):
        if not TABLES.fullmatch(f.name): continue
        tables+=1
        for line in plain_read(f).decode("utf-8-sig").splitlines():
            row=line.split("#",1)[0].strip()
            m=re.match(r"^\[\s*(\d+)\s*\]$",row) or DYN.match(row)
            if m: add([int(m[1])],"stock_pbs:"+f.name)
            if "connection" in f.name.lower() and row and not row.startswith("["):
                fields=[v.strip() for v in row.split(",")]
                if len(fields)==6: add([int(fields[i]) for i in (0,3) if fields[i].isdigit()],"stock_pbs:"+f.name)
    require(tables>0,"No map-owning donor PBS tables audited")
    # Treat any literal in relevant tracked code/data as a possible claim;
    # this is intentionally conservative and not a proof for variable or platform-dependent warps.
    evidence=git(ROOT,"grep","-n","-I","-E",r"(^|[^0-9])40[89][0-9]([^0-9]|$)","--",
                 "qa","scripts","data","PBS",allowed=(0,1))
    for item in evidence.splitlines():
        file,_,line=item.split(":",2)
        if file.endswith(Path(__file__).name) or not file.endswith((".py",".json",".rb",".txt",".yml",".yaml")):
            continue
        add(map(int,DIGITS.findall(line)),"branch_literal:"+file)
    remaining=sorted(i for i in RANGE if not exclude[i])
    output.write_text(json.dumps({"source_revision":DONOR,"scope":"pinned desktop donor; not a live Android audit",
        "examined_slots":sorted(RANGE),"unclaimed_in_scanned_inputs":remaining,
        "excluded":{i:sorted(v) for i,v in exclude.items() if v},"stock_maps":len(files),
        "pbs_tables":tables,"variable_transfers_unresolved":variables,"compiled_dynamic_scripts_verified":False,
        "production_or_scratch_allocations":0,"private_saves_read":False},indent=2)+"\n")
    print("UNOVA_UNASSIGNED_SLOTS_STATIC_AUDIT_OK",len(files),tables,len(remaining),variables)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stock",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    audit(a.stock,a.out)
