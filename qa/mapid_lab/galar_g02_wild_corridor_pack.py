"""Prospective rail cohort compiler, to be used only by hosted Windows QA."""
from pathlib import Path
import json

BASE_IDS={"city":7001,"wedgehurst_hall":7023,"wild_hall":7099,"meetup":7038}
LAND_IDS={"rolling":7039,"east":7042,"motostoke":7002}
DIR={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}
BIT={2:1,4:2,6:4,8:8}
SIGN_KEYS={"rolling_to_east","east_to_rolling"}
SIGN_SPRITE="BlueGalarWildAreaWaypostQA"

# JSON/receipt helpers are injected by the exact running G02 host.
RAIL_IDS={**BASE_IDS,**LAND_IDS}
RAIL_CONTACTS={
 "town_entry":("city","wedgehurst_hall",7300,(14,40),(14,41),8,"town_exit"),
 "town_exit":("wedgehurst_hall","city",7301,(14,16),(14,15),2,"town_entry"),
 "ride_out":("wedgehurst_hall","wild_hall",7302,(11,5),(11,6),8,"ride_back"),
 "ride_back":("wild_hall","wedgehurst_hall",7303,(10,5),(10,6),8,"ride_out"),
 "trail_exit":("wild_hall","meetup",7304,(13,16),(13,15),2,"trail_entry"),
 "trail_entry":("meetup","wild_hall",7305,(14,12),(13,12),6,"trail_exit")
}
OPP={2:8,4:6,6:4,8:2}

def audit(ids,game,rows,load,check):
    for k,mid in ids.items():
        if k=="city":continue
        check(mid not in rows and not (game/"Data"/f"Map{mid:03}.rxdata").exists(),"rail ID collides with exact native target")
    # Both stable reservations remain in source. The unnumbered Wild Area
    # board uses 7099 only after checking the actual QA candidate, not an
    # installer allocation or the active production MapID namespace.
    for f in (game/"Data").glob("Map[0-9]*.rxdata"):
        for e in load(f.read_bytes()).attrs["@events"].values():
            for page in e.attrs["@pages"]:
                for cmd in page.attrs["@list"]:
                    args=cmd.attrs["@parameters"]
                    check(not (cmd.attrs["@code"]==201 and len(args)>1 and args[0]==0 and args[1] in (set(ids.values())-{7001})),
                          "legacy fixed transfer already targets a staged railway peer "+f.name)
    import re
    for f in ((game/"PBS"/name) for name in ("map_metadata.txt","map_connections.txt","encounters.txt")):
        if f.is_file():
            text=f.read_text(encoding="utf-8-sig")
            if f.name=="encounters.txt":
                blocked=set(ids.values())-{7001}
                check(not any(int(x) in blocked for x in re.findall(r"(?m)^\s*\[(\d+)\s*(?:,|\])",text)),
                      "existing encounter table targets a dormant railway or Wild Area ID")
            else:
                check(not re.search(r"(?<!\d)7099(?!\d)",text),"temporary station overlaps native metadata")

def flags(lab, raw, tileset):
    native=lab.gon.loads(raw).attrs
    w,h=native["@width"],native["@height"]
    _,packed=lab.gon.table_values(native["@data"])
    passes=lab.gon.table_values(tileset.attrs["@passages"])[1]
    tags=lab.gon.table_values(tileset.attrs["@terrain_tags"])[1]
    return {(x,y):tuple((passes[t]&15,tags[t]) for t in
            (packed[i*w*h+y*w+x] for i in range(3)) if t)
            for y in range(h) for x in range(w)}

