"""Stage six Wedgehurst chapter maps, retaining exact known numeric IDs in QA only."""
from hashlib import sha256
import json,os,re,subprocess,sys
from pathlib import Path
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_six_map_bundle as bundle
import galar_g02_sonia_native_pages as pages
import galar_g01b_route01_detached_composition as grass
from galar_g03_first_mine_materialize import dry_visual_actor

DEC="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
SOURCES={"Data/MapInfos.rxdata":"6901f5fa54bcb3ee7d4fe98d40b2912185501b30",
         "Data/Tilesets.rxdata":"15ecd8990c28b95835d3dbb9a0e62eb25a0dd8cc",
         "Data/map_connections.dat":"0ba94359df472e358cfe3fa92192fc82832db5b6",
         "PBS/map_connections.txt":"291957728edfa9337e67b1c32dea53b68dac7a75",
         "Data/regional_dexes.dat":"0ae0c09ed12ffaacb6485e2d650036e9545d709c"}
ROLES={"r01":(7011,"r01","Galar - Rota 1",0),"town":(7001,"town","Galar - Wedgehurst",0),
       "lab":(7024,"lab","Galar - Laboratório de Sonia",7001),
       "center":(7098,"center","Galar QA - Centro de Wedgehurst",7001),
       "r02":(7012,"route2","Galar - Rota 2",0),
       "magnolia":(7025,"magnolia","Galar - Casa de Magnolia",7012)}

def sha(data):return sha256(data).hexdigest()
def packed(data):return json.dumps(data,separators=(",",":"),ensure_ascii=False).encode()
def contact(id,xy,approach,face):return dict(id=id,xy=xy,approach=approach,facing=face)
def edge(depart,arrive,face,action=None):return dict(depart=depart,arrive=arrive,facing=face,contact=action)

