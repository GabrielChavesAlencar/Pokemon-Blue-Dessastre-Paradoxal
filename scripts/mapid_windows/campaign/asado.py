"""Merge the verified 8034 quest, sand table and cavern into Windows without changing exits."""
from copy import deepcopy
from pathlib import Path
import io
import json
import re
import struct
import zipfile
from PIL import Image, ImageDraw
from server.ruby_marshal import RubyData
from scripts.mapid_windows.celadon_windows import check, sha, loads, serialize, replace_comp
from scripts.mapid_windows.poco_kanto_west_stage import EVENT_CLASSES
from scripts.mapid_windows.audit_regional_candidate import table, walk
from scripts.mapid_windows.campaign.west import HERE, T, P, C, R, U, S, one, verify_paths

MAP = "Data/Map8034.rxdata"
HABITAT = "Data/MapIDHabitat.rb"
PALETTE = "Graphics/Tilesets/PaldeaApprovedGeometry8034.png"


def marker():
    # A physical flicker/mound indicates the Titan's approach, not a substitute species sprite.
    sheet=Image.new("RGBA",(96,96))
    for row in range(4):
        for wave in range(4):
            tile=Image.new("RGBA",(24,24))
            p=ImageDraw.Draw(tile)
            p.ellipse((1,15,22,21),fill="#806844")
            p.polygon([(2,17),(8,10),(14,12),(19,17)],fill="#b29259",outline="#665636")
            p.arc((6,2+wave,17,13+wave),80,250,fill="#e4cd8b",width=2)
            sheet.paste(tile,(wave*24,row*24))
    return sheet


def png(im):
    buf=io.BytesIO()
    im.save(buf,format="PNG")
    return buf.getvalue()


def reseal(read,files,extend):
    files[P]=extend(read(P).decode()).encode()
    files[C]=replace_comp(read(C),b"RegionStart.rb",extend)
    receipt=json.loads(read(U))
    check(all(sha(read(k))==digest for k,digest in receipt.items()),"Invalid previous seal")
    check(set(receipt)&set(files)=={T},"Unexpected protected file")
    receipt[T]=sha(files[T])
    files[U]=json.dumps(receipt,sort_keys=True,separators=(",",":")).encode()
    files[S]=replace_comp(read(S),b"Main",lambda t:one(t,sha(read(U)).encode().hex(),sha(files[U]).encode().hex()))


