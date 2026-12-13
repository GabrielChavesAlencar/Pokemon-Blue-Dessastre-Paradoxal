"""All six opening maps in a scratch package; no Center MapID assigned.

Known signed cap pairs are authored in RPGXP format. Center's unfinished
reciprocal door waits for target-occupancy checks and has no transfer command.
"""
import json,sys
from pathlib import Path
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_wedgehurst_center_stage as center
import galar_g02_sonia_native_pages as sonia
import galar_g02_route2_layered_draft as route
import galar_g02_magnolia_layers as magnolia

KNOWN=(
 ("to_route2","town",7251,(55,5),(54,5),6,"route2",(8,40),8,7012),
 ("from_route2","route2",7252,(8,41),(8,40),2,"town",(54,5),4,7001),
 ("to_magnolia","route2",7253,(42,11),(42,12),8,"magnolia",(11,16),8,7025),
 ("from_magnolia","magnolia",7254,(11,17),(11,16),2,"route2",(42,12),2,7012))
SYMBOLIC_CENTER={"town":{"draft_event_id":7243,"cap":[38,21],"approach":[38,22],"facing":8},
    "center":{"draft_event_id":7244,"cap":[14,16],"approach":[14,15],"facing":2,"destination_id":None}}
DIR_MASK={2:1,4:2,6:4,8:8}

def action_pair(key,eid,cap,id_,arrival,new_face):
    cond=("defined?(BlueGalarWedgehurstChapter) && BlueGalarWedgehurstChapter.active && "+
                "BlueGalarWedgehurstChapter.active.authorize_native_door!(:%s, self)"%key).encode()
    return sonia.action(eid,*cap,"GALAR_G01I_"+key.upper(),[
        sonia.cmd(111,0,12,cond),sonia.cmd(201,1,0,id_,*arrival,new_face,0),
        sonia.cmd(0,1),sonia.cmd(412,0),sonia.cmd(0,0)])

def hop_page():
    command=("c=defined?(BlueGalarWedgehurstChapter) && BlueGalarWedgehurstChapter.active; "+
       "if c; c.hop_center!(self) do; "+
       "q=pbMessage('Quer conhecer o Centro Pokémon?'.dup,['Quero'.dup,'Agora não'.dup],-1); "+
       "case q; when 0; pbMessage('Aqui você pode curar sua equipe e comprar itens para a viagem.'.dup); :explained; "+
       "when 1; :declined; else; nil; end; end; end").encode()
    # Reuse existing scratch Hop art in the later Windows runner. No asset
    # goes live from this writer and the reader will reject missing art.
    return sonia.action(7282,14,10,"GALAR_G01I_HOP_CENTER",[sonia.cmd(355,0,command),sonia.cmd(0,0)],
                        "trainer_BLUE_GALAR_HOP_QA")

def check_cell(raw,role,cap,stand,facing):
    m=lab.gon.loads(raw)
    _,ids=lab.gon.table_values(m.attrs["@data"])
    b=lab.gon.table_values(role.attrs["@passages"])[1]
    w,h=m.attrs["@width"],m.attrs["@height"]
    def flags(pos):
        x,y=pos
        lab.need(0<=x<w and 0<=y<h,"contact was not in the approved room")
        return [b[ids[i*w*h+y*w+x]]&15 for i in range(3) if ids[i*w*h+y*w+x]]
    sealed,adj=flags(cap),flags(stand)
    lab.need(sealed and adj and all(q==15 for q in sealed) and all(q!=15 and (q&DIR_MASK[facing]) for q in adj),
       "Action door cap/standing bit is not safe")

