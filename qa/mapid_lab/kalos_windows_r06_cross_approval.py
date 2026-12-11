"""Cross-approval source compiler for the five real R06 pairs. No game writes."""
from base64 import b64decode
from collections import deque
from copy import deepcopy
from gzip import decompress
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

PIN="20205a1ef79766b783b72add9989741ad46c3888"
GOLDEN="ebb85a8323902ea353f6875992b5fe287d953f11"
KEEPER="1c33879d84ce4b99d2f1d13d4c37008dda287320"
EXACT={
    5022:("approved-town","camphrier-v1-geometry.json","f1fabe6fc4f4189b12f67f9eb4aa427dd7b72f8d",
          "6452866237c277545c23b232724bfdcb979ddcec81750025882174473178cb11"),
    5106:("approved-parfum","parfum-v1-geometry.json","063b6d896abc59146062bca3f81953cb8f157dd5",
          "fe7db5523bc374e94572593b6994c74767dc576d05b9e8a9ff2c5cedb8525e92"),
    5110:("approved-r05","kalos_r05_v3_cells.json","cd9ff6c85581f98c261b4cab7a61324537145145",
          "14b2d4759913a866882cf737b263061eea8c9bfb3b94b23fe39f77c65546356e"),
    5111:("approved-r06","kalos_r06_v1_cells.gz.b64","f012dfec28635940f6155b59116b02f333131139",
          "248ec4f98e99454ef358551f552f77884e13f5b5b1d7197cfd6790e26c3f4e5c"),
    5112:("approved-east","kalos_r07_v3_cells.gz.b64","84714a5dc5eb135194ac602ab7597bf1dd843c60",
          "a0ad39f2138dc6e53d0d9787d72128317542437c6b7fae5e1307cab8aaa9b23e"),
    5139:("approved-castle","shabboneau-v1-geometry.json","a1237576012ceb140e85c3b93a24478dcd109fe5",
          "2ab68e5064173ac2ef390aa331972ac1fad99cb4dd94d074d4ace4bf93ee5af6"),
}
NAMES={5022:"CAMPHRIER",5106:"PARFUM_JARDIM",5110:"R05",5111:"R06",5112:"R07_LESTE",5139:"SHABBONEAU"}
DIMS={5022:[78,110],5106:[81,108],5110:[65,40],5111:[68,68],5112:[37,36],5139:[19,13]}
PAIRS={
    (5022,5110):((1,(77,58),(76,58)),(1,(0,37),(1,37))),
    (5022,5112):((2,(0,58),(1,58)),(1,(36,20),(35,20))),
    (5022,5139):((3,(38,36),(38,37)),(1,(9,12),(9,11))),
    (5106,5111):((1,(40,107),(40,106)),(1,(38,0),(38,1))),
    (5111,5112):((2,(38,67),(38,66)),(2,(14,0),(14,1))),
}
FACING={(0,1):2,(-1,0):4,(1,0):6,(0,-1):8}
R06_GUARD=(5112,5111)
LEGACY_LINKS=20
# Approved R06 V1 fixture at 54e11c6e0c6e9395bb5f816963d0b2b8d1ba6cc2.
R06_UNWIRED={(19,0),(56,0)}

def require(ok,message):
    if not ok: raise ValueError(message)

def pin(path,rev,rel=None):
    argv=["git","-C",str(path),"rev-parse",f"HEAD:{rel}" if rel else "HEAD"]
    require(subprocess.check_output(argv,text=True).strip()==rev,"wrong pinned input "+str(path))

def xml_hash(raw):
    return sha256(raw).hexdigest()

def read_json(root):
    out={}
    for mid,(folder,filename,rev,digest) in EXACT.items():
        own=root/folder
        pin(own,rev)
        raw=(own/"qa/mapid_lab"/filename).read_bytes()
        if filename.endswith(".gz.b64"): raw=decompress(b64decode(raw.strip(),validate=True))
        require(xml_hash(raw)==digest,f"unapproved source geometry {mid}")
        out[mid]=json.loads(raw)
    return out

def dry_rows(rows,allowed):
    return {(x,y) for y,row in enumerate(rows) for x,tile in enumerate(row) if tile in allowed}

