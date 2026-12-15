"""Open only the gated Blueberry exchange, first deck battle and Central Plaza in isolated QA."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess

from PIL import Image, ImageDraw
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page
from mount_approved_cabo_poco_path import ROOT
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from stage_approved_cove_descent import actor
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child, require

ACADEMY, DECK, PLAZA=8031,8081,8086
OWNERS={ACADEMY:"academy",DECK:"blueberry_academy",PLAZA:"central_plaza"}
# Vanilla academy sponsor counter, signed platform apron, signed plaza perimeter.
# Pin frontage separately from the actor, so events cannot be used from an adjacent sealed sector.
ACTORS={
    "invitation":(ACADEMY,(19,13),(19,14),"Cyrano at the Academy","PaldeaQACyrano",
                   "invite?",(DECK,35,35,8)),
    "home":(DECK,(35,34),(35,35),"Cyrano at the Blueberry dock","PaldeaQACyrano",
             "leave?",(ACADEMY,19,14,2)),
    "lacey":(DECK,(31,34),(32,34),"Lacey at the Blueberry battle deck","trainer_PALDEA_QA_LACEY",
              "lacey",None),
    "terarium":(DECK,(33,32),(33,33),"Blueberry Terarium reception","PaldeaQABlueberryReception",
                 "plaza?",(PLAZA,30,19,2)),
    "from_plaza":(PLAZA,(31,19),(30,19),"Terarium Central Plaza return","PaldeaQABlueberryReception",
                   "leave?",(DECK,33,33,2)),
}

FIGURES={
    "PaldeaQACyrano":("#37537e","#59607d","#c48f73"),
    "trainer_PALDEA_QA_LACEY":("#444a8c","#c67e9b","#e0a98d"),
    "PaldeaQABlueberryReception":("#336f79","#4a3950","#dfb591"),
}

def draw(out, figures=FIGURES):
    for name,(coat,hair,skin) in figures.items():
        sheet=Image.new("RGBA",(112,144))
        for direction in range(4):
            for frame in range(4):
                cell=Image.new("RGBA",(28,36))
                p=ImageDraw.Draw(cell)
                p.rounded_rectangle((6,2,21,20),7,fill=hair,outline="#31314a",width=2)
                p.rounded_rectangle((5,16,23,31),4,fill=coat,outline="#31314a",width=2)
                if direction!=3:
                    p.rounded_rectangle((8,7,19,17),3,fill=skin)
                    for eye in ((11,16),(10,),(17,))[direction]:
                        p.point((eye,12),fill="#353241")
                stride=(0,1,0,-1)[frame]
                p.rectangle((8,28,12,33+stride),fill="#273953")
                p.rectangle((16,28,20,33-stride),fill="#273953")
                sheet.paste(cell,(28*frame,36*direction))
                if direction==frame==0 and name.startswith("trainer_"):
                    port=out/"Graphics/Trainers"/(name.removeprefix("trainer_")+".png")
                    require(not port.exists(),"An existing battle portrait would be overwritten")
                    port.parent.mkdir(parents=True,exist_ok=True)
                    cell.resize((112,144),Image.Resampling.NEAREST).save(port)
        sprite=out/"Graphics/Characters"/(name+".png")
        require(not sprite.exists(),"An existing Blueberry sprite would be overwritten")
        sheet.save(sprite)

def stage(base,out):
    base=base.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use a new isolated QA output")
    setup=json.loads(child(base,"blueberry-terrain-receipt.json").read_bytes())
    require(setup["new_approved_arts_mounted"]==6 and not setup["campaign_installed"] and setup["portals"]==0,
            "Expected six signed Blueberry/Terarium maps without prior open portals")
    require({DECK,PLAZA}<={item["mapid"] for item in setup["maps"]},"Missing platform or plaza survey")
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    story=child(base,"paldea-opening-starter.rb").read_text(encoding="utf-8")
    require("module PaldeaExpansionGate\n" in story and "module PaldeaBlueberryOpening\n" not in story,
            "A signed expansion gate is required")
    inputs={}
    occupancy={}
    for mid,owner in OWNERS.items():
        require([key for key,row in owners.items() if row["id"]==mid]==["paldea:sv:"+owner],
                "Conflicting shared MapID owner")
        raw=child(base,f"Data/Map{mid}.rxdata").read_bytes()
        m,(w,h),cells=read_cells(raw)
        prior=deepcopy(m)
        walk={(x,y) for y in range(h) for x in range(w) if cells[y*w+x]==385}
        occupied={(ev.attrs["@x"],ev.attrs["@y"]) for ev in m.attrs["@events"].values()}
        all_sites={at for actor_mid,at,*_ in ACTORS.values() if actor_mid==mid}
        require(not (occupied&all_sites) and all_sites<=walk,
                "New actor collides with an existing event or a sealed tile: "+str(mid))
        occupancy[mid]=walk-(occupied|all_sites)
        inputs[mid]=(m,prior,cells)
    for mid,anchor in [(ACADEMY,(20,19)),(DECK,(35,35)),(PLAZA,(30,19))]:
        floor=occupancy[mid]
        require(anchor in floor,"Verified map entry point is no longer free")
        walkable=connected(floor,anchor)
        require(all(stance in walkable for site_mid,_,stance,*_ in ACTORS.values() if site_mid==mid),
                "A new actor would sever travel or block the adapter")
    spec={}
    receipt={}
    for kind,(mid,at,stance,label,sprite,call,dest) in ACTORS.items():
        require(abs(at[0]-stance[0])+abs(at[1]-stance[1])==1,"Invalid facing distance")
        identity="Paldea: "+label+" [QA]"
        handler="PaldeaBlueberryOpening."+call+"(@event_id,get_character(0)"
        handler+=(","+":"+kind if call=="leave?" else "")+")"
        if dest:
            end,x,y,face=dest
            require((x,y) in occupancy[end],"Transfer landing tile unavailable")
            page=event_page(sprite=sprite,warp=(end,x,y))
            page.attrs["@list"]=[command(*row) for row in [
                (111,0,[12,handler.encode("ascii")]),(201,1,[0,end,x,y,face,0]),(412,0,[]),(0,0,[])
            ]]
        else:
            page=event_page(sprite=sprite,script=handler)
        require(page.attrs["@trigger"]==0 and not page.attrs["@through"],"Unexpected autorun or touch")
        eid=actor(inputs[mid][0].attrs["@events"],at,identity.encode("ascii"),[page])
        spec[kind]=(mid,stance,identity)
        receipt[kind]={"mapid":mid,"event":eid,"at":at,"stance":stance,"landing":dest}

    shutil.copytree(base,out)
    for mid,(m,prior,cells) in inputs.items():
        raw=serialize(m,EVENT_CLASSES)
        actual,_,checked=read_cells(raw)
        require(actual==m and cells==checked and all(actual.attrs["@events"][key]==event
                for key,event in prior.attrs["@events"].items()),"A pre-existing event or map tile changed")
        (out/f"Data/Map{mid}.rxdata").write_bytes(raw)
    draw(out)
    table="BLUE_PALDEA_BB_LOCATIONS={\n"+",\n".join(
        f"  {key}:[{mid},[{xy[0]},{xy[1]}].freeze,{json.dumps(label)}.freeze].freeze"
        for key,(mid,xy,label) in spec.items())+"\n}.freeze\n"
    script=out/"paldea-opening-starter.rb"
    script.write_text(story+"\n"+table+(ROOT/"qa/paldea_campaign/paldea_blueberry_opening.rb").read_text(encoding="utf-8"),
                      encoding="utf-8")
    subprocess.run(["ruby","-c",str(script)],check=True)
    replaced={f"Map{mid}.rxdata" for mid in inputs}
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f.name not in replaced),"Shared or unrelated Data changed")
    (out/"blueberry-opening-source.json").write_text(json.dumps({
        "bound":receipt,"requires_base_ending":True,"requires_kitakami_ending":True,
        "npc_transfers":4,"deck_battle":True,"rooms_open":False,"campaign_installed":False,"engine_tested":False,
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_BLUEBERRY_OPENING_STATIC_OK",len(receipt),"without class or ending")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("base","out"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.out)
