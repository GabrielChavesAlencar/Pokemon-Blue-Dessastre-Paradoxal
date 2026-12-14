"""Make only the detached Fire Challenge room; no entrances, battles or release."""
import io,json,os,sys
from hashlib import sha1,sha256
from pathlib import Path
from PIL import Image
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import load_checked
ROOT=Path(__file__).resolve().parents[2]
SPRITES={
    "litwick":("LITWICK","fb416d76c8625d79b5fcb232eb6bd54594f306d1"),
    "vulpix":("VULPIX","59632e4a962fa78f30dfdf031e8873e009dddff5"),
    "sizzlipede":("SIZZLIPEDE","6238861c5fe24527267e15771893b1f598d9fdf3")
}
def sha(b):return sha256(b).hexdigest()
def js(v):return(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(world,proposal,board,sealed,stock,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
      p.resolve().parent==tmp and not p.is_symlink() for p in (world,proposal,board,sealed,out)),"fresh hosted stage only")
    wr,pr,br,sr=[(p/"receipt.json").read_bytes() for p in (world,proposal,board,sealed)]
    w,p,b,s=map(json.loads,(wr,pr,br,sr))
    ck(w["candidate_maps"]==30 and p["world"]==sha(wr) and p["mission_receipt"]==sha(sr) and s["board_proof"]==sha(br) and
       not any(r["native"] or r["installer"] for r in (w,p,b,s)) and not w["launch_permitted"] and
       not p["production_reservation"] and not s["missions_mounted"],"unexpected signed inputs")
    mid=p["proposal"]["kabu_mission"]
    src=s["roles"]["kabu_mission"];base=b["roles"]["kabu_mission"]
    ck(src["before"]==base["candidate"] and src["role"]==base["role_sha256"] and src["id"] is None and
       set(src["contacts"])==set(SPRITES),"unexpected mission Action bodies")
    raw=load_checked(sealed,"kabu_mission.candidate.rxdata",src["after"])
    m=native.loads(raw)
    ck(set(m.attrs["@events"])==set(range(7360,7365)) and not m.attrs["@encounter_list"] and
       all([q.attrs["@code"] for q in e.attrs["@pages"][0].attrs["@list"]]==[355,0]
           for e in m.attrs["@events"].values()),"mission gates not sealed")
    idx=native.loads(load_checked(world,"Data/MapInfos.rxdata",w["files"]["Data/MapInfos.rxdata"]))
    tiles=native.loads(load_checked(world,"Data/Tilesets.rxdata",w["files"]["Data/Tilesets.rxdata"]))
    ck(mid not in idx and f"Data/Map{mid}.rxdata" not in w["files"],"room ID taken")
    role=native.loads(load_checked(board,"kabu_mission-role.rxdata",base["role_sha256"]))[1]
    atlas=load_checked(board,"kabu_mission-atlas.png",base["atlas_sha256"])
    tile_name="QA_Galar04_kabu_mission"
    ck(role.attrs["@tileset_name"]==tile_name.encode() and role.attrs["@id"]==m.attrs["@tileset_id"]==1 and
       not any(i and i.attrs["@tileset_name"]==tile_name.encode() for i in tiles),"separate tileset required")
    role.attrs["@id"]=m.attrs["@tileset_id"]=len(tiles)
    tiles.append(role)
    idx[mid]=native.obj("RPG::MapInfo",name="Desafio de Fogo de Motostoke".encode(),parent_id=7101,
        order=max(v.attrs["@order"] for v in idx.values())+1,expanded=False,scroll_x=0,scroll_y=0)
    body=native.serialize(m,extra_classes=pages.RULES)
    ck(native.loads(body).attrs["@events"]==native.loads(raw).attrs["@events"],"preserved Actions expected")
    extra={f"Data/Map{mid}.rxdata":body,"Data/MapInfos.rxdata":native.serialize(idx),"Data/Tilesets.rxdata":native.serialize(tiles),
           f"Graphics/Tilesets/{tile_name}.png":atlas}
    contacts={}
    for who,row in src["contacts"].items():
        species,pin=SPRITES[who]
        sg=m.attrs["@events"][row["id"]].attrs["@pages"][0].attrs["@graphic"].attrs["@character_name"]
        name=row["sprite_role"]
        ck(row["species"]==species and sg==name.encode(),"wrong target sprite")
        path=stock/f"Graphics/Characters/Followers/{species}.png";png=path.read_bytes()
        ck(path.resolve().is_relative_to(stock.resolve()) and not path.is_symlink() and
            sha1(f"blob {len(png)}\0".encode()+png).hexdigest()==pin,"wrong pinned follower")
        pic=Image.open(io.BytesIO(png));pic.verify()
        ck(pic.width%4==0 and pic.height%4==0,"missing directional sprite")
        extra[f"Graphics/Characters/{name}.png"]=png
        contacts[who]={k:v for k,v in row.items() if k!="sprite_role"}
    filepins={k:{"before":w["files"].get(k),"after":sha(v)} for k,v in sorted(extra.items())}
    ck({k for k,v in filepins.items() if v["before"] is not None}=={"Data/MapInfos.rxdata","Data/Tilesets.rxdata"},
       "would overwrite previous map or sprites")
    cohort=sha(wr+pr+sr);pin=sha(body)
    rows=[",".join(map(str,[who,v["id"],*v["action"],*v["stand"],v["face"],v["species"],v["level"]]))
          for who,v in sorted(contacts.items())]
    signature=sha("\n".join(["galar:kabu:mission:v1",str(mid),pin,*rows]).encode())
    host=(ROOT/"scripts/regions/GalarKabuMissionHost.rb").read_bytes()
    token=b"  PINS={}.freeze"
    ck(host.count(token)==1,"cannot alter existing host authorization")
    out.mkdir()
    for k,v in extra.items():
        f=out/"delta"/k;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(v)
    script=host.replace(token,f'  PINS={{"{cohort}"=>"{signature}"}}.freeze'.encode(),1)
    (out/"GalarKabuMissionHost.rb").write_bytes(script)
    (out/"receipt.json").write_bytes(js({"world":sha(wr),"map":mid,"map_pin":pin,"revision":cohort,
      "contacts":contacts,"script":sha(script),"delta":filepins,"doors_open":0,"mission_active":False,
      "native":False,"installer":False}))
    print("MAPID_GALAR_G04_KABU_MISSION_SEALED_ROOM_OK rooms=1 actors=3 doors=0 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
