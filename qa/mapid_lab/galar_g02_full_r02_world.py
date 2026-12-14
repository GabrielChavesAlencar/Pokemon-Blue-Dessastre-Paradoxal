"""Create a sealed 12-map Windows QA candidate with Route 2 pages and catalogs."""
from hashlib import sha256
from pathlib import Path
import json,os,re,sys
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_route02_story_pages as authored
import galar_g02_sonia_native_pages as pages
import galar_g02_rail_native_pack as native
from galar_g02_signed_rail_city import rebind_wedge_pin

R="Runtime/"; OLD=R+"opening-receipt-with-rail.json"; OPEN=R+"opening-manifest-with-rail.json"
WEDGE=R+"wedgehurst_manifest.json"; RAIL_WEDGE=R+"wedgehurst-rail-manifest.candidate.json"
RAIL_MAN=R+"opening-rail-manifest.candidate.json"; LEON=R+"station-leon-late-page-receipt.json"
RAIL_RECEIPT=R+"rail-cohort-receipt.json"; AUDIT=R+"rail-world-audit.json"
STORY=R+"GalarRoute2Story.rb"
IDS={7023,7038,7099}

def sha(raw):
    return sha256(raw).hexdigest()

def dump(o):
    return (json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(",",":"))+"\n").encode()

def ck(ok,why):
    lab.need(ok,why)

