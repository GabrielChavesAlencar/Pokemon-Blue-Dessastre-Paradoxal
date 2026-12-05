"""Three detached C02 slices; topology and boundaries only, never a composed map."""
import json

from alola_hauoli_beachfront import ID, KEY, geometry as beach_geometry, load_plan as beach_plan
from alola_hauoli_marina import geometry as marina_geometry, load_plan as marina_plan
from alola_hauoli_shopping import geometry as shopping_geometry, load_plan as shopping_plan
from alola_iki_stage import HERE, need

NAMES=("beachfront","shopping","marina")
FIELDS={"schema","scope","city_reference","followup","slices","internal","referenced_ids","installed"}


def audit(doc,slices):
    need(type(doc) is dict and doc.keys()==FIELDS and doc["city_reference"]==ID and
         doc["referenced_ids"]==[ID] and doc["schema"]==1 and doc["scope"]=="detached_single_city_plan" and
         doc["installed"] is False and doc["slices"]==list(NAMES),"no new map identities or installation")
    need(tuple(slices)==NAMES and all(d["reference_id"]==ID and d["key"]==KEY and
         not d["events"] and not any(d["ports"].values()) for d,_ in slices.values()),"a city slice was installed or opened")
    lines=doc["internal"]
    need(len(lines)==2 and lines[0].keys()=={"key","left","right","state"} and
         lines[0]["key"]=="beachfront_to_shopping" and lines[0]["state"]=="alignable_not_open" and
         lines[1]=={"key":"shopping_to_marina","missing":"civic_continuation","state":"unmapped_sealed"} and
         doc["followup"]=="survey_civic_continuation_before_marina","a city seam was activated or a missing civic link guessed")
    a,b=lines[0]["left"],lines[0]["right"]
    for v in (a,b):
        need(type(v) is dict and set(v)=={"slice","offset","stand","edge"} and
             len(v["offset"])==2 and all(type(n) is int and n>=0 for n in v["offset"]),
             "invalid draft projection")
    need([(v["slice"],v["stand"],v["edge"]) for v in (a,b)] ==
         [("shopping","beachfront_approach","east"),("beachfront","west_road","west")],"wrong street anchors")

    def project(v):
        d,walls=slices[v["slice"]]
        w,h=d["size"]
        dx,dy=v["offset"]
        sx,sy=d["anchors"][v["stand"]]
        east=v["edge"]=="east"
        cap=(w-1 if east else 0,sy)
        need(sx==(w-2 if east else 1) and (sx,sy) not in walls and cap in walls,
             "contact must have dry inward stand and a solid existing cap")
        return (cap[0]+dx,cap[1]+dy),(dx,dy,w,h)

    ac,ar=project(a)
    bc,br=project(b)
    need(ac[0]+1==bc[0] and ac[1]==bc[1] and ar[0]+ar[2]==br[0],
         "first seam offsets do not align or slice rectangles overlap")
    return {"reference_id":ID,"detached_slices":3,"street_alignments_readonly":1,
            "unmapped_civic_links":1,"opened_caps":0,"added_mapids":0,"installed":False}


def main():
    p=json.loads((HERE/"alola_hauoli_city_slices_plan.json").read_text(encoding="utf-8"))
    sources=((beach_plan,beach_geometry),(shopping_plan,shopping_geometry),(marina_plan,marina_geometry))
    data={}
    for name,(method,build) in zip(NAMES,sources,strict=True):
        d=method()
        data[name]=(d,build(d)[1])
    print("MAPID_ALOLA_HAUOLI_SINGLE_CITY_PLAN_OK",json.dumps(audit(p,data),sort_keys=True))


if __name__=="__main__":
    main()
