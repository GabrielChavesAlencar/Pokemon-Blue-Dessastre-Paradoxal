"""Stage the approved single Stow arena, with a symbolic edition leader."""
import io,json,os,sys
from hashlib import sha256
from pathlib import Path
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_post_ceremony_sealed_layouts as visual
from galar_g03_first_mine_materialize import dry_visual_actor
from galar_g04_route6_story_seats import walk

BOARD="17-stow-on-side-estadio-arena-v1"
META="77e52e41c1825e53fc3bb79b48872e43eac87ec8"
ART="e34d5ffbc3f39fb1dbf97b28911d18db440a5414479010e301c5566f652b6abf"
ACTOR=(17,10)
STAND=(17,11)
SPAWN=(17,19)
SOUTH=(17,23)
W,H=34,24

def sha(b):return sha256(b).hexdigest()

def stage(approved,seed,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.environ.get("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.resolve()==tmp,
             "new isolated game scratch required")
    m=(approved/(BOARD+".json")).read_bytes()
    b=(approved/(BOARD+".png")).read_bytes()
    d=json.loads(m)
    lab.need(lab.blob(m)==META and sha(b)==ART and d["tiles"]==[W,H] and d["mapid"] is None and
      not (d["events_added"] or d["collision_authored"] or d["engine_tested"]),"unapproved Stow arena")
    src=d["anchors_visual_only"]
    lab.need(src["oponente visual"]==list(ACTOR) and src["posição de entrada visual"]==list(SPAWN) and
             src["soleira sul visual"]==list(SOUTH),"arena named entrance drifted")
    im=Image.open(io.BytesIO(b)).convert("RGBA")
    lab.need(im.size==(W*32,H*32) and im.getchannel("A").getextrema()==(255,255),"wrong approved arena pixels")
    # Deliberately use the central authored arena aisle only. Proof never
    # describes the outer stands or north visual gate as native paths.
    dry={(x,y) for x in range(15,20) for y in range(10,20)}
    lab.need(walk(SPAWN,dry,{ACTOR}).get(STAND)==8 and SOUTH not in dry,"center aisle disconnected")
    flags=[[15]*W for _ in range(H)]
    for x,y in dry:
        flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in dry)
    _,tpl,tables=lab.donor_interior(seed)
    body,role,atlas=lab.layer.materialize(visual.render_layers(im,dry,set(),W,H),flags,set(),tpl,tables,1,"QA_Galar04_StowArena")
    lab.need(dry_visual_actor(body,role,ACTOR,STAND,8),"empty native leader approach not dry")
    script=b"BlueGalarStowArenaCast.interact!(self) if defined?(BlueGalarStowArenaCast)"
    event=pages.action(7558,*ACTOR,"GALAR_STOW_EDITION_LEADER",
      [pages.cmd(355,0,script),pages.cmd(0,0)],"trainer_BLUE_GALAR_STOW_ARENA_QA")
    candidate=pages.mount_only_pages(body,{7558:event})
    check=lab.gon.loads(candidate)
    lab.need(check.attrs["@events"].pop(7558)==event and check==lab.gon.loads(body),
             "arena Action altered untouched data")
    out.mkdir()
    r=lab.gon.serialize([None,role])
    a=lab.visual.png(atlas)
    marker=lab.visual.png(pages.standin_sprite())
    for f,raw in (("StowArena.candidate.rxdata",candidate),("StowArena-role.rxdata",r),
                   ("QA_Galar04_StowArena.png",a),("trainer_BLUE_GALAR_STOW_ARENA_QA.png",marker)):
        (out/f).write_bytes(raw)
    receipt={"schema":"mapid-galar-g04-stow-arena-scratch-v1","map_id":None,"single_arena":True,
      "map_sha256":sha(candidate),"role_sha256":sha(r),"atlas_sha256":sha(a),"art_placeholder":True,
      "actor":ACTOR,"approach":STAND,"entry_visual":SPAWN,"sealed_south":SOUTH,"event_id_scratch":7558,
      "leader_by_edition":{"sword":"BEA","shield":"ALLISTER"},"native":False,"installer":False,"mounted":False}
    (out/"receipt.json").write_text(json.dumps(receipt,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G04_STOW_ARENA_LEADER_PAGE_SCRATCH_OK arenas=1 editions=2 map_ids=0 native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
