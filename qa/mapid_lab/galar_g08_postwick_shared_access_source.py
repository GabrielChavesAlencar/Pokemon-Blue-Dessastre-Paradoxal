"""Stage one Galar regional agent on the signed Postwick opening cohort, do not enable it."""
from hashlib import sha256
from pathlib import Path
import json,os,sys
from PIL import Image
import galar_g01b_weald_nine_roles as opening
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import load_checked
from galar_g05_axewell_riverbank_pair import plane
from galar_g03_first_mine_materialize import dry_visual_actor

ID=7696
NAME="GALAR_G08_POSTWICK_REGIONAL_AGENT"
AT=(36,18)
STAND=(36,19)
INLAND=(36,20)
ROUTE=(32,2)
HOME=(7021,7,7,2)
PRIOR={1,2,3,7022,7210}
PINS=("1fd124dbb19f609bf82f3960990b763130a19f58","87b858cf66b20fa0bee48c3c676cbc726578dddb")
def ck(v,m):
    if not v:raise ValueError(m)
def sha(v):return sha256(v).hexdigest()
def stage(stock,art,inside,seed,dex,dex_data,forest,chapter,cast,out):
    t=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==t and seed.resolve().parent==t and
       not out.exists() and not out.is_symlink(),"only fresh rooted scratch")
    pre=t/"g08-signed-opening-unchanged"
    opening.stage(stock,art,inside,seed,dex,dex_data,forest,chapter,cast,pre)
    r=json.loads((pre/"receipt.json").read_bytes())
    ck(not (r["native"] or r["installer"] or r["runtime_attached"] or r["new_game_enabled"]) and
       r["maps"]==[7000,7001,7011,7012,7021,7022,7024,7025,7098] and
       r["wedgehurst_six_protected"],"cannot replace signed shared save cohort")
    f=pre/"cohort/Data"
    post=load_checked(f,"Map7000.rxdata",r["overlay"]["maps"]["7000"])
    home=load_checked(f,"Map7021.rxdata",r["overlay"]["maps"]["7021"])
    a=lab.gon.loads(post).attrs; h=lab.gon.loads(home).attrs; roles=lab.gon.loads((f/"Tilesets.rxdata").read_bytes())
    role=roles[a["@tileset_id"]]
    meta=(art/"11-postwick-v3.json").read_bytes(); png=(art/"11-postwick-v3.png").read_bytes()
    ck((lab.blob(meta),lab.blob(png))==PINS and json.loads(meta)["dimensoes_grade"]==[51,33] and
       set(a["@events"])==PRIOR and not a["@encounter_list"],"missing original doors, Hop, or NPC anchors")
    img=Image.open(art/"11-postwick-v3.png").convert("RGB")
    ck(all(img.getpixel((x*32+16,y*32+16))==(205,164,117) for x,y in (AT,STAND,INLAND,ROUTE)) and
       dry_visual_actor(post,role,AT,STAND,8),"agent seat is not the approved outdoor road")
    _dims,cells=lab.gon.table_values(a["@data"]); _size,passage=lab.gon.table_values(role.attrs["@passages"])
    w,k=a["@width"],a["@height"]
    layer=lambda x,y:[passage[c]&15 for z in range(3) if (c:=cells[z*w*k+y*w+x])]
    blocked={(e.attrs["@x"],e.attrs["@y"]) for e in a["@events"].values()}
    ck(not {AT,STAND,INLAND,ROUTE}&blocked,"candidate impinges on an existing original actor")
    seen={STAND:0}; todo=[STAND]
    for x,y in todo:
        for bit,dx,dy,back in lab.DIRS:
            xx,yy=x+dx,y+dy;q=(xx,yy)
            if not (0<=xx<w and 0<=yy<k) or q in seen or q in blocked or q==AT:continue
            curr,nxt=layer(x,y),layer(xx,yy)
            if curr and nxt and all(not z&bit for z in curr) and all(not z&back for z in nxt):
                seen[q]=seen[(x,y)]+1;todo.append(q)
    ck(INLAND in seen and ROUTE in seen and 15<=seen[ROUTE]<=40,"no confirmed away-step or road connection on signed native format")
    hz=plane(home,roles[h["@tileset_id"]],HOME[1:3])
    ck(hz and any(b[0]&15!=15 and b[2]!=10 for b in hz),"original title bedroom point must remain a valid distinct contact")
    old_wire=sha((f/"map_connections.dat").read_bytes())
    event=pages.action(ID,*AT,NAME,[pages.cmd(355,0,
        b"BlueGalarRegionalAccess.offer(self) if defined?(BlueGalarRegionalAccess)"),pages.cmd(0,0)])
    new=pages.mount_only_pages(post,{ID:event})
    after=lab.gon.loads(new).attrs
    ck(after["@events"]=={**a["@events"],ID:event} and all(v==after[key] for key,v in a.items() if key!="@events") and
       sha((f/"Map7000.rxdata").read_bytes())==sha(post) and sha((f/"map_connections.dat").read_bytes())==old_wire,
       "existing Postwick map, route links or actors were mutated")
    out.mkdir()
    (out/"Map7000-local-agent.candidate.rxdata").write_bytes(new)
    (out/"receipt.json").write_text(json.dumps({"native":False,"installer":False,"enabled":False,
       "new_ids":0,"active_transfers":0,"shared_save_changed":False,"required_installer_proof":"not issued",
       "home":{"reserved_map_id":HOME[0],"tile":HOME[1:],"body":sha(home)},
       "port":{"reserved_map_id":7000,"arrival":[*STAND,8],"next_inland":INLAND,"event":ID,
        "event_name":NAME,"actor":AT,"prior_events":sorted(PRIOR),"before":sha(post),"candidate":sha(new),
        "north_road_steps":seen[ROUTE],"connections":old_wire},
       "outside_arrivals_must_be_supplied_by_shared_installer":True},sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G08_POSTWICK_AGENT_SOURCE_OK old_events=5 held_agents=1 no_title_or_save_change=true native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
