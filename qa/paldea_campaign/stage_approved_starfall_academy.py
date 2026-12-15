"""Mount only the true Starfall Academy finale on exact signed native geometry."""
from __future__ import annotations

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import argparse
import json
import re

from PIL import Image
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from build_johto_events import EVENT_CLASSES, event_page, ruby
from stage_approved_opening_art import require

VIOLET = "58c708df549cac75b13603e25b14fb090158cf0425d7c52fdffe59abe0ea373e"
SCARLET = "d1b654fabe1361dc171e60e6fd697cb06e33211ce30f327937f5b8cfd4697327"
INPUT = {
    8002: "ea732969da95e46b94f95af74c640caf4e1a3f90b5060aae6bd850570fa2baac",
    8031: "015ad02b07dd034a96ba55af0dcabad6bfe8119352c1626fc1cdd7e7326a3c2c",
}
ARTISTS = {
    "PaldeaQAClavell":"82879ece35c50182a4e43f2cec5f4d119a242b839ec427150ec7eca0c3dd90b4",
    "PaldeaQAPenny":"86883ad9fa365ef076450c5ee4746ed3e24043a3ac5b24ff41f6bbc30150414b",
}
CITY_PAVING={(182,195,193,255),(132,154,158,255),(230,235,227,255)}
YARD_PAVING={(200,178,142,255)}
OFFICE_PAVING={(157,175,176,255),(186,201,198,255),(126,151,154,255),(214,224,213,255)}
EVENTS = [
  ("clavell",8002,(47,26),(48,26),(49,25),6,"PaldeaQAClavell", CITY_PAVING, CITY_PAVING),
  ("penny",8002,(57,25),(57,26),(59,27),2,"PaldeaQAPenny", YARD_PAVING, YARD_PAVING),
  ("office",8031,(17,37),(17,38),(16,42),2,"PaldeaQAClavell", OFFICE_PAVING, OFFICE_PAVING),
  ("thanks",8002,(47,40),(48,40),(49,25),6,"PaldeaQAPenny", CITY_PAVING, CITY_PAVING),
]

def hash_of(blob):
    return sha256(blob).hexdigest()

