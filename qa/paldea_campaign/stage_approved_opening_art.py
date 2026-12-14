"""Verify approved archive and build exact, bounded raster pages for the opening."""
import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image

# Two approved home drawings, one registry owner. Never allocate a floor ID here.
OPENING=(
    ("interiores/01-cabo-poco-quarto-2f/mapa.png","player_home",8027,"upper"),
    ("interiores/02-cabo-poco-terreo/mapa.png","player_home",8027,"ground"),
    ("exteriores/01-cabo-poco/mapa.png","cabo_poco",8000,"main"),
    ("exteriores/32-poco-path/mapa.png","poco_path",8028,"main"),
    ("exteriores/02-losplatos/mapa.png","los_platos",8001,"main"),
    ("exteriores/03-mesagoza/mapa.png","mesagoza",8002,"main"),
    ("interiores/03-academia-saguao-biblioteca/mapa.png","academy",8031,"foyer"),
)

def require(ok,reason):
    if not ok:
        raise ValueError(reason)

def child(root,rel):
    path=Path(rel)
    require(not path.is_absolute() and ".." not in path.parts,"Unsafe archive path")
    f=root/path
    require(f.is_file() and f.resolve()==f and f.stat().st_size<=32_000_000,"Invalid archive input: "+rel)
    return f

def main(archive,registry,out):
    archive=archive.resolve(strict=True)
    idx=json.loads(child(archive,"index.json").read_bytes())
    reg=json.loads(registry.read_bytes())["maps"]
    maps=idx["maps"]
    require(idx["approval_scope"]=="visual-only" and idx["integrated"] is False and len(maps)==164,
            "Expected the pinned visual inventory")
    groups=Counter(m["category"] for m in maps)
    require(groups=={"exteriores":62,"interiores":32,"cavernas":70},"Archive counts changed")
    files={}
    inferred=0
    for m in maps:
        require(m["status"]=="aprovado-visual" and m["mapid"] is None and m["integrated"] is False,
                "An archived drawing changed status")
        child(archive,m["docs"])
        inferred+=int(bool(m["inferred_evidence"]))
        for f in m["files"]:
            rel=f["file"]
            require(rel not in files and rel.endswith(".png"),"Duplicate or non-PNG archive record")
            raw=child(archive,rel).read_bytes()
            require(sha256(raw).hexdigest()==f["sha256"],"Wrong approved art hash: "+rel)
            with Image.open(BytesIO(raw)) as png:
                require(png.format=="PNG" and list(png.size)==f["pixels"],"PNG dimensions or format changed: "+rel)
                png.verify()
            files[rel]=f
    require(len(files)==195 and len({f["sha256"] for f in files.values()})==181,
            "Pinned image inventory changed")
    require(1<=len(OPENING)<=10,"Unexpected pilot scope")
    out.mkdir()
    pilot=[]
    for rel,owner,mid,sector in OPENING:
        key="paldea:sv:"+owner
        require([k for k,v in reg.items() if v["id"]==mid]==[key] and reg[key]["owner"]=="paldea"
                and reg[key]["state"]=="reserved","Unowned or duplicate pilot MapID")
        f=files[rel]
        with Image.open(child(archive,rel)) as im:
            atlas=im.convert("RGBA")
        w,h=atlas.size
        require(not(w%32 or h%32) and f["tiles"]==[w//32,h//32],"Opening grid requires manual review")
        pages=[]
        dest=out/"raster"/f"{mid}-{sector}"
        dest.mkdir(parents=True)
        replay=Image.new("RGBA",atlas.size)
        for y in range(0,h,512):
            for x in range(0,w,512):
                bounds=(x,y,min(x+512,w),min(y+512,h))
                fname=f"{len(pages):03d}.png"
                p=dest/fname
                atlas.crop(bounds).save(p)
                with Image.open(p) as decoded:
                    replay.paste(decoded,(x,y))
                pages.append({"file":fname,"bounds":bounds,"sha256":sha256(p.read_bytes()).hexdigest()})
        require(replay.tobytes()==atlas.tobytes(),"RGBA has changed")
        pilot.append({"owner":key,"mapid_reference":mid,"sector":sector,"source":rel,
                      "source_sha256":f["sha256"],"grid":f["tiles"],"pages":pages})
    receipt={"archive_entries":len(maps),"verified_pngs":len(files),"groups":dict(groups),
             "with_inferred_evidence":inferred,"opening_assets":pilot,"new_mapids":0,
             "playable_maps_mounted":0,"game_engine_run":False,"campaign_published":False}
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    print("PALDEA_ARCHIVE_AND_OPENING_RGBA_PAGES_OK",len(maps),len(files),len(pilot))

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    for name in ("archive","registry","out"):
        a.add_argument("--"+name,required=True,type=Path)
    v=a.parse_args()
    main(v.archive,v.registry,v.out)
