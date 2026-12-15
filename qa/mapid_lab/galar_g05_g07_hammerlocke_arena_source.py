"""Author signed Hammerlocke's original arena: Raihan and later Haxorus stay separate and held."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_post_ceremony_sealed_layouts as layouts
import galar_g07_second_outbreak_arenas_source as second
from galar_g03_first_mine_materialize import dry_visual_actor
from galar_g02_six_map_bundle import check_cell

RAIHAN_ID=7695
RAIHAN=(17,10)
RAIHAN_STAND=(17,11)
RAIHAN_NAME="GALAR_G05_HAMMERLOCKE_RAIHAN_ARENA"
ENTRY=(17,22)
SOUTH=(17,23)
NORTH=(17,4)
W,H=34,24
def ck(v,m):
    if not v:raise ValueError(m)
def sha(v):return sha256(v).hexdigest()
def stage(art,seed,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==root and seed.resolve().parent==root
       and not out.exists() and not out.is_symlink(),"fresh scratch for signed role only")
    slug,mp,ip,rgb,post_id,matrix=second.ROWS["hammerlocke"]
    mb=(art/(slug+".json")).read_bytes()
    pic=(art/(slug+".png")).read_bytes()
    j=json.loads(mb)
    ck((lab.blob(mb),lab.blob(pic))==(mp,ip) and sha(pic)==j["clean_sha256"] and j["tiles"]==[W,H] and
       j["mapid"] is None and not any(j[x] for x in ("collision_authored","events_added","engine_tested")) and
       j["anchors_visual_only"]=={"soleira sul visual":list(SOUTH),"acesso norte visual":list(NORTH),
          "oponente visual":list(RAIHAN),"posição de entrada visual":[17,19]} and
       matrix=={"sword":"HAXORUS","shield":"HAXORUS"},"cannot replace the signed arena or borrow a cup final")
    im=Image.open(io.BytesIO(pic)).convert("RGBA")
    ck(im.size==(W*32,H*32) and im.getchannel("A").getextrema()==(255,255) and
       all(im.getpixel((x*32+16,y*32+16))[:3]==rgb for x,y in (RAIHAN,RAIHAN_STAND,second.AT,second.STAND)) and
       im.getpixel((17*32+16,22*32+10))[:3]==(151,77,87),
       "the held contacts or southern carpet drifted")
    # The painted stands and north decorative entrance are not travel lanes.
    dry={(x,y) for x in range(6,28) for y in range(9,21)}|{(x,y) for x in range(14,20) for y in (21,22)}
    original=lab.distances(ENTRY,dry-{RAIHAN})
    both=lab.distances(ENTRY,dry-{RAIHAN,second.AT})
    ck(original.keys()-both.keys()=={second.AT} and both[RAIHAN_STAND]==original[RAIHAN_STAND]==11 and
       both[second.STAND]==9 and SOUTH not in dry and NORTH not in dry,"signed arena walk obstructs earlier fight or opens gate")
    flags=[[15]*W for _ in range(H)]
    for x,y in dry:
        flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in dry)
    _,tpl,tab=lab.donor_interior(seed)
    body,role,atlas=lab.layer.materialize(layouts.render_layers(im,dry,set(),W,H),flags,set(),tpl,tab,1,
                                         "QA_Galar_Hammerlocke_Dragon_Arena")
    attr=lab.gon.loads(body).attrs
    dims,tiles=lab.gon.table_values(attr["@data"])
    masks=lab.gon.table_values(role.attrs["@passages"])[1]
    tags=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
    ck(dims==(3,W,H,3) and not attr["@events"] and not attr["@encounter_list"] and
       all((masks[t]&15)==flags[(i//W)%H][i%W] and tags[t]!=10 for i,t in enumerate(tiles) if t),
       "native-format floor changed or acquired encounters")
    check_cell(body,role,SOUTH,ENTRY,2)
    ck(dry_visual_actor(body,role,RAIHAN,RAIHAN_STAND,8) and
       dry_visual_actor(body,role,second.AT,second.STAND,second.FACE),"one scene lacks dry reciprocal footing")
    base={
      RAIHAN_ID:pages.action(RAIHAN_ID,*RAIHAN,RAIHAN_NAME,[pages.cmd(355,0,
         b"BlueGalarHammerlockeRaihan.offer(self) if defined?(BlueGalarHammerlockeRaihan)"),pages.cmd(0,0)]),
      post_id:pages.action(post_id,*second.AT,"GALAR_G07_SECOND_OUTBREAK_HAMMERLOCKE",[pages.cmd(355,0,
         b"BlueGalarSecondStadiumOutbreaks.offer(:hammerlocke,self) if defined?(BlueGalarSecondStadiumOutbreaks)"),pages.cmd(0,0)])
    }
    raw=pages.mount_only_pages(body,base)
    end=lab.gon.loads(raw).attrs
    ck(end["@events"]==base and all(v==end[k] for k,v in attr.items() if k!="@events"),
       "approved map changed beyond exactly two held pages")
    out.mkdir()
    (out/"hammerlocke-arena.candidate.rxdata").write_bytes(raw)
    (out/"hammerlocke-arena-role.rxdata").write_bytes(lab.gon.serialize([None,role]))
    (out/"hammerlocke-arena-atlas.png").write_bytes(lab.visual.png(atlas))
    (out/"receipt.json").write_text(json.dumps({"map_id":None,"candidate":sha(raw),"board":ip,"dry_cells":len(dry),
       "native":False,"installer":False,"active_transfers":0,"active_battles":0,"legacy_exterior_touched":False,
       "raihan":{"id":RAIHAN_ID,"name":RAIHAN_NAME,"at":RAIHAN,"stand":RAIHAN_STAND,"face":8,"requires":"vault_three_real_duos"},
       "haxorus":{"id":post_id,"at":second.AT,"stand":second.STAND,"face":second.FACE,"editions":matrix},
       "opening_vault_rendezvous_reference":7540,"kept_southern_cap":SOUTH,"steps":[both[RAIHAN_STAND],both[second.STAND]]},
       sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G05_G07_HAMMERLOCKE_ARENA_SOURCE_OK rooms=1 held_actions=2 original_vault_unchanged=true native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
