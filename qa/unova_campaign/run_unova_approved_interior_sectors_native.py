"""Prove individual approved interior sectors without joining their portals."""
import argparse
import json
import os
from pathlib import Path
import re
import struct
import subprocess

from mount_unova_independent_geometry import build, need, route
from mount_unova_r01_v5 import loads
import mount_unova_late_gyms_static as gyms
import mount_unova_shared_interiors_static as shared
import mount_unova_late_sector_groups_static as floors
import mount_unova_city_annexes_static as annexes
import mount_unova_offgrid_towers_static as ruins
import mount_unova_victory_caves_static as victory
import mount_unova_alder_temple_static as alder
import mount_unova_lenora_basement_static as lenora
import mount_unova_exterior_complexes_static as complexes
import mount_unova_unbound_scratch_static as provisional
import mount_unova_bianca_approved_scratch as bianca
import mount_unova_castle_neutral_scratch as castle
import run_unova_approved_dry_routes_native as native

HERE=Path(__file__).parent
GROUPS={
    "gyms":("skyla","brycen","iris","clay"),
    "caves":("chargestone","twist"),
    "towers":("celestial","elite"),
    "annexes":("annex-pinwheel","annex-cold","annex-castelia","lenora"),
    "victory":("victory",),
    "ruins":("dragonspiral","relic"),
    "league":("alder",),
    "exteriors":tuple("exterior-"+k for k in complexes.SPECS),
    "temporary":(*provisional.CASES,"bianca"),
    "castle":("castle-catalog",),
}


