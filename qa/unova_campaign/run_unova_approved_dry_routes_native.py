"""Test approved dry corridors in fresh scratch profiles without opening exits."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import subprocess

from mount_unova_independent_geometry import build, need
import mount_unova_three_approved_corridors as early
import mount_unova_route7_to_9_static as mid
import mount_unova_route10_to_12_static as late
import mount_unova_route13_to_16_static as coast
import mount_unova_route17_18_village_mistralton as shores
import mount_unova_city_and_yard_static as yards
import mount_unova_midwestern_cities_static as cities
import mount_unova_gym_entrances_static as entrances
import mount_unova_frontiers_static as frontiers
import mount_unova_offshoots_static as offshoots
import mount_unova_optional_exteriors_static as optional
from run_unova_approved_opening_batch import native

HERE=Path(__file__).parent
MARKER="UNOVA_NEUTRAL_APPROVED_ROUTE_NATIVE_OK"
GROUPS={"early":("r05","r06","r07"),"middle":("r08","r09","r10"),"late":("r11","r12"),
        "coast":("r13","r14","r15"),"forest":("r16","r17","r18"),"town":("village","mistralton"),
        "yards":tuple(yards.SPECS),"cities":tuple(cities.SPECS),"entrances":tuple(entrances.SPECS),
        "frontiers":tuple(frontiers.SPECS),"offshoots":tuple(offshoots.SPECS),
        "optional":tuple(optional.SPECS),"approaches":("nacrene","pinwheel","skyarrow")}


def assemble(case,stock,work,archive):
    source=next((mod for mod in (early,mid,late,coast,shores,yards,cities,entrances,frontiers,offshoots,optional) if case in mod.SPECS),None)
    if source:
        build(case,stock,work,archive,spec=source.SPECS[case],layout_adapter=source.compiled)
    else:
        need(case in ("r05","skyarrow"),"Unknown neutral area")
        build(case,stock,work,archive)
    spec=json.loads((work/"receipt.json").read_bytes())
    id=spec["mapid"]
    targets=spec.get("interior_approaches") or ([[18,2]] if case=="skyarrow" else [spec.get("far_apron")])
    expected_id=source.SPECS[case][0] if source else ({'r05':4050,'skyarrow':4065}[case])
    need(id==expected_id and all(t and t!=spec["spawn"] for t in targets),"Orphan waypoint or wrong MapID")
    cb=(work/"raster.rb").read_text("utf-8")
    hook=f"Spriteset_Map.prepend(UnovaGeometry{id}RasterQA)\n"
    need(cb.count(hook)==1,"Unexpected renderer hook")
    field=(HERE.parent/"mapid_lab/unova_lab_native_fieldwork.rb").read_text("utf-8")
    helper=field[:field.index("  def self.run(config)")]+ "end\n"
    config="BLUE_UNOVA_NEUTRAL_ROUTE="+json.dumps([id,spec["grid"],spec["spawn"],targets,len(spec["pages"])])
    ruby=(HERE/"unova_neutral_approved_route_native_probe.rb").read_text("utf-8")
    main="\n".join((cb.replace(hook,""),helper,config,ruby)).encode("utf-8")
    sources={f.relative_to(work/"overlay").as_posix():f.read_bytes()
             for f in (work/"overlay").rglob("*") if f.is_file()}
    control={"Data/MapInfos.rxdata","Data/Tilesets.rxdata","Data/Scripts.rxdata"}
    expected=control | {f"Data/Map{id}.rxdata",f"Graphics/Tilesets/UnovaApprovedGeometry{id}.png"} | {
        f"Graphics/Pictures/UnovaGeometry{id}QA/{j:03}.png" for j in range(len(spec["pages"]))}
    need(set(sources)==expected,"Unexpected route fixture files")
    return sources,main,spec,targets


def run_case(case, stock, work, archive, runner, prepared=None, verifier=None, marker=MARKER):
    src,main,spec,targets=prepared if prepared is not None else assemble(case,stock,work,archive)
    src=src.copy()
    controls={"Data/MapInfos.rxdata","Data/Tilesets.rxdata","Data/Scripts.rxdata"}
    paths={rel:stock/rel for rel in src}
    need(all(path.is_file()==(rel in controls) for rel,path in paths.items()),"Route fixture would overwrite stock")
    originals={rel:paths[rel].read_bytes() for rel in controls}
    src["Data/Scripts.rxdata"]=native.patch(originals["Data/Scripts.rxdata"],main)
    profile=runner/("blue-unova-route-profile-"+case)
    profile.mkdir()
    for d in ("appdata","localappdata","saves"):
        (profile/d).mkdir()
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(t in k.upper() for t in ("TOKEN","SECRET"))}
    env.update(BLUE_MAPID_PROFILE=str(profile),BLUE_MAPID_NONCE=nonce,USERPROFILE=str(profile),
               APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"localappdata"),
               GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    try:
        for rel,path in paths.items():
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(src[rel])
        log=profile/"native.log"
        with log.open("xb") as output:
            rc=subprocess.run([str(stock/"Game.exe")],cwd=stock,env=env,stdout=output,
                stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=180).returncode
        proof=profile/"proof.txt"
        if rc!=0 or not proof.is_file():
            err=profile/"error.txt"
            raise RuntimeError((err if err.is_file() else log).read_text("utf-8",errors="replace")[-5000:])
        lines=proof.read_text("utf-8").splitlines()
        if verifier is not None:
            verifier(lines,nonce)
        else:
            last=",".join(map(str,[spec["mapid"],*targets[-1]]))
            need(lines[:3]==[nonce,MARKER,last] and len(lines)==3+len(targets) and
                 all(tuple(map(int,row.split(",")[:2]))==tuple(p) and int(row.split(",")[-1])>0
                     for row,p in zip(lines[3:],targets)),"Incomplete route witness")
        need(all(p.read_bytes()==src[rel] for rel,p in paths.items()),"Engine mutated route input")
        print(marker,case,spec["mapid"],flush=True)
        return {"case":case,"id":spec["mapid"],"approved_sha256":spec["approved_sha256"],"native":lines[2:]}
    finally:
        for rel,path in paths.items():
            if rel in originals:
                path.write_bytes(originals[rel])
            elif path.is_file():
                path.unlink()


def run(cases,stock,archive,mesa,receipt,case_runner=run_case):
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    stock=stock.resolve(strict=True)
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
         stock==runner/"blue-mapid-donor" and receipt.parent.resolve()==runner and not receipt.exists(),
         "Only disposable hosted Unova QA")
    need(subprocess.check_output(["git","-C",str(stock),"rev-parse","HEAD"],text=True).strip()==native.DONOR,
         "Wrong pinned engine")
    unchanged={p:sha256(p.read_bytes()).digest() for p in (stock/"Data").glob("Map*.rxdata")
               if re.fullmatch(r"Map[0-9]+\.rxdata",p.name)}
    need(len(unchanged)==207,"Wrong stock map count")
    for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        f=mesa/"x64"/name
        if f.is_file(): (stock/name).write_bytes(f.read_bytes())
    need((stock/"opengl32.dll").is_file(),"Missing verified Mesa")
    passed,errors=[],{}
    for case in cases:
        try:
            passed.append(case_runner(case,stock,runner/("blue-unova-neutral-"+case),archive,runner))
        except Exception as error:
            errors[case]=str(error)
            print("UNOVA_NEUTRAL_ROUTE_NATIVE_FAILED",case,str(error),flush=True)
    need(all(sha256(f.read_bytes()).digest()==h for f,h in unchanged.items()),"Stock map changed")
    receipt.write_text(json.dumps({"approved_routes_passed":passed,"failed":errors,
         "campaign_changed":False,"user_saves_used":False},indent=2)+"\n",encoding="utf-8")
    need(not errors,"Route proofs failed: "+", ".join(errors))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--group",choices=tuple(GROUPS),required=True)
    p.add_argument("--only",nargs="+")
    for n in ("stock","archive","mesa","receipt","preflight"):
        p.add_argument("--"+n,type=Path)
    a=p.parse_args()
    cases=a.only or GROUPS[a.group]
    need(len(set(cases))==len(cases) and set(cases)<=set(GROUPS[a.group]),"Unknown or duplicate case")
    if a.preflight:
        a.preflight.mkdir()
        for case in cases:
            work=a.preflight/case
            _,main,_,_=assemble(case,a.stock,work,a.archive)
            rb=work/"main.rb"
            rb.write_bytes(main)
            subprocess.run(["ruby","-c",str(rb)],check=True)
    else:
        run(cases,a.stock,a.archive,a.mesa,a.receipt)
