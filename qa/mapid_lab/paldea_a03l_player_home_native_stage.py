"""Parked authored maps and exact Player Touch pages for a hosted disposable proof.

No CLI writes files or runs Game.exe. A separate pinned Windows runner bootstrap
must provide the same authenticated Kanto-only compiler witness as A04ab.
"""
import paldea_a03k_player_home_approaches as prior
import paldea_a04ab_academy_stage as academy
from build_johto_events import EVENT_CLASSES, command, event_page, ruby

home,cabo,walk=prior.home,prior.cabo,prior.walk
INDEX="Data/MapInfos.rxdata"
ROUTE="Data/blue-paldea-home-native-route.dat"
BRANCH="refs/heads/qa/mapid-paldea-a03l-player-home-native-draft"
PROFILE="blue-paldea-home-8027-disposable-profile"
MARKER="MAPID_PALDEA_A03L_HOME_NATIVE_ROUNDTRIP_NO_OWNER_OK"
IDS={"upstairs_stair":401,"downstairs_stair":402,"front_exit":403,"front_entry":404}
CONDITION=b"PaldeaA03lHomeNative.approve_real_touch?"


def event_for(key):
    mid,_,_,cap,target=prior.PORTS[key]
    eid=IDS[key]
    to,x,y,d=target
    cold=event_page(script="nil",touch=False)
    cold.attrs["@list"]=[command(0)]
    hot=event_page(warp=(to,x,y),touch=True)
    hot.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"D"})
    transfer=command(201,0,to,x,y,d,0)
    transfer.attrs["@indent"]=1
    hot.attrs["@list"]=[command(111,12,CONDITION),transfer,command(412),command(0)]
    return ruby("RPG::Event",id=eid,name=f"QA A03l {key}".encode("ascii"),x=cap[0],y=cap[1],pages=[cold,hot])


def channels():
    res={}
    for key,(mid,(x,y),direction,(cx,cy),(dest,dx,dy,face)) in prior.PORTS.items():
        block=1994 if mid==8000 else home.WALL
        upper=home.STAIR if key.endswith("_stair") else 0
        res[IDS[key]]=[mid,x,y,direction,cx,cy,dest,dx,dy,face,block,upper]
    return res


def overlay(raw,mid):
    m=cabo.loads(raw)
    attrs=m.attrs
    before=dict(attrs)
    cabo.need(mid in (8000,8027) and not attrs["@events"] and not attrs["@encounter_list"],
              "not the original empty A03k home proof or wrong map")
    attrs["@events"]={IDS[key]:event_for(key) for key,region in prior.PORTS.items() if region[0]==mid}
    result=cabo.serialize(m,EVENT_CLASSES)
    check=cabo.loads(result).attrs
    cabo.need(check["@events"]==attrs["@events"] and all(check[k]==v for k,v in before.items() if k!="@events"),
              "temporary cold pages altered the underlying map")
    return result


def walking_sequences():
    bits={}
    for name,(mid,cells) in prior.plans().items():
        def leg(rows):
            return [[walk.DIRECTIONS[(b[0]-a[0],b[1]-a[1])][0],*b,True] for a,b in zip(rows,rows[1:])]
        bits[name.encode("ascii")]=[mid,leg(cells),leg(cells[::-1])]
    return bits


def stage(read,reg,catalog,exterior,before_museum,compiler_write):
    """Return an in-memory overlay only, for the already-compiled Kanto scratch model."""
    home.ownership(reg,catalog,exterior)
    old,oslot,outside,art=cabo.anchor_pallet(read,"installed",expected_open_id=8000)
    cabo.need(len(old)==385 and not {8000,8027}&old.keys() and art.endswith("Outside"),
              "standing reservation is occupied or baseline is not clean Kanto 178 + Decades")
    islot,art_i,inside,prio,evidence=academy.installed_museum(read,old,before_museum,compiler_write)
    indoor=home.geometry()
    outdoor=cabo.layout(exterior)
    receipt=prior.audit(exterior,indoor,inside,prio,outdoor,outside)
    cabo.need((receipt["steps"],receipt["live_transfers"])==(106,0),"A03k proof no longer agrees")
    maps={8000:("Cabo Poco",cabo.pack(exterior,oslot,outdoor)),
          8027:("Casa do jogador",cabo.pack({"width":home.W,"height":home.H},islot,indoor))}
    next_index=dict(old)
    order=max(row.attrs["@order"] for row in old.values())
    payload={}
    for n,(label,raw) in maps.items():
        order+=1
        meta=cabo.loads(raw).attrs
        next_index[n]=cabo.RubyObject("RPG::MapInfo",{"@name":label.encode("ascii"),"@parent_id":0,
            "@expanded":False,"@scroll_x":meta["@width"]*16,"@scroll_y":meta["@height"]*16,"@order":order})
        payload[f"Data/Map{n}.rxdata"]=overlay(raw,n)
    payload[INDEX]=cabo.serialize(next_index)
    cabo.need(cabo.loads(payload[INDEX])==next_index,"combined home index changed an existing entry")
    payload[ROUTE]=cabo.serialize([channels(),walking_sequences()])
    return payload, {"dry_steps":106,"caps":4,"preserved_maps":len(old),"museum":evidence,
                     "indoor_graphic":art_i,"native_verified":False,"owner_created":False}
