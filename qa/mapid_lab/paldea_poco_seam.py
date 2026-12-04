"""A02b: produce a two-event Cabo/Poco QA overlay, never install it."""
from copy import deepcopy
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile

import paldea_cabo_poco as cabo
import paldea_poco_path as poco
from build_johto_events import EVENT_CLASSES, event_page, ruby

INDEX="Data/MapInfos.rxdata"
SPEC="paldea_poco_seam_spec.json"
IDS={8000,8028}
OUT_MARKER="MAPID_PALDEA_A02B_TWO_WAY_SCRATCH_RECIPE_OK"
EXPECTED_NATIVE={
    "cabo_poco": {"run":47251389067,"commit":"1af8126b2f9422c9a94a54aa63e409c24fcad6cb"},
    "poco_path": {"run":47309161412,"commit":"c71ef5fccfd82ce95db073fc001678287a7d838b"},
}
EDGES=(
    {"source":8000,"destination":8028,"approach":[18,2],"threshold":[18,1],"arrival":[15,30],"direction":8},
    {"source":8028,"destination":8000,"approach":[15,30],"threshold":[15,31],"arrival":[18,2],"direction":2},
)
CAPS=(
    {"source":8028,"approach":[22,1],"blocked":[22,0],"role":"south_province_area_one"},
    {"source":8028,"approach":[33,18],"blocked":[34,18],"role":"inlet_grotto_story_descent"},
    {"source":8000,"approach":[18,1],"blocked":[18,0],"role":"physical_north_bound"},
)
EVENT=1
# Matches Kanto passage mask bits down,left,right,up.
MASK={2:(0,1,1,8),4:(-1,0,2,4),6:(1,0,4,2),8:(0,-1,8,1)}
CAP_TILE=1668


def validate(spec):
    cabo.need(spec.get("schema")=="blue-mapid-paldea-a02b-two-way-fixture-v1" and
         spec.get("scope")=="scratch_only_no_active_delivery" and spec.get("native_approach_proofs")==EXPECTED_NATIVE,
         "native approach proof or scratch scope mismatch")
    e=spec.get("edges",[])
    cabo.need(len(e)==2 and {r["source"] for r in e}==IDS and {r["destination"] for r in e}==IDS,
              "unowned endpoint or extra/duplicate transfer")
    prior=sorted(e,key=lambda r:r["source"])
    a,b=prior
    cabo.need(a["source"]==b["destination"] and b["source"]==a["destination"] and
        a["arrival"]==b["approach"] and b["arrival"]==a["approach"] and
        a["arrival"]!=b["threshold"] and b["arrival"]!=a["threshold"] and
        {r["direction"] for r in e}=={2,8},"missing true reverse or instant retrigger")
    cabo.need(tuple(prior)==EDGES and tuple(spec.get("retained_caps",[]))==CAPS,
              "unreviewed threshold, direction or unrelated cap")
    return prior


def point(shape,x,y):
    w,h=shape
    cabo.need(type(x) is int and type(y) is int and 0<=x<w and 0<=y<h,"point outside map")
    return x+y*w


def can_step(data,shape,passage,at,direction):
    w,h=shape
    dx,dy,out,into=MASK[direction]
    x,y=at
    nx,ny=x+dx,y+dy
    if not (0<=nx<w and 0<=ny<h):
        return False
    p,q=point(shape,x,y),point(shape,nx,ny)
    area=w*h
    return all(not (lo and passage[lo]&out) and not (hi and passage[hi]&into)
        for lo,hi in ((data[p+i*area],data[q+i*area]) for i in range(3)))


def unpack_map(raw):
    obj=cabo.loads(raw)
    attr=cabo.obj(obj,"RPG::Map")
    shape=attr["@width"],attr["@height"]
    return obj,shape,list(cabo.table(attr["@data"],3,*shape,3))