def side(lab,check,raw,role,stand,wanted):
    # Select a sealed Action cap local to the exact approved dry approach.
    # A blank stock Action on a passable tile can become an over-trigger;
    # no event goes on the stand and no path/natural terrain gets opened.
    cells=flags(lab,raw,role)
    def dry(xy):
        s=cells.get(xy,())
        return s and all(v!=15 and tag!=10 for v,tag in s)
    q=[(stand,0)]
    seen={stand}
    for xy,distance in q:
        if dry(xy):
            for face in wanted:
                dx,dy=DIR[face]
                cap=(xy[0]+dx,xy[1]+dy)
                s=cells.get(cap,())
                if s and all(v==15 and tag!=10 for v,tag in s) and all(v&BIT[face] for v,_ in cells[xy]):
                    return cap,xy,face
        if distance>=4:continue
        src=cells.get(xy,())
        for face in wanted:
            dx,dy=DIR[face]
            to=(xy[0]+dx,xy[1]+dy)
            if to not in seen and src and all(not (v&BIT[face]) for v,_ in src) and (
                    cells.get(to,()) and any(v!=15 for v,_ in cells[to])):
                seen.add(to)
                q.append((to,distance+1))
    raise ValueError("no native sealed Action cap near dry corridor approach "+str(stand))

def dry_sign(check,masks,approved,cfg,raw,flags,cap,stand,face):
    from PIL import Image
    import numpy as np
    pin=cfg["art"]
    data=(approved/(cfg["slug"]+".png")).read_bytes()
    from hashlib import sha256
    from io import BytesIO
    check(sha256(data).hexdigest()==pin,"wrong approved art for dry waypost")
    art=np.asarray(Image.open(BytesIO(data)).convert("RGBA"))
    water,*_=masks(art)
    dx,dy=DIR[face]
    check(cap==(stand[0]+dx,stand[1]+dy),"waypost and approach face must physically align")
    for x,y in (stand,cap):
        cel=flags.get((x,y),())
        check(cel and all(bits!=15 and tag!=10 for bits,tag in cel) and
              not water[y*32:(y+1)*32,x*32:(x+1)*32].any(),
              "dry path waypost projected into water, solid tile or encounter grass")
    check(all(not bits&BIT[face] for bits,_ in flags[stand]),"dry sign isn't adjacent over legal ground")
    return cap,stand,face

def sign_png():
    from PIL import Image,ImageDraw
    from io import BytesIO
    # Isolated small, original wood waymark; no change to the approved map
    # tiles or copy of a game sprite. All character animation cells identical.
    actor=Image.new("RGBA",(32,32))
    d=ImageDraw.Draw(actor)
    d.ellipse((8,26,25,30),fill=(48,44,38,95))
    d.rectangle((14,12,18,27),fill="#8b5737",outline="#4e3729")
    d.line((16,15,16,25),fill="#ae774f")
    d.polygon([(6,5),(23,5),(26,9),(26,14),(7,14),(5,12),(5,7)],
              fill="#b48154",outline="#523629")
    d.line((7,6,22,6),fill="#d3a471")
    d.line((9,9,21,9),fill="#66442f",width=2)
    d.line((9,12,18,12),fill="#66442f")
    sprite=Image.new("RGBA",(128,128))
    for y in range(4):
        for x in range(4):sprite.paste(actor,(32*x,32*y))
    f=BytesIO()
    sprite.save(f,format="PNG")
    return f.getvalue()

