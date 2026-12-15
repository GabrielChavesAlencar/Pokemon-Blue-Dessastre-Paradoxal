"""Stage a visible, reversible West1 bridge as an explicit 2D adaptation, never invisible passability."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess

from PIL import Image
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData, serialize
from stage_approved_artazon_road import samples
from stage_approved_cortondo_west_one import WEST1, WEST_ART, WEST_GATE, ROAD, BANK, WET_GAP, wholly_dry
from stage_approved_opening_art import child, require
from stage_approved_provincial_approaches import shortest

BANK_N=(66,39)
NORTH_TRAIL=(46,6)
DONOR_COMMIT="6794a61d4d2d1efdc5a8002bd0fd05ac2a06f516"
DONOR={
    "route120.bin":"5a05035e557bc5aa82a66e5817708a6e4d280731938f6b2840eef3a90cae4818",
    "fortree.bin":"6b2cca5405514a7c69ad65575ead55ea69d2936bf6a9925ffad8db32c80e06b0",
    "general.png":"365ba5482e7564763e614a0009900d1c317790dcd9f7a06c4ab74c363a3ba2f5",
    "palette.pal":"821f0a62f0ce995c96e9eaa0b4a32a1cd61e4db1f3216bfbe1fd588cf33b7583",
}
GRASS={(38,85),(16,76),(21,79)}
PIXEL_BOX=(66*32,39*32+16,67*32,41*32+16)


def deck(donor):
    for name,expected in DONOR.items():
        require(hashlib.sha256(child(donor,name).read_bytes()).hexdigest()==expected,
                "Stock Hoenn bridge source is not pinned: "+name)
    layout=child(donor,"route120.bin").read_bytes()
    assert_tile=lambda x,y: struct.unpack_from("<H",layout,(y*40+x)*2)[0]&1023
    require([assert_tile(11,y) for y in (15,16)]==[0x297,0x29f],"Hoenn Route 120 bridge source moved")
    metatiles=child(donor,"fortree.bin").read_bytes()
    palette=[tuple(map(int,line.split())) for line in child(donor,"palette.pal").read_text().splitlines()[3:]]
    horizontal=Image.new("RGBA",(64,32))
    with Image.open(child(donor,"general.png")) as atlas:
        require(atlas.mode=="P" and atlas.size==(128,256) and len(palette)==16,"Wrong stock atlas")
        for row,metatile in enumerate((0x297,0x29f)):
            entries=struct.unpack_from("<8H",metatiles,(metatile-512)*16)[4:]
            require(entries==tuple(0x3000|x for x in ((317,317,333,333) if row==0 else (333,333,318,318))),
                    "Bridge foreground or palette changed")
            for square,value in enumerate(entries):
                code=value&1023
                for py in range(8):
                    for px in range(8):
                        index=atlas.getpixel((code%16*8+px,code//16*8+py))
                        if index:
                            for rep in range(4):
                                horizontal.putpixel((rep*16+square%2*8+px,row*16+square//2*8+py),
                                                     (*palette[index],255))
    vertical=horizontal.transpose(Image.Transpose.ROTATE_90)
    require(vertical.size==(32,64) and all(vertical.getpixel((x,y))[3]==255
                 for x in range(12,20) for y in range(64)),"Stock deck does not fully cover its walking center")
    return vertical


def stage(base,archive,donor,out):
    base,archive,donor=(p.resolve(strict=True) for p in (base,archive,donor))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Need fresh bridge output")
    receipt=json.loads(child(base,"paldea-cortondo-west-one-receipt.json").read_bytes())
    link=receipt["edges"][str(WEST1)]
    require(not receipt["crosses_river"] and not receipt["campaign_installed"]
            and tuple(receipt["signed_halt"])==BANK and tuple(receipt["closed_wet_gap"])==WET_GAP,
            "Expected a sealed water cut between the approved banks")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    art,meta=crop(archive,idx,WEST_ART)
    im=art.convert("RGB")
    require(meta["sha256"]==link["approved_art_sha256"] and tuple(meta["tiles"])==(109,81),"West1 art changed")
    fname=f"Data/Map{WEST1}.rxdata"
    raw=child(base,fname).read_bytes()
    require(hashlib.sha256(raw).hexdigest()==link["after"],"Bridge input changed from approved road output")
    m,(w,h),tiles=read_cells(raw)
    old,_,prior=read_cells(raw)
    occupied={(ev.attrs["@x"],ev.attrs["@y"]) for ev in m.attrs["@events"].values()}
    floor={(i%w,i//w) for i,t in enumerate(tiles[:w*h]) if t==385}
    require(BANK in connected(floor-occupied,WEST_GATE[0]) and
            wholly_dry(im,BANK) and wholly_dry(im,BANK_N) and not wholly_dry(im,WET_GAP)
            and WET_GAP not in floor|occupied,"Both dry banks and existing Cortondo connection are required")
    def dry_trail(x,y):
        pixels=samples(im,(x,y))
        road=sum(c in ROAD for c in pixels)
        plain=sum((g-r,g-b) in GRASS for r,g,b in pixels)
        r,g,b=im.getpixel((32*x+16,32*y+16))
        return ((r,g,b) in ROAD or (g-r,g-b) in GRASS) and (road>=25 or road+plain==64) and wholly_dry(im,(x,y))
    avail={(x,y) for x in range(45,67) for y in range(6,40) if dry_trail(x,y)}
    north=shortest(avail-occupied,BANK_N,NORTH_TRAIL)
    require(len(north)==60,"Certified dry path to the north trail shifted")
    additions=(set(north)|{WET_GAP})-floor
    require(all(wholly_dry(im,p) for p in additions-{WET_GAP}),"Only the deck can cover water")
    walkable=connected((floor|additions)-occupied,WEST_GATE[0])
    require(NORTH_TRAIL in walkable and all(0<=x<109 and 0<=y<81 for x,y in walkable),
            "The bridge would bypass an isolated cave or disconnect a trailhead")
    route=shortest(walkable,WEST_GATE[0],NORTH_TRAIL)
    require(WET_GAP in route and NORTH_TRAIL not in connected(walkable-{WET_GAP},WEST_GATE[0]),
            "A dry route was accidentally opened apart from the signed bridge")
    for x,y in additions:
        i=y*w+x
        require(tiles[i]==384 and tiles[i+w*h]==tiles[i+2*w*h]==0,"Deck overwrote another owned layer")
        tiles[i]=385
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(tiles))+
                              struct.pack(f"<{len(tiles)}H",*tiles))
    raw2=serialize(m,EVENT_CLASSES)
    reread,_,after=read_cells(raw2)
    require(reread==m and old.attrs["@events"]==m.attrs["@events"] and
            old.attrs["@encounter_list"]==m.attrs["@encounter_list"] and
            {i for i,(a,b) in enumerate(zip(prior,after)) if a!=b}=={y*w+x for x,y in additions},
            "Bridge touched existing events, encounter data or unrelated terrain")
    sprite=deck(donor)
    shutil.copytree(base,out)
    (out/fname).write_bytes(raw2)
    renderer=child(out,"raster.rb")
    prefix,sep,body=renderer.read_text(encoding="utf-8").partition("}.freeze\n")
    matches=list(re.finditer(rf"(?m)^({WEST1}=>)(\[.*\])(?=,?$)",prefix))
    require(sep and len(matches)==1,"Wrong packed West1 raster renderer")
    match=matches[0]
    rw,rh,pages=json.loads(match.group(2))
    require((rw,rh)==(w,h) and all(len(row)==4 for row in pages),"Current raster already has an overlay")
    newpage=f"Graphics/Pictures/PaldeaApproved{WEST1}/{len(pages):03}.png"
    pending=out/newpage
    require(not pending.exists(),"Bridge sprite would overwrite an approved chunk")
    sprite.save(pending)
    pages.append([*PIXEL_BOX,-19])
    prefix=prefix[:match.start(2)]+json.dumps([rw,rh,pages])+prefix[match.end(2):]
    require(body.count("|(x,y,r,b),i|")==body.count("sprite.z=-20")==1,"Pinned renderer pattern changed")
    body=body.replace("|(x,y,r,b),i|","|(x,y,r,b,z_override),i|").replace("sprite.z=-20","sprite.z=z_override || -20")
    renderer.write_text(prefix+sep+body,encoding="utf-8")
    subprocess.run(["ruby","-c",str(renderer)],check=True)
    require(all(p.read_bytes()==(out/p.relative_to(base)).read_bytes() for p in (base/"Graphics").rglob("*.png")),
            "Approved raster chunk bytes were altered")
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes() for p in (base/"Data").iterdir()
                if f"Data/{p.name}"!=fname),"Unrelated map or shared tables changed")
    (out/"paldea-west-one-visible-bridge-receipt.json").write_text(json.dumps({
        "mapid":WEST1,"wet_deck_tile":WET_GAP,"no_encounter_tile":WET_GAP,"north_bank":BANK_N,"south_bank":BANK,
        "dry_route_end":NORTH_TRAIL,"route_steps":len(route)-1,"new_tiles":len(additions),"other_water_tiles_opened":0,
        "overlay":{"page":newpage,"pixel_box":PIXEL_BOX,"z":-19,"sha256":hashlib.sha256(pending.read_bytes()).hexdigest()},
        "approved_art_unchanged":True,"stock_donor_commit":DONOR_COMMIT,"stock_metatiles":["0x297","0x29f"],
        "adaptation":"90 degree rotation of the existing Route 120 foreground to match the approved 2D banks; not an original Paldea texture",
        "paldea_crossing_reference":"https://www.youtube.com/watch?v=rkPoOZ5oYZU&t=17102s",
        "added_regional_gate":False,"native_gameplay_tested":False,"campaign_installed":False,
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_WEST_ONE_VISIBLE_BRIDGE_STATIC_OK",len(route)-1,len(additions),1)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("base","archive","donor","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    stage(**vars(parser.parse_args()))
