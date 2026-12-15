"""Print a bounded source-only audit of Paldea Titan and lab floor cells."""
import argparse
from collections import Counter
from pathlib import Path
import json
from compose_approved_opening_transfers import read_cells
from mount_approved_gym_towns import crop
from stage_approved_opening_art import child

PINS={
  8018:("exteriores/22-paldea-west-area-1/mapa.png",(10,56,19,74)),
  8023:("exteriores/21-paldea-east-area-3/mapa.png",(39,72,19,44)),
  8036:("exteriores/38-lago-casseroya/mapa.png",(23,63,19,55)),
  8030:("interiores/20-farol-poco-path-laboratorio/mapa.png",(7,28,6,21)),
  8028:("exteriores/32-poco-path/mapa.png",(18,31,4,14)),
}
ROAD={(198,171,114),(145,125,88),(181,155,104),(203,176,132),(178,160,128)}
def sig(tile):
    if sum(rgb in ROAD for rgb in tile)>=48:return "+"
    if sum(g>r+10 and (g>b+10) and b<140 for r,g,b in tile)>=55:return "g"
    if sum(b>r+18 and g>r+10 and b>=g for r,g,b in tile)>=58:return "~"
    if sum(120<=r<=225 and 0<r-g<32 and 12<g-b<62 for r,g,b in tile)>=55:return "s"
    return "#"
def report(base,archive):
    index=json.loads(child(archive,"index.json").read_bytes())["maps"]
    for mid,(name,(xmin,xmax,ymin,ymax)) in PINS.items():
        m,(w,h),layer=read_cells(child(base,f"Data/Map{mid}.rxdata").read_bytes())
        image,meta=crop(archive,index,name)
        image=image.convert("RGB")
        occupied={(e.attrs["@x"],e.attrs["@y"]):i for i,e in m.attrs["@events"].items()}
        print(f"TITAN_MAP {mid} grid={w},{h} art={meta['tiles']} e={occupied}")
        print("     "+"".join(str(x//10%10) for x in range(xmin,xmax+1)))
        print("     "+"".join(str(x%10) for x in range(xmin,xmax+1)))
        hist=Counter()
        for y in range(ymin,ymax+1):
            row=[]
            for x in range(xmin,xmax+1):
                if x>=meta["tiles"][0] or y>=meta["tiles"][1]:
                    row.append("?")
                    continue
                tiles=[image.getpixel((x*32+i,y*32+j)) for i in range(4,29,3) for j in range(4,29,3)]
                hist.update(tiles)
                row.append("E" if (x,y) in occupied else "." if layer[x+y*w]==385 else sig(tiles))
            print(f"{y:3d}: "+"".join(row))
        print(f"TITAN_COLORS {mid} {hist.most_common(18)}")
    p=json.loads(child(base,"provincial-caves-and-eatery-receipt.json").read_bytes())
    for m in p["maps"]:
        if m["mapid"] in (8018,8023,8036):
            print("DEN",m["mapid"],[(s["file"],s["anchor"],s["offset"]) for s in m["sectors"]])
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--archive",type=Path,required=True)
    a=p.parse_args()
    report(a.base.resolve(strict=True),a.archive.resolve(strict=True))