def floors(drafts):
    return {
        5022:{tuple(x) for x in drafts[5022]["dry"]},
        5106:{tuple(x) for x in drafts[5106]["dry"]},
        5110:dry_rows(drafts[5110]["semantic_rows"],{"sand","paved","steps"}),
        5111:dry_rows(drafts[5111]["roles"],{"main","shadow","grass","tall","clear","wing"})-R06_UNWIRED,
        5112:dry_rows(drafts[5112]["5112"]["roles"],{"grass","sand","paving","bridge"}),
        5139:{tuple(x) for x in drafts[5139]["walk"]},
    }

def neighbors(x,y):
    return ((x+1,y),(x-1,y),(x,y+1),(x,y-1))

def distance(tiles,origin):
    require(origin in tiles,"blocked candidate standing tile")
    dist,q={origin:0},deque([origin])
    while q:
        p=q.popleft()
        for k in neighbors(*p):
            if k in tiles and k not in dist:
                q.append(k)
                dist[k]=dist[p]+1
    return dist

def validate_authored(drafts,floor,b,west):
    for mid,dims in DIMS.items():
        require(floor[mid] and all(0<=x<dims[0] and 0<=y<dims[1] for x,y in floor[mid]),
                f"invalid tile in {mid}")
    for mid in (5022,5106,5139):
        require(drafts[mid]["map"]==mid and drafts[mid]["dims"]==DIMS[mid],"visual map ownership moved")
    require(drafts[5111]["id"]==5111 and drafts[5111]["size"]==DIMS[5111] and
            drafts[5112]["5112"]["size"]==DIMS[5112],"route identity moved")
    old=b.opening_layouts(camphrier=True)
    town=old["CAMPHRIER"]
    require([len(town["local_tile_slots"][0]),len(town["local_tile_slots"])]==[33,22],
            "legacy golden Camphrier shape drift")
    require([town["links"]["R05"][k] for k in ("trigger","standing")]==[[32,14],[31,14]],"golden R05 landing changed")
    raw=drafts[5022]["ports"]
    for a,dest in (("R05",5110),("R07_LESTE",5112),("SHABBONEAU",5139)):
        forward,reverse=PAIRS[5022,dest]
        row=raw[a]
        require((row["event"],row["target"],[tuple(x) for x in row["draft"]])==
                (forward[0],dest,list(forward[1:])),"different approved Camphrier passage")
        require(row["native"][1]==town["links"][a]["standing"],"original Camphrier passage drift")
        require(row["draft"]!=row["native"],"approved port accidentally points back to old Camphrier")
        if "peer_approved_v3" in row:
            require([tuple(x) for x in row["peer_approved_v3"]]==list(reverse[1:]),"Camphrier peer changed")
    require(drafts[5139]["port"]["preview_only_peer"]==raw["SHABBONEAU"]["draft"],"castle visual peer disagreement")
    require([tuple(x) for x in drafts[5106]["port"]["draft"]]==list(PAIRS[5106,5111][0][1:]) and
            [tuple(x) for x in drafts[5106]["port"]["peer_approved_R06_V1"]]==list(PAIRS[5106,5111][1][1:]),
            "Parfum official threshold disagreement")
    require(west.NPCS["SHABBONEAU"]==((401,(9,4),"KALOS_SHABBONEAU_KEEPER","keeper"),) and
            west.GATES[("R07_LESTE","R06")]==("r06","shabboneau_briefed"),"pinned owner or story requirement changed")
    require([(x["map"] if "map" in x else None) for x in [drafts[5022],drafts[5106],drafts[5139]]]
             ==[5022,5106,5139],"approved surface map identities changed")

