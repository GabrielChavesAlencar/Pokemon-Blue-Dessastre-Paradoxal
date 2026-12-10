"""Export exact approved routes and reciprocal repairs for Windows intake. Never install."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

from qa.mapid_lab.kalos_r04_approved import stage as r04
from qa.mapid_lab.kalos_r05_approved import stage as r05
from qa.mapid_lab.kalos_r06_approved import stage as r06
from scripts.regions.stage import serialize
from server.ruby_marshal import loads

def need(value, why):
    if not value:
        raise ValueError(why)

def read(p):
    return loads(p.read_bytes())

def warp(obj, dest):
    rows=[]
    for eid,ev in obj.attrs["@events"].items():
        for i,page in enumerate(ev.attrs["@pages"]):
            for j,cmd in enumerate(page.attrs["@list"]):
                if cmd.attrs["@code"]==201 and cmd.attrs["@parameters"][1]==dest:
                    rows.append((eid,i,j,ev,page,cmd))
    need(len(rows)==1,"missing or ambiguous directed transfer: "+str(dest))
    return rows[0]

def movement(obj,dest):
    e,i,j,ev,p,c=warp(obj,dest)
    return [e,i,j,ev.attrs["@x"],ev.attrs["@y"],*c.attrs["@parameters"]]

def edit(base,from_fixture,mid,dest,old,new,guard=None):
    left=warp(base[mid],dest); right=warp(from_fixture[mid],dest)
    e,i,j,old_ev,old_page,old_cmd=left
    need((e,i,j)==right[:3],"shared portal ID or page changed")
    projected=deepcopy(right[3])
    # Stage names differ between the two original QA builders, never game actors.
    if projected.attrs["@name"]!=old_ev.attrs["@name"]:
        need({projected.attrs["@name"],old_ev.attrs["@name"]}==
             {b"Kalos route passage",b"Camphrier source passage"},"different event identity")
        projected.attrs["@name"]=old_ev.attrs["@name"]
    params=projected.attrs["@pages"][i].attrs["@list"][j].attrs["@parameters"]
    old_params=old_cmd.attrs["@parameters"]
    need(old_params[2:4]==list(old) and params[2:4]==list(new),"claimed arrival mismatch")
    params[2:4]=list(old)
    need(projected==old_ev,"source event differs outside arrival")
    if guard:
        need(old_page.attrs["@list"][0].attrs["@parameters"]==[12,guard],"original gate missing")
    old_params[2:4]=list(new)

def stage():
    tmp=Path(sys.argv[1]).resolve(strict=True)
    stock=(tmp/"stock").resolve(strict=True)
    source=Path("kalos-provenance").resolve(strict=True)
    frlg=Path(".blue-work/frlg-source/Essentials FRLG").resolve(strict=True)
    outputs=[]
    for i,fn in ((4,r04),(5,r05),(6,r06)):
        place=tmp/f"mapid-kalos-r0{i}-approved-joint"
        place.mkdir()
        out=place/"report"
        fn(stock,source,frlg,out)
        outputs.append(out)
    import kalos_opening_bundle as b
    records=[]
    for out in outputs:
        maps={int(p.stem[3:]):read(p) for p in out.glob("Map*.rxdata")}
        pal=read(out/"Tilesets.rxdata")
        records.append((maps,pal))
    (four,p4),(five,p5),(six,p6)=records
    need(len(four)==14 and len(five)==len(six)==20 and set(five)==set(six) and set(four)<=set(six),
         "candidate phases have incompatible index")
    need(all(five[i]==six[i] for i in set(six)-{5022,5099,5106,5110,5111,5112}),
         "unrelated Camphrier maps differ")
    need(movement(four[5099],5109)==movement(six[5099],5109),"different R04 boundary in Lumiose")
    unchanged_lum=deepcopy(warp(six[5099],5109)[3])
    out=deepcopy(six)
    edit(out,four,5008,5109,(15,31),(15,54),b"BlueKalosPostViola.r04_open?")
    edit(out,five,5099,5110,(33,15),(63,13),b"BlueKalosCamphrier.r05_open?")
    edit(out,five,5022,5110,(1,14),(1,37))
    need(warp(out[5099],5109)[3]==unchanged_lum and
         warp(out[5099],5109)[0]!=warp(out[5099],5110)[0],"the two Lumiose entries collide")
    need(movement(out[5106],5111)[-4:-2]==[38,1] and movement(out[5112],5111)[-4:-2]==[38,66],
         "R06 arrivals missing")
    need(warp(out[5112],5111)[4].attrs["@list"][0].attrs["@parameters"]==
         [12,b"BlueKalosCamphrier.r06_open?"],"Shabboneau gate missing")
    lead=list(p6[:-1])
    need(p4[:-1]==p5[:-1]==lead,"stock palette arithmetic differs")
    graphics=set()
    for mid,table,maps,root in ((5109,p4,four,outputs[0]),(5110,p5,five,outputs[1]),(5111,p6,six,outputs[2])):
        obj=deepcopy(maps[mid]); oldslot=obj.attrs["@tileset_id"]; palette=deepcopy(table[oldslot])
        graphic=palette.attrs["@tileset_name"].decode("ascii")
        need(graphic not in graphics and (root/(graphic+".png")).is_file(),"missing or colliding palette")
        graphics.add(graphic)
        palette.attrs["@id"]=len(lead); obj.attrs["@tileset_id"]=len(lead)
        lead.append(palette); out[mid]=obj
    need(lead[:-3]==p6[:-1] and set(out)==set(six),"surrounding palette/index changed")
    need(all(out[i]==six[i] for i in set(out)-{5008,5022,5099,5109,5110,5111}),"unrelated map touched")
    for i,obj in out.items():
        need(loads(serialize(obj,b.EVENT_CLASSES))==obj,"map cannot round-trip: "+str(i))
    need(loads(serialize(lead))==lead,"palette cannot round-trip")

    # Store only under the disposable test root. A staged file is not installer readiness.
    dest=tmp/"windows-kalos-r04-r06-staged"
    dest.mkdir()
    additions={5109,5110,5111}
    receivers={5008,5022,5099}
    expected=additions|receivers
    (dest/"Data").mkdir()
    (dest/"Graphics"/"Tilesets").mkdir(parents=True)
    staged={}
    def persist(rel,value):
        target=dest/rel
        with target.open("xb") as stream:
            stream.write(value)
        readback=target.read_bytes()
        need(readback==value,"staging changed bytes: "+rel)
        staged[rel]=sha256(readback).hexdigest()
        return readback
    for mid in sorted(expected):
        binary=persist(f"Data/Map{mid:03}.rxdata",serialize(out[mid],b.EVENT_CLASSES))
        need(loads(binary)==out[mid],"staged map no longer round-trips")
    # Palettes must preserve the original prefix and refer to the exact approved atlases.
    binary=persist("Data/Tilesets.rxdata",serialize(lead))
    finalpal=loads(binary)
    need(finalpal[:-3]==p6[:-1],"palette prefix changed")
    for mid,root in zip(sorted(additions),outputs):
        slot=loads((dest/f"Data/Map{mid:03}.rxdata").read_bytes()).attrs["@tileset_id"]
        entry=finalpal[slot]
        graphic=entry.attrs["@tileset_name"].decode("ascii")
        need(entry.attrs["@id"]==slot and graphic in graphics,"map points outside its staged palette")
        image=persist("Graphics/Tilesets/"+graphic+".png",(root/(graphic+".png")).read_bytes())
        from io import BytesIO
        from PIL import Image
        with Image.open(BytesIO(image)) as img:
            need(img.format=="PNG" and img.width==256 and img.height%32==0,"invalid tileset atlas")
            img.verify()
    need(len(staged)==10 and not (dest/"Data"/"MapInfos.rxdata").exists(),"unexpected staged file set")
    print("MAPID_WINDOWS_KALOS_R04_R06_STAGED_INPUTS_OK "+json.dumps({
        "route_maps":sorted(additions),"receiver_maps":sorted(receivers),
        "sha256_by_file":staged,"palette_original_prefix_preserved":True,
        "main_installer_written":False,"compiled":False,"published":False},sort_keys=True))

    print("KALOS_R04_R06_DETACHED_JOIN_OK "+json.dumps({
        "routes":[5109,5110,5111],"maps":20,"lumiose_events":[warp(out[5099],5109)[0],warp(out[5099],5110)[0]],
        "distinct_appended_tilesets":3,"reciprocal_pairs":6,"world_mounted":False,
        "precompile_991":False,"native":False,"published":False},sort_keys=True))

if __name__=="__main__":
    stage()
