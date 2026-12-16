"""Build the seven Way Home maps from signed local inputs. No external warp."""
from copy import deepcopy
import json
import re
from zipfile import ZipFile

from PIL import Image
from scripts.mapid_windows.celadon_windows import check as require, sha, loads, serialize
from scripts.mapid_windows.poco_kanto_west_stage import EVENT_CLASSES
from scripts.mapid_windows.campaign.west import HERE,I,T,P,R,S,U,C,one,floors
from scripts.mapid_windows.campaign.asado import png,reseal

ZERO=range(8050,8057)
PINS={
 16919072549:"18b9b8d68551952d6f0c53f601d7ea1e17cc95d4d6671c93d73b089b97db0d95",
 16916858981:"25b9f64f43522cc4e1ff65abddcf5b95278dfe15e7743b5df9ea0f72fc94da51",
 16919010402:"7b94ae7c20dada4d3a0b303a480b24ba5a8c0f98c2662903770bcf1b5f00fa5e",
 16916344374:"a466f5b9d2bea1db6ef42b50b0a2b3437d14fbd9ae4aecc19adf33d907b413ae",
}


def build(work):
    root=work/"dot-windows-campaign-witness-20261215/candidate"
    west=work/"dot-west-one-windows-20261216"
    town="Data/Map8002.rxdata"
    before={k:v["after"] for k,v in json.loads((HERE/"legends.json").read_bytes())["files"].items()
            if k in (I,T,P,C,R,S,U)}
    before[town]="0489e0ad9864e561d1ea1bd8a7e672b2394717addc741fea56eec35ef1a44714"
    def read(k):
        raw=(root/k).read_bytes()
        require(k not in before or sha(raw)==before[k],"Wrong predecessor "+k)
        return raw
    raw=(west/"registry.json").read_bytes()
    require(sha(raw)=="64e5f1340cf296e22557a878dda0a528305169d40448af22f2e578870735a75d","Registry")
    registry=json.loads(raw)["maps"]
    idx=loads(read(I))
    slots=loads(read(T))
    require(len(idx)==1032 and len(slots)==270 and not set(ZERO)&set(loads(read("Data/map_metadata.dat"))),
            "Occupied map metadata")
    files={}
    def archive(fid):
        path=work/f"paldea/{fid}.zip"
        require(sha(path.read_bytes())==PINS[fid],"Archive "+str(fid))
        return ZipFile(path)
    receipt,base,ending,actors=map(archive,PINS)
    rows=json.loads(receipt.read("paldea-area-zero/area-zero-terrain-receipt.json"))["maps"]
    for key in actors.namelist():
        if key.startswith("Graphics/") and key.endswith(".png"):
            files[key]=actors.read(key)
    titles=["Zero Gate","Area Zero"]+[f"Research Station {i}" for i in range(1,5)]+["Zero Lab"]
    owners=["zero_gate","area_zero_descent"]+[f"research_station_{i}" for i in range(1,5)]+["zero_lab"]
    lines=[]
    paths={}
    for mid,title,key in zip(ZERO,titles,owners):
        matches=[k for k,v in registry.items() if v["id"]==mid]
        require(matches==["paldea:sv:"+key] and registry[matches[0]]["owner"]=="paldea"
                and registry[matches[0]]["state"]=="reserved" and mid not in idx,"Wrong registry owner")
        row,=[r for r in rows if r["mapid"]==mid]
        width,height=row["grid"]
        canvas=Image.new("RGBA",(width*32,height*32))
        for sector in row["sectors"]:
            digest=sector["sha256"]
            path=work/"dot-zero-windows-20261216"/(digest+".png")
            require(sha(path.read_bytes())==digest,"Wrong artwork")
            pic=Image.open(path).convert("RGBA")
            require(pic.size==tuple(v*32 for v in sector["tiles"]),"Dimensions")
            canvas.paste(pic,tuple(v*32 for v in sector["offset"]))
        boxes=[]
        for y in range(0,canvas.height,512):
            for x in range(0,canvas.width,512):
                box=(x,y,min(x+512,canvas.width),min(y+512,canvas.height))
                tile=canvas.crop(box)
                if tile.getchannel("A").getbbox():
                    files[f"Graphics/Pictures/PaldeaApproved{mid}/{len(boxes):03}.png"]=png(tile)
                    boxes.append(box)
        role=deepcopy(slots[266])
        name=f"PaldeaApprovedGeometry{mid}"
        slot=len(slots)
        require(not any(s and s.attrs["@tileset_name"]==name.encode() for s in slots),"Existing role")
        role.attrs.update({"@name":name.encode(),"@tileset_name":name.encode(),"@id":slot})
        slots.append(role)
        files[f"Graphics/Tilesets/{name}.png"]=png(Image.new("RGBA",(256,32)))
        idx[mid]=deepcopy(idx[8018])
        idx[mid].attrs.update({"@name":(title+" [QA]").encode(),"@order":max(v.attrs["@order"] for v in idx.values())+1})
        lines.append(f"{mid}=>"+json.dumps([width,height,boxes])+",")
        data=f"Data/Map{mid}.rxdata"
        obj=loads((ending if mid==8056 else base).read(data))
        a=obj.attrs
        require([a["@width"],a["@height"]]==row["grid"] and not a["@encounter_list"]
                and not a["@autoplay_bgm"],"Unsupported map "+str(mid))
        a["@tileset_id"]=slot
        paths[str(mid)]=[len(floors(obj)),len(a["@events"])]
        files[data]=serialize(obj,EVENT_CLASSES)
    local=loads(read(town))
    events=local.attrs["@events"]
    require(18 not in events and (49,69) in floors(local),"Arrival conflict")
    actor=loads(ending.read(town)).attrs["@events"][18]
    actor.attrs["@pages"][0].attrs["@condition"].attrs["@self_switch_valid"]=True
    events[18]=actor
    files[town]=serialize(local,EVENT_CLASSES)
    files[T]=serialize(slots)
    files[I]=serialize(idx)
    def extend(t):
        pattern=r"(module BlueWindowsPaldeaPrologue\n  IDS = )(\[[0-9, ]+\])(\.freeze)"
        row,=re.findall(pattern,t)
        old=json.loads(row[1])
        require(old==sorted(i for i in idx if 8000<=i<9000 and i not in ZERO),"Previous ownership")
        t=one(t,"".join(row),row[0]+json.dumps(sorted(old+list(ZERO)))+row[2])
        return one(t,"BLUE_PALDEA_RASTER_PLAN={","BLUE_PALDEA_RASTER_PLAN={\n"+"\n".join(lines)+"\n")
    files[R]=(one(one(read(R).decode(),before[I],sha(files[I])),"(expansion ? 1032 : 1015)","(expansion ? 1039 : 1015)")+
              'load "Data/MapIDZero.rb"\n').encode()
    files["Data/MapIDZero.rb"]=(HERE/"runtime/MapIDZero.rb").read_text(encoding="utf8").encode()
    reseal(read,files,extend)
    require({key for key in files if (root/key).exists()}==set(before),"Asset conflict")
    return files,dict(files={key:dict(before=before.get(key),after=sha(raw)) for key,raw in sorted(files.items())},
                      paths=paths,external_links_missing=[8050],gameplay=False)
