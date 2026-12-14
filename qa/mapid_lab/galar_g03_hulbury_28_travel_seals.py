"""Sign the exact 28-map door bytes for an isolated later host."""
import json,os,sys
from pathlib import Path
from hashlib import sha256
from galar_g02_south_delta import load_checked
ROOT=Path(__file__).resolve().parents[2]
def sha(b):return sha256(b).hexdigest()
def enc(o):return(json.dumps(o,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(d,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       q.resolve().parent==tmp and not q.is_symlink() for q in (d,out)),"fresh hosted candidate only")
    r=(d/"receipt.json").read_bytes();data=json.loads(r)
    ck(data["map_count"]==28 and not any(data[k] for k in (
        "armed","native","installer","reservation_in_production","wet_original_opened")),"wrong sealed 28 handoff")
    rooms={"city":7004,**data["qa_roles"]}; rows=data["records"]; pins={}
    for mid in rooms.values():
        f=f"Data/Map{mid}.rxdata"
        desired=data["delta"][f]["after"]
        b=load_checked(d/"delta",f,desired)
        pins[mid]=sha(b)
    ck(len(pins)==5 and len(rows)==8 and all(
       row["map"] in pins and row["target"][0] in pins for row in rows.values()),"incomplete verified room inventory")
    def seq(*a):return ",".join(map(str,a))
    lines=[seq(k,v["map"],v["id"],*v["cap"],*v["stand"],v["face"],*v["target"],v["event_name"])
           for k,v in sorted(rows.items())]
    lines.extend(seq(*t) for t in sorted(pins.items()))
    pin=sha(("galar:hulbury:interior-travel:v1\n"+"\n".join(lines)).encode())
    cohort=sha(r+enc(pins))
    source=(ROOT/"scripts/regions/GalarHulburyInteriorTravel.rb").read_bytes()
    needle=b"  PINS={}.freeze"
    ck(source.count(needle)==1,"no production travel pin allowed")
    signed=source.replace(needle,f'  PINS={{"{cohort}"=>"{pin}"}}.freeze'.encode(),1)
    out.mkdir()
    (out/"GalarHulburyInteriorTravel.rb").write_bytes(signed)
    (out/"receipt.json").write_bytes(enc({"cohort":cohort,"source":sha(r),"script":sha(signed),"roles":rooms,
      "records":rows,"map_pins":pins,"native":False,"armed":False}))
    print("MAPID_GALAR_G03_HULBURY_28_TRAVEL_SEALS_OK map_pins=5 gates=8 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
