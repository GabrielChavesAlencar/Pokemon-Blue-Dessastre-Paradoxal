"""A04ab native Academy door staging. In-memory only; never an install entrypoint."""
from hashlib import sha256
from struct import unpack_from

import paldea_a04aa_academy_approach as walk
import paldea_a04z_mesagoza_south_gate as south
import paldea_academy_foyer as foyer
import paldea_cabo_poco as cabo
import paldea_mesagoza_sealed_compound as ring
from build_johto_events import EVENT_CLASSES, command, event_page, ruby

BASE="refs/heads/qa/mapid-paldea-a04ab-academy-native"
PROBE="paldea_a04ab_academy_native.rb"
COMPILER_PROBE="paldea_a04ab_museum_compiler_witness.rb"
COMPILER_WITNESS="academy-museum-precompile-witness.bin"
COMPILER_EVENTS_SHA="ec31fce14606d1fc4f0ace1ba9b34b0535020b85d87c23f7fceadd13c42e5e35"
MARKER="MAPID_PALDEA_A04AB_ACADEMY_NATIVE_TWO_WAY_NO_SCENE_OK"
MUSEUM=300
MUSEUM_KEY="kanto:frlg:pewter_museum"
# pilot.install_runtime writes LOCATION_NAMES[PEWTER_MUSEUM], not the donor's MapInfo name.
MUSEUM_INSTALLED_NAME="Museu de Pewter"
ID=302
COND=b"PaldeaA04abAcademy.approve_real_touch?"
ROWS={
  8002:(8031,(26,9),(26,8),(15,22),8,8,south.EXPECTED_CAP,{south.ID}),
  8031:(8002,(15,22),(15,23),(26,9),2,2,foyer.WALL,set()),
}


def ownership():
    match=cabo.json_read(cabo.HERE/"kanto_remap_candidate.json")
    rows=[(k,r) for k,r in match["maps"].items() if r["source_id"]==29 or r["candidate_id"]==MUSEUM]
    cabo.need(rows==[(MUSEUM_KEY,{"source_id":29,"candidate_id":MUSEUM,"preview_only":False})],
              "Kanto Museum owner changed")
    pair=ring.endpoints()[-1]
    cabo.need(pair["role"]=="academy_front" and pair["state"]=="closed","A04y no longer has the closed hall pair")
    for label in ("city","neighbor"):
        node=pair[label]
        mid=node["id"]
        to,approach,cap,land,d,face,_wall,_before=ROWS[mid]
        other=pair["neighbor" if label=="city" else "city"]
        cabo.need((approach,cap,d)==(tuple(node["approach"]),tuple(node["cap"]),node["toward"]) and
                  (to,land,face)==(other["id"],tuple(other["approach"]),other["retreat"]),
                  "A04ab proposed landing or approach does not match the authored closed pair")


def museum_map(read,index,verified_sha):
    info=cabo.obj(index[MUSEUM],"RPG::MapInfo")
    cabo.need(cabo.text(info["@name"])==MUSEUM_INSTALLED_NAME,
              "Kanto Map300 does not carry the canonical Museu de Pewter name")
    raw=read(f"Data/Map{MUSEUM}.rxdata")
    cabo.need(sha256(raw).hexdigest()==verified_sha,
              "compiled Museum map differs from the verified Kanto source-29 build receipt")
    return cabo.obj(cabo.loads(raw),"RPG::Map")


def before_compile(read,kanto_receipt):
    ownership()
    digests=kanto_receipt.get("map_sha256")
    cabo.need(isinstance(digests,dict) and isinstance(digests.get(str(MUSEUM)),str),
              "no verified Kanto Museum map digest")
    index=cabo.loads(read(walk.INDEX))
    digest=digests[str(MUSEUM)]
    return index[MUSEUM],museum_map(read,index,digest),digest


def witness_bytes(raw,nonce):
    prefix=nonce.encode("ascii")+b"\n"
    cabo.need(raw.startswith(prefix) and len(raw)>len(prefix),
              "Map300 native compiler witness has the wrong runner nonce or no recorded map")
    return raw[len(prefix):]


