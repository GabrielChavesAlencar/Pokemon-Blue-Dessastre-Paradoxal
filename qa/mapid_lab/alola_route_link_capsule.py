"""AP06a reversible in-memory prototype: sealed Route 1 / Iki, no active event."""
from dataclasses import dataclass
from hashlib import sha256
import json

import alola_opening_topology as opening
from server.ruby_marshal import RubyData, RubyObject, loads

# No Mahalo event, Plank Bridge ID, disk API, activation flag or Game.exe call.
OWNERS={
    6000:("alola:usum:iki_town",b"[Alola pilot] Iki Town",(14,25),(14,26),6010,(7,2),2,"S"),
    6010:("alola:usum:route_01",b"[Alola pilot] Route 1 Main Ascent",(7,1),(7,0),6000,(14,24),8,"N")
}
EVENT_CLASSES=("RPG::Event","RPG::Event::Page","RPG::Event::Page::Condition",
               "RPG::Event::Page::Graphic","RPG::EventCommand","RPG::MoveRoute","RPG::MoveCommand")
NATIVE={6000:47247903207,6010:47308511074}


def sha(raw):
    return sha256(raw).hexdigest()


def need(ok,message):
    if not ok:
        raise ValueError(message)


def ruby(class_name,**fields):
    return RubyObject(class_name,{"@"+k:v for k,v in fields.items()})


def inert_event(x,y,event_id):
    end=ruby("RPG::EventCommand",code=0,indent=0,parameters=[])
    graphic=ruby("RPG::Event::Page::Graphic",tile_id=0,character_name=b"",character_hue=0,
                 direction=2,pattern=0,opacity=255,blend_type=0)
    condition=ruby("RPG::Event::Page::Condition",switch1_valid=False,
        switch2_valid=False,variable_valid=False,self_switch_valid=False,switch1_id=1,
        switch2_id=1,variable_id=1,variable_value=0,self_switch_ch=b"A")
    stop=ruby("RPG::MoveRoute",repeat=True,skippable=True,
              list=[ruby("RPG::MoveCommand",code=0,parameters=[])])
    page=ruby("RPG::Event::Page",condition=condition,graphic=graphic,move_type=0,move_speed=3,
              move_frequency=3,move_route=stop,walk_anime=False,step_anime=False,direction_fix=True,
              through=True,always_on_top=False,trigger=0,list=[end])
    return ruby("RPG::Event",id=event_id,name=b"AP06a inert seam placeholder",x=x,y=y,pages=[page])


def validate(spec,plans):
    need(spec["schema"] == 1 and spec["status"] == "inert_memory_only"
         and spec["campaign_gate"] == "pending_usum_first_hau_battle"
         and spec["native_evidence"] == {str(k):v for k,v in NATIVE.items()}
         and spec["enabled_links"] == spec["enabled_transfer_commands"] == 0,
         "capsule must remain dormant and pinned to both Windows audits")
    entries = spec["claims"]
    need(len(entries)==2 and {e["source_id"] for e in entries}==set(OWNERS),
         "only two documented owner maps are allowed")
    result={}
    for e in entries:
        mid=e["source_id"]
        key,_,touch,cap,destination,landing,face,orientation=OWNERS[mid]
        need(set(e)=={"source_id","source_key","event_id","direction","touch","outside",
                      "destination_id","landing","facing"}
             and e["source_key"]==key and e["event_id"]==1 and tuple(e["touch"])==touch
             and tuple(e["outside"])==cap and e["destination_id"]==destination
             and tuple(e["landing"])==landing and e["facing"]==face and e["direction"]==orientation,
             "unexpected owner or moved native anchor")
        d,_,blocked=plans[mid]
        dest,_,dest_blocked=plans[destination]
        need(d["key"]==key and cap in blocked and touch not in blocked and
             dest["key"]==OWNERS[destination][0] and landing not in dest_blocked and
             abs(landing[0]-OWNERS[destination][2][0])+abs(landing[1]-OWNERS[destination][2][1])==1,
             "unwalkable landing, immediate return loop, or missing cap")
        # This is reference data only. No event constructor receives code 201.
        result[mid]={"code":201,"parameters":[0,destination,*landing,face,0]}
    return result