def stage(outside,inside,archive,out):
    lab.need(not out.exists() and out.parent.is_dir() and not out.resolve().is_relative_to(lab.gon.ROOT),
       "require new runner scratch")
    out.mkdir()
    opening=out/"base_opening";school=out/"center";paths=out/"route2";house=out/"magnolia"
    sonia.stage(outside,inside,archive,opening)
    center.stage(outside,inside,archive,school)
    route.stage(outside,archive,paths)
    magnolia.stage(inside,archive,house)
    role_paths={"lab":opening/"laboratory/Data/Tilesets.rxdata","center":school/"candidate-role.rxdata",
             "route2":paths/"route2-role.rxdata","magnolia":house/"magnolia-role.rxdata"}
    catalog=lab.gon.loads((opening/"opening/Data/Tilesets.rxdata").read_bytes())
    layers={k:lab.gon.loads(p.read_bytes())[1] for k,p in role_paths.items()}
    layers.update(r01=catalog[2],town=catalog[3])
    maps={"r01":(opening/"opening/Data/Map7011.rxdata").read_bytes(),
          "town":(opening/"Map7001.candidate.rxdata").read_bytes(),
          "lab":(opening/"Map7024.candidate.rxdata").read_bytes(),
          "center":(school/"center-candidate.rxdata").read_bytes(),
          "route2":(paths/"route2-candidate.rxdata").read_bytes(),
          "magnolia":(house/"magnolia-candidate.rxdata").read_bytes()}
    events={k:{} for k in maps}
    pairs={}
    for key,src,eid,cap,stand,face,dst,at,new_face,id_ in KNOWN:
        check_cell(maps[src],layers[src],cap,stand,face)
        events[src][eid]=action_pair(key,eid,cap,id_,at,new_face)
        pairs[key]=dict(source=src,id=eid,cap=cap,approach=stand,face=face,destination=dst,
                        arrival=at,arrival_face=new_face,map_id=id_)
    for role,row in SYMBOLIC_CENTER.items():
        check_cell(maps[role],layers[role],row["cap"],row["approach"],row["facing"])
    events["center"][7282]=hop_page()
    payload={}
    for tag,raw in maps.items():
        if events[tag]:raw=sonia.mount_only_pages(raw,events[tag])
        m=lab.gon.loads(raw)
        if tag in role_paths:
            role=layers[tag]
            role.attrs["@id"]=len(catalog)
            m.attrs["@tileset_id"]=len(catalog)
            catalog.append(role)
        payload[tag]=lab.gon.serialize(m,extra_classes=sonia.RULES)
    sizes={k:len(v) for k,v in payload.items()}
    for t,raw in payload.items():(out/(t+".candidate.rxdata")).write_bytes(raw)
    expected={"r01":[],"town":[7241,7251],"lab":[7242,7281],"center":[7282],
              "route2":[7252,7253],"magnolia":[7254]}
    for t,raw in payload.items():
        m=lab.gon.loads(raw);lab.need(sorted(m.attrs["@events"])==expected[t] and
             m.attrs["@tileset_id"]==layers[t].attrs["@id"] and m.attrs["@encounter_list"]==[],
             "unexpected native events, tileset slot or registered encounters")
    (out/"combined-catalog.rxdata").write_bytes(lab.gon.serialize(catalog))
    report={"schema":"mapid-galar-g02-all-six-scratch-bundle-v1","maps_count":len(payload),"sizes":sizes,
       "sha256":{k:lab.sha(v) for k,v in payload.items()},"only_draft_event_ids":expected,"known_actions":pairs,
       "center_pair_unassigned":SYMBOLIC_CENTER,"center_actor_requires_approved_asset":True,
       "active_warps":0,"runtime":False,"encounters":0,"installer":False}
    (out/"receipt.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print("MAPID_GALAR_G02_ALL_SIX_SCRATCH_BUNDLE_OK maps=6 authored_pages=8 center_map_id=unassigned native=false")

if __name__=="__main__":
    if len(sys.argv)!=5:raise SystemExit("usage: g02-six-maps OUTSIDE INTERIORS DONOR_RAR FRESH_SCRATCH")
    stage(*map(Path,sys.argv[1:]))