def after_compile(read,index,before,compiler_write):
    original_info,original,original_sha=before
    cabo.need(index.get(MUSEUM)==original_info,"Map300 index metadata changed in precompile")
    raw=read(f"Data/Map{MUSEUM}.rxdata")
    final_sha=sha256(raw).hexdigest()
    cabo.need((compiler_write is None and final_sha==original_sha) or compiler_write==raw,
              f"unexpected Map300 rewrite without exact compiler save witness pre={original_sha} post={final_sha}")
    src=cabo.obj(cabo.loads(raw),"RPG::Map")
    changed=[key for key in original.keys()|src.keys() if key!="@events" and
             (key not in original or key not in src or original[key]!=src[key])]
    cabo.need(not changed,f"Map300 compiler changed non-event fields: {sorted(changed)}")
    old_events=original["@events"]
    new_events=src["@events"]
    cabo.need(type(old_events) is dict and type(new_events) is dict and
              new_events.keys()<=old_events.keys(),"Map300 compiler introduced a new event owner")
    for key,event in new_events.items():
        cur=cabo.obj(event,"RPG::Event")
        start=cabo.obj(old_events[key],"RPG::Event")
        cabo.need(tuple(cur[k] for k in ("@id","@x","@y"))==
                  tuple(start[k] for k in ("@id","@x","@y")) and cur["@id"]==key,
                  "Map300 compiler relocated or rekeyed an event")
    return src,{"compiler_save_witnessed":compiler_write is not None,
                "precompile_sha256":original_sha,"compiled_sha256":final_sha,
                "event_count_before":len(old_events),"event_count_after":len(new_events)}


def installed_museum(read,index,before,compiler_write):
    src,evidence=after_compile(read,index,before,compiler_write)
    tiles=cabo.loads(read("Data/Tilesets.rxdata"))
    slot=src["@tileset_id"]
    cabo.need(type(slot) is int and 0<slot<len(tiles),"no installed Museum palette")
    s=cabo.obj(tiles[slot],"RPG::Tileset")
    name=cabo.text(s["@tileset_name"])
    cabo.need(s["@id"]==slot and name in {p+"Museum interior" for p in cabo.PREFIXES}
              and tuple(cabo.text(a) for a in s["@autotile_names"])==("",)*7,
              "wrong compiled Museum palette identity")
    art_path=f"Graphics/Tilesets/{name}.png"
    data=read(art_path)
    cabo.need(sha256(data).hexdigest()==foyer.ART_SHA and unpack_from(">2I",data,16)==(256,736)
              and all(sha256(s[k].data).hexdigest()==v for k,v in foyer.TABLES.items()),
              "Museum art or collision fingerprints differ from A04x")
    return (slot,art_path,*(cabo.table(s[k],1,568,1,1) for k in ("@passages","@priorities")),evidence)


def transfer(mid):
    to,_,_,arrive,_,face,_,_=ROWS[mid]
    return [0,to,*arrive,face,0]


def fixture_event(mid):
    to,_,(cx,cy),arrive,_,_,_,_=ROWS[mid]
    cold=event_page(script="nil",touch=False)
    cold.attrs["@list"]=[command(0)]
    hot=event_page(warp=(to,*arrive),touch=True)
    hot.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"D"})
    tx=command(201,*transfer(mid))
    tx.attrs["@indent"]=1
    hot.attrs["@list"]=[command(111,12,COND),tx,command(412),command(0)]
    return ruby("RPG::Event",id=ID,name=b"QA A04ab closed Academy door",x=cx,y=cy,pages=[cold,hot])