def assembly(base,faces,inside,seed,dex,dex_pin,out):
    ctx=lab.gon
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir()
             and not out.resolve().is_relative_to(ctx.ROOT),"fresh isolated workspace required")
    root=subprocess.check_output(["git","-C",str(base),"rev-parse","HEAD"],text=True).strip()
    lab.need(root==DEC,"wrong baseline Git revision")
    for f,blob in SOURCES.items():
        path=base/f
        lab.need(path.is_file() and not path.is_symlink() and lab.blob(path.read_bytes())==blob,
                 "wrong baseline preimage "+f)
    index=ctx.loads((base/"Data/MapInfos.rxdata").read_bytes())
    catalogue=ctx.loads((base/"Data/Tilesets.rxdata").read_bytes())
    targets={row[0] for row in ROLES.values()}
    registry=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    roles={"r01":"route_01","town":"wedgehurst","lab":"sonia_lab",
           "r02":"route_02","magnolia":"professor_magnolia_home"}
    for name,key in roles.items():
        row=registry.get("galar:swsh:"+key)
        lab.need(row and row["id"]==ROLES[name][0] and row["owner"]=="galar" and row["state"]=="reserved",
                 "not the already reserved Galar role "+name)
    lab.need(not any(row["id"]==7098 for row in registry.values()),"QA-only Wedgehurst Center collided")
    files=subprocess.check_output(["git","-C",str(base),"ls-tree","-r","--name-only","HEAD"],text=True).splitlines()
    physical={int(m[1]) for f in files if (m:=re.fullmatch(r"Data/Map(\d+)\.rxdata",f,re.I))}
    lab.need(not (set(index)|physical)&targets,"would replace an existing map/index entry")
    conn=ctx.loads((base/"Data/map_connections.dat").read_bytes())
    lab.need(isinstance(conn,list) and all(not ({e[0],e[3]}&targets) for e in conn), "occupied stock border")
    d=json.loads(dex.read_bytes())
    lab.need(d["legacy_preserved"] and d["ordered_count"]==400 and d["compiled_candidate_sha256"]==sha(dex_pin.read_bytes()),
             "wrong signed Galar Dex candidate")
    out.mkdir()
    staging=out/"raw-chapter"
    bundle.stage(faces,inside,seed,staging)
    r01=out/"route1_candidate"
    grass.build(staging/"base_opening"/"opening",r01)
    catalog_path=staging/"combined-catalog.rxdata"
    tmp_catalog=ctx.loads(catalog_path.read_bytes())
    original_catalog=list(catalogue)
    original_index=dict(index)
    gfx=out/"Graphics"/"Tilesets";gfx.mkdir(parents=True)
    data=out/"Data";data.mkdir()
    configured={}
    tiles={}
    before=[]
    town_link=bundle.action_pair("to_center",7243,(38,21),7098,(14,15),8)
    center_link=bundle.action_pair("from_center",7244,(14,16),7001,(38,22),2)
    station_label="GALAR_B01_LEON_STATION"
    station_call=(b'if defined?(BlueGalarApprovedOpening) && BlueGalarApprovedOpening.meet_leon!(self); '
                  b'pbMessage("Leon: Vamos voltar para Postwick. Quero apresentar tres parceiros."); end')
    station=pages.action(2,14,41,station_label,[pages.cmd(355,0,station_call),pages.cmd(0,0)],"NPC_SWSH_Leon")

    for tag,(mid,key,label,parent) in ROLES.items():
        raw=(r01/"Map7011.rxdata").read_bytes() if tag=="r01" else (staging/(key+".candidate.rxdata")).read_bytes()
        model=ctx.loads(raw)
        role=tmp_catalog[model.attrs["@tileset_id"]]
        additions={}
        if tag=="town":
            bundle.check_cell(raw,role,(38,21),(38,22),8)
            lab.need(dry_visual_actor(raw,role,(14,41),(14,42),8),"Leon is not on signed station frontage")
            additions={2:station,7243:town_link}
        if tag=="center":
            bundle.check_cell(raw,role,(14,16),(14,15),2)
            additions={7244:center_link}
        if additions:
            raw=pages.mount_only_pages(raw,additions)
            model=ctx.loads(raw)
        role_name=role.attrs["@tileset_name"].decode()
        external={
          "center":staging/"center"/"candidate-atlas.png",
          "r02":staging/"route2"/"route2-atlas.png",
          "magnolia":staging/"magnolia"/"magnolia-atlas.png",
          "lab":staging/"base_opening/laboratory/Graphics/Tilesets"/(role_name+".png")}
        atlas=external.get(tag,staging/"base_opening/opening/Graphics/Tilesets"/(role_name+".png"))
        lab.need(atlas.is_file() and role_name not in tiles and model.attrs["@encounter_list"]==[],
                 "missing unique approved tile layer or unexpected per-map encounters")
        native_slot=len(catalogue)
        role.attrs["@id"]=native_slot
        model.attrs["@tileset_id"]=native_slot
        catalogue.append(role)
        on_disk=ctx.serialize(model,extra_classes=pages.RULES)
        index[mid]=ctx.obj("RPG::MapInfo",name=label.encode(),parent_id=parent,order=len(index)+1,
                          expanded=False,scroll_x=0,scroll_y=0)
        (data/f"Map{mid}.rxdata").write_bytes(on_disk)
        png=atlas.read_bytes();(gfx/(role_name+".png")).write_bytes(png)
        tiles[role_name]=sha(png)
        configured[tag]=dict(id=mid,size=[model.attrs["@width"],model.attrs["@height"]],sha256=sha(on_disk))
        before.append((mid,sorted(model.attrs["@events"])))
    lab.need(catalogue[:len(original_catalog)]==original_catalog and
              {k:index[k] for k in original_index}==original_index,"changed protected stock maps or roles")
    (data/"MapInfos.rxdata").write_bytes(ctx.serialize(index))
    (data/"Tilesets.rxdata").write_bytes(ctx.serialize(catalogue))
    (data/"regional_dexes.dat").write_bytes(dex_pin.read_bytes())
    # Physical Postwick map remains an upstream dependency of the route seam.
    transitions={
       "from_route1":edge([17,-1],[16,46],8),"back_route1":edge([16,47],[17,0],2),
       "to_lab":edge([45,36],[14,16],8,contact(7241,[45,35],[45,36],8)),
       "from_lab":edge([14,16],[45,36],2,contact(7242,[14,17],[14,16],2)),
       "to_center":edge([38,22],[14,15],8,contact(7243,[38,21],[38,22],8)),
       "from_center":edge([14,15],[38,22],2,contact(7244,[14,16],[14,15],2)),
       "to_route2":edge([54,5],[8,40],6,contact(7251,[55,5],[54,5],6)),
       "from_route2":edge([8,40],[54,5],2,contact(7252,[8,41],[8,40],2)),
       "to_magnolia":edge([42,12],[11,16],8,contact(7253,[42,11],[42,12],8)),
       "from_magnolia":edge([11,16],[42,12],2,contact(7254,[11,17],[11,16],2))}
    actors={"sonia":contact(7281,[15,8],[15,9],8),"hop":contact(7282,[14,10],[14,11],8)}
    mk=lambda v,fields:[[k,*(v[k][f] for f in fields)] for k in sorted(v)]
    target_digest=sha(packed([mk(configured,("id","size","sha256")),mk(transitions,("depart","arrive","facing","contact")),
                              list(sorted(actors.items())),35,d["list_sha256"]]))
    proof={"maps":configured,"ports":transitions,"actors":actors,"dex_index":35,"dex_list_sha256":d["list_sha256"],
        "chapter_readiness_digest":target_digest,"events":before,"graphics_hashes":tiles,"qa_center":7098,
        "base_index_sha256":sha((base/"Data/MapInfos.rxdata").read_bytes()),"candidate_index_sha256":sha((data/"MapInfos.rxdata").read_bytes()),
        "native":False,"installer":False,"upstream_start_not_included":[7000,7021],"active_load":False}
    (out/"receipt.json").write_text(json.dumps(proof,ensure_ascii=False,sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G01B_WEDGEHURST_SIX_ROLE_ASSEMBLY_OK maps=6 dex=400 center_qa=7098 native=false")

if __name__=="__main__":
    assembly(*map(Path,sys.argv[1:]))