def stage(archive,out):
    require(archive.is_file() and archive.stat().st_size<4_000_000 and
            hash_of(archive.read_bytes()) in {VIOLET,SCARLET},"Unrecognized Starfall QA source bundle")
    require(not out.exists(),"Expected standalone output")
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for mid, owner in ((8002,"paldea:sv:mesagoza"),(8031,"paldea:sv:academy")):
        require([k for k,o in owners.items() if o["id"]==mid]==[owner] and
                owners[owner]["owner"]=="paldea","MapID ownership drift")
    data={}
    bindings=[]
    proof=[]
    with ZipFile(archive) as z:
        manifest=json.loads(z.read("manifest.json"))["files"]
        def locked(name):
            raw=z.read(name)
            require(manifest[name]==hash_of(raw),"Unverified source member: "+name)
            return raw
        ras=locked("raster.rb").decode("utf8")
        maps={}
        for mid, digest in INPUT.items():
            path=f"Data/Map{mid}.rxdata"
            source=locked(path)
            require(hash_of(source)==digest,"Underlying event IDs/positions changed")
            m,(w,h),cells=read_cells(source)
            old=dict(m.attrs["@events"])
            floor={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
            require(all(v==0 for v in cells[w*h:]),"Unexpected upper map layers")
            row,=re.findall(rf"(?m)^{mid}=>(\[.*\])(?=,?$)",ras)
            uw,uh,boxes=json.loads(row)
            require((uw,uh)==(w,h),"Approved raster dimensions changed")
            im=Image.new("RGBA",(w*32,h*32))
            for i,(x,y,x2,y2) in enumerate(boxes):
                with Image.open(BytesIO(locked(f"Graphics/Pictures/PaldeaApproved{mid}/{i:03}.png"))) as pic:
                    require(pic.size==(x2-x,y2-y),"Approved raster chunk changed shape")
                    im.paste(pic,(x,y))
            maps[mid]=(path,m,w,h,cells,old,floor,im,source)
        for role,mid,(x,y),approach,entry,direction,sprite,actor_palette,walk_palette in EVENTS:
            path,m,w,h,cells,old,floor,im,source=maps[mid]
            sprite_path=f"Graphics/Characters/{sprite}.png"
            require(hash_of(locked(sprite_path))==ARTISTS[sprite],"Prior approved NPC identity changed")
            current=m.attrs["@events"]
            occupied={(e.attrs["@x"],e.attrs["@y"]) for e in current.values()}
            require((x,y) not in occupied and approach not in occupied and approach in connected(floor-occupied,entry),
                    "Missing free signed physical route to "+role)
            require((x,y) not in floor and abs(x-approach[0])+abs(y-approach[1])==1 and
                    cells[x+y*w]==384 and cells[approach[0]+approach[1]*w]==385,
                    "Actor would narrow the previously signed route")
            for cell,palette in (((x,y),actor_palette),(approach,walk_palette)):
                px,py=cell
                samples=im.crop((32*px,32*py,32*(px+1),32*(py+1))).getdata()
                require(sum(c in palette for c in samples)>=850,"Finale scene is not on appropriate approved artwork")
            actor_name=f"Paldea: Starfall {role} [QA]"
            event_id=max(current,default=0)+1
            page=event_page(script=f"PaldeaStarfall.on_event(@event_id, get_character(0), :{role})",sprite=sprite)
            page.attrs["@graphic"].attrs["@direction"]=direction
            require(page.attrs["@trigger"]==0,"Starfall encounter must be manually initiated")
            current[event_id]=ruby("RPG::Event",id=event_id,name=actor_name.encode(),x=x,y=y,pages=[page])
            bindings.append(f"[:{role},nil,{mid},{event_id},[{x},{y}],{json.dumps(actor_name)}]")
            proof.append({"event_id":event_id,"role":role,"map_id":mid,"actor":[x,y],"approach":approach,"entry":entry})
        for mid,(path,m,w,h,cells,old,_,_,source) in maps.items():
            final=serialize(m,EVENT_CLASSES)
            got,shape,checked=read_cells(final)
            prior=read_cells(source)[0].attrs
            require(got==m and shape==(w,h) and cells==checked and
                    {k:v for k,v in prior.items() if k!="@events"}=={k:v for k,v in got.attrs.items() if k!="@events"} and
                    all(m.attrs["@events"][k]==v for k,v in old.items()),"Unrelated original native records changed")
            data[path]=final
    here=Path(__file__).parent
    pieces=["paldea_area_zero_story_gate.rb","paldea_starfall_battles.rb","paldea_starfall.rb"]
    runtime="\n".join((here/rel).read_text(encoding="utf8") for rel in pieces)
    runtime+="\nPaldeaStarfall.bind!([\n"+",\n".join(bindings)+"\n])\n"
    data["starfall-academy-runtime.rb"]=runtime.encode()
    report={"qa_only":True,"gameplay_tested":False,"ending_earned":False,
            "star_bases_mounted":0,"events":proof,"source_map_hashes":INPUT,
            "required_scene_sprites":ARTISTS,
            "files":{rel:hash_of(blob) for rel,blob in sorted(data.items())}}
    data["starfall-academy-stage.json"]=(json.dumps(report,indent=2)+"\n").encode()
    for rel,blob in data.items():
        tgt=out/rel
        tgt.parent.mkdir(parents=True,exist_ok=True)
        tgt.write_bytes(blob)
    print("PALDEA_STARFALL_ACADEMY_SIGNED_STAGE_OK",len(proof),len(INPUT))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    p.add_argument("out",type=Path)
    args=p.parse_args()
    stage(args.archive,args.out)