def overlay(raw,mid,passages):
    obj=cabo.loads(raw)
    a=obj.attrs
    old_events=a["@events"]
    _to,approach,cap,_arrive,d,_face,wall,expect=ROWS[mid]
    w,h=a["@width"],a["@height"]
    tiles=cabo.table(a["@data"],3,w,h,3)
    planes=[list(tiles[i*w*h:(i+1)*w*h]) for i in range(3)]
    idx=cap[0]+cap[1]*w
    cabo.need(set(old_events)==expect and not a["@encounter_list"] and
              planes[1][idx]==wall and planes[2][idx]==0 and walk.closed(planes,w,h,passages,cap),
              "Academy door is not the original sealed barrier")
    # Model only the single-cell live change, never serialize this opening.
    planes[1][idx]=0
    eligible=[]
    for (dx,dy),(direction,leave,enter) in walk.DIRECTIONS.items():
        test=(cap[0]-dx,cap[1]-dy)
        if walk.mask(planes,w,h,passages,test,leave) and walk.mask(planes,w,h,passages,cap,enter):
            eligible.append((test,direction))
    cabo.need(eligible==[(approach,d)],"Academy door has another reachable side or blocked base")
    before=dict(a)
    a["@events"]={**old_events,ID:fixture_event(mid)}
    result=cabo.serialize(obj,EVENT_CLASSES)
    reread=cabo.loads(result).attrs
    cabo.need(reread["@events"]==a["@events"] and
              all(reread[k]==v for k,v in before.items() if k!="@events"),
              "staging changed source properties or the existing south gate")
    return result


def stage(read,previous,registry,catalog,before,compiler_write):
    ownership()
    foyer.ownership(registry,catalog)
    old=cabo.loads(read(walk.INDEX))
    sandbox=cabo.loads(previous[walk.INDEX])
    cabo.need(set(sandbox)==set(old)|south.IDS and foyer.ID not in sandbox and
              all(sandbox[k]==v for k,v in old.items()) and
              set(previous)=={walk.INDEX,walk.CITY_MAP,"Data/Map8012.rxdata"},
              "unexpected A04z-only predecessor")
    slot,art,fp,prio,evidence=installed_museum(read,old,before,compiler_write)
    _old,outside,cp,_name=cabo.anchor_pallet(read,"installed",expected_open_id=foyer.ID)
    layout=cabo.json_read(cabo.HERE/walk.city.LAYOUT)
    city=cabo.loads(previous[walk.CITY_MAP]).attrs
    cabo.need(city["@tileset_id"]==outside and slot!=outside and
              city["@data"]==cabo.loads(cabo.pack(layout,outside,walk.city.terrain(layout))).attrs["@data"],
              "native city terrain no longer matches A04aa")
    gp=foyer.geometry()
    p=walk.audit(layout,walk.city.terrain(layout),cp,gp,fp,prio)
    lock=cabo.json_read(cabo.HERE/"paldea_a04aa_academy_approach_receipt.json")
    cabo.need(p==lock["proof"],"compiled collisions no longer match the A04aa itinerary")
    hall=cabo.pack({"width":foyer.W,"height":foyer.H},slot,gp)
    title=cabo.RubyObject("RPG::MapInfo",{"@name":b"Academy Entrance Hall","@parent_id":0,
          "@expanded":False,"@scroll_x":foyer.W*16,"@scroll_y":foyer.H*16,
          "@order":max(v.attrs["@order"] for v in sandbox.values())+1})
    index=cabo.serialize({**sandbox,foyer.ID:title})
    cabo.need(cabo.loads(index)=={**sandbox,foyer.ID:title},"Academy changed protected index entries")
    return {**previous,walk.INDEX:index,
            walk.CITY_MAP:overlay(previous[walk.CITY_MAP],walk.city.ID,cp),
            foyer.MAP:overlay(hall,foyer.ID,fp)},art,evidence


def verify_witness(value,nonce,case):
    label=case["case"]
    want=[nonce,MARKER,label,str(south.ATTEMPTS[label]),"92","2","3",
          "8002,26,42","resealed","same_party_wallet_bag_respawn","no_save","no_school_scene"]
    cabo.need(case["decision"]==south.ATTEMPTS[label] and value.splitlines()==want,
              "invalid Academy real walk, touches, closed caps, or profile")
    return dict(case=label, native_steps=92, physical_academy_transfers=2, closed_denials=3,
                return_position=[8002,26,42], school_scene=False)
