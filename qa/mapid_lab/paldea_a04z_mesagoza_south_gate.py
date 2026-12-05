"""A04z · Parked south-gate test fixture. No production or disk-writing entry point."""
import paldea_cabo_poco as cabo
import paldea_mesagoza as mesa
import paldea_mesagoza_sealed_compound as ring
from build_johto_events import EVENT_CLASSES, command, event_page, ruby

BASE="refs/heads/qa/mapid-paldea-a04z-south-gate-proof"
MARKER="MAPID_PALDEA_A04Z_MESAGOZA_SOUTH_NATIVE_WIN_LOSS_ROUNDTRIP_OK"
PROBE="paldea_a04z_mesagoza_south_native.rb"
IDS={8012,8002}
ID=301
COND=b"PaldeaA04zSouthGate.approve_real_touch?"
POINTS={
    8012:dict(to=8002,approach=(28,1),cap=(28,0),arrive=(26,42),toward=8,face=8),
    8002:dict(to=8012,approach=(26,42),cap=(26,43),arrive=(28,1),toward=2,face=2),
}
ATTEMPTS={"fuecoco_win":1,"quaxly_loss":2}
GATE_ONLY={8012:{1,2,ID},8002:{ID}}
EXPECTED_CAP=1668
DIRECTIONS={2:(0,1,1,8),4:(-1,0,2,4),6:(1,0,4,2),8:(0,-1,8,1)}


def assure_contract(doc):
    proofs=ring.endpoints()
    first=proofs[0]
    expected={"city":8002,"neighbor":8012}
    cabo.need(doc["pairs"]==proofs and doc["active_transfers"]==0 and not doc["native_promoted"]
              and first["role"]=="south_gate"
              and {v:first[v]["id"] for v in expected}==expected,
              "A04y did not leave the exact south pair sealed")
    for name,ident in expected.items():
        e=first[name]
        p=POINTS[ident]
        cabo.need(tuple(e["approach"])==p["approach"] and tuple(e["cap"])==p["cap"]
                  and e["toward"]==p["toward"] and POINTS[p["to"]]["approach"]==p["arrive"]
                  and p["face"]==first["neighbor" if name=="city" else "city"]["retreat"],
                  "south-gate direction, position or safe away-facing arrival changed")


def args(mid):
    p=POINTS[mid]
    return [0,p["to"],*p["arrive"],p["face"],0]


def gate_event(mid):
    p=POINTS[mid]
    dormant=event_page(script="nil",touch=False)
    dormant.attrs["@list"]=[command(0)]
    active=event_page(warp=(p["to"],*p["arrive"]),touch=True)
    gate=active.attrs["@condition"].attrs
    gate["@self_switch_valid"],gate["@self_switch_ch"]=True,b"D"
    transfer=command(201,*args(mid))
    transfer.attrs["@indent"]=1
    active.attrs["@list"]=[command(111,12,COND),transfer,command(412),command(0)]
    return ruby("RPG::Event",id=ID,name=b"QA A04z sealed south gate",x=p["cap"][0],y=p["cap"][1],
                pages=[dormant,active])


def verify_event(mid,event):
    d=event.attrs
    cabo.need(len(d["@pages"])==2,"wrong gate page count")
    dormant,active=(x.attrs for x in d["@pages"])
    cond=active["@condition"].attrs
    c0=dormant["@condition"].attrs
    g=active["@graphic"].attrs
    listed=lambda page:[(c.attrs["@code"],c.attrs["@indent"],c.attrs["@parameters"]) for c in page["@list"]]
    switches=("@switch1_valid","@switch2_valid","@variable_valid")
    cabo.need((d["@id"],d["@x"],d["@y"])==(ID,*POINTS[mid]["cap"]) and
              dormant["@trigger"]==0 and not dormant["@through"] and
              not any(c0[k] for k in (*switches,"@self_switch_valid")) and listed(dormant)==[(0,0,[])] and
              active["@trigger"]==1 and active["@through"] and g["@tile_id"]==0 and not g["@character_name"] and
              not any(cond[k] for k in switches) and cond["@self_switch_valid"] and cond["@self_switch_ch"]==b"D" and
              listed(active)==[(111,0,[12,COND]),(201,1,args(mid)),(412,0,[]),(0,0,[])],
              "south gate must have an inert cold page and one guarded Player Touch on the scratch flag")


