"""Strict post-finale survey of already native Apple Hills and Reveler's Road dry habitats."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from stage_approved_cove_descent import samples
from stage_approved_kitakami_signs import SITES, GRASS, PATH, TALL
from stage_approved_opening_art import child, require

CONFIG={
  8065:("818b639d3f470f4425d2c7036d1757e7ec5ff9551bbaf8c193fe545ed52b12c6",(56,41),(3,40,11,32),
        {(2,22),(22,11),(44,14)},(16,22)),
  8074:("00ffa6994ddd9262e57057e687c502983b16e7965c803f7a3dcda9a375111755",(60,73),(12,28,20,39),
        {(10,44),(31,18)},(30,17)),
}
GRASS=GRASS|{(131,166,94),(115,157,101),(139,175,102)}
ROCK={(168,156,137),(229,218,192),(197,183,162),(165,154,132),(184,172,149),(189,176,156),(179,161,138),(163,167,160)}

def digest(b): return sha256(b).hexdigest()
def dist(p,q): return abs(p[0]-q[0])+abs(p[1]-q[1])

def survey(base,archive,mid):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    expected_art,shape,box,gates,anchor=CONFIG[mid]
    gates=set(gates)
    names=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    owner,slug,*_=SITES[mid]
    require([k for k,v in names.items() if v["id"]==mid]==["paldea:sv:"+owner],"Unexpected map owner")
    art,meta=crop(archive,json.loads(child(archive,"index.json").read_bytes())["maps"],
                  f"exteriores/{slug}/mapa.png")
    require(meta["sha256"]==expected_art,"Approved exterior SHA changed")
    art=art.convert("RGB")
    native=child(base,f"Data/Map{mid}.rxdata").read_bytes()
    geometry=child(base,f"Graphics/Tilesets/PaldeaApprovedGeometry{mid}.png").read_bytes()
    palette=child(base,"Data/Tilesets.rxdata").read_bytes()
    mp,(w,h),cells=read_cells(native)
    require((w,h)==shape==tuple(meta["tiles"]),"Native and signed location shapes differ")
    floor={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385 and not cells[i+w*h] and not cells[i+2*w*h]}
    events={(e.attrs["@x"],e.attrs["@y"]) for e in mp.attrs["@events"].values()}
    require(gates<=floor and anchor in floor,"Signed trail or imported warp landing changed")
    receipts={}
    # These stage receipts record actors and guarded arrivals. Preserve all gates at final-stage offsets.
    for filename,group in (("kitakami-signs-source.json","events"),("kitakami-final-sign-source.json","bindings"),
      ("kitakami-main-ending-source.json","new_bindings"),("kitakami-mask-hunt-source.json","bindings")):
        raw=child(base,filename).read_bytes()
        receipts[filename]=digest(raw)
        for row in json.loads(raw).get(group,{}).values():
            if isinstance(row,dict) and row.get("mapid")==mid:
                gates.add(tuple(row["stance"]))
                events.add(tuple(row.get("at",row.get("position",row.get("pos",[])))))
            target=row.get("landing",row.get("destination")) if isinstance(row,dict) else None
            if isinstance(target,(list,tuple)) and len(target)==4 and target[0]==mid:
                gates.add(tuple(target[1:3]))
    runway=connected(floor-events,anchor)
    require(gates<=runway,"Existing story landing or warp isn't linked to its dry route")
    l,r,t,b=box
    protected={p for p in floor if any(dist(p,s)<=3 for s in events|gates) or not (l<=p[0]<=r and t<=p[1]<=b)}
    eligible=sorted(runway-protected)
    classified={k:[] for k in ("grass","tall_grass","road","prairie_road","rock","mixed_dry","unverified")}
    for p in eligible:
        vals=samples(art,p)
        name=next((k for k,pal in (("grass",GRASS),("tall_grass",TALL),("road",PATH),("rock",ROCK))
                   if sum(x in pal for x in vals)>=27),"mixed_dry"
                 if sum(x in GRASS|TALL|PATH|ROCK for x in vals)>=32 else "unverified")
        if name=="road":
            near=[(p[0]+dx,p[1]+dy) for dx,dy in ((0,-1),(1,0),(0,1),(-1,0))]
            if sum(sum(v in (GRASS|TALL) for v in samples(art,n))>=27 for n in near)>=2:
                name="prairie_road"
        classified[name].append(p)
    return {"id":mid,"owner":owner,"art_sha":expected_art,"shape":shape,"palette_sha":digest(palette),
      "native_sha":digest(native),"geometry_sha":digest(geometry),"slot":mp.attrs["@tileset_id"],
      "base_floor_count":len(floor),"reachable_count":len(runway),"protected_count":len(protected),
      "actors":sorted(events),"stances":sorted(gates),"receipt_pins":receipts,
      "classifications":classified,"eligible_native":eligible}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("base","archive","out"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    require(not a.out.exists(),"Fresh habitat survey required")
    data={mid:survey(a.base,a.archive,mid) for mid in CONFIG}
    for mid,row in data.items():
        print("KITAKAMI_EXISTING_HABITAT_SURVEY",json.dumps(row,sort_keys=True))
    a.out.write_text(json.dumps(data,indent=2,sort_keys=True)+"\n",encoding="utf-8")
