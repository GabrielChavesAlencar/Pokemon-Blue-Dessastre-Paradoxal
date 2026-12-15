"""Assemble the existing authenticated Wild Area chain as one held source cohort."""
from collections import deque
from hashlib import sha256
import json,os,sys
from pathlib import Path
import galar_postwick_pilot as native
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell
import galar_g05_north_spine_split_pair as spine
import galar_g05_stony_inner_north_source as inner

ROLES={7042:"east_lake_axewell",7048:"motostoke_riverbank",7049:"bridge_field",7050:"stony_wilderness",
       7052:"giants_mirror",7055:"hammerlocke_hills"}
BEFORE={7042:{7334,7335,7576},7048:{7574,7577},7049:{7575,7578},
        7050:{7570,7579},7052:{7571,7573},7055:{7557,7572}}
def sha(b):return sha256(b).hexdigest()
def req(p,m):
    if not p:raise ValueError(m)
def read(p):return p.read_bytes()
def doc(p):return json.loads(read(p/"receipt.json"))

def distances(body,role,start):
    attrs=native.loads(body).attrs
    _,w,h,z=native.table_values(attrs["@data"])[0]
    vals=native.table_values(attrs["@data"])[1]
    flags=native.table_values(role.attrs["@passages"])[1]
    event={(e.attrs["@x"],e.attrs["@y"]) for e in attrs["@events"].values()}
    def at(pos):
        x,y=pos
        if not (0<=x<w and 0<=y<h) or pos in event:return 15
        masks={flags[t]&15 for k in range(z) if (t:=vals[k*w*h+y*w+x])}
        req(len(masks)<=1,"authored movement layers disagree")
        return next(iter(masks),15)
    req(at(tuple(start))!=15,"standing tile is closed")
    steps={tuple(start):0};q=deque(steps)
    for_dx=((1,0,1,8),(2,-1,0,4),(4,1,0,2),(8,0,-1,1))
    while q:
        p=q.popleft()
        for mask,dx,dy,back in for_dx:
            d=(p[0]+dx,p[1]+dy)
            if d in steps or at(p)&mask or at(d)&back:continue
            steps[d]=steps[p]+1;q.append(d)
    return steps