def verify_closed_surface(m,mid,passage):
    p=POINTS[mid]
    a=m.attrs
    w,h=a["@width"],a["@height"]
    cols=cabo.table(a["@data"],3,w,h,3)
    def layers(x,y):
        return [cols[lev*w*h+y*w+x] for lev in range(3)] if 0<=x<w and 0<=y<h else None
    def allows(row,bits):
        return row is not None and all(not n or not passage[n]&bits for n in row)
    facing=p["toward"]
    dx,dy,out,into=DIRECTIONS[facing]
    cap=p["cap"]
    front=p["approach"]
    exact=layers(*cap)
    cabo.need((front[0]+dx,front[1]+dy)==cap and allows(layers(*front),out) and
              exact[1:]==[EXPECTED_CAP,0] and exact[0] and not allows(exact,into) and
              allows([exact[0]],15),"south gate is not on the verified dry, physically sealed ground")
    # Removing only the cap by the live test must not open a second entrance or allow stepping off-map.
    neighbors=[]
    for xdelta,ydelta,origin,target in DIRECTIONS.values():
        here=(cap[0]-xdelta,cap[1]-ydelta)
        if allows(layers(*here),origin) and allows([exact[0]],target):
            neighbors.append(here)
    cabo.need(neighbors==[front],"another walkable tile could use the south gate")


def overlay(raw,mid,passage):
    m=cabo.loads(raw)
    before=dict(m.attrs)
    events=before["@events"]
    cabo.need(set(events)==GATE_ONLY[mid]-{ID} and not before["@encounter_list"],
              "unexpected Nemona or city event ownership")
    verify_closed_surface(m,mid,passage)
    m.attrs["@events"]={**events,ID:gate_event(mid)}
    staged=cabo.serialize(m,EVENT_CLASSES)
    reread=cabo.loads(staged)
    cabo.need({k:v for k,v in reread.attrs.items() if k!="@events"}==
              {k:v for k,v in before.items() if k!="@events"} and
              reread.attrs["@events"]=={**events,ID:gate_event(mid)},
              "staging changed terrain or the proven Nemona events")
    verify_event(mid,reread.attrs["@events"][ID])
    return staged


def stage(read,fixture,registry,catalog):
    req=cabo.json_read(cabo.HERE/"paldea_mesagoza_sealed_compound.json")
    layout=cabo.json_read(cabo.HERE/mesa.LAYOUT)
    ring.validate_contract(req,registry,catalog,layout)
    assure_contract(req)
    original=cabo.loads(read(ring.INDEX))
    cabo.need(set(fixture)=={ring.INDEX,"Data/Map8012.rxdata"} and not IDS&original.keys(),"unexpected world at test start")
    index,slot,passage,_=cabo.anchor_pallet(read,"installed",expected_open_id=8012)
    cabo.need(index==original,"stock index changed before staging")
    source,receipt=mesa.prepare(lambda path:fixture[path] if path in fixture else read(path),
                                "installed",layout,registry,catalog)
    area=overlay(fixture["Data/Map8012.rxdata"],8012,passage)
    city=overlay(source["Data/Map8002.rxdata"],8002,passage)
    end=cabo.loads(source[ring.INDEX])
    cabo.need(set(end)==set(original)|IDS and all(end[k]==v for k,v in original.items()) and
              all(cabo.loads(data).attrs["@tileset_id"]==slot for data in (area,city)),
              "isolated fixture altered protected index or Kanto palette")
    return {ring.INDEX:source[ring.INDEX],"Data/Map8012.rxdata":area,"Data/Map8002.rxdata":city}


def verify_witness(data,nonce,case):
    label=case["case"]
    want=[nonce,MARKER,label,str(ATTEMPTS[label]),"2","3","8012,28,1",
          "sealed_again","same_party_wallet_bag_respawn","no_save"]
    cabo.need(case["decision"]==ATTEMPTS[label] and data.splitlines()==want,
              "invalid native south-gate case, 2 transfers, 3 denials or save/party receipt")
    return {"case":label,"decision":ATTEMPTS[label],"physical_transfers":2,
            "closed_denials":3,"return":[8012,28,1],"resealed":True}
