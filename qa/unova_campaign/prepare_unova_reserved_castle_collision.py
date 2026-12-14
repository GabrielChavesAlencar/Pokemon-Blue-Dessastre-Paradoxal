"""Review conservative dry floor patches without generating Map4040 or a game overlay."""
import argparse
import json
from pathlib import Path
from mount_unova_independent_geometry import ROOT, need, read_json, points, route
from mount_unova_gate_and_league_sectors_static import late_source

# Rectangles in approved PNG coordinates, not game coordinates. Leave visible
# rails, trim, stairs, NPC furniture and every threshold outside the samples.
BOXES={
    "1f": (352,258,830,374),
    "2f": (305,206,910,256),
    "3f": (408,201,946,258),
    "4f": (305,206,910,256),
    "5f": (211,209,939,282),
    "anthea-e-concordia": (104,268,241,294),
    "laboratorio-3f": (146,231,210,278),
    "quarto-de-n": (73,300,201,336),
    "sala-do-trono": (143,885,366,976),
}

def audit(late,output,part):
    r=read_json(ROOT/"qa/mapid_lab/extended_registry.json")["maps"]
    owns=[k for k,v in r.items() if v["id"]==4040]
    need(owns==["unova:bw:ns_castle"] and r[owns[0]]["state"]=="reserved",
         "Map4040 must remain reserved")
    rows=[]
    for sector,(l,t,r,b) in BOXES.items():
        if part=="floors" and not sector[0].isdigit() or part=="rooms" and sector[0].isdigit():
            continue
        slug="unova-castelo-de-n-"+sector
        im,g,digest=late_source(late,slug)
        need(g["escala_inteira"]==3 and tuple(g["tamanho_previa_px"])==im.size and
             0<=l<r<=im.width and 0<=t<b<=im.height,"Source projection changed")
        a={(int(x*3)//32,int(y*3)//32) for x,y in
           (v for v in g["pontos_geometricos_referencia_local"].values()
            if type(v) is list and len(v)==2 and all(type(n) is int for n in v))}
        def matches(x,y):
            X,Y=int(x*32),int(y*32)
            return l+8<=X<=r-8 and t+8<=Y<=b-8 and all(
                im.getpixel((X+dx,Y+dy))[3]==255 and im.getpixel((X+dx,Y+dy))[:3]!=(10,15,25)
                for dx in (-8,0,8) for dy in (-8,0,8))
        mask=points(im.width//32,im.height//32,matches)
        need(len(mask)>=2 and len(route(mask,min(mask)))==len(mask) and not mask&a,
             "Dry sample is disconnected or touches a sealed anchor: "+slug+" "+str(sorted(mask)))
        rows.append({"slug":slug,"source_sha256":digest,"box_px":[l,t,r,b],
                     "dry_review_cells":sorted(mask),"source_anchor_cells_excluded":sorted(a),
                     "mapid_assigned":None,"activated":False})
    need(len(rows)==(5 if part=="floors" else 4),"Castle approval set changed")
    output.write_text(json.dumps({"reserved_registry_reference":4040,"map4040_generated":False,
        "engine_run":False,"any_transition_active":False,"any_event_active":False,
        "review_patches":rows},indent=2)+"\n")
    print("UNOVA_RESERVED_CASTLE_SOURCE_DRY_REVIEW_OK",part,len(rows),
          sum(len(x["dry_review_cells"]) for x in rows))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",choices=("floors","rooms"),required=True)
    for n in ("late","out"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    audit(a.late,a.out,a.case)