def stage(world,scenes,catalog,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.parent.resolve()==tmp and not out.exists(),"fresh hosted scratch only")
    src=(world/"receipt.json").read_bytes()
    base=json.loads(src)
    ck(base["embedded_loading_ready_for_harness"] is True and
       not any(base[k] for k in ("native","mounted","installer","launcher_linked")),"not the unarmed compiled world")
    data={}
    for path,pin in base["files"].items():
        f=world/path
        ck(not f.is_symlink() and f.resolve().is_relative_to(world.resolve()),"unsafe candidate path")
        raw=f.read_bytes()
        ck(sha(raw)==pin,"changed base candidate path: "+path)
        data[path]=raw
    c=json.loads((scenes/"receipt.json").read_bytes())
    catalog_bytes=(catalog/"receipt.json").read_bytes()
    b=json.loads(catalog_bytes)
    ck(c["before_verified"] and c["five_actions"] and not c["runtime_armed"] and not c["native"] and
       b["preserved_first_hop"] and b["stock_changed"]==0 and not b["native"] and not b["mounted"],
       "storybook/candidate catalog is not verified scratch")
    original=json.loads(data[OPEN]); proof=json.loads(data[OLD]); rail=json.loads(data[RAIL_RECEIPT])
    audit=json.loads(data[AUDIT]); wedge=json.loads((scenes/"wedgehurst-proposed.json").read_bytes())
    opening=json.loads((scenes/"opening-proposed.json").read_bytes())
    rail_manifest=json.loads(data[RAIL_MAN]); leon=json.loads(data[LEON])
    ck(sha(data[OPEN])==proof["manifest_candidate_sha256"] and
       sha(data[WEDGE])==proof["wedgehurst_data_sha256"] and
       sha(data[RAIL_RECEIPT])==audit["rail_cohort_receipt_sha256"] and
       sha(data[LEON])==rail["files"][LEON] and audit["rail_journey_digest"]==rail["journey_digest"] and
       wedge["chapter_readiness_digest"]==rebind_wedge_pin(wedge)==c["wedgehurst_readiness_to"],
       "outer receipts no longer authenticate current stock candidate")
    ck(set(c["maps"])=={"7012","7025"} and set(opening["maps"])==set(original["maps"]),"wrong Route 2 extent")
    added_art={}
    # Keep the same real Leon sheet already in the staged opening. The
    # Magnolia stand-in is only for the isolated, still-unarmed candidate.
    added_art["Graphics/Characters/trainer_BLUE_GALAR_LEON_QA.png"]=data["Graphics/Characters/NPC_SWSH_Leon.png"]
    added_art["Graphics/Characters/trainer_BLUE_GALAR_MAGNOLIA_QA.png"]=lab.visual.png(pages.standin_sprite())
    for k,raw in added_art.items():
        ck(k not in data and k not in opening["files"],"refusing to replace character graphics")
        data[k]=raw
        opening["files"][k]=sha(raw)
    for mid,row in c["maps"].items():
        rel=f"Data/Map{mid}.rxdata"
        raw=(scenes/f"Map{mid}.candidate.rxdata").read_bytes()
        ck(sha(raw)==row["new"]==opening["files"][rel] and sha(data[rel])==row["old"]==original["files"][rel] and
           opening["maps"][mid]==row["events"] and wedge["maps"][row["key"]]["sha256"]==row["new"],
           "source maps do not match exact proposed records")
        data[rel]=raw
    for fname,num in (("trainer_types.dat",3),("trainers.dat",6),("items.dat",5)):
        q=b["catalogs"][fname]
        new=(catalog/fname).read_bytes()
        ck(q["new"]==num and sha(new)==q["sha256"],"bad compiled catalog "+fname)
        label="Data/"+fname
        ck(label in original["files"] if fname!="items.dat" else label not in original["files"],"wrong old item scope")
        data[label]=new
        opening["files"][label]=sha(new)
    before_events={7012:b"7012=>[7252,7253]",7025:b"7025=>[7254]"}
    livetext=data[R+"GalarOpeningLifecycleV2.rb"]
    for mid,token in before_events.items():
        ck(livetext.count(token)==1,"lifecycle map roles changed")
        merged=",".join(map(str,opening["maps"][str(mid)]))
        livetext=livetext.replace(token,f"{mid}=>[{merged}]".encode(),1)
    old=b"Data/regional_dexes.dat Data/encounters.dat Data/trainers.dat Data/trainer_types.dat"
    ck(livetext.count(old)==1 and b"Data/items.dat" not in livetext,"opening asset declarations drifted")
    data[R+"GalarOpeningLifecycleV2.rb"]=livetext.replace(old,old+b" Data/items.dat",1)
    cfg=data[R+"GalarWedgehurstChapter.rb"]
    prev=c["wedgehurst_readiness_from"].encode()
    ck(cfg.count(prev)==1 and leon["readiness_digest"]==prev.decode(),"Wedgehurst script and station proof disagree")
    data[R+"GalarWedgehurstChapter.rb"]=cfg.replace(prev,wedge["chapter_readiness_digest"].encode(),1)
    story=(scenes/"GalarRoute2Story.inert.rb").read_bytes()
    ck(sha(story)==c["story_code_sha256"] and story.count(b"REVISION_PINS={}.freeze")==1 and
       b"BlueGalarRailEngineEnvelope.sha256" in story,"refusing to arm unsigned storyline")
    data[STORY]=story
    data[R+"route2-signed-seats.json"]=dump(c)
    data[R+"route2-catalog-receipt.json"]=catalog_bytes
    ck(len(opening["files"])<=64 and sum(len(data[k]) for k in opening["files"])<=48*1024*1024,
       "combined package exceeded real opening boot limits")
    data[OPEN]=dump(opening); data[WEDGE]=dump(wedge); data[RAIL_WEDGE]=data[WEDGE]
    leon["readiness_digest"]=wedge["chapter_readiness_digest"]
    data[LEON]=dump(leon)
    for key,pin in opening["files"].items():
        ck(sha(data[key])==pin,"new opening manifest not self-consistent")
        rail_manifest["files"][key]=pin
    rail_manifest["maps"].update(opening["maps"])
    data[RAIL_MAN]=dump(rail_manifest)
    for key in rail["files"]:
        rail["files"][key]=sha(data[key])
    data[RAIL_RECEIPT]=dump(rail)
    audit["opening_sha256"]=sha(data[OPEN])
    audit["rail_cohort_receipt_sha256"]=sha(data[RAIL_RECEIPT])
    proof["manifest_candidate_sha256"]=sha(data[OPEN]); proof["wedgehurst_data_sha256"]=sha(data[WEDGE])
    proof["hashed_resources"]=len(opening["files"])
    for key in proof["runtime_scripts"]:
        proof["runtime_scripts"][key]=sha(data[R+key])
    data[OLD]=dump(proof)
    expected={}
    for key,(src,dst,e,xy,stand,facing,reverse) in native.RAIL_CONTACTS.items():
        other=native.RAIL_CONTACTS[reverse]
        expected[(native.RAIL_IDS[src],e)]=(key,xy,[0,native.RAIL_IDS[dst],*other[4],native.OPP[other[5]],0])
    idx=lab.gon.loads(data["Data/MapInfos.rxdata"])
    watched=set(); cmds=var=seen=0
    for key,raw in data.items():
        match=re.fullmatch(r"Data/Map([0-9]+)\.rxdata",key)
        if not match:continue
        mid=int(match[1])
        md=lab.gon.loads(raw)
        ck(md.name=="RPG::Map" and mid in idx,"map missing actual role index")
        seen+=1
        for eid,event in md.attrs["@events"].items():
            known=expected.get((mid,eid))
            if known:
                tag,xy,target=known
                pg=event.attrs["@pages"]
                code=pg[0].attrs["@list"]
                ck(len(pg)==1 and tuple(event.attrs[k] for k in ("@x","@y"))==xy and
                   event.attrs["@name"]==("GALAR_FIRST_RAIL_"+tag.upper()).encode() and
                   [cmd.attrs["@code"] for cmd in code]==[111,201,0,412,0] and
                   code[1].attrs["@parameters"]==target and b"authorize!" in code[0].attrs["@parameters"][1],
                   "rail Action no longer has its trusted guard")
                watched.add((mid,eid))
            for pg in event.attrs["@pages"]:
                for code in pg.attrs["@list"]:
                    if code.attrs["@code"]!=201:continue
                    par=code.attrs["@parameters"]
                    cmds+=1
                    if par[0]!=0:var+=1
                    else:ck(par[1] not in IDS or (known and par==known[2]),"unexpected direct train warp")
    ck(seen==audit["reviewed_maps"]==12 and set(expected)==watched and
       cmds==audit["checked_transfer_commands"] and var==audit["variable_transfer_commands"],
       "the authored Route 2 pages changed the existing transfer graph")
    data[AUDIT]=dump(audit)
    report=base.copy()
    report.update({"nine_map_opening_sha256":sha(data[OPEN]),"combined_audit_sha256":sha(data[AUDIT]),
      "rekey_route2_for_scratch":True,"r02_story_armed":False,"r02_magnolia_sprite_placeholder":True,
      "rail_audit_opening_sha256":audit["opening_sha256"],"files":{p:sha(raw) for p,raw in sorted(data.items())}})
    out.mkdir()
    for p,raw in data.items():
        f=out/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(raw)
    (out/"receipt.json").write_bytes(dump(report))
    print("MAPID_GALAR_G02_FULL_R02_WORLD_OK maps=12 route_actions=5 route_trainers=6 route_items=5 native=false armed=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
