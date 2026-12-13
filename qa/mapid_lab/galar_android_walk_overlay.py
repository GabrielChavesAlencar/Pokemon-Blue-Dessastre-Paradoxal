"""Produce an append-only overlay for the Galar walkthrough; no installation.

The input is a save-free inventory/workshop directory and the reviewed three
map generation. This program never writes the source tree or a game profile.
"""
import json,os,re,sys
from pathlib import Path
from hashlib import sha256
import galar_g02_wedgehurst_lab_stage as lab
import galar_wedgehurst_v1_opening_trio as exact

ROLES=(7000,7011,7001)
CORE=("Data/MapInfos.rxdata","Data/Tilesets.rxdata","Data/map_connections.dat","PBS/map_connections.txt")
NAMES={7000:"Postwick",7011:"Rota 1",7001:"Wedgehurst"}
def sha(v):return sha256(v).hexdigest()
def read(p,limit=20000000):
    lab.need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=limit,"invalid preflight input "+p.name)
    return p.read_bytes()
def stage(baseline,visual,out,pins):
    root=lab.gon.ROOT
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and
             out.parent.is_dir() and not out.resolve().is_relative_to(root),"fresh scratch only")
    p=json.loads(read(pins,8192))
    known=json.loads(read(visual/"android-walk-receipt.json",8192))
    lab.need(set(p)==set(CORE) and known["mobile_started"] is False and
      known["event_pages_added"]==0 and set(known["maps"])==set(map(str,ROLES)),"wrong profile/index scope")
    prior={f:read(baseline/f) for f in CORE}
    lab.need(all(sha(v)==p[k] for k,v in prior.items()),"baseline changed after read-only scan")
    ctx=lab.gon
    idx,tiles,links=[ctx.loads(prior[name]) for name in CORE[:3]]
    lab.need(isinstance(idx,dict) and isinstance(tiles,list) and isinstance(links,list),"unsupported data")
    stock_ids={int(m[1]) for f in (baseline/"Data").iterdir()
                if (m:=re.fullmatch(r"Map(\d+)\.rxdata",f.name,flags=re.I))}
    wanted=set(ROLES)
    lab.need(not (wanted&(stock_ids|set(idx))) and all(not wanted&set(row[::3]) for row in links),
      "an existing map, alias or connection uses the requested IDs")
    base_pbs=prior[CORE[3]]
    rows=[x.split(b"#",1)[0].strip().split(b",") for x in base_pbs.splitlines()]
    lab.need(all(not wanted&{int(t) for t in row[::3] if t.isdigit()} for row in rows),
      "an existing PBS connection uses the requested IDs")
    fresh=ctx.loads(read(visual/"Data/Tilesets.rxdata"))
    old_index=dict(idx);old_tiles=list(tiles)
    used={g.attrs["@tileset_name"] for g in tiles if g is not None}
    artifacts={}
    out.mkdir()
    def output(label,content):
        target=out/label
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open("xb") as f:f.write(content)
        artifacts[label]=sha(content)
    for position,mid in enumerate(ROLES,1):
        filename=f"Data/Map{mid}.rxdata"
        atlas=f"Graphics/Tilesets/QA_Galar_Peer_{mid}.png"
        body=read(visual/filename)
        art=read(visual/atlas)
        seal=known["maps"][str(mid)]
        lab.need(sha(body)==seal["data_sha256"] and sha(art)==seal["atlas_sha256"],"unexpected map file")
        model=ctx.loads(body)
        role=fresh[position]
        a=model.attrs.copy()
        lab.need(a["@tileset_id"]==position and not a["@events"] and not a["@encounter_list"] and
            role.attrs["@tileset_name"] not in used,"unexpected candidate role")
        slot=len(tiles)
        model.attrs["@tileset_id"]=role.attrs["@id"]=slot
        tiles.append(role)
        idx[mid]=ctx.obj("RPG::MapInfo",name=("Galar - "+NAMES[mid]).encode(),parent_id=0,
            order=max((x.attrs["@order"] for x in idx.values()),default=0)+1,
            expanded=False,scroll_x=0,scroll_y=0)
        candidate=ctx.serialize(model)
        lab.need(ctx.loads(candidate).attrs=={**a,"@tileset_id":slot},"more than the local tileset slot changed")
        output(filename,candidate)
        output(atlas,art)
    output(CORE[0],ctx.serialize(idx))
    output(CORE[1],ctx.serialize(tiles))
    output(CORE[2],ctx.serialize(links+exact.WIRE))
    add=b"\n".join(b",".join(str(v).encode() if isinstance(v,int) else v for v in t) for t in exact.WIRE)
    output(CORE[3],base_pbs+b"\n"+add+b"\n")
    lab.need(all(old_index[i]==idx[i] for i in old_index) and tiles[:len(old_tiles)]==old_tiles and
      all(read(baseline/f)==content for f,content in prior.items()),"existing stock data mutated")
    (out/"overlay-receipt.json").write_text(json.dumps({"files":artifacts,"baseline_sha256":p,"preview_ids":list(ROLES),
       "append_only":True,"save_files_accessed":0,"cold_mobile_launch":False,"gameplay_ready":False,
       "new_game_entry_wired":False},sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_ANDROID_APPEND_ONLY_SCOPE_OK maps=3 new_links=2 saves=0 mobile=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
