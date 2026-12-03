"""SR03: stage 128 genuine geometry maps with compact, losslessly reindexed palettes."""
from collections import defaultdict
from copy import deepcopy
import json
from pathlib import Path
import re
import struct
import sys

from compose_audit import binary, read_donor, sha
from geometry_compose import serialize
from hoenn_lab_author_stage import put
from projection import map_file
from sinnoh_lab_provenance import MARKER as PROVENANCE, run as audit
from verify_fixture import loads, require, text
from audit_sinnoh_expansion_f03 import table
from server.ruby_marshal import RubyData
from sinnoh_city_expansion import city_atlases
import sinnoh_private_visual as pv

MARKER = "MAPID_SINNOH_SR03_128_ORIGINAL_TERRAINS_STAGED_OK"
FIELDS = ("@passages","@priorities","@terrain_tags")


def compose(author_zip, source_proof, dest):
    require(source_proof["marker"] == PROVENANCE and not dest.exists(), "census identity or scratch output wrong")
    rows = {sym:r for sym,r in source_proof["by_symbol"].items() if r["class"]=="original"}
    generated_ids = {r["id"] for r in source_proof["by_symbol"].values() if r["class"]=="project_authored"}
    require(len(rows)==128 and len(generated_ids)==16, "wrong intake provenance")
    stock, stock_raw, palette_blob = read_donor()
    donor_tiles = loads(binary(palette_blob))
    idx, palettes = deepcopy(stock), deepcopy(donor_tiles)
    source_to_target = {r["source_file_id"]:r["id"] for r in rows.values()}
    all_ids = set(source_to_target.values()) | generated_ids
    require(len(source_to_target)==128 and all_ids==set(range(3000,3144)) and all_ids.isdisjoint(idx),
            "reservation mismatch with stock")
    worlds, source_cells, atlas_sets, assets, checks = {}, {}, defaultdict(dict), {}, {}
    order = max(r.attrs["@order"] for r in idx.values())
    with pv.verified_archive(author_zip,"maps") as z:
        src_tiles = loads(pv.member(z,pv.MAP_ROOT+"Data/Tilesets.rxdata"))
        src_infos = loads(pv.member(z,pv.MAP_ROOT+"Data/MapInfos.rxdata"))
        for sym,r in rows.items():
            sid,tid = r["source_file_id"],r["tileset"]
            raw = pv.member(z,pv.MAP_ROOT+"Data/"+map_file(sid))
            require(sha(raw)==r["sha256"] and tid in (24,25), f"unexpected pinned map or tileset {sym}")
            m=loads(raw); a=m.attrs
            w,h=r["dim"]
            require(m.name=="RPG::Map" and (a["@width"],a["@height"],a["@tileset_id"])==(w,h,tid),
                    "wrong terrain identity: "+sym)
            cells=table(a["@data"],(3,w,h,3))
            require(any(cells) and all(t == 0 or 48<=t<7880 for t in cells), "unreviewed source tile: "+sym)
            worlds[sym]=m; source_cells[sym]=cells
            atlas_sets[tid][sym]={t for t in cells if t>=384}
        atlases, palette_attrs, tables = {}, {}, {}
        for tid,sets in atlas_sets.items():
            p=src_tiles[tid].attrs
            sheet=text(p["@tileset_name"])
            require(sheet=={24:"outdoors",25:"indoors"}[tid], "unexpected original palette")
            atlas=pv.member(z,pv.MAP_ROOT+"Graphics/Tilesets/"+sheet+".png")
            atlases.update(city_atlases(atlas,sets))
            tables[tid]={k:pv.table(p[k],7880) for k in FIELDS}
            names=[]
            require(len(p["@autotile_names"])==7, "invalid source autotile slots")
            for slot, n in enumerate(p["@autotile_names"]):
                name=text(n)
                if not name:
                    names.append(b"")
                    continue
                require(re.fullmatch(r"[A-Za-z0-9 _.()_-]{1,100}",name) and
                        not name.endswith((" ",".")), "unreviewed source autotile name")
                target=f"BlueLab_sinnoh_{tid}_auto_{slot+1}"
                art=pv.member(z,pv.MAP_ROOT+"Graphics/Autotiles/"+name+".png")
                w,h=pv.dims(art)
                require(0<w<=4096 and 0<h<=4096,"autotile dimensions")
                assets[f"Graphics/Autotiles/{target}.png"]=art
                names.append(target.encode("ascii"))
            palette_attrs[tid]=names
    for sym,r in sorted(rows.items(),key=lambda entry:entry[1]["id"]):
        sid,dst,tid=r["source_file_id"],r["id"],r["tileset"]
        w,h=r["dim"]; m=worlds[sym]; a=m.attrs
        src_cells=source_cells[sym]
        require(all(t==0 or t>=384 or palette_attrs[tid][t//48-1] for t in src_cells),
                "source terrain uses missing autotile: "+sym)
        png,rename=atlases[sym]
        require(pv.dims(png)[0]==256 and 0 < pv.dims(png)[1] <=4096, "unsafe compact atlas dimensions")
        reverse={v:k for k,v in rename.items()}
        cells=[rename[t] if t>=384 else t for t in src_cells]
        require(len(set(rename.values()))==len(rename) and
                all(x==reverse.get(y,y) for x,y in zip(src_cells,cells,strict=True)), "lossy tile remap: "+sym)
        palette=deepcopy(src_tiles[tid]); pa=palette.attrs
        new_tid=len(palettes)
        name=f"BlueLab_sinnoh_{dst}"
        pa.update({"@id":new_tid,"@name":name.encode(),"@tileset_name":name.encode(),
                   "@autotile_names":palette_attrs[tid],"@panorama_name":b"",
                   "@fog_name":b"","@battleback_name":b""})
        for k, old in tables[tid].items():
            n=384+((len(rename)+7)//8)*8
            dest_values=list(old[:384])+([15] if k=="@passages" else [0])*(n-384)
            for i,j in rename.items():
                dest_values[j]=old[i]
            require(all(old[x]==dest_values[y] for x,y in zip(src_cells,cells,strict=True)),
                    "passability/priority/terrain changed: "+sym)
            pa[k]=pv.table1(dest_values)
        palettes.append(palette)
        assets[f"Graphics/Tilesets/{name}.png"]=png
        num=len(cells)
        a.update({"@tileset_id":new_tid,"@events":{},"@encounter_list":[],
                  "@autoplay_bgm":False,"@autoplay_bgs":False,
                  "@data":RubyData("Table",struct.pack("<5I",3,w,h,3,num)+struct.pack(f"<{num}H",*cells))})
        for field in ("@bgm","@bgs"):
            a[field].attrs["@name"]=b""
        map_raw=serialize(m)
        require(loads(map_raw)==m, "terrain did not survive roundtrip")
        rel="Data/"+map_file(dst)
        put(dest,rel,map_raw)
        order+=1
        info=deepcopy(src_infos[sid])
        parent=source_to_target.get(r["parent"],0)
        require(type(parent) is int and parent!=dst and (parent==0 or parent in source_to_target.values()),
                "orphan or self-parent")
        info.attrs.update({"@parent_id":parent,"@order":order})
        idx[dst]=info
        checks[dst]={"symbol":sym,"source_id":sid,"dimensions":[w,h],"tileset":new_tid,
                     "parent":parent,"sha256":sha(map_raw)}
    for k in checks:
        parents=set()
        while k in checks:
            require(k not in parents, "source parent cycle")
            parents.add(k); k=checks[k]["parent"]
    put(dest,"Data/MapInfos.rxdata",serialize(idx))
    put(dest,"Data/Tilesets.rxdata",serialize(palettes))
    for rel,png in assets.items():
        put(dest,rel,png)
    actual=loads((dest/"Data/MapInfos.rxdata").read_bytes())
    final_palettes=loads((dest/"Data/Tilesets.rxdata").read_bytes())
    require(len(actual)==335 and all(actual[k]==v for k,v in stock.items()) and set(actual)-set(stock)==set(checks)
            and final_palettes[:len(donor_tiles)]==donor_tiles and len(final_palettes)==len(donor_tiles)+128,
            "stock data changed or remap incomplete")
    require({p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()} ==
            set(assets)|{"Data/MapInfos.rxdata","Data/Tilesets.rxdata"}|{"Data/"+map_file(k) for k in checks},
            "unknown staged file")
    return {"marker":MARKER,"source_archive_sha256":source_proof["exact_original_archive_sha256"],
            "original_staged":128,"authored_pending":sorted(generated_ids),"maps":checks,
            "file_sha256":{p.relative_to(dest).as_posix():sha(p.read_bytes()) for p in dest.rglob("*") if p.is_file()},
            "stock_preserved":len(stock),"events_imported":False,"runtime_started":False}


def run(work,out,*,setup_scratch=None):
    receipt_path=out.with_name("blue-mapid-sr03-provenance.json")
    audit(work,receipt_path,setup_scratch=setup_scratch)
    result=compose(work/pv.PACKS["maps"][0],json.loads(receipt_path.read_text(encoding="utf-8")),work/"terrain")
    with out.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,sort_keys=True)
        f.write("\n")
    print(MARKER,"original=128 authored_pending=16 stock=207")


if __name__ == "__main__":
    run(*(Path(p) for p in sys.argv[1:]))
