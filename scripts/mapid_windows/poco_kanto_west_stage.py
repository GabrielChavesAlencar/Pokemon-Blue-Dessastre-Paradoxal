"""Build the Windows-specific Kanto delta from the exact installed POCO v6 archive."""
import json
from hashlib import sha256
from pathlib import Path

from server.ruby_marshal import loads, text
from scripts.regions.stage import serialize
from scripts.mapid_windows.poco_kanto_audio import CUES, TRACKS, merge as field_music
from scripts.mapid_windows.poco_kanto_west import render

EVENT_CLASSES = {"RPG::Event","RPG::Event::Page","RPG::Event::Page::Condition",
                 "RPG::Event::Page::Graphic","RPG::MoveRoute","RPG::MoveCommand","RPG::EventCommand"}
WALK_MUSIC = "Data/blue-kanto-music.txt"
AUDIO = {
    21:"1-21. Pokémon Center.mp3",
    32:"1-32. Road to Cerulean City - Leaving Mt. Moon.mp3",
    34:"1-34. Mt. Moon.mp3",
    38:"1-38. Lavender Town.mp3",
    39:"1-39. Pokémon Tower.mp3",
    48:"1-48. Road to Fuchsia City - Leaving Lavender Town.mp3",
}
ROUTES = {365:("ROUTE_8",32),369:("ROUTE_7",32),650:("ROUTE_12",48)}
ADDITIONS = {365:{1,2,3,6,7,8,9,10,11,12,14,15,16,17,18,19,20,21},369:{4}}
EXTENSIONS = {650,651,652}
EXPECTED_DIMENSIONS={352:(30,20,40),365:(68,46,28),369:(20,49,28),
                     650:(30,119,28),651:(33,15,29),652:(20,15,29)}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def map_file(mid):
    return f"Data/Map{mid:03d}.rxdata"


def sig(event):
    return tuple(event.attrs[k] for k in ("@id","@x","@y","@name"))


def kanto_music(data):
    lines=field_music(data).splitlines()
    # Insert the new scope before any MAP clause. Preserve every battle rule.
    scope_header=next(i for i,line in enumerate(lines) if not line.startswith(("BLUE_KANTO_","SCOPE\t")))
    lines.insert(scope_header,"SCOPE\t650\tROUTE_12\t0")
    for mid,(symbol,track) in ROUTES.items():
        if mid in ADDITIONS:
            sealed=f"SCOPE\t{mid}\t{symbol}\t1"
            need(lines.count(sealed)==1,f"Unverified Kanto publication role: {mid}")
            lines[lines.index(sealed)]=f"SCOPE\t{mid}\t{symbol}\t0"
        need(not any(line.startswith(f"MAP\t{mid}\t") for line in lines),f"Music collision on {mid}")
        lines.append(f"MAP\t{mid}\tKanto/{AUDIO[track]}\t80\t100")
    return ("\n".join(lines)+"\n").encode("utf-8")


def plan(base,read_overlay,proof,audio_source):
    """No writes. Caller supplies a digest-verified archive and Windows atlas proof."""
    ids=loads((base/"Data/MapInfos.rxdata").read_bytes())
    need(not (ids.keys() & EXTENSIONS) and {352,365,369}<=ids.keys(),"Kanto target index conflict")
    donor_index=loads(read_overlay("Data/blue-kanto-west-south/MapNames.rxdata"))
    need(set(donor_index)==(EXTENSIONS|{365}),"Unexpected mobile index scope")
    out={}
    for mid,dims in EXPECTED_DIMENSIONS.items():
        path=map_file(mid)
        native=loads(read_overlay(path))
        expected=tuple(native.attrs[k] for k in ("@width","@height","@tileset_id"))
        need(expected==dims and proof(mid,native) is True,f"Unverified native tileset closure: {mid}")
        if mid in EXTENSIONS:
            need(not (base/path).exists(),"Windows extension ID is occupied")
            out[path]=serialize(native,EVENT_CLASSES)
        else:
            old=loads((base/path).read_bytes())
            prior,donor=old.attrs["@events"],native.attrs["@events"]
            need(old.attrs["@data"]==native.attrs["@data"] and
                 old.attrs["@tileset_id"]==native.attrs["@tileset_id"] and
                 set(donor)-set(prior)==ADDITIONS.get(mid,set()) and
                 all(k in donor and sig(donor[k])==sig(v) for k,v in prior.items()),
                 f"Kanto grid/event preimage mismatch: {mid}")
            if mid in ADDITIONS:
                old.attrs["@events"]={**prior,**{k:donor[k] for k in ADDITIONS[mid]}}
                out[path]=serialize(old,EVENT_CLASSES)
    # Retain existing entries exactly; new entries can retain only a parent
    # that is part of the exact admitted extension or the existing catalog.
    for mid in EXTENSIONS:
        need(donor_index[mid].attrs["@parent_id"] in (ids.keys()|EXTENSIONS|{0}),
             "Invalid Kanto extension parent")
    out["Data/MapInfos.rxdata"]=serialize({**ids,**{i:donor_index[i] for i in sorted(EXTENSIONS)}})
    old_graph=loads((base/"Data/map_connections.dat").read_bytes())
    need(all(isinstance(r,list) and len(r)==6 and not EXTENSIONS.intersection((r[0],r[3]))
             for r in old_graph) and any({r[0],r[3]}=={348,352} for r in old_graph),
         "Kanto south route graph overlaps or lacks Lavender east road")
    out["Data/map_connections.dat"]=serialize(old_graph+[[352,b"S",0,650,b"N",0]])
    out[WALK_MUSIC]=kanto_music((base/WALK_MUSIC).read_text(encoding="utf-8-sig"))
    for n,filename in AUDIO.items():
        path=f"Audio/BGM/Kanto/{filename}"
        raw=audio_source(n)
        need(isinstance(raw,bytes) and len(raw)>1000,"Missing approved Kanto track")
        if (base/path).exists():
            need((base/path).read_bytes()==raw,"Installed Kanto track conflicts")
        else:
            out[path]=raw
    pack=render()
    return out,pack
