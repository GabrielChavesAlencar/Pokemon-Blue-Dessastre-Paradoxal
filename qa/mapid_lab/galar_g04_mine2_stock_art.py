"""Bind existing stock Galar sprites to signed Mine 2 event/trainer roles."""
import json,os,sys
from pathlib import Path
from hashlib import sha1,sha256
from PIL import Image
from io import BytesIO
from galar_g02_south_delta import load_checked
import galar_postwick_pilot as native
STOCK=[["Characters","NPC_SWSH_Bede.png","BlueGalarMineBedeQA.png","5dd6b34b2663fbf877d04524a39876f555d755a3"],["Characters","NPC_SWSH_Worker_Man.png","BlueGalarMineWorkerQA.png","4968f3da1b4f4f5d547dac673019c89228f4c87c"],["Characters","NPC_SWSH_Worker_Woman.png","BlueGalarMineWorkerWomanQA.png","6ae9742471395570c8424438f8adbc2d4c5bfba3"],["Characters","NPC_SWSH_Yell_Grunt_Woman.png","BlueGalarMineYellQA.png","b50d64be0135c1a059c32c15c077b5f4cc996efc"],["Characters","NPC_SWSH_Kabu.png","BlueGalarMineKabuQA.png","bab343d3ba5cdd68394b3a2b4e7af9df7ce6b199"],["Characters","NPC_SWSH_Rain_Staff.png","BlueGalarMineRailQA.png","0696327180f846c324761a0f084c9d775e0c835e"],["Characters","NPC_SWSH_Yell_Grunt_Man.png","BlueGalarMineYellManQA.png","eea48928d2d3e0c98953d707eddda24095a56f97"],["Characters","NPC_SWSH_Marnie.png","BlueGalarBudewMarnieQA.png","b992e2531d7f59183f1d718874efa4156a9e2df2"],["Trainers","GALARIAN_SWSH_BEDE.png","BLUE_GALAR_MINE2_BEDE.png","eedcdfe9a7d46765983ea7732c9844e752869b28"],["Trainers","GALARIAN_SWSH_WORKER_MAN.png","BLUE_GALAR_MINE2_WORKER.png","e3988f459cdd0c7d10a6a069af8e392acc5766e0"],["Trainers","GALARIAN_SWSH_WORKER_WOMAN.png","BLUE_GALAR_MINE2_WORKER_F.png","9f314e02f7923f89f9104b74be290846a677d9db"],["Trainers","GALARIAN_SWSH_YELL_GRUNT_WOMAN.png","BLUE_GALAR_MINE2_YELL_F.png","8bd9307464025f09db5b5bf848306cd7204255b6"],["Trainers","GALARIAN_SWSH_YELL_GRUNT_MAN.png","BLUE_GALAR_MINE2_YELL.png","ea700557f380c46f6858a617deae720220c13cd2"],["Trainers","GALARIAN_SWSH_RAILSTAFF.png","BLUE_GALAR_MINE2_RAIL.png","54ebabaef55842bc2b7420da91ad6292a200830e"],["Trainers","GALARIAN_SWSH_MARNIE.png","BLUE_GALAR_BUDEW_MARNIE.png","457811e4a43ffede59427deba2a7321075a7ce4d"]]
ROLES={"bede":"BlueGalarMineBedeQA","francis":"BlueGalarMineWorkerQA","yvonne":"BlueGalarMineWorkerWomanQA",
       "yell":"BlueGalarMineYellQA","kabu":"BlueGalarMineKabuQA","vincent":"BlueGalarMineRailQA"}
def sha(raw):return sha256(raw).hexdigest()
def ck(ok,msg):
    if not ok:raise ValueError(msg)
def stage(corridor,catalog,stock,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
        p.resolve().parent==tmp and not p.is_symlink() for p in (corridor,catalog,out)),"isolated source only")
    raw=(corridor/"receipt.json").read_bytes()
    d=json.loads(raw);t=json.loads((catalog/"receipt.json").read_bytes())
    ck(d["map_count"]==30 and t["corridor"]==sha(raw) and len(t["rows"])==7 and
       set(d["mine_story_actions"])==set(ROLES) and not d["armed"] and not t["battles_mounted"],"wrong source cohort")
    rel="Data/Map7027.rxdata"
    m=native.loads(load_checked(corridor/"delta",rel,d["delta"][rel]["after"])).attrs
    for key,alias in ROLES.items():
        row=d["mine_story_actions"][key];e=m["@events"][row["id"]].attrs
        p=e["@pages"][0].attrs
        ck(p["@graphic"].attrs["@character_name"]==alias.encode() and row["sprite_role"]==alias and
           e["@name"]==("GALAR_MINE2_STORY_"+key.upper()).encode(),"wrong role binding")
    expect=set(row["id"][0]+".png" for row in t["rows"].values())
    ck(expect=={dst for kind,_,dst,_ in STOCK if kind=="Trainers"},"portrait does not match typed trainer")
    files={}
    out.mkdir()
    for kind,source,dest,pin in STOCK:
        rel=f"Graphics/{kind}/{source}"
        path=stock/rel;data=path.read_bytes()
        ck(path.resolve().is_relative_to(stock.resolve()) and not path.is_symlink() and
           sha1(f"blob {len(data)}\0".encode()+data).hexdigest()==pin,"unexpected sprite: "+rel)
        im=Image.open(BytesIO(data));im.verify()
        im=Image.open(BytesIO(data)).convert("RGBA")
        w,h=im.size
        ck(w<=1024 and h<=1024 and im.getbbox() and (kind!="Characters" or
            w%4==0 and h%4==0 and sum(bool(im.crop((x*w//4,y*h//4,(x+1)*w//4,(y+1)*h//4)).getbbox())
              for y in range(4) for x in range(4))==16),"invalid directional art: "+rel)
        dest_rel=f"Graphics/{kind}/{dest}"
        p=out/dest_rel;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f:f.write(data)
        files[dest_rel]={"from":rel,"git":pin,"sha256":sha(data),"dimensions":[w,h]}
    (out/"receipt.json").write_text(json.dumps({"corridor":sha(raw),"files":files,
       "on_map_cast":ROLES,"marnie_and_second_yell_mounted":False,"armed":False,"native":False},sort_keys=True)+"\n")
    print("MAPID_GALAR_G04_MINE2_STOCK_ART_OK actors=6 portraits=7 secondary_sheets=2 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
