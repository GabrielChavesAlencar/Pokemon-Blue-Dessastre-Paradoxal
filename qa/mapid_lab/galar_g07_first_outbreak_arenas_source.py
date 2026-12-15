"""Stage first-wave outbreak seats, applying only the exact detached Hulbury preimage."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_g03_hulbury_story_interiors as hul
import galar_g03_hulbury_interior_actions as casts
from galar_g05_axewell_riverbank_pair import plane
from galar_g02_south_delta import load_checked

ROWS={
 "turffield":("11-turffield-arena-v1","88a6dc6045233f8d6df65674b0975fae0fc9e5ef","fffcb86bbcf6b370ff5e69b191b41d1bc7736aa3",(108,154,93),7686,"TSAREENA"),
 "hulbury":("12-hulbury-arena-v1","4109fd781738dd788295d05fee4f158a3c0a239e","67daddef4b0f741d376ffaea97b9b24adfbb6dcb",(96,145,186),7687,"GYARADOS"),
 "motostoke":("08-motostoke-arena-v1","fe3464c80cc6e9abdd663f18dc08ecaccb437525","2308cbc85e3d93e0dbf3a7accd5c1eb28f2534aa",(168,126,94),7688,"TORKOAL"),
}
AT,STAND,FACE=(17,14),(17,15),8
CAP,ENTRY=(19,28),(19,27)
def sha(v):return sha256(v).hexdigest()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(art,seed,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==root and seed.resolve().parent==root and
       not out.exists() and not out.is_symlink(),"source scratch only")
    verdict={}
    for name,(slug,j,p,swatch,id,mon) in ROWS.items():
        meta=(art/(slug+".json")).read_bytes()
        img=(art/(slug+".png")).read_bytes()
        m=json.loads(meta)
        ck((lab.blob(meta),lab.blob(img))==(j,p) and m["visual_only"] is True and m["grid"]==[40,29] and
           m["portals"]=={"Túnel sul · desafiante":[19,28]} and m["walk_candidate_cells"]==395,
           "an approved existing arena was substituted")
        im=Image.open(io.BytesIO(img)).convert("RGB")
        ck(im.size==(1280,928) and all(im.getpixel((x*32+16,y*32+16))==swatch for x,y in (AT,STAND)),
           "seat is not the approved inner dry field")
        floor={(x,y) for l,y,r in m["walkable_row_spans"] for x in range(l,r+1)}-{(x,28) for x in range(40)}
        first=lab.distances(ENTRY,floor-{(20,12)})
        after=lab.distances(ENTRY,floor-{AT,(20,12)})
        ck(first.keys()-after.keys()=={AT} and after.get((20,13))==first.get((20,13)) and STAND in after,
           "outbreak seat clobbered the existing leader's approach")
        verdict[name]={"board":p,"id":id,"species":mon,"actor":AT,"stand":STAND,"face":FACE,
                       "visual_path_steps":after[STAND],"bound_map_id":None,"candidate":None}
    original=root/"g07-first-arena-hulbury"
    prior=root/"g07-first-arena-hulbury-casts"
    hul.stage(art,seed,original)
    casts.stage(original,prior)
    auth=json.loads((original/"receipt.json").read_bytes())
    witness=json.loads((prior/"receipt.json").read_bytes())
    ar=witness["rooms"]["arena"]
    ck(not any(witness[k] for k in ("native","installer","armed")) and ar["map_id"] is None and ar["actors"]["nessa"]["event"]==1,
       "exact previous Nessa scene is required")
    body=load_checked(prior,"arena.candidate.rxdata",ar["after"])
    role=lab.gon.loads(load_checked(original,"arena-tileset.rxdata",auth["rooms"]["arena"]["role_sha256"]))[1]
    pt,ps=plane(body,role,AT),plane(body,role,STAND)
    ck(pt and ps and all(not x[0]&1 and x[2]!=10 for x in pt) and all(not x[0]&8 and x[2]!=10 for x in ps),
       "no reciprocal native-format dry stance on original Hulbury")
    before=lab.gon.loads(body).attrs
    ck(set(before["@events"])=={1} and not before["@encounter_list"],"Nessa or base arena encounters changed")
    eid=ROWS["hulbury"][4]
    event=pages.action(eid,*AT,"GALAR_G07_FIRST_OUTBREAK_HULBURY",[
        pages.cmd(355,0,b"BlueGalarFirstStadiumOutbreaks.offer(:hulbury,self) if defined?(BlueGalarFirstStadiumOutbreaks)"),
        pages.cmd(0,0)])
    new=pages.mount_only_pages(body,{eid:event})
    actual=lab.gon.loads(new).attrs
    ck(actual["@events"]=={**before["@events"],eid:event} and all(x==actual[k] for k,x in before.items() if k!="@events"),
       "replacement lost Nessa or modified geometry")
    verdict["hulbury"].update(candidate=sha(new),preimage=sha(body),preserved_native_events=[1])
    out.mkdir()
    (out/"hulbury-first-wave.candidate.rxdata").write_bytes(new)
    (out/"receipt.json").write_text(json.dumps({"first_wave":verdict,"native":False,"installer":False,"live_actors":0,
       "active_transfers":0,"signed_visual_seats":3,"native_format_candidates":1,
       "preserve_for_future":{"turffield":"Milo exact role required","motostoke":"retain Kabu/Rose fallback 7342; no replacement built"}},
       sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G07_FIRST_OUTBREAK_ARENAS_SOURCE_OK signed_visual_seats=3 native_format_candidates=1 nessa_preserved=1 native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