def case_sources(case,stock,w,initial,late):
    selected=None
    area=None
    if case.startswith("exterior-"):
        key=case.removeprefix("exterior-")
        complexes.compose(key,initial,late,stock,w)
        expected=complexes.SPECS[key][0]
        area=complexes.SPECS[key][3]
    elif case in provisional.CASES:
        w=Path(os.environ["RUNNER_TEMP"]).resolve()/("blue-unbound-native-"+case)
        provisional.stage(case,initial,late,stock,w)
        ids=json.loads((w/"id-audit.json").read_bytes())["unclaimed_in_scanned_inputs"]
        expected=dict(zip(provisional.CASES,ids))[case]
        area=case
    elif case=="bianca":
        w=Path(os.environ["RUNNER_TEMP"]).resolve()/"blue-unova-bianca-neutral-native"
        bianca.build(initial,stock,w)
        expected=4078
        area="bianca"
    elif case=="castle-catalog":
        w=Path(os.environ["RUNNER_TEMP"]).resolve()/"blue-castle-neutral-native"
        castle.stage(late,stock,w)
        ids=json.loads((w/"slot-audit.json").read_bytes())["unclaimed_in_scanned_inputs"]
        expected=ids[len(provisional.CASES)]
        need(expected!=4040,"Never use the reserved Castle ID in the neutral QA")
    elif case.startswith("annex-"):
        key=case.removeprefix("annex-")
        annexes.compose(key,initial,stock,w)
        expected=annexes.SPECS[key][0]
        selected=set(annexes.SPECS[key][-1])
    elif case in ruins.GROUPS:
        ruins.compose(case,late,stock,w)
        expected=ruins.GROUPS[case][0]
    elif case=="victory":
        victory.build(initial,late,stock,w)
        expected=4074
        selected={f"unova-victory-road-{n}f" for n in range(1,8)}
    elif case=="alder":
        alder.build(initial,late,stock,w)
        expected=4045
        selected={"unova-liga-recepcao","unova-liga-camara-sob-praca",alder.SLUG}
    elif case=="lenora":
        lenora.build(initial,stock,w)
        expected=4036
        selected={"nacrene-lenora-v1"}
    elif case in gyms.SPECS:
        build(case,stock,w,late,spec=gyms.SPECS[case],layout_adapter=gyms.compiled,late_source=True)
        expected=gyms.SPECS[case][0]
    elif case in shared.GROUPS:
        shared.compose(case,initial,late,stock,w)
        expected=shared.GROUPS[case][0]
    else:
        need(case in floors.GROUPS,"Unrecognized interior")
        floors.compose(case,late,stock,w)
        expected=floors.GROUPS[case][0]
    spec=json.loads((w/"receipt.json").read_bytes())
    mid=spec["mapid"]
    need(mid==expected and mid!=4040 and not spec.get("outside_access_open",False),
         "Incorrect MapID or a world access in a detached interior")
    src={f.relative_to(w/"overlay").as_posix():f.read_bytes()
         for f in (w/"overlay").rglob("*") if f.is_file()}
    mapfile=f"Data/Map{mid}.rxdata"
    control={"Data/MapInfos.rxdata","Data/Tilesets.rxdata","Data/Scripts.rxdata"}
    pngs={f"Graphics/Pictures/UnovaGeometry{mid}QA/{j:03}.png" for j in range(len(spec["pages"]))}
    need(set(src)==control|pngs|{mapfile,f"Graphics/Tilesets/UnovaApprovedGeometry{mid}.png"},
          "Unexpected interior QA file")
    mapdata=loads(src[mapfile])
    width,height=spec["grid"]
    need(not mapdata.attrs["@events"] and mapdata.attrs["@width"]==width and
         mapdata.attrs["@height"]==height,"A detached interior event or size changed")
    tiles=struct.unpack_from(f"<{width*height}H",mapdata.attrs["@data"].data,20)
    walk={(j%width,j//width) for j,t in enumerate(tiles) if t==385}
    need(len(walk)==spec["open_cells"] and all(0<x<width-1 and 0<y<height-1 for x,y in walk),
         "Dry floor doesn't match the authored mask")
    cb=(w/"raster.rb").read_text("utf-8")
    hook=f"Spriteset_Map.prepend(UnovaGeometry{mid}RasterQA)\n"
    need(cb.count(hook)==1,"Unexpected renderer")
    field=(HERE.parent/"mapid_lab/unova_lab_native_fieldwork.rb").read_text("utf-8")
    helper=field[:field.index("  def self.run(config)")]+ "end\n"
    probe=(HERE/"unova_neutral_approved_route_native_probe.rb").read_text("utf-8")
    items={}
    seen=set()
    sectors=spec.get("sectors")
    if spec.get("parts"):
        sectors=[]
        for j,part in enumerate(spec["parts"],1):
            x,y=part["source_bounds_px"][:2]
            cells={(a+x//32+2,b+y//32+2) for a,b in part["review_cells"]}
            need(cells<=walk,"An unassigned interior drifted outside its approved walking mask")
            label=case if len(spec["parts"])==1 else f"{case}-part-{j}"
            sectors.append({"slug":label,"spawn":min(cells),"dry_cells":len(cells),
                            "source_sha256":spec["approved_sha256"]})
    if not sectors:
        sectors=[{"slug":case,"spawn":spec["spawn"],"source_sha256":spec["approved_sha256"],
                  "dry_cells":len(walk),"targets":spec.get("interior_approaches")}]
    for sector in sectors:
        slug=sector.get("slug") or sector.get("sector") or sector.get("approval")
        slug=slug.removesuffix(".png")
        need(re.fullmatch(r"[a-z0-9-]+",slug) is not None and slug not in items,"Unexpected sector name")
        if sector["spawn"] is None:
            need(sector["dry_cells"]==0,"Closed art has an unexpected walkable footprint")
            continue
        spawn=tuple(sector["spawn"])
        accessible=route(walk,spawn)
        need(spawn in accessible and len(accessible)==sector["dry_cells"] and len(accessible)>1 and
             not seen.intersection(accessible),"Sector footprint leaked or has no walking witness")
        seen.update(accessible)
        if sector.get("previous_interior") or (selected is not None and slug not in selected):
            continue
        targets=sector.get("targets")
        if targets is None:
            spot=max(accessible,key=lambda pt:(abs(pt[0]-spawn[0])+abs(pt[1]-spawn[1]),pt))
            targets=[list(spot)]
        need(all(tuple(pt) in accessible and tuple(pt)!=spawn for pt in targets),"Unexpected walking target")
        digest=sector.get("source_sha256",sector.get("approved_sha256"))
        need(re.fullmatch(r"[0-9a-f]{64}",digest) is not None,"Missing approved sector digest")
        config="BLUE_UNOVA_NEUTRAL_ROUTE="+json.dumps([mid,spec["grid"],spawn,targets,len(spec["pages"])])
        main="\n".join((cb.replace(hook,""),helper,config,probe)).encode("utf-8")
        items[slug]=(src,main,{**spec,"approved_sha256":digest,"approved_area":area or slug},targets)
    if spec.get("sectors") or spec.get("parts"):
        need(seen==walk,"An approved confined floor was omitted")
    if selected is not None:
        need(set(items)==selected,"An intended new interior was not selected")
    return items


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--group",choices=tuple(GROUPS),required=True)
    p.add_argument("--only",nargs="+")
    for opt in ("stock","initial","late","mesa","receipt","preflight"):
        p.add_argument("--"+opt,type=Path)
    a=p.parse_args()
    need(all((a.stock,a.initial,a.late)),"Missing inputs")
    if a.preflight:
        work=a.preflight
    else:
        runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
        need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
             os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
             os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
             a.stock.resolve(strict=True)==runner/"blue-mapid-donor" and a.mesa and a.receipt,
             "Not a disposable Windows runner")
        work=runner/("blue-unova-interior-build-"+a.group)
    work.mkdir()
    plans={}
    for case in GROUPS[a.group]:
        for slug,plan in case_sources(case,a.stock,work/case,a.initial,a.late).items():
            need(slug not in plans,"Duplicate approved sector")
            plans[slug]=plan
    selected=a.only or list(plans)
    need(len(set(selected))==len(selected) and set(selected)<=plans.keys(),"Unknown or duplicate retry sectors")
    if a.preflight:
        for slug in selected:
            path=work/(slug+".rb")
            path.write_bytes(plans[slug][1])
            subprocess.run(["ruby","-c",str(path)],check=True)
    else:
        def execute(case,stock,scratch,initial,runner):
            result=native.run_case(case,stock,scratch,initial,runner,prepared=plans[case])
            result["approved_area"]=plans[case][2]["approved_area"]
            return result
        native.run(selected,a.stock,a.initial,a.mesa,a.receipt,case_runner=execute)
