"""Isolate and test 18 already assembled Blueberry approved sections in the real Windows engine."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory

from copy import deepcopy
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES
from paldea_cabo_poco import serialize
from mount_approved_cabo_poco_path import ROOT,loads
from stage_approved_opening_art import child,require
import paldea_approved_opening_native as native

RECEIPT="blueberry-caves-and-rooms-receipt.json"
MARKER="PALDEA_APPROVED_NATIVE_BLUEBERRY_CAVES_ROOMS_OK"
IDS={8081,8082,8083,8084,8085}
FILES={f"d{i:02}" for i in range(2,16)}|{"league-club","dormitory","cafeteria","classroom"}
ROOMS={
    "interiores/29-blueberry-clube-liga/mapa.png":"league-club",
    "interiores/30-blueberry-dormitorio-jogador/mapa.png":"dormitory",
    "interiores/31-blueberry-cafeteria/mapa.png":"cafeteria",
    "interiores/32-blueberry-sala-1-4/mapa.png":"classroom",
}

def label(path):
    if path in ROOMS:
        return ROOMS[path]
    m=re.fullmatch(r"cavernas/(d\d{2})-[a-z0-9-]+/mapa\.png",path)
    require(m and m[1] in FILES,"Unexpected approved sector: "+path)
    return m[1]

def bind(anchors):
    require({x[0] for x in anchors}==FILES and len(anchors)==18 and {x[1] for x in anchors}==IDS,
            "Sector inventory changed")
    native.ANCHORS=anchors
    native.EXTRA=[]
    native.IDS=IDS
    native.MARK=MARKER

def package(base,stock,out):
    doc=native.read(child(base,RECEIPT))
    require(doc["new_approved_arts_mounted"]==18 and doc["portals"]==0 and not doc["campaign_installed"],
            "Blueberry sections do not have their approved geometry receipt")
    rows=doc["maps"]
    anchors=sorted((label(s["file"]),row["mapid"],s["anchor"][0],s["anchor"][1])
                   for row in rows for s in row["sectors"])
    bind(anchors)
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require(all(len([x for x in owners.values() if x["id"]==mid and x["owner"]=="paldea"])==1 for mid in IDS),
            "MapID owner changed")
    require(not out.exists(),"Expected fresh artifact")
    out.mkdir()
    with TemporaryDirectory(dir=out.parent) as td:
        qa=Path(td)
        for path in ("Data","Graphics/Tilesets","Graphics/Pictures"): (qa/path).mkdir(parents=True)
        names=["MapInfos.rxdata","Tilesets.rxdata"]
        raw=[child(stock,"Data/"+n).read_bytes() for n in names]
        i0,t0=map(loads,raw)
        i,t=(loads(child(base,"Data/"+n).read_bytes()) for n in names)
        require(IDS.isdisjoint(i0) and IDS<=set(i) and all(i[k]==v for k,v in i0.items()) and t[:len(t0)]==t0,
                "Donor records drifted")
        reduced_info=dict(i0)
        reduced_tiles=list(t0)
        raster=child(base,"raster.rb").read_text(encoding="utf-8")
        prefix,sep,body=raster.partition("}.freeze\n")
        require(sep and prefix.startswith("BLUE_PALDEA_RASTER_PLAN={"),"Invalid raster script")
        reduced_plan=[]
        for mid in sorted(IDS):
            n=f"Data/Map{mid}.rxdata"
            m,shape,_=read_cells(child(base,n).read_bytes())
            require(not m.attrs["@events"] and not m.attrs["@encounter_list"] and m.attrs["@tileset_id"]>=len(t0),
                    "Independent terrain cannot include playable events")
            reduced_info[mid]=i[mid]
            tile=deepcopy(t[m.attrs["@tileset_id"]])
            tile.attrs["@id"]=len(reduced_tiles)
            m.attrs["@tileset_id"]=tile.attrs["@id"]
            reduced_tiles.append(tile)
            (qa/n).write_bytes(serialize(m,EVENT_CLASSES))
            row=re.findall(rf"(?m)^{mid}=>(\[.*\])(?=,?$)",prefix)
            require(len(row)==1 and json.loads(row[0])[:2]==list(shape),"Raster dimensions changed")
            reduced_plan.append(f"{mid}=>"+row[0])
            chars=f"Graphics/Tilesets/PaldeaApprovedGeometry{mid}.png"
            pics=f"Graphics/Pictures/PaldeaApproved{mid}"
            shutil.copy2(child(base,chars),qa/chars)
            shutil.copytree(base/pics,qa/pics)
        (qa/"Data"/names[0]).write_bytes(serialize(reduced_info))
        (qa/"Data"/names[1]).write_bytes(serialize(reduced_tiles))
        (qa/"raster.rb").write_text("BLUE_PALDEA_RASTER_PLAN={\n"+",\n".join(reduced_plan)+sep+body,encoding="utf-8")
        (qa/"paldea-opening-starter.rb").write_text("# Terrain-only QA: no campaign script injection.\n",encoding="ascii")
        evidence=[native.route(qa,*anchor) for anchor in anchors]
        manifest={"version":1,"source":os.environ["GITHUB_SHA"],"donor":native.REV,
                  "files":{},"scenarios":evidence,"approved_art_count":18}
        for f in sorted(qa.rglob("*")):
            if not f.is_file(): continue
            rel=f.relative_to(qa).as_posix()
            require(native.item(rel),"Unexpected catalog member")
            p=out/rel
            p.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(f,p)
            manifest["files"][rel]=native.digest(p)
        (out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="ascii")
    print("PALDEA_BLUEBERRY_CATALOG_WALK_PLAN_OK",len(anchors),len(IDS))

def run(game,fixture,mesa,report):
    doc=native.read(fixture/"manifest.json")
    bind([(s[0],s[1],s[4],s[5]) for s in doc["scenarios"]])
    # Reuse the exact engine witness. Only the expected cohort size and
    # receipt marker differ; the test is still nonce-bound and save-free.
    base=Path(native.__file__).with_name(native.SCRIPT).read_text(encoding="utf-8")
    require(base.count("rows.length==19 && rows.map(&:first).uniq.length==19")==1 and base.count(native.MARK)==0 and
            base.count("PALDEA_APPROVED_OPENING_NATIVE_GEOMETRY_OK")==1,"Native verifier changed, review first")
    with TemporaryDirectory(dir=Path(os.environ["RUNNER_TEMP"])) as d:
        folder=Path(d)
        (folder/native.SCRIPT).write_text(base.replace("rows.length==19 && rows.map(&:first).uniq.length==19",
            "rows.length==18 && rows.map(&:first).uniq.length==18").replace(
            "PALDEA_APPROVED_OPENING_NATIVE_GEOMETRY_OK",MARKER),encoding="utf-8")
        native.__file__=str(folder/"adapter.py")
        native.run(game,fixture,mesa,report)
    data=json.loads(report.read_bytes())
    require(data["approved_arts"]==18 and data["save_files_written"]==0 and not data["campaign_tested"],
            "Wrong runtime scope")

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    modes=a.add_subparsers(dest="mode",required=True)
    p=modes.add_parser("package")
    for k in ("base","stock","out"): p.add_argument(k,type=Path)
    q=modes.add_parser("run")
    for k in ("game","fixture","mesa","report"): q.add_argument(k,type=Path)
    d=a.parse_args()
    if d.mode=="package": package(d.base,d.stock,d.out)
    else: run(d.game,d.fixture,d.mesa,d.report)
