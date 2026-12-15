"""Reconstruct Ballonlea arena from its signed board and add one held Bede Action."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as layer
import galar_g02_sonia_native_pages as pages
from galar_g02_six_map_bundle import check_cell
from galar_g05_axewell_riverbank_pair import plane

BOARD="18-ballonlea-estadio-arena-v1"
PINS=("ba4daef8b6bc9ae2dfcc6e6c713b0874df73bb02","8344a7043cd1bc3dac6b72c821bbde242a5b9d6e")
_ID=7685
NAME="GALAR_G07_BALLONLEA_BEDE"
W,H=34,24
AT,STAND,FACE=(15,12),(15,13),8
OPAL,OPAL_STAND=(17,10),(17,11)
SOUTH,APPROACH,NORTH=(17,23),(17,22),(17,4)
def ck(v,m):
    if not v:raise ValueError(m)
def sha(v):return sha256(v).hexdigest()
def stage(art,seed,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==root and seed.resolve().parent==root
       and not out.exists() and not out.is_symlink(),"fresh hosted scratch only")
    md=(art/(BOARD+".json")).read_bytes()
    png=(art/(BOARD+".png")).read_bytes()
    m=json.loads(md)
    ck((lab.blob(md),lab.blob(png))==PINS and m["clean_sha256"]==sha(png) and m["tiles"]==[W,H] and
       m["mapid"] is None and not (m["events_added"] or m["collision_authored"] or m["engine_tested"]) and
       m["anchors_visual_only"]=={"soleira sul visual":list(SOUTH),"acesso norte visual":list(NORTH),
          "oponente visual":list(OPAL),"posição de entrada visual":[17,19]},
       "signed Ballonlea arena, not a wiki map or new stadium")
    pic=Image.open(io.BytesIO(png)).convert("RGBA")
    ck(pic.size==(W*32,H*32) and pic.getchannel("A").getextrema()==(255,255),"exact approved arena scale no longer matches")
    pixels=pic.convert("RGB")
    ck(all(pixels.getpixel((x*32+16,y*32+16))==(120,182,164) for x,y in (AT,STAND,OPAL,OPAL_STAND)) and
       all(pixels.getpixel((x*32+16,y*32+10))==(128,109,168) for x,y in (APPROACH,(17,21))) and
       pixels.getpixel((17*32+16,5*32+16))==(111,92,151),"placement overlapped decoration or the spectator ring")
    floor={(x,y) for x in range(6,28) for y in range(9,21)}|{(x,y) for x in range(14,20) for y in (21,22)}
    ck(not ({SOUTH,NORTH,(17,5),(2,9),(31,9)}&floor),"the outdoor/public doors and stadium seating must be sealed")
    base=lab.distances(APPROACH,floor)
    only_post=lab.distances(APPROACH,floor-{AT})
    ck(len(base)==len(floor) and base.keys()-only_post.keys()=={AT} and
       STAND in only_post and OPAL in only_post and only_post[OPAL_STAND]==base[OPAL_STAND],
       "postgame stage must not steal the actual Opal seat or change the walk to Opal")
    masks=[[15]*W for _ in range(H)]
    for x,y in floor:
        masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in floor)
    _,tpl,tables=lab.donor_interior(seed)
    raw,role,atlas=lab.layer.materialize(layer.render_layers(pic,floor,set(),W,H),masks,set(),tpl,tables,1,
                                        "QA_Galar_Ballonlea_Fairy_Arena")
    before=lab.gon.loads(raw).attrs
    shape,ids=lab.gon.table_values(before["@data"])
    flags=lab.gon.table_values(role.attrs["@passages"])[1]
    tags=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
    ck(shape==(3,W,H,3) and not before["@events"] and not before["@encounter_list"] and
       all(flags[t]&15==masks[(i//W)%H][i%W] and tags[t]!=10 for i,t in enumerate(ids) if t),
       "approved maze generated an unintended encounter or collision")
    check_cell(raw,role,SOUTH,APPROACH,2)
    here,there=plane(raw,role,STAND),plane(raw,role,AT)
    ck(here and there and all(not p[0]&8 for p in here) and all(not p[0]&1 for p in there),
       "postgame scene is not a reciprocal dry contact")
    script=b"BlueGalarBallonleaPostgame.offer(self) if defined?(BlueGalarBallonleaPostgame)"
    e=pages.action(_ID,*AT,NAME,[pages.cmd(355,0,script),pages.cmd(0,0)])
    new=pages.mount_only_pages(raw,{_ID:e})
    got=lab.gon.loads(new).attrs
    ck(got["@events"]=={_ID:e} and all(v==got[k] for k,v in before.items() if k!="@events"),
       "held page changed the Fairy arena or added a battle trigger/warp")
    out.mkdir()
    (out/"ballonlea-arena.candidate.rxdata").write_bytes(new)
    (out/"ballonlea-arena-role.rxdata").write_bytes(lab.gon.serialize([None,role]))
    (out/"ballonlea-arena-atlas.png").write_bytes(lab.visual.png(atlas))
    (out/"receipt.json").write_text(json.dumps({"role":"ballonlea_postgame_bede","art":PINS[1],"after":sha(new),
       "map_id":None,"native":False,"installer":False,"active_scene":False,"active_transfers":0,
       "opal_anchor":OPAL,"opal_stand":OPAL_STAND,"opal_mounted":False,"bede":{"id":_ID,"name":NAME,"at":AT,"stand":STAND,"face":FACE},
       "field_dry_cells":len(floor),"steps_to_bede_stand":only_post[STAND],"north_closed":True},
       sort_keys=True)+"\n",encoding="utf8")
    print(f"MAPID_GALAR_G07_BALLONLEA_FAIRY_ARENA_BEDE_SOURCE_OK rooms=1 floor={len(floor)} held_contacts=1 new_ids=0 native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
