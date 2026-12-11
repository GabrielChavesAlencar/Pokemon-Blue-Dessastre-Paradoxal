"""Read-only reservation preflight and compile the approved Route 1B Centre in QA."""
from copy import deepcopy
from hashlib import sha256
import json
from struct import pack

from alola_primary_v01_opening import add_new, command, dry, ev, layout, need, obj
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from registry import reserve, validate
from server.ruby_marshal import RubyData, loads, text
from stage import serialize

MAP=6094
KEY="alola:usum:hauoli_outskirts_pokemon_center"
EVIDENCE="qa:alola:center:approved-art-9ff1b388dd3d7870a96fe30ce67738455e38c780"
ROUTE=6010
VISUAL_DOOR=(30,42)
PORT=(30,43)
OUT=(30,44)
ENTRY=(12,13)
EXIT=(12,14)
LILLIE=(12,8)
TUTORIAL=(12,9)
NURSE=(11,6)
CARE=(11,7)
MARKER="AlolaV01LillieKanto"
ATLAS="Poke Centre interior"
ATLAS_SHA="78e93e6493406fe412405cf8558c8d4b9a4ea033f410ae84a456945f27d8d424"
ART_SHA="df6d7c2cbe440966911921a80b01eb71599569fde3709b3f063fb75dcda184bc"

def temporary_reservation(registry, map_infos, map_files):
    """A successful check is for this disposable setup, never a repo/main reservation."""
    reg=deepcopy(registry)
    validate(reg)
    need(KEY not in reg["maps"] and MAP not in map_infos and f"map{MAP}.rxdata" not in map_files,
         "candidate Centre ID is already assigned or partially installed")
    need(reserve(reg,KEY,EVIDENCE)==MAP and all(reg["maps"][k]==x for k,x in registry["maps"].items()),
         "unexpected Alola reservation or crossed region")
    return reg["maps"][KEY]

def center_art(data, sheet, png):
    data=data.replace(b"\r\n",b"\n")
    need(sha256(data).hexdigest()==ART_SHA,"unapproved Centre visual source")
    j=json.loads(data)
    need(j["map_id"] is None and j["edition_base"]=="Ultra Sun / Ultra Moon" and
        j["revision"]=="v01" and not j["runtime_validated"] and not j["functional_transfers"] and
        len(j["sectors"])==2,"wrong visual-only Centre approval")
    s=j["sectors"][0]
    need(s["size"]==[24,16] and s["atlas"]==ATLAS and s["atlas_sha256"]==ATLAS_SHA and
         sha256(png).hexdigest()==ATLAS_SHA and s["tile_px"]==32 and
         text(sheet.attrs["@tileset_name"]).endswith(ATLAS),"wrong Centre palette")
    layers=s["layers"]
    cap=(len(sheet.attrs["@passages"].data)-20)//2
    need(len(layers)==3 and all(len(t)==384 and all(type(x) is int and
         (x==0 or 384<=x<cap) for x in t) for t in layers),"invalid Centre tile indices")
    return layers

def wire_center(route_blob, approved, reservation, route_sheet, center_sheet, center_atlas):
    need(reservation["id"]==MAP and reservation["owner"]=="alola" and
         reservation["state"]=="reserved" and reservation["evidence"]==EVIDENCE,"no scoped owner")
    layers=center_art(approved,center_sheet,center_atlas)
    m=loads(route_blob)
    prior=dict(m.attrs["@events"])
    w,h,old=layout(m)
    need((w,h)==(68,65) and sorted(prior)==[1,2,3,4,5,6,7,8,9,10,101,102,103] and
         old[1][VISUAL_DOOR[0]+VISUAL_DOOR[1]*w]==1993 and old[1][PORT[0]+PORT[1]*w]==1339,
         "Route 1 Centre facade changed")
    dry_route=dry(m,route_sheet)-{(e.attrs["@x"],e.attrs["@y"]) for e in prior.values()}
    need(PORT not in dry_route and OUT in dry_route,"Centre approach cannot be used")
    go=path((61,55),OUT,dry_route)  # Actual warm save after Natasha.
    ext=ev(11,"Alola V01: porta do Centro nos Arredores",PORT,
       [command(111,12,b"BlueAlolaV01OutskirtsCenter.enter?"),command(201,0,MAP,*ENTRY,8,0,indent=1),
        command(412),command(0)],MARKER)
    ext.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
    add_new(m,{11:ext})
    flat=[t for row in layers for t in row]
    tbl=RubyData("Table",pack("<5I",3,24,16,3,len(flat))+pack(f"<{len(flat)}H",*flat))
    audio=obj("AudioFile",name=b"",volume=100,pitch=100)
    center=obj("Map",width=24,height=16,tileset_id=center_sheet.attrs["@id"],autoplay_bgm=False,bgm=audio,
            autoplay_bgs=False,bgs=audio,encounter_list=[],encounter_step=30,data=tbl,events={})
    room=dry(center,center_sheet)
    need({ENTRY,EXIT,LILLIE,TUTORIAL,NURSE,CARE}<=room,"Centre visit bounces on blocked terrain")
    room-={EXIT,LILLIE,NURSE}
    in_w=path(ENTRY,TUTORIAL,room)
    nurse_w=path(TUTORIAL,CARE,room)
    back_w=path(CARE,ENTRY,room)
    exit_ev=ev(1,"Alola V01: saída do Centro",EXIT,
         [command(201,0,ROUTE,*OUT,2,0),command(0)],MARKER)
    exit_ev.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
    l=ev(2,"Alola V01: Lillie no Centro",LILLIE,
         [command(355,b"BlueAlolaV01OutskirtsCenter.visit"),command(0)],MARKER)
    n=ev(3,"Alola V01: Enfermagem nos Arredores",NURSE,
         [command(355,b"BlueAlolaV01OutskirtsCenter.nurse"),command(0)],MARKER)
    n.attrs["@pages"][0].attrs["@graphic"].attrs["@character_hue"]=190
    add_new(center,{1:exit_ev,2:l,3:n})
    r,c=(serialize(x,extra_classes=CLASSES) for x in (m,center))
    rr,cc=loads(r),loads(c)
    need(rr==m and cc==center and layout(rr)==(w,h,old) and
         layout(cc)==(24,16,[tuple(t) for t in layers]) and all(rr.attrs["@events"][i]==v for i,v in prior.items()),
         "Centre modified visual or old events")
    return r,c,{"route":go,"lillie":in_w,"nurse":nurse_w,"back":back_w}

