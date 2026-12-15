"""Merge the exact approved League, Starfall and Paldea epilogue in Map8002."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
from zipfile import ZipFile

from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import serialize
from mount_approved_player_home import connected
from build_johto_events import EVENT_CLASSES
from paldea_cabo_poco import RubyData
from stage_approved_opening_art import require

ORIGINAL="58c708df549cac75b13603e25b14fb090158cf0425d7c52fdffe59abe0ea373e"
BASE_BODY="ea732969da95e46b94f95af74c640caf4e1a3f90b5060aae6bd850570fa2baac"
LEAGUE_ZIP="e0bad2c977db3d3375834d3c55f8f0a5aaafa83607570511722a7bd2b366bd2b"
LEAGUE_BODY="a019c74756ae110176bb06f3b3a168a7e17a67f415fd6d957bec03993cbbd24b"
ENDING_ZIP="7b94ae7c20dada4d3a0b303a480b24ba5a8c0f98c2662903770bcf1b5f00fa5e"
CITY="Data/Map8002.rxdata"
ORIGINAL_EXTRAS={
    b"Paldea: Mesagoza trail to the Pokemon League [QA]",
    b"Paldea: Nemona in Mesagoza final match [QA]",
}
KEEP={
    b"Paldea: Starfall clavell [QA]",b"Paldea: Starfall penny [QA]",
    b"Paldea: Starfall thanks [QA]",b"Paldea: The Way Home arrival [QA]",
}
ALLOWED={0,111,201,355,411,412,655}

def checked(arc, limit, digest):
    require(arc.is_file() and arc.stat().st_size<=limit and sha256(arc.read_bytes()).hexdigest()==digest,
            "Signed integration source changed")
    return ZipFile(arc)

def one(archive, filename):
    files=[i for i in archive.infolist() if i.filename==filename or
           ("/" in i.filename and i.filename.endswith("/"+filename))]
    item,=files
    require(not item.is_dir() and item.file_size<=2_000_000,"Unexpected Mesagoza native asset")
    return archive.read(item)

def stage(original,league,ending,out):
    require(not out.exists(),"Use a new standalone QA output")
    with checked(original,4_194_304,ORIGINAL) as native, checked(league,60_000,LEAGUE_ZIP) as win, \
         checked(ending,60_000,ENDING_ZIP) as story:
        raw=one(native,CITY)
        league_raw=one(win,"Map8002.rxdata")
        story_raw=one(story,CITY)
        story_receipt=json.loads(one(story,"area-zero-return-receipt.json"))
        require(sha256(raw).hexdigest()==BASE_BODY and sha256(league_raw).hexdigest()==LEAGUE_BODY and
                sha256(story_raw).hexdigest()==story_receipt["files"][CITY],"Map proof mismatch")
    og,shape,layer=read_cells(raw)
    a,ash,al=read_cells(league_raw)
    b,bsh,bl=read_cells(story_raw)
    require(shape==ash==bsh==(100,89),"Unexpected shared Mesagoza dimensions")
    w,h=shape
    def header(m):
        return {k:v for k,v in m.attrs.items() if k not in ("@data","@events","@tileset_id")}
    require(header(og)==header(a)==header(b),"Mesagoza metadata conflicts between branches")
    old,levents,story=b.attrs["@events"],a.attrs["@events"],og.attrs["@events"]
    require(all(old.get(i)==event and levents.get(i)==event for i,event in story.items()),
            "An existing story actor would be replaced")
    extra_l={i:v for i,v in levents.items() if i not in story}
    extra_b={i:v for i,v in old.items() if i not in story}
    require({e.attrs["@name"] for e in extra_l.values()}==ORIGINAL_EXTRAS and len(extra_l)==len(ORIGINAL_EXTRAS) and
            {e.attrs["@name"] for e in extra_b.values()}==KEEP and len(extra_b)==len(KEEP),
            "Mesagoza role inventory changed")
    arrival_id=story_receipt["actor_id"]
    require(old[arrival_id].attrs["@name"]==b"Paldea: The Way Home arrival [QA]" and
            (old[arrival_id].attrs["@x"],old[arrival_id].attrs["@y"])==(49,70),
            "Ending actor has a fixed signed identity on the primary branch")
    pool=list(bl)
    grown=set()
    for i,(prior,l,r) in enumerate(zip(layer,al,bl)):
        require(r==prior,"Unexpected floor changed in Starfall/epilogue")
        if l==prior:
            continue
        require(i<w*h and prior==384 and l==385,"League lane edits protected collision")
        grown.add((i%w,i//w))
        pool[i]=l
    reserved={(47,26),(48,26),(57,25),(57,26),(47,40),(48,40),(49,69),(49,70)}
    require(grown.isdisjoint(reserved),"League route overwrites existing story geometry")
    occupied={(e.attrs["@x"],e.attrs["@y"]) for e in old.values()}
    remap={}
    for ident in sorted(extra_l):
        event=deepcopy(extra_l[ident])
        spot=(event.attrs["@x"],event.attrs["@y"])
        require(spot not in occupied and spot not in reserved and event.attrs["@id"]==ident,
                "Two different story actors occupy the same tile")
        for page in event.attrs["@pages"]:
            for c in page.attrs["@list"]:
                require(c.attrs["@code"] in ALLOWED,"Cannot automatically rebind an external event reference")
        occupied.add(spot)
        target=max(old,default=0)+1
        remap[ident]=target
        event.attrs["@id"]=target
        old[target]=event
    base={ (i%w,i//w) for i,c in enumerate(pool[:w*h]) if c==385 }
    stands={(12,1),(50,52),(49,69)}
    require(stands<=connected(base-occupied,(49,60)),"Mesagoza additions would block step-by-step access")
    b.attrs["@data"]=RubyData("Table",pack("<5I",3,w,h,3,len(pool))+pack(f"<{len(pool)}H",*pool))
    result=serialize(b,EVENT_CLASSES)
    reread,_,result_floor=read_cells(result)
    require(reread==b and result_floor==pool and reread.attrs["@events"][arrival_id]==old[arrival_id],
            "Combined Mesagoza did not round-trip")
    path=out/CITY
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(result)
    receipt={"qa_only":True,"map_id":8002,"league_event_id_remap":remap,
             "unchanged_bound_credits_event_id":arrival_id,"new_league_ground_cells":len(grown),
             "verified_runtime":False,"map_sha256":sha256(result).hexdigest()}
    (out/"mesagoza-three-story-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8")
    print("PALDEA_MESAGOZA_THREE_STORIES_STATIC_OK",len(remap),len(KEEP),len(grown))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("original","league","ending","out"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    stage(a.original,a.league,a.ending,a.out)
