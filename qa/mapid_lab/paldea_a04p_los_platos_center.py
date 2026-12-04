"""A04p: one original Los Platos nurse placement on the exact existing red counter.
In-memory only; no travel, installer, save, or altered collision.
"""
from copy import deepcopy
import hashlib

import paldea_cabo_poco as cabo
import paldea_los_platos as town
import paldea_a04_closed_handoff as closed
import paldea_poco_seam as walk
import paldea_a04k_nemona_detached as event_helpers
import paldea_a04i_nemona_provenance as provenance
from build_johto_events import EVENT_CLASSES, command, ruby

ID=8001
LOCAL_EVENT=201
PATH="Data/Map8001.rxdata"
STOCK_REVISION="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
SPRITE="NPC_SV_Nurse"
ASSET=dict(path="Graphics/Characters/NPC_SV_Nurse.png",bytes=7981,
           git_blob="48738162e9611f377cae56a40ca4d8cb76862a69",
           sha256="4366424b12c83383fcbb63eaaaf39e54332145d717c8006b4735fb87f27c97e6")
COUNTER=(27,10)
FRONT=(27,11)
SEED=(27,12)
MARKER="MAPID_PALDEA_A04P_LOS_PLATOS_RED_COUNTER_SOURCE_OK"
CALL=b"PaldeaLosPlatosCenter.interact"

def nurse_bytes(raw):
    provenance.verify_digest(raw,ASSET)
    provenance.verify_png(raw,256,256)

def create_nurse():
    page=event_helpers.page(SPRITE,2,0,False,[command(355,CALL)])
    return ruby("RPG::Event",id=LOCAL_EVENT,name=b"Paldea - Centro Pokemon Los Platos",
                x=COUNTER[0],y=COUNTER[1],pages=[page])

def verify_nurse(ev):
    k=ev.attrs
    cabo.need(k["@id"]==LOCAL_EVENT and (k["@x"],k["@y"])==COUNTER and len(k["@pages"])==1,"wrong service event")
    p=k["@pages"][0].attrs
    g=p["@graphic"].attrs
    c=p["@condition"].attrs
    cabo.need(g["@character_name"]==SPRITE.encode() and g["@tile_id"]==0 and g["@direction"]==2 and
        p["@trigger"]==0 and not p["@through"] and
        not any(c[f"@{name}_valid"] for name in ("self_switch","switch1","switch2","variable")) and
        [(line.attrs["@code"],line.attrs["@parameters"]) for line in p["@list"]]==[(355,[CALL]),(0,[])],
        "wrong actor/action/condition or forbidden service effects")

def overlay(raw):
    m=cabo.loads(raw)
    before=deepcopy(m.attrs)
    cabo.need(not m.attrs["@events"] and not m.attrs["@encounter_list"],"unexpected old event or encounter")
    m.attrs["@events"]={LOCAL_EVENT:create_nurse()}
    out=cabo.serialize(m,EVENT_CLASSES)
    got=cabo.loads(out).attrs
    cabo.need({k:v for k,v in got.items() if k!="@events"}=={k:v for k,v in before.items() if k!="@events"}
              and set(got["@events"])=={LOCAL_EVENT},"terrain or existing map-local actor changed")
    verify_nurse(got["@events"][LOCAL_EVENT])
    return out

def compose(read_file,mode,town_layout,reg,catalog,actor_raw):
    nurse_bytes(actor_raw)
    _,_,passage,_=cabo.anchor_pallet(read_file,mode,expected_open_id=ID)
    maps,_=town.prepare(read_file,mode,town_layout,reg,catalog)
    index=closed.INDEX
    cabo.need(set(maps)=={index,PATH},"only the Los Platos terrain should mount")
    baseline=maps[PATH]
    raw,shape,tiles=walk.unpack_map(baseline)
    clone=deepcopy(raw)
    clone.attrs["@tileset_id"]=1
    cabo.need(hashlib.sha256(cabo.serialize(clone)).hexdigest()==
              closed.PINS["los_platos"]["source_mode_rxdata_sha256"],"known Los Platos terrain differs")
    w,h=shape
    i=walk.point(shape,*COUNTER)
    cabo.need(tiles[i+w*h]==1430 and not walk.can_step(tiles,shape,passage,FRONT,8) and
              walk.can_step(tiles,shape,passage,SEED,8)
              and town_layout["landmarks"]["healing_front"]==list(FRONT),
              "red counter, safe prompt pose or terrain clipping drifted")
    for e in town_layout["edges"]:
        a,b=e["approach"],e["cap"]
        d=next(k for k,(dx,dy,*_) in walk.MASK.items() if [dx,dy]==[b[0]-a[0],b[1]-a[1]])
        cabo.need(not walk.can_step(tiles,shape,passage,a,d),"a road cap was opened")
    maps[PATH]=overlay(baseline)
    return maps,dict(marker=MARKER,assets_verified=ASSET,front=list(FRONT),counter=list(COUNTER),
               event_id=LOCAL_EVENT,external_links=0,other_services=0,files_written=0,native_tested=False,
               respawn_added=False,source_variant=mode)

def local_inputs():
    return [cabo.json_read(cabo.HERE/n) for n in ("paldea_los_platos_layout.json",
            "extended_registry.json","paldea_lab_candidate.json")]
