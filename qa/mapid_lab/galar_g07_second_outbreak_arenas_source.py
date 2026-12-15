"""Stage the second post-Champion wave on signed stadiums without mounting a battle."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_g04_stow_arena_stage as stow
import galar_g05_circhester_rooms as cir
from galar_g03_first_mine_materialize import dry_visual_actor
from galar_g02_south_delta import load_checked

# Preserve the original shared Stow stage and differing Circhester art.
ROWS={
    "stow":(stow.BOARD,stow.META,"54477b027353846803eaf4f15bb62ae50e0f301f",(180,132,101),7691,
            {"sword":"CONKELDURR","shield":"DUSKNOIR"}),
    "circhester_sword":("19-circhester-estadio-arena-sword-v1","c98ec2a5f01c44f982f3f4a0262adfa5766e19af",
            "fd78028be9d95ef50d1876e0e5a450c41ca7fa55",(183,149,96),7692,{"sword":"GIGALITH"}),
    "circhester_shield":("19-circhester-estadio-arena-shield-v1","259ce368bf9beb11b3f387a83ca63145633a815f",
            "63f5f77f82e4b1907a24923fddd5a9fbdb37b916",(117,175,200),7693,{"shield":"FROSLASS"}),
    "hammerlocke":("15-hammerlocke-estadio-arena-v1","83a169e3a3ddcd8df59c3ec560d3ddee9ccc306c",
            "6528997ff390b9d57309c972946a4b023a2ae78f",(95,121,142),7694,{"sword":"HAXORUS","shield":"HAXORUS"}),
}
AT,STAND,FACE=(15,14),(15,15),8

def ck(v,m):
    if not v:raise ValueError(m)
def sha(v):return sha256(v).hexdigest()

def stage(art,seed,out):
    t=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==t and seed.resolve().parent==t and
       not out.exists() and not out.is_symlink(),"fresh scratch, never native game")
    sp=t/"g07-second-stow-original"; cp=t/"g07-second-circhester-original"
    stow.stage(art,seed,sp)
    cir.stage(art,seed,cp)
    sr=json.loads((sp/"receipt.json").read_bytes());cr=json.loads((cp/"receipt.json").read_bytes())
    ck(not (sr["native"] or sr["installer"] or sr["mounted"] or cr["native"] or cr["installer"] or cr["mechanics_mounted"]) and
       sr["single_arena"] and sr["leader_by_edition"]=={"sword":"BEA","shield":"ALLISTER"} and sr["event_id_scratch"]==7558,
       "prior Stow or Circhester role proof changed")
    out.mkdir()
    receipts={}
    for key,(slug,mp,ip,color,id,edition_rules) in ROWS.items():
        meta=(art/(slug+".json")).read_bytes()
        png=(art/(slug+".png")).read_bytes()
        j=json.loads(meta); im=Image.open(io.BytesIO(png)).convert("RGB")
        ck((lab.blob(meta),lab.blob(png))==(mp,ip) and j["mapid"] is None and j["tiles"]==[34,24] and
           j["anchors_visual_only"]["oponente visual"]==[17,10] and
           im.size==(1088,768) and all(im.getpixel((x*32+16,y*32+16))==color for x,y in (AT,STAND)),
           "signed arena or proposed dry contact changed: "+key)
        rec={"art":ip,"event":id,"actor":AT,"stand":STAND,"face":FACE,"species_by_edition":edition_rules,
             "installed_map_id":None,"held_room_candidate":None,"hero_or_gym_preserved":[]}
        if key=="hammerlocke":
            # Not a new empty arena. Require the actual older Raihan role
            # before adding any signed Action, and do not build a duplicate.
            rec["not_materialized_reason"]="existing Raihan arena candidate must be authenticated"
            receipts[key]=rec
            continue
        if key=="stow":
            old=sr
            body=load_checked(sp,"StowArena.candidate.rxdata",old["map_sha256"])
            role=lab.gon.loads(load_checked(sp,"StowArena-role.rxdata",old["role_sha256"]))[1]
            dry={(x,y) for x in range(15,20) for y in range(10,20)}
            start=stow.SPAWN
            leaders={stow.ACTOR}
            preserve={7558}
        else:
            old=cr["rooms"][slug]
            ck(old["events"]==0 and old["warps"]==0,"do not overwrite actual Gordie or Melony pages")
            body=load_checked(cp,slug+".rxdata",old["map_sha256"])
            role=lab.gon.loads(load_checked(cp,slug+"-role.rxdata",old["role_sha256"]))[1]
            dry,start,anchors,seals=cir.geometry(slug)
            leaders={(17,10)} # keep exact approved leader landmark, not a live leader action
            preserve=set()
        before=lab.gon.loads(body).attrs
        ck(old["map_id"] is None and set(before["@events"])==preserve and not before["@encounter_list"] and
           dry_visual_actor(body,role,AT,STAND,FACE),"host role or permanent old actors changed")
        before_walk=lab.distances(start,dry-leaders)
        after_walk=lab.distances(start,dry-leaders-{AT})
        ck(before_walk.keys()-after_walk.keys()=={AT} and after_walk[(17,11)]==before_walk[(17,11)]==8 and
           after_walk[STAND]==6 and AT not in leaders,"the new contact cuts off the leader, room or original pad")
        label="GALAR_G07_SECOND_OUTBREAK_"+key.upper()
        cmd=f"BlueGalarSecondStadiumOutbreaks.offer(:{key},self) if defined?(BlueGalarSecondStadiumOutbreaks)".encode("ascii")
        e=pages.action(id,*AT,label,[pages.cmd(355,0,cmd),pages.cmd(0,0)])
        mounted=pages.mount_only_pages(body,{id:e})
        after=lab.gon.loads(mounted).attrs
        ck(after["@events"]=={**before["@events"],id:e} and all(v==after[k] for k,v in before.items() if k!="@events"),
           "original actor, encounter or collision was overwritten")
        (out/(key+".candidate.rxdata")).write_bytes(mounted)
        rec.update(held_room_candidate=sha(mounted),before=sha(body),hero_or_gym_preserved=sorted(preserve),
                   reserved_leader=list(next(iter(leaders))),stand_steps=after_walk[STAND])
        receipts[key]=rec
    ck(receipts["circhester_sword"]["art"]!=receipts["circhester_shield"]["art"] and
       len({r["held_room_candidate"] for r in receipts.values() if r["held_room_candidate"]})==3,
       "edition-specific arenas were accidentally flattened")
    (out/"receipt.json").write_text(json.dumps({"second_wave":receipts,"signed_visual_sites":4,"source_rooms":3,
       "stow_single_shared_arena":True,"original_stow_cast_preserved":7558,"native":False,"installer":False,
       "active_transfers":0,"live_actors":0},sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G07_SECOND_OUTBREAK_ARENAS_SOURCE_OK signed_visual_sites=4 source_rooms=3 stow_leader_preserved=7558 native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