def compose(lab,check,raw,roles,ax,city,art_module,approved):
    q=ax["boards"]
    check(set(q)=={"rolling","east"} and not ax["active_warps"] and not ax["enabled_encounters"]
          and not ax["native_game"] and not ax["installer"],"wrong exact axial topology evidence")
    check(city["reserved_map"]==7002 and city["geometry_only"] and city["lower_cells"]==451 and
          city["upper_cells"]==276 and not city["warps"] and not city["native_lift"],"wrong exact Motostoke geometry evidence")
    def signed(k,l,wanted):
        r=q[k]
        check(r["reserved_map"]==LAND_IDS[k] and r["native_draft_sha"]==lab.sha(raw[k]) and not r["unresolved"],
              "axial endpoint not generated by the signed map")
        return side(lab,check,raw[k],roles[k],tuple(r["linked_land_cells"][l]),wanted)
    check(city["candidate_map_hash"]==lab.sha(raw["motostoke"]),"Motostoke layers drift")
    # Preserve the heading of the real projected trail rather than putting
    # an invisible Action on the nearest wet cap. These coordinates came
    # from independently decoding each pinned visual, within two tiles
    # of the dry-proxy receipts. Exact native flags must still pass.
    def dry(k,l,cap,stand,face):
        r=q[k]
        check(r["reserved_map"]==LAND_IDS[k] and r["native_draft_sha"]==lab.sha(raw[k]) and not r["unresolved"],
              "wrong signed receiver near waypost")
        rx,ry=r["linked_land_cells"][l]
        check(abs(rx-stand[0])+abs(ry-stand[1])<=2,"waypost displaced from signed dry entry")
        return dry_sign(check,art_module.masks,approved,art_module.MAPS[k],raw[k],
                        flags(lab,raw[k],roles[k]),cap,stand,face)
    data=[
      ("meetup_to_rolling","meetup","rolling",7310,((8,0),(8,1),8),"rolling_to_meetup"),
      ("rolling_to_meetup","rolling","meetup",7311,signed("rolling","meetup",(2,4,6,8)),"meetup_to_rolling"),
      ("rolling_to_east","rolling","east",7312,dry("rolling","east_lake",(30,21),(30,22),8),"east_to_rolling"),
      ("east_to_rolling","east","rolling",7313,dry("east","rolling_fields",(11,58),(11,57),2),"rolling_to_east"),
      ("east_to_motostoke","east","motostoke",7314,signed("east","motostoke_stair",(8,4,6,2)),"motostoke_to_east"),
      ("motostoke_to_east","motostoke","east",7315,((55,61),(55,60),2),"east_to_motostoke"),
    ]
    return {**RAIL_CONTACTS,**{k:(a,b,i,xy,at,d,rv) for k,a,b,i,(xy,at,d),rv in data}}

def compile_events(pages,check,probe,raw,catalog,contacts):
    new={k:{} for k in raw}
    for key,(src,dst,event,xy,at,face,reverse) in contacts.items():
        if key not in SIGN_KEYS:
            try:
                probe(raw[src],catalog[src],xy,at,face)
            except Exception as exc:
                raise ValueError(f"unsafe sealed door: {key} {xy}/{at}") from exc
        a=contacts[reverse]
        result=[0,RAIL_IDS[dst],*a[4],OPP[a[5]],0]
        root="defined?(BlueGalarFirstRailJourney) && BlueGalarFirstRailJourney.active"
        permit="%s && BlueGalarFirstRailJourney.active.authorize!(:%s,self)"%(root,key)
        if key in ("ride_out","ride_back"):
            prompt={"ride_out":"Embarcar para a Wild Area?", "ride_back":"Voltar para Wedgehurst?"}[key]
            permit+=" { pbConfirmMessage(%s.dup) }"%json.dumps(prompt,ensure_ascii=False)
        name="GALAR_FIRST_RAIL_"+key.upper()
        new[src][event]=pages.action(event,*xy,name,[
            pages.cmd(111,0,12,permit.encode()),pages.cmd(201,1,*result),
            pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)],SIGN_SPRITE if key in SIGN_KEYS else "")
    meet="meetup"
    check(7316 not in new[meet] and pages.SPRITE=="trainer_BLUE_GALAR_SONIA_QA","Sonia's verified actor slot changed")
    probe(raw[meet],catalog[meet],(13,10),(13,11),8)
    new[meet][7316]=pages.action(7316,13,10,"GALAR_FIRST_MEETUP_SONIA_BOX",[
        pages.cmd(355,0,b"BlueGalarMeetupBoxLink.interact(self) if defined?(BlueGalarMeetupBoxLink)"),
        pages.cmd(0,0)],pages.SPRITE)
    return {k:pages.mount_only_pages(raw[k],new[k]) for k in raw}