TABLE_SHA={
    "@terrain_tags":"c4dc45442fd4848d25803ed7ab8fc32fae78851c0514374d358615ca900a5560",
    "@priorities":"29f24c3339c57d10ae080971e94ee817204778edb6aefecf94e91a340ed56236",
    "@passages":"ef67b171644ad592c6087c31fc039fd8dfa042617a50b10ffe07238c705e3eef",
}


def approved_center_sheet(sheet):
    return (sheet is not None and
            all(sha256(sheet.attrs[k].data).hexdigest()==h for k,h in TABLE_SHA.items()) and
            sheet.attrs["@autotile_names"]==[b""]*7 and
            not any(sheet.attrs[k] for k in ("@panorama_name","@fog_name","@battleback_name")))


def center_palette_for_candidate(source,game):
    """Issue a single missing FRLG palette, only inside the disposable game copy."""
    need(source.resolve()!=game.resolve() and not game.resolve().is_relative_to(source.resolve()),
         "Centre palette may not alter the original FRLG source")
    palette=game/"Data/Tilesets.rxdata"
    stock=palette.read_bytes()
    existing=loads(stock)
    choices=[]
    for slot,entry in enumerate(existing):
        if not entry:
            continue
        n=text(entry.attrs["@tileset_name"])
        if (n==ATLAS or n.endswith("_"+ATLAS)) and approved_center_sheet(entry):
            file=game/"Graphics/Tilesets"/(n+".png")
            if file.is_file() and sha256(file.read_bytes()).hexdigest()==ATLAS_SHA:
                need(entry.attrs["@id"]==slot,"authenticated Centre palette index changed")
                priority=(0 if n=="AlolaQA_"+ATLAS else
                          1 if n=="FRLG_Preview_"+ATLAS else 2 if n==ATLAS else 3)
                choices.append((priority,slot,entry,file))
    if choices:
        # Harness may keep two valid slots. Both atlas bytes and all collision,
        # priority and terrain tables were proven equal; never rewrite either.
        _,slot,entry,file=min(choices,key=lambda row: (row[0],row[1]))
        print(f"ALOLA_CENTER_PALETTE_CHOICE: slot={slot}; authenticated_slots={len(choices)}")
        return slot,entry,file,sha256(stock).hexdigest(),False

    source_blobs=(source/"Data/Tilesets.rxdata").read_bytes()
    donor=loads(source_blobs)
    matches=[r for r in donor if r and text(r.attrs["@tileset_name"])==ATLAS and approved_center_sheet(r)]
    donor_png=(source/"Graphics/Tilesets"/(ATLAS+".png")).read_bytes()
    need(len(matches)==1 and sha256(donor_png).hexdigest()==ATLAS_SHA,
         "pinned FRLG donor is not the exact approved Centre palette")
    installed=deepcopy(matches[0])
    slot=len(existing)
    alias="AlolaQA_"+ATLAS
    installed.attrs["@id"]=slot
    installed.attrs["@tileset_name"]=alias.encode("ascii")
    installed.attrs["@name"]=b"Alola QA "+installed.attrs["@name"]
    out=game/"Graphics/Tilesets"/(alias+".png")
    need(not out.exists() and not out.is_symlink() and all(
        not t or text(t.attrs["@tileset_name"])!=alias for t in existing),"Centre QA alias collides")
    serialized=serialize([*existing,installed])
    need(loads(serialized)[:-1]==existing,"Centre addition altered old palette entries")
    with out.open("xb") as file:
        file.write(donor_png)
    need(palette.read_bytes()==stock,"palette changed during Centre verification")
    palette.write_bytes(serialized)
    need((source/"Data/Tilesets.rxdata").read_bytes()==source_blobs and
         out.read_bytes()==donor_png,"Centre import modified a source or lost its PNG")
    return slot,installed,out,sha256(serialized).hexdigest(),True
