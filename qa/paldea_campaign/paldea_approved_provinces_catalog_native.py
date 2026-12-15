"""Test 12 distinct Paldea province exteriors in the native engine without opening story routes."""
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

from mount_approved_south_west_provinces import SITES as SOUTH_WEST
from mount_approved_east_north_provinces import SITES as EAST_NORTH

RECEIPTS=("south-west-provinces-terrain-receipt.json","east-north-provinces-terrain-receipt.json")
MARKER="PALDEA_APPROVED_NATIVE_PROVINCES_TERRAIN_OK"
IDS=set(range(8015,8027))
SITES={mid:(owner,rel,spec[3]) for mid,owner,_,rel,spec in SOUTH_WEST+EAST_NORTH}
TOTAL=12

def label(path):
    m=re.fullmatch(r"exteriores/(\d{2}-paldea-[a-z0-9-]+)/mapa\.png",path)
    require(m,"Unexpected approved exterior: "+path)
    return m[1]

def bind(anchors):
    require(set(SITES)==IDS and len(anchors)==TOTAL and len({r[0] for r in anchors})==TOTAL and
            {tuple(r) for r in anchors}=={(label(rel),mid,*pt) for mid,(_,rel,pt) in SITES.items()},
            "Province inventory or canonical anchor changed")
    native.ANCHORS=anchors
    native.EXTRA=[]
    native.IDS=IDS
    native.MARK=MARKER

def package(base,stock,archive,out):
    base=base.resolve(strict=True)
    stock=stock.resolve(strict=True)
    archive=archive.resolve(strict=True)
    index=json.loads(child(archive,"index.json").read_bytes())["maps"]
    png={v["file"]:(row,v) for row in index for v in row["files"]}
    docs=[native.read(child(base,n)) for n in RECEIPTS]
    require(all(d["new_approved_arts_mounted"]==6 and d["portals"]==0 and not d["campaign_installed"]
                for d in docs),"The two approved geometry receipts are incomplete or not sealed")
    rows=[r for d in docs for r in d["maps"]]
    require(len(rows)==TOTAL and {r["mapid"] for r in rows}==IDS and
            len({r["sha256"] for r in rows})==TOTAL,"A province is absent or double-counted")
    for r in rows:
        mid=r["mapid"]
        _,rel,pt=SITES[mid]
        entry,meta=png[rel]
        require(entry["status"]=="aprovado-visual" and not entry["integrated"] and
                meta["tiles"]==r["grid"] and meta["sha256"]==r["sha256"] and
                meta["sha256"]==native.digest(child(archive,rel)) and
                tuple(r["anchor"])==pt and not r["door_open"],"Archive mismatch or unsealed province: "+rel)
    anchors=sorted((label(SITES[r["mapid"]][1]),r["mapid"],*r["anchor"]) for r in rows)
    bind(anchors)
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require(all([k for k,v in owners.items() if v["id"]==mid]==[f"paldea:sv:{SITES[mid][0]}"] and
                owners[f"paldea:sv:{SITES[mid][0]}"]["owner"]=="paldea" for mid in IDS),"MapID owner changed")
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
                  "files":{},"scenarios":evidence,"approved_art_count":TOTAL}
        for f in sorted(qa.rglob("*")):
            if not f.is_file(): continue
            rel=f.relative_to(qa).as_posix()
            require(native.item(rel),"Unexpected catalog member")
            p=out/rel
            p.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(f,p)
            manifest["files"][rel]=native.digest(p)
        (out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="ascii")
    print("PALDEA_PROVINCES_CATALOG_WALK_PLAN_OK",len(anchors),len(IDS))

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
            f"rows.length=={TOTAL} && rows.map(&:first).uniq.length=={TOTAL}").replace(
            "PALDEA_APPROVED_OPENING_NATIVE_GEOMETRY_OK",MARKER),encoding="utf-8")
        native.__file__=str(folder/"adapter.py")
        native.run(game,fixture,mesa,report)
    data=json.loads(report.read_bytes())
    require(data["approved_arts"]==TOTAL and data["save_files_written"]==0 and not data["campaign_tested"],
            "Wrong runtime scope")

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    modes=a.add_subparsers(dest="mode",required=True)
    p=modes.add_parser("package")
    for k in ("base","stock","archive","out"): p.add_argument(k,type=Path)
    q=modes.add_parser("run")
    for k in ("game","fixture","mesa","report"): q.add_argument(k,type=Path)
    d=a.parse_args()
    if d.mode=="package": package(d.base,d.stock,d.archive,d.out)
    else: run(d.game,d.fixture,d.mesa,d.report)
