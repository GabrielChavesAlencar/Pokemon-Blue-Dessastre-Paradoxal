"""Build signed G03 controller inputs from the exact rekeyed 22-map candidate."""
from hashlib import sha256
from pathlib import Path
import json,os,sys
from galar_g02_south_delta import load_checked
import galar_postwick_pilot as native
from galar_g03_first_mine_pages import MAPS,ACTORS,PAIR

ROOT=Path(__file__).resolve().parents[2]
ACTOR_ROWS={"route3_sonia":((35,17),(35,18),8,"trainer_BLUE_GALAR_SONIA_QA"),
            "first_mine_bede":((16,3),(16,4),8,"BlueGalarBedeQA")}
NAMES=("GalarFirstMineNative.rb","GalarFirstMineStory.rb","GalarFirstMineBedeOpponent.rb",
       "GalarFirstMineCampaignBinding.rb","GalarMineReusableRope.rb","GalarRoute3Optionals.rb","GalarRoute3Trainers.rb","GalarRoute3WildSource.rb")
def sha(x):return sha256(x).hexdigest()
def enc(a):return(json.dumps(a,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(candidate,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==tmp and not p.is_symlink() for p in (candidate,out))
      and not out.exists(),"fresh hosted scratch only")
    raw=(candidate/"receipt.json").read_bytes();w=json.loads(raw)
    revision=sha(raw);pins=w["files"]
    expanded=w["candidate_maps"]==24 and w.get("rekeyed_hulbury") and w.get("typed_route5_installed_in_candidate") and not w.get("expanded_boot_permitted")
    ck((w["candidate_maps"]==22 or expanded) and w["rekeyed_first_mine"] and not any(w[k] for k in
       ("native","installer","mounted","launcher_linked","first_mine_source_armed")),"wrong sealed 22-map candidate")
    delta=json.loads(load_checked(candidate,"Runtime/mine-world-delta.json",w["mine_world_delta_sha256"]))
    refs={key:pins[f"Data/Map{mid}.rxdata"] for key,mid in MAPS.items()}
    expects=delta["approved_maps"].copy()
    if expanded:
        h=json.loads(load_checked(candidate,"Runtime/hulbury-world-delta.json",w["hulbury_delta_sha256"]))
        row=h["delta"]["Data/Map7003.rxdata"]
        ck(h["maps"]==24 and h["guarded"]==4 and row["before"]==expects["turffield"] and
           row["after"]==refs["turffield"] and not h["new_mount"],"unauthenticated east Turffield page")
        expects["turffield"]=row["after"]
    ck(expects==refs and delta["guarded_actions"]==8,"changed verified Mine layout")
    maps={key:native.loads(load_checked(candidate,f"Data/Map{mid}.rxdata",refs[key])).attrs for key,mid in MAPS.items()}
    for key,(room,event,cap,stand,face,peer) in PAIR.items():
        obj=maps[room]["@events"][event].attrs
        page=obj["@pages"][0].attrs
        other,_,_,landing,look,_=PAIR[peer]
        facing={2:8,8:2,4:6,6:4}[look]
        ck(len(obj["@pages"])==1 and obj["@name"]==("GALAR_G03_"+key.upper()).encode() and
           (obj["@x"],obj["@y"])==cap and page["@trigger"]==0 and
           [inst.attrs["@code"] for inst in page["@list"]]==[111,201,0,412,0] and
           page["@list"][1].attrs["@parameters"]==[0,MAPS[other],*landing,facing,0],"invalid signed Action "+key)
    seats={}
    for key,(room,event) in ACTORS.items():
        at,stand,face,sprite=ACTOR_ROWS[key]
        obj=maps[room]["@events"][event].attrs
        page=obj["@pages"][0].attrs
        ck(len(obj["@pages"])==1 and (obj["@x"],obj["@y"])==at and page["@trigger"]==0 and
           obj["@name"]==("GALAR_G03_"+key.upper()).encode() and page["@graphic"].attrs["@character_name"]==sprite.encode(),
           "invalid signed story actor "+key)
        seats[key]=[at,stand,face]
    optionals=delta["r03_optional_trainers"]
    ck(len(optionals)==6,"wrong optional trainer contact count")
    for key,row in optionals.items():
        e=maps["r03"]["@events"][row["event_id"]].attrs
        pg=e["@pages"][0].attrs
        ck(len(e["@pages"])==1 and e["@name"]==("GALAR_R03_TRAINER_"+key.upper()).encode() and
           (e["@x"],e["@y"])==tuple(row["at"]) and pg["@trigger"]==0 and
           pg["@graphic"].attrs["@character_name"]==row["sprite"].encode(),"wrong optional trainer contact")
    trainer_manifest={"map":7013,"candidate":refs["r03"],"native_optional_trainers":optionals}
    grass=delta["r03_grass_roles"]
    role_cells={tuple(x) for t in grass.values() for x in t}
    ck([len(grass[k]) for k in ("mine","motostoke")]==[42,75] and len(role_cells)==117 and
       not(role_cells&{tuple(row["at"]) for row in optionals.values()}),"grass cells overlap optional actors")
    lines=[",".join([key,pin]) for key,pin in sorted(refs.items())]
    lines.extend(",".join(map(str,[key,*a,*b,face])) for key,(a,b,face) in sorted(seats.items()))
    digest=sha(("galar:first-mine:campaign:v1\n"+"\n".join(lines)).encode())
    out.mkdir();src={}
    for name in NAMES:
        text=(ROOT/"scripts/regions"/name).read_bytes()
        ck(0<len(text)<100000 and not b'require "' in text,"unexpected G03 source dependency")
        if name=="GalarFirstMineCampaignBinding.rb":
            needle=b"  PINS={}.freeze"
            ck(text.count(needle)==1,"first Mine adapter is already globally armed")
            text=text.replace(needle,f'  PINS={{"{revision}"=>"{digest}"}}.freeze'.encode(),1)
        (out/name).write_bytes(text)
        src[name]=sha(text)
    report={"schema":"galar-g03-first-mine-activation-source-v1","world":revision,"controller_seal":digest,
       "source_pins":src,"maps":refs,"actors":seats,"map_ids":MAPS,
       "rope_item":"BLUE_GALAR_ESCAPE_ROPE","route3_trainers":trainer_manifest,"route3_grass":grass,"doors":8,"native":False,"installer":False,"armed":False}
    (out/"receipt.json").write_bytes(enc(report))
    print("MAPID_GALAR_G03_FIRST_MINE_RUNTIME_SEALS_SOURCE_OK maps=5 doors=8 actors=2 source_files=8 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
