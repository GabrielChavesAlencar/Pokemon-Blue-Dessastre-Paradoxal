"""Native bitmap verification for the sealed Dragonspiral floor and badge sheet."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess

from PIL import Image
import mount_unova_offgrid_towers_static as tower
import mount_unova_gate_and_league_sectors_static as gates
from mount_unova_independent_geometry import need
from mount_unova_r01_v5 import loads
import run_unova_approved_dry_routes_native as native

HERE=Path(__file__).parent
CASES=("dragonspiral-art","badge-gates-art")
MARKER="UNOVA_SEALED_ART_NATIVE_OK"

def assemble(case, stock, work, initial, late):
    if case=="dragonspiral-art":
        tower.compose("dragonspiral",late,stock,work)
    else:
        gates.compose("badges",initial,late,stock,work)
    spec=json.loads((work/"receipt.json").read_bytes())
    mid=spec["mapid"]
    selected=[s for s in spec["sectors"] if s["sector"]=="unova-torre-dragonspiral-5f" or
              s["sector"].startswith("badge-panel-")]
    need(len(selected)==(1 if case=="dragonspiral-art" else 9),"Missing sealed visual")
    src={f.relative_to(work/"overlay").as_posix():f.read_bytes()
         for f in (work/"overlay").rglob("*") if f.is_file()}
    mapfile=f"Data/Map{mid}.rxdata"
    controls={"Data/MapInfos.rxdata","Data/Tilesets.rxdata","Data/Scripts.rxdata"}
    prefix=f"Graphics/Pictures/UnovaGeometry{mid}QA/"
    pages=spec["pages"]
    need(set(src)==controls|{mapfile,f"Graphics/Tilesets/UnovaApprovedGeometry{mid}.png"}|
         {f"{prefix}{i:03}.png" for i in range(len(pages))},"Unexpected visual sandbox files")
    game_map=loads(src[mapfile])
    w,h=spec["grid"]
    need(not game_map.attrs["@events"] and 4040 not in loads(src["Data/MapInfos.rxdata"]),"Story or castle present")
    vals=struct.unpack_from(f"<{w*h}H",game_map.attrs["@data"].data,20)
    samples=[]
    blocked=[]
    for sector in selected:
        x1,y1,x2,y2=sector.get("crop_px") or sector["destination_crop_px"]
        expected=sector["dry_cells"]
        need(expected==(4 if sector["sector"]=="badge-panel-0" else 0),"Protected floor opened")
        inside=[(x,y) for x in range(x1//32,(x2+31)//32) for y in range(y1//32,(y2+31)//32)]
        need(sum(vals[y*w+x]==385 for x,y in inside)==expected,"Visual mask differs from approval")
        blocked.extend((x,y) for x,y in inside if vals[y*w+x]==384)
        picks=[]
        for i,page in enumerate(pages):
            x,y,r,b=page["bounds"]
            l,t,rr,bb=max(x,x1),max(y,y1),min(r,x2),min(b,y2)
            if l>=rr or t>=bb:
                continue
            f=work/"overlay"/f"{prefix}{i:03}.png"
            need(sha256(f.read_bytes()).hexdigest()==page["sha256"],"Paged raster checksum changed")
            with Image.open(f) as im:
                candidates=[(X,Y) for Y in range(t,bb,max((bb-t)//12,1))
                            for X in range(l,rr,max((rr-l)//12,1))]
                colors=set()
                for X,Y in candidates:
                    rgba=im.getpixel((X-x,Y-y))
                    if rgba[-1]==255 and rgba not in colors:
                        picks.append([i,X-x,Y-y,*rgba])
                        colors.add(rgba)
                    if len(colors)>=4:
                        break
        need(len(picks)>=4,"No opaque witnesses for "+sector["sector"])
        samples.append(picks)
    cfg=[mid,spec["grid"],spec["spawn"],len(pages),samples,blocked]
    hook=f"Spriteset_Map.prepend(UnovaGeometry{mid}RasterQA)\n"
    renderer=(work/"raster.rb").read_text("utf-8")
    need(renderer.count(hook)==1,"Unexpected renderer")
    field=(HERE.parent/"mapid_lab/unova_lab_native_fieldwork.rb").read_text("utf-8")
    helper=field[:field.index("  def self.run(config)")]+ "end\n"
    probe=(HERE/"unova_sealed_art_native_probe.rb").read_text("utf-8")
    main="\n".join((renderer.replace(hook,""),helper,"BLUE_UNOVA_SEALED_ART="+json.dumps(cfg),probe)).encode("utf-8")
    return src,main,spec,samples

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=CASES,required=True)
    for n in ("stock","initial","late","mesa","receipt","preflight"):
        p.add_argument("--"+n,type=Path)
    a=p.parse_args()
    need(all((a.stock,a.initial,a.late)),"Missing inputs")
    if a.preflight:
        a.preflight.mkdir()
        _,main,_,_=assemble(a.case,a.stock,a.preflight/"case",a.initial,a.late)
        rb=a.preflight/"main.rb"
        rb.write_bytes(main)
        subprocess.run(["ruby","-c",str(rb)],check=True)
        print("UNOVA_SEALED_ART_PREFLIGHT_OK",a.case)
        return
    def execute(case,stock,work,initial,runner):
        src,main,spec,samples=assemble(case,stock,work,initial,a.late)
        expected=["visual,1",*(str(len(s)) for s in samples)]
        def verify(lines,nonce):
            need(lines==[nonce,MARKER,*expected],"Incomplete sealed visual proof")
        return native.run_case(case,stock,work,initial,runner,prepared=(src,main,spec,None),
                               verifier=verify,marker=MARKER)
    native.run((a.case,),a.stock,a.initial,a.mesa,a.receipt,case_runner=execute)

if __name__=="__main__":
    main()
