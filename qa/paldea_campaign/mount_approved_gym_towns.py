"""Mount two early gym towns and three approved receptions, without opening doors."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess

from PIL import Image
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT,table,pack,loads,serialize,RubyData,RubyObject
from mount_approved_player_home import connected
from mount_approved_treasure_south import pages
from stage_approved_cove_descent import samples
from stage_approved_opening_art import child,require

GYMS=[
    (8003,"cortondo","Cortondo","04-cortondo",None,"09-paldea-09-recepcao-cortondo"),
    (8004,"artazon","Artazon","06-artazon",
     ((26,33,43,61),{(198,174,132),(210,187,153),(130,127,99),(226,214,178)},26,(30,60),(30,49),58),
     "10-paldea-10-recepcao-artazon"),
    (8005,"levincia","Levincia","10-levincia",
     ((25,38,68,92),{(200,212,194),(117,136,132),(206,220,206),(225,232,230)},26,(28,91),(34,72),119),
     "11-paldea-11-recepcao-levincia"),
]
UPPER_GYMS=[
    (8006,"cascarrafa","Cascarrafa","07-cascarrafa",
     ((2,15,38,40),{(199,214,209),(225,232,230)},27,(4,39),(15,39),42),
     "12-paldea-12-recepcao-cascarrafa"),
    (8009,"medali","Medali","09-medali",
     ((24,32,44,56),{(201,173,129),(226,214,178)},26,(27,55),(29,46),33),
     "13-paldea-13-recepcao-medali"),
    (8011,"montenevera","Montenevera","12-montenevera",
     ((7,20,3,18),{(184,202,217),(225,232,230)},26,(10,6),(15,16),40),
     "14-paldea-14-recepcao-montenevera"),
    (8010,"alfornada","Alfornada","05-alfornada",
     ((2,20,25,27),{(203,158,118)},27,(4,26),(18,26),38),
     "15-paldea-15-recepcao-alfornada"),
]
RECEPTION=((11,24,15,17),{(171,177,169),(159,164,157),(172,173,162),(166,173,167),(168,170,158),
                         (142,153,144),(170,179,166),(128,138,134),(207,213,198),(104,116,118)},30,(15,17),(20,15),42)

def crop(archive,index,rel):
    matches=[(row,p) for row in index for p in row["files"] if p["file"]==rel]
    (r,p),=matches
    f=child(archive,rel)
    require(r["status"]=="aprovado-visual" and not r["integrated"] and r["mapid"] is None and
            sha256(f.read_bytes()).hexdigest()==p["sha256"],"Approved source changed: "+rel)
    with Image.open(f) as img: data=img.convert("RGBA")
    require(data.size==tuple(n*32 for n in p["tiles"]),"Art isn't at native grid")
    return data,p

def reviewed(im,bounds):
    (l,r,t,b),palette,floor,anchor,target,count=bounds
    im=im.convert("RGB")
    options={(x,y) for y in range(t,b+1) for x in range(l,r+1)
             if sum(v in palette for v in samples(im,(x,y)))>=floor}
    require(anchor in options,"Candidate entrance is obstructed")
    chosen=connected(options,anchor)
    require(len(chosen)==count and target in chosen and
            all(0<x<im.width//32-1 and 0<y<im.height//32-1 for x,y in chosen),
            "A corridor has shifted or exits an unproven boundary")
    return chosen

def stage(base,archive,out,wave="first"):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    h= json.loads(child(base,"treasure-hunt-receipt.json").read_bytes())
    require(h["opening_invitations_mounted"] and not h["provincial_gates_open"],"Expected sealed post-academy candidate")
    if wave=="upper":
        prior=json.loads(child(base,"gym-terrain-receipt.json").read_bytes())
        require(prior["new_approved_arts_mounted"]==5 and prior["newly_used_reserved_ids"]==[8004,8005]
                and not prior["campaign_installed"],"First gym cohort must stay intact")
    group=GYMS[:1] if wave=="cortondo" else (GYMS if wave=="first" else UPPER_GYMS)
    added_ids={row[0] for row in group if row[4] is not None}
    count=len(group)+len(added_ids)
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    ip,tp="Data/MapInfos.rxdata","Data/Tilesets.rxdata"
    i0,t0=map(lambda n: loads(child(base,n).read_bytes()),(ip,tp))
    infos,tiles=deepcopy(i0),deepcopy(t0)
    code=child(base,"raster.rb").read_text(encoding="utf-8")
    header,sep,body=code.partition("}.freeze\n")
    require(sep and header.startswith("BLUE_PALDEA_RASTER_PLAN={"),"Wrong approved raster table")
    shutil.copytree(base,out)
    records=[]
    allowed={ip,tp}
    for mid,ident,name,city,spec,room in group:
        k=f"paldea:sv:{ident}"
        require([n for n,v in owners.items() if v["id"]==mid]==[k] and owners[k]["owner"]=="paldea",
                "MapID ownership changed: "+name)
        bitmap,cmeta=crop(archive,idx,f"exteriores/{city}/mapa.png")
        inside,rmeta=crop(archive,idx,f"interiores/{room}/mapa.png")
        cw,ch=cmeta["tiles"]
        rw,rh=rmeta["tiles"]
        require((rw,rh)==(34,20),"Reception template grid changed")
        rel=f"Data/Map{mid}.rxdata"
        allowed.add(rel)
        palette=f"PaldeaApprovedGeometry{mid}"
        if spec is None:
            m,(aw,ah),old=read_cells(child(base,rel).read_bytes())
            require((aw,ah)==(cw,ch) and mid in infos and not m.attrs["@events"] and not m.attrs["@encounter_list"],
                    "Cortondo no longer in expected sealed state")
        else:
            require(mid not in infos and not (base/rel).exists(),"Existing reserved city collided")
            t=deepcopy(tiles[1])
            slot=len(tiles)
            t.attrs.update({"@id":slot,"@name":palette.encode(),"@tileset_name":palette.encode(),
                            "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b"",
                            "@passages":table([15]*385+[0]),"@priorities":table([0]*386),
                            "@terrain_tags":table([0]*386)})
            tiles.append(t)
            floor=reviewed(bitmap,spec)
            a=[385 if (x,y) in floor else 384 for y in range(ch) for x in range(cw)]
            native=pack({"width":cw,"height":ch},slot,[a,[0]*(ch*cw),[0]*(ch*cw)])
            m,_,old=read_cells(native)
            infos[mid]=RubyObject("RPG::MapInfo",{"@name":(name+" [QA]").encode(),
                "@order":max(v.attrs["@order"] for v in infos.values())+1,"@parent_id":0,
                "@expanded":False,"@scroll_x":0,"@scroll_y":0})
            Image.new("RGBA",(256,32)).save(out/"Graphics/Tilesets"/(palette+".png"))
        ox,oy=cw+6,2
        w,h=ox+rw+1,max(ch,oy+rh+1)
        composite=Image.new("RGBA",(w*32,h*32))
        composite.paste(bitmap,(0,0))
        composite.paste(inside,(ox*32,oy*32))
        require(composite.crop((0,0,cw*32,ch*32)).tobytes()==bitmap.tobytes() and
                composite.crop((ox*32,oy*32,(ox+rw)*32,(oy+rh)*32)).tobytes()==inside.tobytes(),
                "Compositing changed approved pixels")
        planes=[384]*(w*h)+[0]*(2*w*h)
        for z in range(3):
            for y in range(ch):
                planes[(z*h+y)*w:(z*h+y)*w+cw]=old[(z*ch+y)*cw:(z*ch+y)*cw+cw]
        ext={(i%cw,i//cw) for i,value in enumerate(old[:cw*ch]) if value==385}
        require(not any(x in (0,cw-1) or y in (0,ch-1) for x,y in ext),"Exterior unexpectedly opens the edge")
        dry=reviewed(inside,RECEPTION)
        added={(x+ox,y+oy) for x,y in dry}
        arrive=(ox+RECEPTION[3][0],oy+RECEPTION[3][1])
        for x,y in added: planes[x+y*w]=385
        require(connected(ext|added,arrive)==added,"Reception crosses into another sector")
        m.attrs["@width"],m.attrs["@height"]=w,h
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(planes))+
                                  struct.pack(f"<{len(planes)}H",*planes))
        compiled=serialize(m)
        after,_,actual=read_cells(compiled)
        require(m==after and actual==planes and not after.attrs["@events"],"Compiled map did not stay sealed")
        (out/rel).write_bytes(compiled)
        target=out/"Graphics/Pictures"/f"PaldeaApproved{mid}"
        if spec is None:
            require(target.is_dir(),"Earlier raster missing")
            shutil.rmtree(target)
        boxes=pages(composite,target)
        row=f"{mid}=>"+json.dumps([w,h,boxes])
        if spec is None:
            header,changed=re.subn(rf"(?m)^{mid}=>\[[^\n]*\](?=,?\n|$)",row,header)
            require(changed==1,"Existing city renderer duplicated")
        else:
            require(f"{mid}=>" not in header,"New city already bound")
            header+=",\n"+row
        records.append({"mapid":mid,"grid":[w,h],"exterior_cells":len(ext),"reception_cells":len(added),
                        "reception_front":arrive,"city_sha256":cmeta["sha256"],"interior_sha256":rmeta["sha256"],
                        "exterior_new":spec is not None,"linked":False})
    bs_i,bs_t=serialize(infos),serialize(tiles)
    require(loads(bs_i)==infos and loads(bs_t)==tiles and set(infos)-set(i0)==added_ids
            and all(infos[k]==v for k,v in i0.items()) and tiles[:len(t0)]==t0,
            "Unrelated MapInfo or Tileset changed")
    (out/ip).write_bytes(bs_i)
    (out/tp).write_bytes(bs_t)
    (out/"raster.rb").write_text(header+sep+body,encoding="utf-8")
    subprocess.run(["ruby","-c",str(out/"raster.rb")],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes()
                for f in (base/"Data").iterdir() if "Data/"+f.name not in allowed),"Base data drift")
    receipt="gym-terrain-receipt.json" if wave in ("first","cortondo") else "gym-upper-terrain-receipt.json"
    (out/receipt).write_text(json.dumps({
        "maps":records,"new_approved_arts_mounted":count,"newly_used_reserved_ids":sorted(added_ids),
        "portals":0,"gym_events":0,"engine_tested":False,"campaign_installed":False
    },indent=2)+"\n",encoding="utf-8")
    print({"first":"PALDEA_APPROVED_FIRST_GYMS_STATIC_OK","upper":"PALDEA_APPROVED_UPPER_GYMS_STATIC_OK",
           "cortondo":"PALDEA_APPROVED_CORTONDO_RECEPTION_STATIC_OK"}[wave],
          count,"new_art_sections","exits_sealed")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","out"): p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--wave",choices=("first","upper","cortondo"),default="first")
    a=p.parse_args()
    stage(a.base,a.archive,a.out,a.wave)
