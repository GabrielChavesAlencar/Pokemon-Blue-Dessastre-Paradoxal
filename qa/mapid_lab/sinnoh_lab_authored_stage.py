"""SR04: project-authored layouts only. Do not execute installers or event scripts."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import struct
import sys

from compose_audit import sha
from hoenn_lab_projection import gitblob
from hoenn_lab_author_stage import put
from geometry_compose import serialize
from sinnoh_lab_author_stage import run as stage_original
from sinnoh_lab_provenance import ROOT
from verify_fixture import loads, require
from projection import map_file
from pilot_hoenn import ruby
from server.ruby_marshal import RubyData
import sinnoh_private_visual as pv
import sinnoh_f11a_gym as gym
import sinnoh_f12c2_eterna_preview as eterna

MARKER="MAPID_SINNOH_SR04_144_TERRAINS_WITH_16_AUTHORED_STAGED_OK"
def gym_cells(W,H,order):
    floor={(x,y) for y in range(1,H-1) for x in range(1,W-1)}
    cells=[0]*(W*H*3)
    for y in range(H):
        for x in range(W):
            cells[y*W+x]=385 if (x,y) not in floor else (386 if 5<=x<=9 and 2<=y<=4 else 384)
    pillars=(((3,4),(11,4),(3,6),(11,6)) if order<2 else
             ((3,3),(11,3),(5,6),(9,6),(3,8),(11,8)) if order==2 else
             ((4,3),(10,3),(4,5),(10,5),(4,7),(10,7),(2,8),(12,8)) if order==3 else
             ((3,4),(4,4),(10,4),(11,4),(3,5),(4,5),(10,5),(11,5),(5,7),(9,7)) if order==4 else
             ((3,3),(11,3),(3,5),(11,5),(5,6),(9,6),(3,8),(11,8)) if order==5 else
             ((3,3),(11,3),(4,5),(10,5),(4,6),(10,6),(2,8),(12,8)) if order==6 else
             ((3,4),(11,4),(5,5),(9,5),(3,7),(11,7),(5,8),(9,8)))
    for xy in pillars:
        cells[xy[1]*W+xy[0]]=387;floor.remove(xy)
    return cells


def eterna_cells(W,H,i,layout,UP,DOWN,EXIT):
    ground=layout(i+1)
    cells=[0]*(W*H*3)
    for y in range(H):
        for x in range(W):
            p=(x,y)
            cells[y*W+x]=(385 if p not in ground else 384)
    if i<3:cells[UP[1]*W+UP[0]]=388
    if i>0:cells[DOWN[1]*W+DOWN[0]]=389
    if i==0:cells[EXIT[1]*W+EXIT[0]]=389
    return cells


def match_fragment(src, fn, local, first, last, *, loop=False):
    tree=ast.parse(src)
    body=next(n.body for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==fn)
    if loop:
        body=next(n.body for n in body if isinstance(n,ast.For) and isinstance(n.target,ast.Tuple)
                  and [e.id for e in n.target.elts]==["i","mid"])
    start=next(i for i,n in enumerate(body) if isinstance(n,ast.Assign) and
               isinstance(n.targets[0],ast.Name) and n.targets[0].id==first)
    end=next(i for i,n in enumerate(body) if isinstance(n,ast.Assign) and
             isinstance(n.targets[0],ast.Name) and n.targets[0].id==last)
    mine=next(n.body[:-1] for n in ast.parse(Path(__file__).read_bytes()).body
              if isinstance(n,ast.FunctionDef) and n.name==local)
    require([ast.dump(x) for x in body[start:end]]==[ast.dump(x) for x in mine],
            "geometry no longer exactly matches the project-authored fragment: "+fn)


def construct(work, provenance, previous):
    stage=work/"terrain"
    keep=previous["file_sha256"]
    require(all(sha((stage/rel).read_bytes())==d for rel,d in keep.items()), "original scratch payload changed")
    by=provenance["by_symbol"]
    generated={sym:r for sym,r in by.items() if r["class"]=="project_authored"}
    require(len(generated)==16 and {r["id"] for r in generated.values()}==set(previous["authored_pending"]),
            "unexpected reserved authored set")
    for r in generated.values():
        raw=(ROOT/r["builder"]).read_bytes().replace(b"\r\n",b"\n")
        require(gitblob(raw)==r["builder_blob_lf"],"authored builder source changed")
    match_fragment(Path(gym.__file__).read_bytes(),"build","gym_cells","floor","room")
    match_fragment(Path(eterna.__file__).read_bytes(),"preview","eterna_cells","ground","room",loop=True)
    idxp=stage/"Data/MapInfos.rxdata"; tp=stage/"Data/Tilesets.rxdata"
    before_idx=loads(idxp.read_bytes()); before_tiles=loads(tp.read_bytes())
    idx,tiles=deepcopy(before_idx),deepcopy(before_tiles)
    order=max(a.attrs["@order"] for a in idx.values())
    template=loads((stage/"Data"/map_file(by["SINNOH_SANDGEM_TOWN"]["id"])).read_bytes())
    palette_template=deepcopy(tiles[template.attrs["@tileset_id"]])
    staged={}

    def add_palette(name,png,prototype,passages,priorities,terrain):
        require(pv.dims(png)[0]==256 and 0<pv.dims(png)[1]<=4096 and
                len(passages)==len(priorities)==len(terrain), "authored palette dimensions")
        n=len(tiles)
        p=deepcopy(prototype); fmt=name.encode("ascii")
        p.attrs.update({"@id":n,"@name":fmt,"@tileset_name":fmt,"@autotile_names":[b""]*7,
             "@panorama_name":b"","@fog_name":b"","@battleback_name":b"",
             "@passages":pv.table1(passages),"@priorities":pv.table1(priorities),"@terrain_tags":pv.table1(terrain)})
        tiles.append(p)
        put(stage,"Graphics/Tilesets/"+name+".png",png)
        return n

    def add_map(sym,label,w,h,cells,tid):
        nonlocal order
        dst=generated[sym]["id"]
        require(sym not in staged and dst not in idx and len(cells)==w*h*3 and any(cells),"invalid authored map")
        m=deepcopy(template)
        m.attrs.update({"@width":w,"@height":h,"@tileset_id":tid,"@events":{},"@encounter_list":[],
                    "@autoplay_bgm":False,"@autoplay_bgs":False,
                    "@data":RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))})
        raw=serialize(m)
        require(loads(raw)==m,"authored map roundtrip")
        rel="Data/"+map_file(dst)
        put(stage,rel,raw)
        order+=1
        idx[dst]=ruby("RPG::MapInfo",name=label.encode("ascii"),parent_id=0,order=order,
                       expanded=False,scroll_x=0,scroll_y=0)
        staged[sym]={"id":dst,"width":w,"height":h,"tileset":tid,"sha256":sha(raw)}

    with pv.verified_archive(work/pv.PACKS["maps"][0],"maps") as z:
        srcpal=loads(pv.member(z,pv.MAP_ROOT+"Data/Tilesets.rxdata"))[25]
        a=srcpal.attrs
        require(a["@tileset_name"]==b"indoors" and not any(a["@autotile_names"]),"unexpected original interior palette")
        layers={sym:pv.interior_cells(sym) for sym in pv.INTERIOR_SIZES}
        used={t for cel in layers.values() for t in cel if t}
        art,remap=pv.compact_atlas(pv.member(z,pv.MAP_ROOT+"Graphics/Tilesets/indoors.png"),used)
        def table(name,default):
            old=pv.table(a[name],7880)
            vals=list(old[:384])+[default]*(((len(remap)+7)//8)*8)
            for x,y in remap.items():
                vals[y]=old[x]
            return vals
        p=table("@passages",15)
        tid=add_palette("BlueLab_sinnoh_authored_homes",art,srcpal,
                        p,table("@priorities",0),table("@terrain_tags",0))
        for sym,(w,h) in pv.INTERIOR_SIZES.items():
            cells=layers[sym]
            require(bool(pv.connected(cells,w,h,pv.table(a["@passages"],7880),(w//2,h-2))),"interior spawn lost")
            add_map(sym,sym.removeprefix("SINNOH_").replace("_"," ").title(),w,h,[remap[t] if t else 0 for t in cells],tid)

    for i,leader in enumerate(gym.LEADER_ORDER):
        sym,*_,label=gym.GYM_SPECS[leader]
        tid=add_palette(f"BlueLab_sinnoh_authored_gym_{i+1}",gym.tileset_png(leader),palette_template,
                        [15]*384+[0,15,0,15,15,15,15,15], [0]*392,[0]*392)
        add_map(sym,label,gym.W,gym.H,gym_cells(gym.W,gym.H,i),tid)
    tid=add_palette("BlueLab_sinnoh_authored_galactic",eterna.tileset_png(),palette_template,
                    [15]*384+[0,15,0,15,0,0,15,15],[0]*392,[0]*392)
    for i,sym in enumerate(eterna.SYMBOLS):
        add_map(sym,f"Galactic Eterna Building {i+1}F - QA",eterna.W,eterna.H,
                eterna_cells(eterna.W,eterna.H,i,eterna.layout,eterna.UP,eterna.DOWN,eterna.EXIT),tid)
    require(staged.keys()==generated.keys(),"incomplete authored patch")
    idxp.write_bytes(serialize(idx));tp.write_bytes(serialize(tiles))
    tested=loads(idxp.read_bytes()); p=loads(tp.read_bytes())
    require(len(tested)==351 and set(tested)-set(before_idx)=={r["id"] for r in generated.values()}
            and all(tested[k]==v for k,v in before_idx.items()) and p[:len(before_tiles)]==before_tiles,
            "original map or palette changed")
    require(all(sha((stage/rel).read_bytes())==h for rel,h in keep.items()
                if rel not in ("Data/MapInfos.rxdata","Data/Tilesets.rxdata")),
            "original staged terrain or asset was overwritten")
    return {"marker":MARKER,"original_staged":128,"authored_staged":staged,
            "file_sha256":{p.relative_to(stage).as_posix():sha(p.read_bytes()) for p in stage.rglob("*") if p.is_file()},
            "stock_preserved":207,"campaign_events_imported":False,"native_tested":False}


def run(work,out,*,setup_scratch=None):
    before=out.with_name("blue-mapid-sr04-original.json")
    stage_original(work,before,setup_scratch=setup_scratch)
    provenance=out.with_name("blue-mapid-sr03-provenance.json")
    result=construct(work,json.loads(provenance.read_text(encoding="utf-8")),
                     json.loads(before.read_text(encoding="utf-8")))
    with out.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,sort_keys=True)
        f.write("\n")
    print(MARKER,"original=128 authored=16 total=144 stock=207")


if __name__=="__main__":
    run(*(Path(p) for p in sys.argv[1:]))