@dataclass(frozen=True)
class Escrow:
    old: tuple[tuple[int,bytes],...]
    old_hashes: tuple[tuple[int,str],...]
    preview_hashes: tuple[tuple[int,str],...]
    index_hash: str


def preview(spec,plans,raw_maps,raw_index,verified_palette_slot):
    """Return inert map bytes in memory, old-byte escrow and proposed commands."""
    from stage import serialize
    commands=validate(spec,plans)
    index=loads(raw_index)
    need(type(verified_palette_slot) is int and verified_palette_slot > 0 and
         all(mid in index and mid in raw_maps for mid in OWNERS),
         "owned maps or Kanto palette slot not present")
    result=dict(raw_maps)
    for mid,keyval in OWNERS.items():
        _,name,touch,*_=keyval
        record=index[mid]
        need(record.name=="RPG::MapInfo" and record.attrs["@name"]==name and record.attrs["@parent_id"]==0,
             "input index does not identify the exact authored owners")
        _,layers,_=plans[mid]
        opening.verify_rpg_map(raw_maps[mid],mid,verified_palette_slot,layers)
        event=inert_event(*touch,1)
        candidate=loads(raw_maps[mid])
        candidate.attrs["@events"]={1:event}
        result[mid]=serialize(candidate,EVENT_CLASSES)
        check=loads(result[mid])
        pages=check.attrs["@events"][1].attrs["@pages"]
        need(len(pages)==1 and pages[0].attrs["@through"] and pages[0].attrs["@trigger"]==0
             and [c.attrs["@code"] for c in pages[0].attrs["@list"]]==[0],
             "inert preview contains a live command or blocking trigger")
        check.attrs["@events"]={}
        need(check==loads(raw_maps[mid]),"candidate changed other native map data")
    escrow=Escrow(tuple(sorted((mid,raw_maps[mid]) for mid in OWNERS)),
                  tuple(sorted((mid,sha(raw)) for mid,raw in raw_maps.items())),
                  tuple(sorted((mid,sha(raw)) for mid,raw in result.items())),sha(raw_index))
    return result,escrow,commands


def rollback(current,raw_index,escrow):
    """Refuse edit drift instead of restoring over other work."""
    need(sha(raw_index)==escrow.index_hash and
         tuple(sorted((mid,sha(raw)) for mid,raw in current.items()))==escrow.preview_hashes,
         "rollback refused: index or preview bytes changed")
    restored={**current,**dict(escrow.old)}
    need(tuple(sorted((mid,sha(raw)) for mid,raw in restored.items()))==escrow.old_hashes,
         "rollback refused: mutated escrow")
    return restored


def fixture(plans,palette_slot=1):
    """Serialize only authored geometry for a non-engine hostile-input fixture."""
    import struct
    from stage import serialize
    idx={}
    raw={}
    for k,(doc,planes,_) in plans.items():
        w,h=doc["size"]
        flat=[tile for plane in planes for tile in plane]
        mat=RubyData("Table",struct.pack("<5I",3,w,h,3,len(flat))+struct.pack(f"<{len(flat)}H",*flat))
        audio=ruby("RPG::AudioFile",name=b"",volume=100,pitch=100)
        obj=ruby("RPG::Map",tileset_id=palette_slot,width=w,height=h,autoplay_bgm=False,bgm=audio,
                 autoplay_bgs=False,bgs=audio,encounter_list=[],encounter_step=30,data=mat,events={})
        raw[k]=serialize(obj)
        idx[k]=ruby("RPG::MapInfo",name=OWNERS[k][1] if k in OWNERS else b"[Alola pilot] Mahalo Trail",
                    parent_id=0,order=len(idx)+1,expanded=False,scroll_x=0,scroll_y=0)
    return raw,serialize(idx)


def main():
    spec=json.loads((opening.iki.HERE/"alola_route_link_capsule.json").read_text(encoding="utf8"))
    plans,_=opening.routes()
    raw,index=fixture(plans)
    mock,undo,cmds=preview(spec,plans,raw,index,1)
    need(rollback(mock,index,undo)==raw and mock[6028]==raw[6028] and set(cmds)==set(OWNERS),
         "reversal or untouched Mahalo proof differs")
    print("MAPID_ALOLA_AP06A_IKI_ROUTE01_INERT_CAPSULE_OK owners=2 active_warps=0 untouched_mahalo=1 exact_rollback=1")


if __name__=="__main__":
    main()
