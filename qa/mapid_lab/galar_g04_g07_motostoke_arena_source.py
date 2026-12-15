"""Stage Motostoke's original arena pages plus one dormant first-wave postgame contact."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_motostoke_room_layers as rooms
import galar_g02_ceremony_room_pages as ceremony
import galar_g02_sonia_native_pages as pages
import galar_g04_kabu_arena_pages as kabu
import galar_g07_first_outbreak_arenas_source as outbreak
from galar_g03_first_mine_materialize import dry_visual_actor
from galar_g02_six_map_bundle import check_cell
from galar_g02_south_delta import load_checked

def ck(v,m):
    if not v:raise ValueError(m)
def sha(v):return sha256(v).hexdigest()
def stage(art,seed,out):
    t=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==t and seed.resolve().parent==t and
       not out.exists() and not out.is_symlink(),"fresh scratch source only")
    pre=t/"g07-ceremony-exact-pins"
    rooms.stage(art,seed,pre)
    r=json.loads((pre/"receipt.json").read_bytes())
    ck(not (r["native"] or r["installer"] or r["events"] or r["warps"]) and r["rooms"]["arena"]["dry"]==390,
       "old arena is not the approved detached candidate")
    raw={};roles={}
    for name in ("lobby","arena"):
        key="motostoke_"+name
        row=r["rooms"][name]
        ck(row["map_id"] is None,"unexpected active chamber")
        raw[key]=load_checked(pre,name+".rxdata",row["compiled_sha256"])
        roles[key]=lab.gon.loads((pre/(name+"-role.rxdata")).read_bytes())[1]
    exact=ceremony.pages_for(pages,ck,check_cell,dry_visual_actor,raw,roles)
    slot="motostoke_arena"
    ck(set(exact["motostoke_lobby"])=={7340} and set(exact[slot])=={7341,7342,7343},
       "must retain old lobby entrance, Rose and taxi, not restage actors from memory")
    before=pages.mount_only_pages(raw[slot],exact[slot])
    with_kabu=kabu.wrap_kabu_contact(before,roles[slot])
    obj=lab.gon.loads(with_kabu).attrs
    initial=lab.gon.loads(before).attrs
    ck(obj["@events"].keys()==initial["@events"].keys() and
       all(obj["@events"][n]==initial["@events"][n] for n in (7341,7343)) and
       all(v==obj[k] for k,v in initial.items() if k!="@events"),
       "Kabu adapter changed the return, taxi, or room")
    actual=obj["@events"][7342].attrs["@pages"][0].attrs["@list"][0].attrs["@parameters"][0]
    ck(isinstance(actual,bytes) and b"BlueGalarKabuArenaBattle.interact(self)" in actual and
       b"BlueGalarMotostokeArenaGate.talk(:rose,self)" in actual,"earlier Rose fallback lost")
    slug,j,p,color,id,mon=outbreak.ROWS["motostoke"]
    mr=(art/(slug+".json")).read_bytes()
    png=(art/(slug+".png")).read_bytes()
    ck((lab.blob(mr),lab.blob(png))==(j,p) and p==r["rooms"]["arena"]["approved_image_git"] and mon=="TORKOAL",
       "common postgame role is not the same signed Motostoke arena")
    img=Image.open(io.BytesIO(png)).convert("RGB")
    xy,stand,face=outbreak.AT,outbreak.STAND,outbreak.FACE
    ck(dry_visual_actor(with_kabu,roles[slot],xy,stand,face) and
       all(img.getpixel((x*32+16,y*32+16))==color for x,y in (xy,stand)),
       "outbreak contact overlays furniture or its dry arrival strayed")
    m=json.loads(mr)
    dry={(x,y) for a,y,b in m["walkable_row_spans"] if 0<y<28 for x in range(a,b+1) if 0<x<39}
    other={(e.attrs["@x"],e.attrs["@y"]) for e in obj["@events"].values()}
    pre_route=lab.distances(outbreak.ENTRY,dry-other)
    late_route=lab.distances(outbreak.ENTRY,dry-other-{xy})
    ck(pre_route.keys()-late_route.keys()=={xy} and
       pre_route.get((20,12))==late_route.get((20,12))==16 and late_route.get((18,25))==3 and
       late_route.get(stand)==14,
       "Torkoal candidate affects authorized Kabu/Rose, taxi or current return path")
    event=pages.action(id,*xy,"GALAR_G07_FIRST_OUTBREAK_MOTOSTOKE",[
       pages.cmd(355,0,b"BlueGalarFirstStadiumOutbreaks.offer(:motostoke,self) if defined?(BlueGalarFirstStadiumOutbreaks)"),
       pages.cmd(0,0)])
    raw_out=pages.mount_only_pages(with_kabu,{id:event})
    final=lab.gon.loads(raw_out).attrs
    ck(final["@events"]=={**obj["@events"],id:event} and not final["@encounter_list"] and
       all(v==final[k] for k,v in obj.items() if k!="@events"),"held Torkoal Action altered old pages or map")
    out.mkdir()
    (out/"motostoke-arena.candidate.rxdata").write_bytes(raw_out)
    (out/"receipt.json").write_text(json.dumps({
        "existing_reserved_role":ceremony.ROOMS[slot],"assigned_new_map_id":None,
        "source_approved_art":p,"original_ceremony_hash":sha(before),"kabu_wrapped_hash":sha(with_kabu),
        "candidate_hash":sha(raw_out),"original_events_held_sorted":[7341,7342,7343],"original_lobby_not_changed":7340,
        "rose_fallback":True,"story_guarded_existing_return":7341,"added_postgame":{"id":id,"species":mon,"at":xy,"stand":stand},
        "actual_transfers_activated":0,"native":False,"installer":False},sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G04_G07_MOTOSTOKE_ARENA_SOURCE_OK previous_actions=3 rose_fallback=true held_torkoal=1 new_transfers=0 native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
