"""Author the original Milo arena and a distinct later Tsareena contact; never install."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_post_ceremony_sealed_layouts as layouts
import galar_g07_first_outbreak_arenas_source as wave
from galar_g05_axewell_riverbank_pair import plane
from galar_g02_six_map_bundle import check_cell

ROLE="turffield_arena"
W,H=40,29
MILO_ID=7690
MILO=(20,12)
MILO_STAND=(20,13)
MILO_FACE=8
MILO_NAME="GALAR_G03_TURFFIELD_MILO"
CHALLENGER=(20,17)
def ck(v,m):
    if not v:raise ValueError(m)
def sha(v):return sha256(v).hexdigest()

def stage(art,seed,out):
    temp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==temp and seed.resolve().parent==temp and
       not out.exists() and not out.is_symlink(),"isolated source-only arena")
    slug,meta_pin,img_pin,raid_color,raid_id,raid_species=wave.ROWS["turffield"]
    meta=(art/(slug+".json")).read_bytes()
    png=(art/(slug+".png")).read_bytes()
    j=json.loads(meta)
    ck((lab.blob(meta),lab.blob(png))==(meta_pin,img_pin) and j["grid"]==[W,H] and j["visual_only"] is True and
       j["collision"]=="Prévia estrutural: sem eventos, regiões de colisão ou transferências serializadas no MapID." and j["tile_px"]==32 and j["walk_cells"]==j["walk_candidate_cells"]==395 and
       j["portals"]=={"Túnel sul · desafiante":list(wave.CAP)} and
       j["landmarks"]==[{"name":"Marca do desafiante","xy":list(CHALLENGER),"standing":True},
                         {"name":"Posição de Milo","xy":list(MILO),"standing":True}] and raid_species=="TSAREENA",
       "signed arena art, origin or roster changed")
    pic=Image.open(io.BytesIO(png)).convert("RGBA")
    def center(o):
        x,y=o
        return pic.getpixel((x*32+16,y*32+16))[:3]
    ck(pic.size==(W*32,H*32) and pic.getchannel("A").getextrema()==(255,255) and
       [center(a) for a in (MILO,MILO_STAND,CHALLENGER,wave.AT,wave.STAND,wave.ENTRY)]==
         [(108,154,93),(78,133,93),(79,108,84),raid_color,raid_color,(52,76,73)],
       "a chosen contact left the signed arena field")
    floor=set()
    for left,y,right in j["walkable_row_spans"]:
        ck(0<=left<=right<W and 0<=y<H,"illegal approved row span")
        if 0<y<H-1:
            row={(x,y) for x in range(left,right+1) if 0<x<W-1}
            ck(not floor&row,"overlapping signed row spans")
            floor|=row
    ck(len(floor)==390 and CHALLENGER in floor and wave.CAP not in floor,"unsafe external edge or lost challenge stance")
    ordinary=lab.distances(wave.ENTRY,floor)
    with_milo=lab.distances(wave.ENTRY,floor-{MILO})
    with_both=lab.distances(wave.ENTRY,floor-{MILO,wave.AT})
    ck(len(ordinary)==len(floor) and ordinary.keys()-with_both.keys()=={MILO,wave.AT} and
       with_both[MILO_STAND]==with_milo[MILO_STAND] and with_both[CHALLENGER]==with_milo[CHALLENGER] and
       with_both[wave.STAND]==14 and with_both[MILO_STAND]==15,
       "placing Tsareena would change the original approach to Milo")
    flags=[[15]*W for _ in range(H)]
    for x,y in floor:
        flags[y][x]=sum(k for k,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in floor)
    _,template,tables=lab.donor_interior(seed)
    body,role,atlas=lab.layer.materialize(layouts.render_layers(pic,floor,set(),W,H),flags,set(),
        template,tables,1,"QA_Galar_Turffield_Arena_Approved")
    before=lab.gon.loads(body).attrs
    dims,data=lab.gon.table_values(before["@data"])
    ps=lab.gon.table_values(role.attrs["@passages"])[1]
    ts=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
    ck(dims==(3,W,H,3) and not before["@events"] and not before["@encounter_list"] and
       all((ps[t]&15)==flags[(i//W)%H][i%W] and ts[t]!=10 for i,t in enumerate(data) if t),
       "native-format arena would create a wild encounter or alter collision")
    check_cell(body,role,wave.CAP,wave.ENTRY,2)
    for xy,stand in ((MILO,MILO_STAND),(wave.AT,wave.STAND)):
        a,b=plane(body,role,xy),plane(body,role,stand)
        ck(a and b and all(not p[0]&1 for p in a) and all(not p[0]&8 for p in b),"no reciprocal dry route to Action")
    acts={
        MILO_ID:pages.action(MILO_ID,*MILO,MILO_NAME,[
            pages.cmd(355,0,b"BlueGalarTurffieldMilo.offer(self) if defined?(BlueGalarTurffieldMilo)"),pages.cmd(0,0)]),
        raid_id:pages.action(raid_id,*wave.AT,"GALAR_G07_FIRST_OUTBREAK_TURFFIELD",[
            pages.cmd(355,0,b"BlueGalarFirstStadiumOutbreaks.offer(:turffield,self) if defined?(BlueGalarFirstStadiumOutbreaks)"),
            pages.cmd(0,0)])
    }
    candidate=pages.mount_only_pages(body,acts)
    after=lab.gon.loads(candidate).attrs
    ck(after["@events"]==acts and all(v==after[k] for k,v in before.items() if k!="@events"),"map or passage change outside held Actions")
    out.mkdir()
    (out/"turffield-arena.candidate.rxdata").write_bytes(candidate)
    (out/"turffield-arena-role.rxdata").write_bytes(lab.gon.serialize([None,role]))
    (out/"turffield-arena-atlas.png").write_bytes(lab.visual.png(atlas))
    (out/"receipt.json").write_text(json.dumps({"role":ROLE,"map_id":None,"art":img_pin,"native":False,
       "installer":False,"active_transfers":0,"active_battles":0,"opening_milo_leader_only":True,
       "dry_floor":len(floor),"challenger":CHALLENGER,"door_cap":wave.CAP,"door_stand":wave.ENTRY,
       "candidate_hash":sha(candidate),"milo":{"id":MILO_ID,"name":MILO_NAME,"at":MILO,"stand":MILO_STAND,"face":MILO_FACE},
       "postgame":{"id":raid_id,"species":raid_species,"at":wave.AT,"stand":wave.STAND,"face":wave.FACE},
       "steps_milo_stand":with_both[MILO_STAND],"steps_postgame_stand":with_both[wave.STAND]},
       sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G03_G07_TURFFIELD_ARENA_SOURCE_OK rooms=1 dry_floor=390 held_actions=2 active_transfers=0 native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