def project(pairs,floor,b,west):
    require(set(pairs)==set(PAIRS), "omitted/west/foreign link is not admitted")
    events={mid:{} for mid in NAMES}
    transfers=[]
    for (a,c),(d,e) in pairs.items():
        for src,dst,here,other in ((a,c,d,e),(c,a,e,d)):
            eid,trigger,standing=here
            require(eid not in events[src] and trigger!=standing and
                    {trigger,standing}<=floor[src] and
                    sum(abs(x-y) for x,y in zip(trigger,standing))==1,"portal identity or walkability collision")
            occupied={tuple(x.attrs[k] for k in ("@x","@y")) for x in events[src].values()}
            require(trigger not in occupied,"two portals share a tile")
            arrival=other[2]
            direction=FACING[tuple(s-t for t,s in zip(other[1],arrival))]
            page=b.event_page(warp=(dst,*arrival),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=direction
            gated=(src,dst)==R06_GUARD
            if gated: west.apply_gate(page,"r06")
            ops=page.attrs["@list"]
            require(page.attrs["@trigger"]==1 and [x.attrs["@code"] for x in ops]==
                    ([111,201,0,411,355,0,412,0] if gated else [201,0]),"command shape rewritten")
            require(ops[int(gated)].attrs["@parameters"]==[0,dst,*arrival,direction,0],"stale inbound coordinates")
            if gated:
                require(ops[0].attrs["@parameters"]==[12,b"BlueKalosCamphrier.r06_open?"] and
                        ops[4].attrs["@parameters"]==[b"BlueKalosCamphrier.r06_blocked"],"dangerous story bypass")
            event=b.ruby("RPG::Event",id=eid,name=b"QA port template",x=trigger[0],y=trigger[1],pages=[page])
            require(b.loads(b.serialize(event,b.EVENT_CLASSES))==event,"event marshal round trip failed")
            events[src][eid]=event
            transfers.append([src,eid,dst,*arrival,direction,int(gated)])
    # Actor with authentic callback, non-shipping graphics marker only.
    castle=b.ruby("RPG::Map",events=deepcopy(events[5139]))
    west.bind_events(castle,"SHABBONEAU",floor[5139],
                     [{"trigger":[9,12],"standing":[9,11]}],"Object ball")
    actor=castle.attrs["@events"][401]
    p,=actor.attrs["@pages"]
    require(actor.attrs["@name"]==b"KALOS_SHABBONEAU_KEEPER" and
            [actor.attrs["@x"],actor.attrs["@y"]]==[9,4] and p.attrs["@trigger"]==0 and
            [v.attrs["@code"] for v in p.attrs["@list"]]==[355,0] and
            p.attrs["@list"][0].attrs["@parameters"]==[b"BlueKalosCamphrier.keeper"],
            "Keeper safe action source differs")
    require(b.loads(b.serialize(actor,b.EVENT_CLASSES))==actor,"Keeper marshal round trip failed")
    # The validated actor belongs to the emitted QA map, not just the fixture copy.
    require(401 not in events[5139],"Keeper owns a unique event slot")
    events[5139][401]=actor
    require(set(events[5112])=={1,2} and
            all((e.attrs["@x"],e.attrs["@y"])!=(0,20) for e in events[5112].values()) and
            set(events[5111])=={1,2},"premature bridge or side-mouth operation")
    return events,sorted(transfers)

def paths(pairs,floor,events):
    allowed={i:floor[i]-{(e.attrs["@x"],e.attrs["@y"]) for e in events[i].values()} for i in events}
    allowed[5139]-={(9,4)}
    require(distance(allowed[5139],(9,11))[(9,5)]==6 and distance(allowed[5139],(9,5))[(9,11)]==6,
            "guard must be physically reachable from the approved door")
    require(distance(allowed[5022],(76,58))[(38,37)]==59 and
            distance(allowed[5022],(1,58))[(38,37)]==58,"approved Castle foreground corridor drift")
    w,h=DIMS[5111]
    perimeter={(x,y) for x,y in floor[5111] if x in (0,w-1) or y in (0,h-1)}
    require(perimeter=={(38,0),(38,67)} and len(floor[5111])==3735,
            "R06 approved side mouths must remain sealed")
    require(not any((e.attrs["@x"],e.attrs["@y"]) in R06_UNWIRED for e in events[5111].values()),
            "R06 side mouth unexpectedly has a transfer")
    require(distance(allowed[5111],(38,66))[(38,1)]==65 and
            distance(allowed[5111],(38,1))[(38,66)]==65,
            "R06 north-south dry traversal drift")
    require(distance(allowed[5112],(35,20)).get((14,1),0)>0 and
            (40,32) in distance(allowed[5106],(40,106)),"damp or disconnected approach")

def provider(source,review,out):
    pin(review,KEEPER)
    p=source/"scripts/regions/KalosCamphrier.rb"
    pin(source,"85f1dedce1adfc6a88ee8a5b76690b84cd0c6907","scripts/regions/KalosCamphrier.rb")
    fixture=(review/"qa/mapid_lab/kalos_windows_r06_keeper_admission_contract.rb").read_bytes()
    raw=p.read_bytes()
    needle=b"replacement=<<~'RUBY_METHOD'\n"
    require(fixture.count(needle)==1 and fixture.count(b"\nRUBY_METHOD\n")==1,"missing reviewed keeper prototype")
    patch=fixture.split(needle,1)[1].split(b"\nRUBY_METHOD\n",1)[0]+b"\n"
    a,b=b"  def self.keeper\n",b"  def self.r06_open?\n"
    require(raw.count(a)==raw.count(b)==1 and raw.index(a)<raw.index(b) and b"keeper_context?" not in raw,
            "keeper patch does not apply to exact predecessor")
    require(patch.count(a)==1 and patch.count(b"def self.keeper_context?")==1,"wrong keeper adapter")
    candidate=raw[:raw.index(a)]+patch+b"\n"+raw[raw.index(b):]
    require(candidate.replace(patch+b"\n",raw[raw.index(a):raw.index(b)],1)==raw,"unrelated provider changed")
    require(not out.exists(),"cannot reuse compile output")
    out.write_bytes(candidate)
    return xml_hash(candidate)

if __name__=="__main__":
    root=Path.cwd()
    pinned=root/"kalos-provenance"
    pin(pinned,PIN)
    pin(root/"proven-r05",GOLDEN)
    sys.path[:0]=[str(pinned/"qa/kalos_fossil_windows"),str(pinned/"scripts/regions"),str(pinned)]
    import kalos_opening_bundle as bundle
    import kalos_camphrier as camphrier
    require(Path(bundle.__file__).resolve().is_relative_to(pinned) and
            Path(camphrier.__file__).resolve().is_relative_to(pinned),"source import escaped")
    drafts=read_json(root)
    floor=floors(drafts)
    validate_authored(drafts,floor,bundle,camphrier)
    events,rows=project(PAIRS,floor,bundle,camphrier)
    require(len(rows)==10 and sum(x[-1] for x in rows)==1 and
            not set(events)&set(range(5000,5011)) and LEGACY_LINKS==20,"old doors touched")
    paths(PAIRS,floor,events)
    negatives=0
    mutations=[dict(PAIRS) for _ in range(3)]
    mutations[0][5022,5139]=((3,(15,6),(15,7)),PAIRS[5022,5139][1])
    mutations[1][5112,5113]=((3,(0,20),(1,20)),(1,(110,20),(109,20)))
    mutations[2][5022,5112]=((1,(0,58),(1,58)),PAIRS[5022,5112][1])
    for bad in mutations:
        try:
            v,p=project(bad,floor,bundle,camphrier)
            paths(bad,floor,v)
            require(bad==PAIRS,"not approved projected placements")
        except ValueError:
            negatives+=1
    require(negatives==3,"an invalid projection was accepted")
    digest=provider(pinned,root/"approved-keeper",Path(sys.argv[1]))
    print("MAPID_WINDOWS_KALOS_R06_CROSS_APPROVAL_SOURCE_OK "+json.dumps({
      "r05_anchor_run":48650922511,"map_ids":sorted(NAMES),"ports":rows,
      "keeper":[5139,401,9,4,0],"keeper_event_in_projected_map":401 in events[5139],"guarded_only":[5112,2,5111],
      "visual_camphrier":[78,110],"previous_native_camphrier":[33,22],
      "negative_cases":negatives,"keeper_adapter_sha256":digest,"legacy_required":20,
      "castle_steps":6,"route6_steps":65,"r06_dry":len(floor[5111]),"r06_perimeter":[[38,0],[38,67]],"map_binaries_mounted":False,"native":False,
      "missing":"Native projection of approved Camphrier/Parfum visual assets and full palette/actor compaction; engine keeper method not attested.",
      "published":False,"installed":False},sort_keys=True))
