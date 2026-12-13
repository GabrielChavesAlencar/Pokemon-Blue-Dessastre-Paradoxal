"""Extend the signed eight-map scratch candidate with the exact Weald pages, not boot code."""
from hashlib import sha256
import importlib.util,json,re,subprocess,sys
from pathlib import Path
import galar_g02_wedgehurst_lab_stage as lab
import galar_g01b_postwick_wedgehurst_eight as eight
import galar_g02_sonia_native_pages as pages
from galar_g02_six_map_bundle import check_cell
from galar_g03_first_mine_materialize import dry_visual_actor
import galar_g01r_hop_standin as hop_art

WEALD="195bd9fac5bc8df066175f3e62c8aac2688d051e89758248a77969b5c7dc9261"
RECIPE_COMMIT="4e56a332e4a776ded829af6552e60165cae95459"
CHAPTER_COMMIT="e6b9c5b0af90d4f049ba0a557cfffdb48eba2fc5"
ART_COMMIT="ff6091b23603b3298ad72a7584b02a51e1d01c0e"

def githead(path):
    return subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True).strip()

def sha(blob):
    return sha256(blob).hexdigest()

def guard_page(side,cap,dest,label):
    return pages.action(7022,*cap,label,[pages.cmd(111,0,12,
      ("BlueGalarWealdDoor.allowed?(self, :"+side+")").encode()),
      pages.cmd(201,1,*dest),pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])

