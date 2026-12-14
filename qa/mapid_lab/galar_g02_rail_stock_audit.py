"""Audit the complete, pinned stock map namespace before assigning QA rail peers."""
import json
from hashlib import sha1, sha256
import os
from pathlib import Path
import re
import subprocess
import sys

from galar_g02_rail_native_pack import RAIL_IDS
from galar_g02_signed_rail_city import STOCK
import galar_g02_wedgehurst_lab_stage as lab

MAP=re.compile(r"Data/Map[0-9]+\.rxdata")
INDEX="Data/MapInfos.rxdata"
OPTIONAL=("Data/map_connections.dat","Data/map_metadata.dat","PBS/map_metadata.txt","PBS/map_connections.txt")

def audited_stage(root,out):
    stage_root=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.environ.get("GITHUB_ACTIONS")=="true" and out.parent.resolve()==stage_root and
      not out.exists() and not out.is_symlink(),"expected new hosted scratch audit receipt")
    def git(*args):
        return subprocess.check_output(["git","-C",str(root),*args])
    lab.need(git("rev-parse","HEAD").decode().strip()==STOCK,"wrong native base revision")
    entries={}
    for line in git("ls-tree","-rz","--full-tree",STOCK).split(b"\0"):
        if not line:continue
        header,p=line.split(b"\t",1)
        path=p.decode("utf-8")
        if not (MAP.fullmatch(path) or path==INDEX or path in OPTIONAL):continue
        mode,kind,blob=header.decode().split()
        lab.need(kind=="blob" and mode in ("100644","100755") and path not in entries,
                 "wrong pinned stock path type")
        entries[path]=blob
    files={p for p in entries if MAP.fullmatch(p)}
    lab.need(INDEX in entries and bool(files),"pinned map inventory is incomplete")
    targets={RAIL_IDS[k] for k in RAIL_IDS if k!="city"}
    lab.need(not targets & {int(Path(p).stem[3:]) for p in files},
             "a railway QA map already exists in stock")
    audit=sha256()
    count=0
    for path,expected in sorted(entries.items()):
        f=root/path
        lab.need(f.is_file() and not f.is_symlink(),"incomplete stock checkout: "+path)
        body=f.read_bytes()
        chk=sha1(b"blob "+str(len(body)).encode()+b"\0"+body).hexdigest()
        lab.need(chk==expected,"installed stock bytes do not equal pinned tree: "+path)
        audit.update((path+"\0"+chk+"\n").encode())
        if path==INDEX:
            index=lab.gon.loads(body)
            lab.need(isinstance(index,dict) and not (targets & set(index)),"rail peer already in stock index")
        elif path=="Data/map_connections.dat":
            links=lab.gon.loads(body)
            lab.need(isinstance(links,list) and all(isinstance(link,list) and len(link)>=6 and
              not (targets & {link[0],link[3]}) for link in links),"ambiguous or used rail connection")
        elif path=="Data/map_metadata.dat":
            metadata=lab.gon.loads(body)
            lab.need(isinstance(metadata,dict) and not (targets & set(metadata)),
                     "unsupported or overlapping stock map metadata")
        elif path in ("PBS/map_metadata.txt","PBS/map_connections.txt"):
            lab.need(not re.search(r"(?<!\d)7099(?!\d)",body.decode("utf-8-sig")),
                     "stock text has a Wild Area QA ID reference")
        elif path in files:
            obj=lab.gon.loads(body)
            lab.need(obj.name=="RPG::Map" and isinstance(obj.attrs["@events"],dict),"stock map shape changed")
            for e in obj.attrs["@events"].values():
                for pg in e.attrs["@pages"]:
                    for cmd in pg.attrs["@list"]:
                        if cmd.attrs["@code"]!=201:continue
                        args=cmd.attrs["@parameters"]
                        lab.need(isinstance(args,list) and len(args)>1,"malformed stock transfer command")
                        lab.need(args[0]!=0 or args[1] not in targets,"stock transfer collides at "+path)
                        count+=1
    receipt={"schema":"mapid-galar-g02-stock-rail-audit-v1","stock_commit":STOCK,
      "inventory_sha256":audit.hexdigest(),"stock_maps":len(files),"transfer_commands":count,
      "checked_peer_ids":sorted(targets),"wild_hall_qa_only":7099,"wild_hall_production_id":None,
      "stock_fixed_transfers_complete":True,"dynamic_script_transfers_claimed":False,
      "candidate_world_scan_required":True,"native":False,"installer":False,"mounted":False}
    out.write_text(json.dumps(receipt,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G02_STOCK_RAIL_NAMESPACE_OK maps=%d commands=%d native=false"% (len(files),count))

if __name__=="__main__":
    audited_stage(*map(Path,sys.argv[1:]))