def stage(art,seed,lake_pair,north_pair,hills_role,mirror_role,stony_pair,hills_pair,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    req(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==root and not out.exists(),
        "fresh source output only")
    extra=root/"g05-corridor-stony-inner"
    inner.stage(art,seed,extra) # Also regenerates the exact Bridge Field + Stony prior.
    bp=root/"g05-stony-north-previous"
    lake_role=root/"g05-east-riverbank-east"; planes=root/"g05-east-riverbank-river"
    a,b,c,d,e,f,g=map(doc,(lake_pair,bp,extra,hills_pair,hills_role,mirror_role,north_pair))
    req(not any(x["native"] for x in (a,b,c,d,e,f,g)) and
        not (a["gates_armed"] or b["gates_armed"] or c["gates_armed"] or d["guard_mounted"] or g["armed"]),
        "only held source pages are allowed")
    st_match=doc(stony_pair)
    req(not (st_match["native"] or st_match["guard_mounted"]),"stony/mirror must be held")
    maps={7042:(lake_pair,a["maps"]["7042"]),7048:(lake_pair,a["maps"]["7048"]),
        7049:(bp,b["maps"]["7049"]),7050:(extra,c["files"]["Map7050.candidate.rxdata"]),
        7052:(hills_pair,d["maps"]["7052"]),7055:(hills_pair,d["maps"]["7055"])}
    p,q=doc(lake_role),doc(planes)
    assets={7042:(lake_role,"role.rxdata","QA_Galar_EastLakePedestrianNorth.png",p["files"]),
       7048:(planes/"7048","role.rxdata","QA_Galar_WildNorthShoulders_7048.png",q["maps"]["7048"]["files"]),
       7049:(planes/"7049","role.rxdata","QA_Galar_WildNorthShoulders_7049.png",q["maps"]["7049"]["files"]),
       7050:(extra,"role.rxdata","QA_Galar_Stony_InnerNorth.png",c["files"]),
       7052:(mirror_role,"role.rxdata","QA_Galar05_GiantsMirror.png",{}),
       7055:(hills_role,"role.rxdata","QA_Galar05_HammerlockeHills.png",{})}
    # The Mirror and Hills stages use separate schemas for their role and atlas digests.
    for mid,x in ((7052,f),(7055,e)):
        folder,rn,_,_=assets[mid]
        options=list(folder.glob("*.png"))
        req(len(options)==1,"ambiguous atlas")
        assets[mid]=(folder,rn,options[0].name,{rn:x["role_sha256"],options[0].name:x["atlas_sha256"]})
    registry=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    rows={}; data={}; tiles={}
    out.mkdir()
    for mid,(folder,digest) in maps.items():
        reg=registry["galar:swsh:"+ROLES[mid]]
        req((reg["id"],reg["owner"],reg["state"])==(mid,"galar","reserved"),"unregistered map")
        source=load_checked(folder,f"Map{mid}.candidate.rxdata",digest)
        ad,rn,pn,h=assets[mid]
        if rn not in h or pn not in h:
            # North shoulders publish the exact artifact file names under files.
            png=[x for x in h if x.endswith(".png")]
            req(len(png)==1 and rn in h,"missing proven role or atlas")
            pn=png[0]
        role=load_checked(ad,rn,h[rn]);atlas=load_checked(ad,pn,h[pn])
        m=native.loads(source).attrs;r=native.loads(role)[1]
        req(set(m["@events"])==BEFORE[mid] and not m["@encounter_list"] and
            m["@tileset_id"]==r.attrs["@id"]==1,"a prior contact or source role was replaced")
        graphics_name=r.attrs["@tileset_name"].decode()
        dest=out/str(mid);dest.mkdir()
        for name,raw in (("map.rxdata",source),("role.rxdata",role),(graphics_name+".png",atlas)):
            (dest/name).write_bytes(raw)
        data[mid]=source;tiles[mid]=r
        rows[mid]={"map":digest,"role":sha(role),"atlas":sha(atlas),"atlas_name":graphics_name,
                   "event_ids":sorted(BEFORE[mid])}
    # Verify exact reciprocal geometry and native Action opening protocol on every
    # already-authored edge, but do not invent a path between blocked shoulders.
    held={}
    pairs={**a["rows"],**spine.ROWS,**b["rows"],**st_match["rows"],**d["rows"],**g["rows"]}
    req(len(pairs)==12,"wrong campaign portal set")
    for key,p in pairs.items():
        mid=p["map"];eid=p.get("id",p.get("event"));dst=p.get("target",p.get("arrival",p.get("landing")))
        req(mid in data or (mid==7005 and key=="city_to_hills"),"noncohort portal origin")
        cap=tuple(p["cap"]);stand=tuple(p["stand"])
        blob=data[mid] if mid in data else load_checked(north_pair,"Map7005.candidate.rxdata",g["maps"]["7005"])
        e=native.loads(blob).attrs["@events"][eid].attrs
        seq=e["@pages"][0].attrs["@list"]
        req((e["@x"],e["@y"])==cap and [x.attrs["@code"] for x in seq]==[111,201,0,412,0] and
            seq[1].attrs["@parameters"]==[0,*dst,0] and seq[1].attrs["@indent"]==1,
            "a previously sealed Action was replaced")
        if mid in data:check_cell(blob,tiles[mid],cap,stand,p["face"])
        if dst[0] in data:
            back=[x for x in pairs.values() if x["map"]==dst[0] and x.get("target",x.get("arrival",x.get("landing")))[0]==mid]
            req(len(back)==1 and back[0]["stand"]==dst[1:3],"wrong reciprocal stance")
        held[key]=[mid,eid,dst]
    endpoints={7048:((17,25),(17,1)),7049:((22,29),(25,1)),7050:((30,26),(56,9)),
               7052:((13,44),(16,1)),7055:((52,22),(28,3))}
    reach={mid:distances(data[mid],tiles[mid],a1).get(a2) for mid,(a1,a2) in endpoints.items()}
    req(all(reach[mid] is None for mid in (7048,7049,7050)) and reach[7055] is not None,
        "known elevated blockers or playable hillside drifted")
    summary={"maps":rows,"held_transfers":held,"walking_steps_between_contacts":reach,
        "blocked_viaduct_maps":[7048,7049,7050],"new_warps":0,"launch_permitted":False,
        "shared_world_overlay_requires_catalog_rekey":True,"native":False,"installer":False}
    (out/"receipt.json").write_text(json.dumps(summary,sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G05_SIX_MAP_WILD_CORRIDOR_SOURCE_OK maps=6 held_actions=12 blocked_viaduct_maps=3 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