def overlay_one(raw,edge,passage):
    m,shape,cells=unpack_map(raw)
    before=deepcopy(m)
    cabo.need(not m.attrs["@events"] and not m.attrs["@encounter_list"],"unexpected prior event or encounter")
    w,h=shape
    dx,dy,_,_=MASK[edge["direction"]]
    at=edge["approach"]
    threshold=edge["threshold"]
    cabo.need([at[0]+dx,at[1]+dy]==threshold and not can_step(cells,shape,passage,at,edge["direction"]),
              "original cap was not adjacent and locked")
    cell=point(shape,*threshold)
    overlay_index=w*h+cell
    cabo.need(cells[overlay_index]==CAP_TILE and cells[cell+2*w*h]==0 and
         cells[cell] and not passage[cells[cell]]&15,"threshold contains unreviewed terrain")
    cells[overlay_index]=0
    cabo.need(can_step(cells,shape,passage,at,edge["direction"]),"touch step remains blocked")
    packed=struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells)
    m.attrs["@data"]=cabo.RubyData("Table",packed)
    target=edge["destination"]
    x,y=edge["arrival"]
    page=event_page(warp=(target,x,y),touch=True)
    page.attrs["@list"][0].attrs["@parameters"]=[0,target,x,y,edge["direction"],0]
    m.attrs["@events"]={EVENT:ruby("RPG::Event",id=EVENT,name=b"QA Paldea A02b Player Touch",
                              x=threshold[0],y=threshold[1],pages=[page])}
    body=cabo.serialize(m,EVENT_CLASSES)
    native,_,new_cells=unpack_map(body)
    original=cabo.table(before.attrs["@data"],3,*shape,3)
    cabo.need([i for i,(a,b) in enumerate(zip(original,new_cells)) if a!=b]==[overlay_index],
              "candidate changed another terrain tile")
    cabo.need({k:v for k,v in native.attrs.items() if k not in ("@data","@events")}==
         {k:v for k,v in before.attrs.items() if k not in ("@data","@events")},"candidate changed map metadata")
    ev=native.attrs["@events"]
    cabo.need(set(ev)=={EVENT},"candidate added extra events")
    ev=ev[EVENT].attrs
    cabo.need(ev["@id"]==EVENT and [ev["@x"],ev["@y"]]==threshold and len(ev["@pages"])==1,"bad touch event")
    pg=ev["@pages"][0].attrs
    cond=pg["@condition"].attrs
    cabo.need(pg["@trigger"]==1 and pg["@through"] and not any(cond[k] for k in
         ("@switch1_valid","@switch2_valid","@variable_valid","@self_switch_valid")),
         "touch event gained external state")
    cmds=[(x.attrs["@code"],x.attrs["@parameters"]) for x in pg["@list"]]
    cabo.need(cmds==[(201,[0,target,x,y,edge["direction"],0]),(0,[])],"only one direct transfer is allowed")
    return body


def prepare(read_file,mode,spec,reg,candidate,cabo_spec,poco_spec):
    edges=validate(spec)
    data={}
    prior=cabo.loads(read_file(INDEX))
    _,_,passages,_=cabo.anchor_pallet(read_file,mode)
    f,p=cabo.stage_payload(read_file,mode,cabo_spec,reg,candidate)
    data.update(f)
    lookup=lambda rel:data[rel] if rel in data else read_file(rel)
    f,r=poco.prepare(lookup,mode,poco_spec,reg,candidate)
    data.update(f)
    expected_a=cabo_spec["landmarks"]
    expected_b=poco_spec["landmarks"]
    cabo.need(expected_a["poco_path_approach"]==edges[0]["approach"] and
         expected_a["poco_path_seal"]==edges[0]["threshold"] and
         expected_b["arrival_from_cabo_poco"]==edges[1]["approach"],"audited ground roles changed")
    index=cabo.loads(data[INDEX])
    cabo.need(set(index)==set(prior)|IDS and all(index[k]==v for k,v in prior.items()),
              "candidate rewrote a protected index entry")
    shapes={}
    for edge in edges:
        name=f"Data/Map{edge['source']}.rxdata"
        data[name]=overlay_one(data[name],edge,passages)
        _,shape,values=unpack_map(data[name])
        shapes[edge["source"]]=(shape,values)
    for cap in CAPS:
        a,b=cap["approach"],cap["blocked"]
        direc=next(d for d,(dx,dy,_,_) in MASK.items() if [a[0]+dx,a[1]+dy]==b)
        shape,values=shapes[cap["source"]]
        cabo.need(not can_step(values,shape,passages,a,direc),"unrelated cap opened")
    return data,{
        "marker":OUT_MARKER,"edges":edges,"retained_caps":list(CAPS),
        "sealed_candidate_hashes":[p["map_sha256"],r["map_sha256"]],
        "scratch_hashes":{name:hashlib.sha256(raw).hexdigest() for name,raw in data.items()},
        "old_index_entries_preserved":len(prior),"native_roundtrip_tested":False,
        "main_or_installer_updated":False,"live_transfers_activated":False,
    }


def local_inputs():
    return [cabo.json_read(cabo.HERE/name) for name in (
        SPEC,"extended_registry.json","paldea_lab_candidate.json","paldea_cabo_poco_layout.json",
        "paldea_poco_path_layout.json")]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kanto-root",type=Path,required=True)
    parser.add_argument("--mode",choices=("source","installed"),required=True)
    parser.add_argument("--out",type=Path,required=True)
    a=parser.parse_args()
    root,out=a.kanto_root.resolve(strict=True),a.out.resolve()
    cabo.need(not os.path.lexists(a.out) and not out.is_relative_to(root) and not root.is_relative_to(out)
         and all(not os.path.lexists(root/f"Data/Map{i}.rxdata") for i in IDS),
         "scratch stage must be separate and map slots unoccupied")
    files,proof=prepare(lambda rel:cabo.read(root,rel),a.mode,*local_inputs())
    with tempfile.TemporaryDirectory(prefix=".blue-paldea-scratch-seam-",dir=out.parent) as work:
        stage=Path(work)/"payload"
        (stage/"Data").mkdir(parents=True)
        for name,raw in files.items():
            (stage/name).write_bytes(raw)
        with (stage/"receipt.json").open("x",encoding="utf8") as f:
            json.dump(proof,f,indent=2)
            f.write("\n")
        cabo.need(not os.path.lexists(out),"stage became occupied")
        stage.rename(out)
    print(OUT_MARKER)


if __name__=="__main__":
    main()
