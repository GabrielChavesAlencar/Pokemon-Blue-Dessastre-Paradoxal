"""Stage the five approved Route 2 scene Action pages against the assembled world."""
import hashlib,json,os,sys
from pathlib import Path
import galar_g02_route02_story_pages as pages
import galar_g02_sonia_native_pages as native
import galar_g02_wedgehurst_lab_stage as lab
from galar_g02_signed_rail_city import rebind_wedge_pin

def sha(raw):
    return hashlib.sha256(raw).hexdigest()
def encode(obj):
    return (json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":"))+"\n").encode()

def stage(world,scene,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and out.parent.resolve()==tmp and not out.exists(),
             "new hosted scratch only")
    early=json.loads((world/"receipt.json").read_bytes())
    draft=json.loads((scene/"r02-story-pages-receipt.json").read_bytes())
    lab.need(early["native"] is False and early["mounted"] is False and
             early["embedded_loading_ready_for_harness"] is True,"wrong candidate version")
    lab.need(not any(draft[q] for q in ("runtime","mounted","installer")),"route phases were already active")
    def read(path):
        raw=(world/path).read_bytes()
        lab.need(sha(raw)==early["files"][path],"Windows asset changed: "+path)
        return raw
    opening=json.loads(read("Runtime/opening-manifest-with-rail.json"))
    wedge=json.loads(read("Runtime/wedgehurst_manifest.json"))
    signed=(scene/"combined-catalog.rxdata").read_bytes()
    scenetiles=lab.gon.loads(signed)
    finaltiles=lab.gon.loads(read("Data/Tilesets.rxdata"))
    out.mkdir()
    finalrows={}
    bindings={}
    for kind,key,mid in (("route2","r02",7012),("magnolia","magnolia",7025)):
        initial=read(f"Data/Map{mid}.rxdata")
        historic=(scene/(kind+".candidate.rxdata")).read_bytes()
        with_scene=(scene/(kind+".story-draft.rxdata")).read_bytes()
        dp=draft["maps"][kind]
        lab.need(sha(historic)==dp["base_sha256"] and sha(with_scene)==dp["candidate_sha256"] and
                 sha(initial)==opening["files"][f"Data/Map{mid}.rxdata"]==wedge["maps"][key]["sha256"],
                 "historical approval or final world pin no longer matches")
        a,b,c=map(lab.gon.loads,(initial,historic,with_scene))
        old_id=b.attrs["@tileset_id"]
        new_id=a.attrs["@tileset_id"]
        lab.need(pages.decode(historic,scenetiles[old_id])==pages.decode(initial,finaltiles[new_id]),
                 "the live-shaped cohort's physical approaches differ from the authored pages")
        lab.need(a.attrs["@events"]==b.attrs["@events"] and
                 sorted(a.attrs["@events"])==opening["maps"][str(mid)],"opening role has new independent events")
        new_events={}
        for name,link in draft["bindings"].items():
            if link["map"]!=mid:
                continue
            eid,ename,_=pages.NAMES[name]
            e=c.attrs["@events"][eid]
            lab.need(link["id"]==eid and eid not in a.attrs["@events"] and e.attrs["@name"]==ename.encode() and
                     [e.attrs["@x"],e.attrs["@y"]]==link["xy"],"route event was not the authorized page")
            new_events[eid]=e
        combined=native.mount_only_pages(initial,new_events)
        d=lab.gon.loads(combined)
        lab.need(all(d.attrs["@events"].pop(k)==v for k,v in new_events.items()) and d==a and
                 sorted(new_events)==dp["new_pages"],"outside data changed")
        (out/f"Map{mid}.candidate.rxdata").write_bytes(combined)
        newsha=sha(combined)
        for name,link in draft["bindings"].items():
            if link["map"]==mid:
                bindings[name]={**link,"sha256":newsha}
        finalrows[str(mid)]={"old":sha(initial),"new":newsha,"events":sorted([*a.attrs["@events"],*new_events]),"key":key}
    rows=[]
    for name,d in sorted(bindings.items()):
        rows.append(",".join(str(x) for x in [name,d["map"],d["id"],*d["xy"],*d["approach"],d["direction"],d["sha256"]]))
    story_pin=sha(("galar:route2:story:v1\n"+"\n".join(rows)).encode())
    contract=(lab.gon.ROOT/"scripts/regions/GalarRoute2Story.rb").read_bytes()
    lab.need(contract.count(b'      require "digest"\n')==1 and
             contract.count(b"Digest::SHA256.hexdigest")==1 and contract.count(b"REVISION_PINS={}.freeze")==1,
             "unexpected previously active Route 2 signature")
    source=contract.replace(b'      require "digest"\n',b"")
    source=source.replace(b"Digest::SHA256.hexdigest",b"BlueGalarRailEngineEnvelope.sha256")
    (out/"GalarRoute2Story.inert.rb").write_bytes(source)
    old_wedge=wedge["chapter_readiness_digest"]
    for mid,row in finalrows.items():
        wedge["maps"][row["key"]]["sha256"]=row["new"]
        opening["files"][f"Data/Map{mid}.rxdata"]=row["new"]
        opening["maps"][mid]=row["events"]
    new_wedge=rebind_wedge_pin(wedge)
    lab.need(old_wedge!=new_wedge and rebind_wedge_pin(json.loads(read("Runtime/wedgehurst_manifest.json")))==old_wedge,
             "the authorized cloned map signatures did not rekey Wedgehurst")
    wedge["chapter_readiness_digest"]=new_wedge
    (out/"opening-proposed.json").write_bytes(encode(opening))
    (out/"wedgehurst-proposed.json").write_bytes(encode(wedge))
    (out/"receipt.json").write_bytes(encode({"maps":finalrows,"story_revision":story_pin,"contacts":bindings,
      "story_code_sha256":sha(source),"wedgehurst_readiness_from":old_wedge,"wedgehurst_readiness_to":new_wedge,"native":False,
      "installed":False,"runtime_armed":False,"before_verified":True,"five_actions":True}))
    print("MAPID_GALAR_G02_ROUTE2_PAGES_ON_COMPILED_COHORT_OK maps=2 pages=5 rekey_wedgehurst=true native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
