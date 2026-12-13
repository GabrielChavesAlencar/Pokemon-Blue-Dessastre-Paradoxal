"""Independent scratch layout for Budew rooms and certified recovery."""
from pathlib import Path
import re

MOTO_NURSE=7338
NURSE_ART="BlueGalarNurseQA"
HOTEL_ID=7102
HOTEL_TRAVEL={
 "city_hotel":("motostoke","motostoke_hotel",7330,(45,11),(45,12),8,"hotel_city"),
 "hotel_city":("motostoke_hotel","motostoke",7331,(13,20),(13,19),2,"city_hotel")
}
OPP={2:8,4:6,6:4,8:2}

def assert_slot(ctx,game,rows,registry):
    ctx.check(HOTEL_ID not in rows and not (game/"Data/Map7102.rxdata").exists() and
      all(x["id"]!=HOTEL_ID for x in registry["maps"].values()),"Hotel QA role conflicts with an active or reserved map")
    for f in (game/"Data").glob("Map[0-9]*.rxdata"):
        for e in ctx.loads(f.read_bytes()).attrs["@events"].values():
            for p in e.attrs["@pages"]:
                for cmd in p.attrs["@list"]:
                    a=cmd.attrs["@parameters"]
                    ctx.check(not (cmd.attrs["@code"]==201 and len(a)>1 and a[0]==0 and a[1]==HOTEL_ID),
                      "existing transfer targets temporary Hotel "+f.name)
    for key in ("map_connections.txt","map_metadata.txt","encounters.txt"):
        p=game/"PBS"/key
        if p.is_file():
            ctx.check(not re.search(r"(?<!\d)7102(?!\d)",p.read_text(encoding="utf-8-sig")),
                      "temporary Hotel role collides with "+key)

def seal(pages,probe,check,dry_flags,raw,roles,hotel_script,center_image):
    additions={"motostoke":{},"motostoke_hotel":{},"motostoke_center":{}}
    ids={"motostoke":7002,"motostoke_hotel":HOTEL_ID}
    for key,(src,dst,eid,cap,at,face,reverse) in HOTEL_TRAVEL.items():
        probe(raw[src],roles[src],cap,at,face)
        target=HOTEL_TRAVEL[reverse]
        cond=("BlueGalarFirstRailJourney.active && BlueGalarFirstRailJourney.active.authorize!(:%s,self)"%key).encode()
        additions[src][eid]=pages.action(eid,*cap,"GALAR_FIRST_MOTOSTOKE_"+key.upper(),[
            pages.cmd(111,0,12,cond),pages.cmd(201,1,0,ids[dst],*target[4],OPP[target[5]],0),
            pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
    additions["motostoke_hotel"].update(hotel_script.story_events(pages,check,dry_flags,
            raw["motostoke_hotel"],roles["motostoke_hotel"]))
    probe(raw["motostoke_center"],roles["motostoke_center"],(14,6),(14,7),8)
    additions["motostoke_center"][MOTO_NURSE]=pages.action(MOTO_NURSE,14,6,"GALAR_MOTOSTOKE_LOCAL_NURSE",[
        pages.cmd(355,0,b"BlueGalarMotostokeLocalNurse.heal(self) if defined?(BlueGalarMotostokeLocalNurse)"),
        pages.cmd(0,0)],center_image)
    return additions

def nurse_png():
    from PIL import Image,ImageDraw
    from io import BytesIO
    out=Image.new("RGBA",(128,128))
    for face in range(4):
        for step in range(4):
            p=Image.new("RGBA",(32,32))
            d=ImageDraw.Draw(p)
            a=(0,-1,0,1)[step]
            d.ellipse((8,27,24,30),fill=(36,43,48,96))
            d.rectangle((10+a,24,14+a,28),fill="#eee5e1",outline="#62556b")
            d.rectangle((17-a,24,21-a,28),fill="#eee5e1",outline="#62556b")
            d.polygon([(11,15),(20,15),(25,25),(6,25)],fill="#f1e8e3",outline="#777486")
            d.line((11,22,20,22),fill="#ce8496",width=2)
            d.ellipse((7,6,24,18),fill="#af698b",outline="#60405c")
            d.rounded_rectangle((10,7,21,16),radius=3,fill="#e1aa8f",outline="#774d57")
            d.rectangle((8,4,23,9),fill="#f2ece7",outline="#8d7b89")
            d.line((13,6,17,6),fill="#b85c7c",width=1)
            d.line((15,4,15,8),fill="#b85c7c",width=1)
            if face!=3:
                for xy in ((12,12),(19,12)) if face==0 else (((11,12),) if face==1 else ((20,12),)):
                    d.point(xy,fill="#423147")
            out.paste(p,(step*32,face*32))
    f=BytesIO()
    out.save(f,format="PNG")
    return f.getvalue()