def build(work):
    root=work/"dot-windows-campaign-witness-20261215/candidate"
    before={k:r["after"] for k,r in json.loads((HERE/"west.json").read_bytes())["files"].items()
            if k in (T,P,C,R,U,S)}
    before.update({MAP:"2cf2ced0b9e1d95f29f63391c13135391b336c9804fd4f767d9dd67393eba8fa",
                   HABITAT:"4a45039b968e63581ab5fe173beb4f228c7944fc1103f83aac6046567b0caa20",
                   PALETTE:"311e4d675deedeb9e9467e445de4d30c0fbda785990d912b0e1acaf42370785b"})
    def read(k):
        raw=(root/k).read_bytes()
        check(k not in before or sha(raw)==before[k],"Wrong predecessor "+k)
        return raw
    raw=(work/"paldea/16924293505.zip").read_bytes()
    check(sha(raw)=="7222533f261bd770599e6de9adc109874aca8aae80c69c5a902e63e9c3f54387","Asado ZIP")
    z=zipfile.ZipFile(io.BytesIO(raw))
    plan=json.loads(z.read("Data/blue-paldea-habitat/Asado8034.json"))["maps"][0]
    check(plan["map_id"]==8034 and plan["map_sha256"]==sha(z.read(MAP)),"Habitat receipt")
    base=loads(read(MAP))
    merged=deepcopy(base)
    signed=loads(z.read(MAP))
    pre=loads(z.read("preimage/"+MAP))
    original=base.attrs
    a=signed.attrs
    check((original["@width"],original["@height"],original["@tileset_id"])==(82,50,265)
          and (a["@width"],a["@height"],a["@tileset_id"])==(116,50,49),"Wrong Asado owner")
    check(set(original["@events"])=={1,2} and set(a["@events"])==set(range(1,8)) and
          a["@events"]==pre.attrs["@events"],"Event ownership")
    check(all(a[k]==original[k] for k in original.keys()-{"@events","@width","@tileset_id","@data"}),"Changed audio or other settings")
    current=table(original["@data"])
    target=table(a["@data"])
    prior=table(pre.attrs["@data"])
    cells=set(map(tuple,plan["habitats"][0]["cells"]))
    reserved=set(map(tuple,plan["reserved"]))
    check(len(cells)==37 and not cells&reserved,"Reserved habitat position")
    check({(i%116,i//116) for i,(x,y) in enumerate(zip(prior,target)) if x!=y}==cells,"Habitat footprint")
    for i,(old,new) in enumerate(zip(prior,target)):
        if old!=new:
            check(i<116*50 and old==385 and new==386,"Habitat layer")
        x=i%116
        y=(i//116)%50
        layer=i//(116*50)
        if x<82:
            own=current[x+82*(y+50*layer)]
            check(own==new or (layer==0 and own==384 and new==385) or
                  (layer==0 and old==385 and new==386 and own in (384,385)),"Foreign tile collision")
    out=merged.attrs
    out["@width"]=116
    out["@data"]=a["@data"]
    for eid in range(3,8):
        out["@events"][eid]=deepcopy(a["@events"][eid])
    for eid in (1,2):
        old=out["@events"][eid].attrs
        new=a["@events"][eid].attrs
        check(all(old[k]==new[k] for k in ("@x","@y","@name")),"Road collision")
    check(not cells & {(v.attrs["@x"],v.attrs["@y"]) for v in out["@events"].values()},"Actor overlap")
    files={MAP:serialize(merged,EVENT_CLASSES)}
    check(loads(files[MAP])==merged,"Asado round trip")
    slots=loads(read(T))
    check(len(slots)==267,"Role count")
    local=slots[265].attrs
    oldslot=loads(z.read("preimage/"+T))[49].attrs
    newslot=loads(z.read(T))[49].attrs
    check(local["@tileset_name"]==b"PaldeaApprovedGeometry8034","Wrong terrain slot")
    for key,value in [("@passages",0),("@priorities",0),("@terrain_tags",241)]:
        check(local[key]==oldslot[key] and tuple(table(newslot[key]))==tuple(table(local[key]))+(value,),"Terrain suffix")
        local[key]=newslot[key]
    files[T]=serialize(slots)
    check([v for i,v in enumerate(loads(files[T])) if i!=265]==[v for i,v in enumerate(loads(read(T))) if i!=265],"Foreign palette")
    palette=Image.open(io.BytesIO(read(PALETTE))).convert("RGBA")
    check(palette.size==(256,32) and palette.getchannel("A").getbbox() is None,"Visible terrain palette")
    files[PALETTE]=png(palette)
    files["Graphics/Characters/PaldeaQAAsadoTraces.png"]=png(marker())
    raw=(work/"dot-titans-windows-20261216/a08-herba-acida-asado.png").read_bytes()
    check(sha(raw)=="a2e88bc784d9f227137172815777db8246ebb75c06ddfc699c74354a8e596805","Cavern art")
    cave=Image.open(io.BytesIO(raw)).convert("RGBA")
    check(cave.size==(896,704),"Cavern grid")
    boxes=[]
    for y in range(0,704,512):
        for x in range(0,896,512):
            b=(x,y,min(896,x+512),min(704,y+512))
            files[f"Graphics/Pictures/PaldeaApproved8034/{24+len(boxes):03}.png"]=png(cave.crop(b))
            boxes.append([2816+x,y,2816+b[2],b[3]])
    def extend(text):
        row,=re.findall(r"(?m)^8034=>(\[.*\])(?=,?$)",text)
        width,height,pages=json.loads(row)
        check((width,height,len(pages))==(82,50,24),"Previous Asado pages")
        return one(text,"8034=>"+row,"8034=>"+json.dumps([116,50,pages+boxes]))
    plan["map_sha256"]=sha(files[MAP])
    species=loads(read("Data/species.dat"))
    for edition,periods in plan["habitats"][0]["pools"].items():
        for period,rows in periods.items():
            check(all(k in species for _,k,_,_ in rows) and
                  ("STONJOURNER" in [k for _,k,_,_ in rows])==(edition=="scarlet"),"Species binding")
    start=read(HABITAT).decode()
    old,=re.findall(r"(?m)^MAPID_HABITATS = (.*)$",start)
    pools=json.loads(old.replace("=>",":"))
    check([x["map_id"] for x in pools["maps"]]==[8013,8014],"Habitat owners")
    pools["maps"].append(plan)
    files[HABITAT]=one(start,old,json.dumps(pools,ensure_ascii=False).replace(": ","=>")).encode()
    files["Data/MapIDAsado.rb"]=(HERE/"runtime/MapIDAsado.rb").read_bytes().replace(b"\r\n",b"\n")
    files[R]=read(R)+b'load "Data/MapIDAsado.rb"\n'
    reseal(read,files,extend)
    check({key for key in files if (root/key).exists()}==set(before),"Asset conflict")
    maps={mid:loads(read(f"Data/Map{mid}.rxdata")) for mid in (8003,8006,8018,8007)}
    maps[8034]=merged
    paths=verify_paths(maps,slots)
    for p,q in [((80,31),(50,30)),((50,30),(37,29)),((37,29),(34,28)),((101,20),(102,14))]:
        steps=walk({8034:out},slots,(8034,*p),(8034,*q),False)
        check(steps is not None,"Titan route")
        paths.append(steps)
    check(walk({8034:out},slots,(8034,34,28),(8034,101,20),False) is None,"Chamber bypass")
    # Every sand tile must also be reachable without passing through a visible actor.
    for p in cells:
        check(walk({8034:out},slots,(8034,80,31),(8034,*p),False) is not None,"Unreachable sand")
    return files,dict(files={key:dict(before=before.get(key),after=sha(raw)) for key,raw in sorted(files.items())},
                      paths=paths,habitat_cells=len(cells),mapid=8034,gameplay=False)