def stage(stock,outside,inside,archive,dex,dex_binary,forest_source,chapter,cast,out):
    lab.need(githead(forest_source)==RECIPE_COMMIT and githead(chapter)==CHAPTER_COMMIT
       and githead(cast)==ART_COMMIT,"wrong exact reviewed input source")
    module_path=forest_source/"qa/mapid_lab/galar_weald_v2_stage.py"
    lab.need(lab.blob(module_path.read_bytes())=="0c53410314205b5445f42e290167470ab303d6f9",
       "changed approved Weald stage")
    artifact=lab.gon.ROOT/"qa/mapid_lab/galar_g01r_hop_standin.py"
    lab.need(lab.blob(artifact.read_bytes())=="6783c2c72cada6b7685e3ed3ff8cd851fc68b287","changed reviewed Hop art source")
    eight.build(stock,outside,inside,archive,dex,dex_binary,out)
    cohort=out/"cohort"
    data=cohort/"Data"
    gate=out/"receipt.json"
    previous=json.loads(gate.read_bytes())
    manifest=json.loads((cohort/"receipt.json").read_bytes())
    lab.need(previous["maps"]==[7000,7001,7011,7012,7021,7024,7025,7098]
         and previous["new_game_enabled"] is False,"wrong exact eight-role preimage")
    spec=importlib.util.spec_from_file_location("reviewed_galar_weald_v2",module_path)
    helper=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    stage=out/"forest"
    helper.stage(outside,archive,stage)
    r=json.loads((stage/"receipt.json").read_bytes())
    body=(stage/"Data/Map7022.rxdata").read_bytes()
    lab.need(sha(body)==WEALD==r["map_sha256"] and r["dry_cells"]==374 and r["events"]==r["encounters"]==0,
             "compiled forest plane differs from approved native dry seed")
    role=lab.gon.loads((stage/"Data/Tilesets.rxdata").read_bytes())[1]
    base=(data/"Map7000.rxdata").read_bytes()
    town=lab.gon.loads(base)
    roles=lab.gon.loads((data/"Tilesets.rxdata").read_bytes())
    index=lab.gon.loads((data/"MapInfos.rxdata").read_bytes())
    idx_copy=dict(index);roles_copy=list(roles)
    stock_paths=subprocess.check_output(["git","-C",str(stock),"ls-tree","-r","--name-only","HEAD"],text=True).splitlines()
    lab.need(7022 not in index and not any(f.lower()=="data/map7022.rxdata" for f in stock_paths),"occupied Weald ID")
    wires=(data/"map_connections.dat").read_bytes()
    lab.need(all(7022 not in row[::3] for row in lab.gon.loads(wires)),"cannot turn the Weald Action door into a seam")
    check_cell(base,roles[town.attrs["@tileset_id"]],(0,30),(1,30),4)
    check_cell(body,role,(49,66),(48,66),6)
    lab.need(dry_visual_actor(base,roles[town.attrs["@tileset_id"]],(41,16),(42,16),4),
       "Hop point has no dry approach")
    hop=pages.action(3,41,16,"GALAR_B01_HOP_FIRST_BATTLE",[
      pages.cmd(355,0,b"BlueGalarFirstHopBattle.challenge(self) if defined?(BlueGalarFirstHopBattle)"),pages.cmd(0,0)
    ],"trainer_BLUE_GALAR_HOP_QA")
    hop.attrs["@pages"][0].attrs["@graphic"].attrs["@direction"]=6
    post=guard_page("postwick",(0,30),(0,7022,48,66,4,0),"GALAR_WEALD_A_FROM_POSTWICK")
    forest=guard_page("weald",(49,66),(0,7000,1,30,6,0),"GALAR_WEALD_A_FROM_WEALD")
    (data/"Map7000.rxdata").write_bytes(pages.mount_only_pages(base,{3:hop,7022:post}))
    fm=lab.gon.loads(pages.mount_only_pages(body,{7022:forest}))
    roles.append(role)
    fm.attrs["@tileset_id"]=role.attrs["@id"]=len(roles)-1
    index[7022]=lab.gon.obj("RPG::MapInfo",name="Galar - Floresta do Sono".encode(),parent_id=0,order=len(index)+1,
                          expanded=False,scroll_x=0,scroll_y=0)
    (data/"MapInfos.rxdata").write_bytes(lab.gon.serialize(index))
    (data/"Tilesets.rxdata").write_bytes(lab.gon.serialize(roles))
    lab.need({m:index[m] for m in idx_copy}==idx_copy and roles[:-1]==roles_copy,"chapter changed earlier registry")
    with (data/"Map7022.rxdata").open("xb") as f:f.write(lab.gon.serialize(fm,extra_classes=pages.RULES))
    atlas="QA_Galar_Weald_7022_V2.png"
    with (cohort/"Graphics/Tilesets"/atlas).open("xb") as f:f.write((stage/"Graphics/Tilesets"/atlas).read_bytes())
    portrait,splash=hop_art.render()
    for rel,blob in (("Graphics/Characters/trainer_BLUE_GALAR_HOP_QA.png",portrait),("Graphics/Trainers/BLUE_GALAR_HOP_QA.png",splash)):
        dest=cohort/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open("xb") as f:f.write(blob)
    clips=("trainer_types_galar_first_hop.txt","trainers_galar_first_hop.txt")
    for p in clips:
        source=lab.gon.ROOT/"qa/mapid_lab/galar_g01r_pbs"/p
        with (cohort/"PBS"/p).open("xb") as f:f.write(source.read_bytes())
    overlay=out/"overlay-proof.json"
    subprocess.run(["ruby",str(Path(__file__).with_name("galar_g01b_weald_materialize_overlay.rb")),
                   str(data),str(cast),str(chapter),str(overlay)],check=True,timeout=50)
    exact=json.loads(overlay.read_bytes())
    lab.need((data/"map_connections.dat").read_bytes()==wires and len(exact["maps"])==3 and
             exact["cast_verified"] is True and exact["native"] is False,"wrong Weald overlay witness")
    for q in manifest["maps"].values():
        lab.need(sha((data/f'Map{q["id"]}.rxdata').read_bytes())==q["sha256"],"changed original six role maps")
    for key,value in exact["maps"].items():
        lab.need(sha((data/f"Map{key}.rxdata").read_bytes())==value,"Ruby event overlay file differs")
    gate.write_text(json.dumps({"maps":sorted(previous["maps"]+[7022]),"overlay":exact,"forest_plane":WEALD,
         "wedgehurst_six_protected":True,"weald_outer_sealed":True,"new_game_enabled":False,
         "runtime_attached":False,"native":False,"installer":False},
         sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G01B_NINE_ROLE_WEALD_STORY_SOURCE_OK maps=9 overlay=3 stock_preserved=true native=false installer=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
