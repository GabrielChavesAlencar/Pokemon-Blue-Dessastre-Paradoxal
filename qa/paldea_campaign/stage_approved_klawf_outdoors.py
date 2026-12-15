"""Mount Klawf's two authored outdoor battle events; leave its chamber inaccessible."""
import argparse
from hashlib import sha1
import json
from pathlib import Path
import shutil
import subprocess

from PIL import Image, ImageDraw
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES,event_page
from mount_approved_cabo_poco_path import ROOT
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from stage_approved_cove_descent import actor
from stage_approved_opening_art import child,require

MAP=8014
ACTORS=[
 ("cliff",(33,15),(33,14),"Klawf at the southern cliffs"),
 ("chase",(41,17),(42,17),"Klawf and Arven at the den"),
]
DONOR_BLOB="dcd134f2622de87ecbd44ce4bb838afcc2db5b4f"

def arven_partner_back(out):
    # The doubles scene looks up a separate back sheet for the partner type.
    # Retain existing front/overworld art; use an original stand-in only for QA.
    target=out/"Graphics/Trainers/PALDEA_QA_ARVEN_back.png"
    require(not target.exists(),"Arven back-sprite alias collides with existing art")
    sheet=Image.new("RGBA",(480,96))
    for frame in range(5):
        cell=Image.new("RGBA",(96,96))
        d=ImageDraw.Draw(cell)
        d.rounded_rectangle((23,37,66,88),8,fill="#627e45",outline="#3a4937",width=3)
        d.rectangle((28,70,39,93),fill="#494453")
        d.rectangle((48,70,59,93),fill="#494453")
        d.ellipse((30,12,61,47),fill="#c1a47d",outline="#494157",width=2)
        d.polygon([(30,21),(33,13),(49,8),(62,17),(58,34),(39,37),(33,31)],
                  fill="#ad9a86",outline="#4f4a54",width=2)
        d.rounded_rectangle((24,43,55,68),4,fill="#776750",outline="#494353",width=2)
        ax,ay=[(68,56),(67,44),(65,36),(77,40),(75,49)][frame]
        d.line(((61,48),(ax,ay)),fill="#738b53",width=8)
        d.ellipse((ax-3,ay-3,ax+3,ay+3),fill="#c8997a")
        sheet.paste(cell,(frame*96,0))
    sheet.save(target)
    with Image.open(target) as test:
        require(test.size==(480,96) and all(test.crop((n*96,0,(n+1)*96,96)).getbbox()
                                           for n in range(5)),"Invalid partner throw atlas")
    print("PALDEA_APPROVED_ARVEN_PARTNER_BACK_STATIC_OK",5)


def stage(base,out,asset):
    base=base.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    receipt=json.loads(child(base,"klawf-approach-receipt.json").read_bytes())
    require(receipt["mapid"]==MAP and receipt["portals"]==0 and not receipt["campaign_installed"],
            "Klawf exterior not proven")
    blob=asset.read_bytes()
    require(sha1(b"blob "+str(len(blob)).encode()+b"\0"+blob).hexdigest()==DONOR_BLOB,
            "Pinned donor sprite changed")
    with Image.open(asset) as src:
        im=src.convert("RGBA")
    require(im.width%4==im.height%4==0 and min(im.size)>=64 and im.getbbox(),"Invalid walking atlas")
    rel=f"Data/Map{MAP}.rxdata"
    source=child(base,rel).read_bytes()
    m,(w,h),cells=read_cells(source)
    old,_,prior=read_cells(source)
    rows=m.attrs["@events"]
    walk={(i%w,i//w) for i,c in enumerate(cells[:w*h]) if c==385}
    live=connected(walk,(3,25))
    require(tuple(receipt["cave_anchor"]) not in live and tuple(receipt["sealed_mouth"]) not in live,
            "Klawf chamber already connects to the road")
    evidence={}
    for phase,stand,tile,label in ACTORS:
        require(stand in live and tile not in walk and abs(tile[0]-stand[0])+abs(tile[1]-stand[1])==1,
                "Actor position would collide or obstruct the approach")
        p=event_page(script=f"PaldeaKlawfOutdoors.on_event(@event_id,get_character(0),:{phase})",
                     sprite="PaldeaQAKlawfTitan")
        k=actor(rows,tile,("Paldea: "+label+" [QA]").encode(),[p])
        require(p.attrs["@trigger"]==0 and not p.attrs["@through"],"Expected an owned static encounter")
        evidence[phase]={"actor":k,"tile":tile,"approach":stand}
    raw=serialize(m,EVENT_CLASSES)
    compared,_,after=read_cells(raw)
    require(m==compared and after==prior and all(rows[i]==v for i,v in old.attrs["@events"].items()),
            "Klawf stage changed passage, terrain or another event")
    shutil.copytree(base,out)
    (out/rel).write_bytes(raw)
    im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST).save(out/"Graphics"/"Characters"/"PaldeaQAKlawfTitan.png")
    arven_partner_back(out)
    rb=child(out,"paldea-opening-starter.rb")
    src=ROOT/"qa/paldea_campaign"
    rb.write_text(rb.read_text(encoding="utf-8")+"\n"+"\n".join((src/p).read_text(encoding="utf-8")
                  for p in ("paldea_klawf_trial.rb","paldea_klawf_native.rb","paldea_klawf_outdoors.rb")),encoding="utf-8")
    subprocess.run(["ruby","-c",str(rb)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f.name!=Path(rel).name),"Unrelated map or shared data changed")
    (out/"klawf-outdoors-receipt.json").write_text(json.dumps({"mapid":MAP,"sprite_git_blob":DONOR_BLOB,
           "actors":evidence,"native_battle_attempted":False,"cave_sealed":True,"dash_live":False,
           "campaign_installed":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_KLAWF_OUTDOORS_STATIC_OK",MAP,len(evidence),"cave_and_dash_sealed")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","out","asset"): p.add_argument("--"+k,type=Path,required=True)
    args=p.parse_args()
    stage(args.base,args.out,args.asset)
