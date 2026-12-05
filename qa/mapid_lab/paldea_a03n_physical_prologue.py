"""Build cold native event pages for the Paldea physical prologue into in-memory QA maps."""
from hashlib import sha256

import paldea_a03l_player_home_native_stage as house
import paldea_a03k_player_home_approaches as path
from build_johto_events import EVENT_CLASSES, command, event_page, ruby

cabo=house.cabo
BRANCH="refs/heads/qa/mapid-paldea-a03n-physical-prologue-source"
MOM=b"FRLG_Pilot_NPC 28"
CLAVELL=b"NPC_FRLG_Gentleman"
# Actions sit next to authored dry ground; these are XP adaptation coordinates.
# Facing = direction of the player, actor direction is the opposite.
ROLES=(
 (451,8027,(22,8),(22,9,8),MOM,0,"mom_kitchen"),
 (452,8027,(22,16),(22,17,8),CLAVELL,0,"clavell_living"),
 (453,8027,(9,5),(9,6,8),b"",526,"equipment_desk"),
 (454,8000,(12,12),(13,12,4),CLAVELL,0,"clavell_yard"),
 (455,8000,(14,12),(13,12,6),MOM,0,"mom_yard"),
 (456,8000,(26,18),(27,18,4),CLAVELL,0,"starter_site"),
)
ARCHIVE="48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683"
MOM_MAP_SHA="eb0012c373fed06426a1efcf27cb9a20099b224cb9f590f646affede3c86f6cd"
MOM_ART_SHA="9ebe8327298629e8d32bde59f5956db29cc77c4b0ea3444e5898ab45fe85135d"
CLAVELL_ART_BLOB="589032fc7fe0f664b5bd376162591afb16b71795"
MARKER="MAPID_PALDEA_A03N_PHYSICAL_PROLOGUE_COLD_PAGES_OK"


def authenticate_mother(raw_map, raw_png):
    """Authenticates only the reusable Kanto placeholder; never Paldea actor identity."""
    cabo.need(sha256(raw_map).hexdigest()==MOM_MAP_SHA and sha256(raw_png).hexdigest()==MOM_ART_SHA,
              "Pallet mother placeholder source or art changed")
    src=cabo.loads(raw_map).attrs["@events"][13].attrs
    cabo.need(src["@id"]==13 and src["@name"]==b"Mom" and (src["@x"],src["@y"])==(7,4) and
              [p.attrs["@graphic"].attrs["@character_name"] for p in src["@pages"]]==[b"NPC 28"]*4,
              "Pallet mother placeholder was rebound")


def topology(outside,inside,outer,ip,prio,op):
    r=path.audit(outside,inside,ip,prio,outer,op)
    cabo.need(r["steps"]==106 and r["live_transfers"]==0,"home traversal source changed")
    floors={8027:(inside,house.home.W,house.home.H,ip),8000:(outer,outside["width"],outside["height"],op)}
    existing={(mid,cap) for mid,at,d,cap,target in path.PORTS.values()}
    seen=set()
    for eid,mid,where,(x,y,face),art,tile,label in ROLES:
        p,w,h,ps=floors[mid]
        dx,dy=path.DIR_BY_KEY[face]
        cabo.need(where==(x+dx,y+dy) and (mid,where) not in existing|seen and
                 path.walk.mask(p,w,h,ps,(x,y),15),"actor pose is inaccessible, duplicated or on a transfer cap")
        seen.add((mid,where))
        n=where[0]+where[1]*w
        cabo.need((p[1][n]==tile and ps[tile]&15==15) if tile else path.walk.mask(p,w,h,ps,where,15),
                  "room prop or actor tile disagrees with authored geometry")
        cabo.need(bool(tile)!=bool(art),"each action must use only one authenticated visual kind")
        if label=="starter_site":
            cabo.need(mid==8000 and list((x,y))==outside["landmarks"]["nemona_home_front"],
                      "starter site must be exterior near Nemona, not Cabo Poco entry or a menu")
    return r


def make_event(row):
    eid,mid,(x,y),(_px,_py,face),graphic,tile,label=row
    cold=event_page(script="nil",touch=False)
    cold.attrs["@list"]=[command(0)]
    cold.attrs["@through"]=True
    hot=event_page(script=f"PaldeaA03nPhysicalIntro.contact({eid})",touch=False)
    hot.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"C"})
    hot.attrs["@graphic"].attrs.update({"@character_name":graphic,"@direction":10-face,"@tile_id":tile})
    hot.attrs["@through"]=False
    # Never generate a grant, an autorun, durability, or a transfer command.
    hot.attrs["@list"]=[command(355,f"PaldeaA03nPhysicalIntro.contact({eid})".encode("ascii")),command(0)]
    return ruby("RPG::Event",id=eid,name=f"QA Paldea A03n {label}".encode("ascii"),x=x,y=y,pages=[cold,hot])


def compose(registry,catalog,exterior,indoor_receipt,outdoor_receipt):
    house.home.ownership(registry,catalog,exterior)
    ip,prio,op=path.exact_pass(indoor_receipt,outdoor_receipt)
    indoor,outer=house.home.geometry(),cabo.layout(exterior)
    r=topology(exterior,indoor,outer,ip,prio,op)
    raw={8027:cabo.pack({"width":house.home.W,"height":house.home.H},18,indoor),
         8000:cabo.pack(exterior,1,outer)}
    output={}
    for mid,terrain in raw.items():
        cold=house.overlay(terrain,mid)
        obj=cabo.loads(cold)
        before=dict(obj.attrs)
        events={row[0]:make_event(row) for row in ROLES if row[1]==mid}
        cabo.need(not events.keys()&before["@events"].keys(),"actor would shadow an existing door check")
        obj.attrs["@events"]={**before["@events"],**events}
        rendered=cabo.serialize(obj,EVENT_CLASSES)
        check=cabo.loads(rendered).attrs
        cabo.need(all(check[k]==v for k,v in before.items() if k!="@events") and
                  all(check["@events"][i]==e for i,e in before["@events"].items()) and
                  check["@events"].keys()==before["@events"].keys()|events.keys(),
                  "actor stage changed sealed map geometry or house doors")
        output[mid]=rendered
    return output, {"marker":MARKER,"dry_predecessor_steps":r["steps"],"action_contacts":len(ROLES),
                     "home_actions":3,"external_actions":3,"all_cold_by_default":True,
                     "visual_identity":"provisional_kanto","starter_field_site":8000,
                     "starter_grants":0,"region_owner_writes":0,"saves_written":0,"installed":False}
