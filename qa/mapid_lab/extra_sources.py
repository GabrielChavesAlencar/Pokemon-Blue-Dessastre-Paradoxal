"""W05d Stage exact Hoenn terrain and audit the real Sinnoh palette without using either installer."""
import hashlib
import copy
import json
import os
from pathlib import Path
import re
import shutil
from struct import pack, unpack_from
import sys
from urllib.parse import quote
from urllib.request import Request, urlopen

from compose_audit import plan_dry_run, summarize
from geometry_compose import compose
from projection import map_file
from verify_fixture import loads, require, text

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"scripts/regions"))
from sinnoh_source_download import retry_download  # noqa: E402
from sinnoh_private_visual import verified_archive, member, MAP_ROOT, compact_atlas, dims, map_cells, table, table1  # noqa: E402
from stage import serialize  # noqa: E402
from server.ruby_marshal import RubyData  # noqa: E402

HOENN_REV = "c59233bdbaac4fbfeca6aa01c7f05be628da2a92"
HOENN_TREE = "c3876ecea7545eb3a91b9c8748d7e2b13f07805d"
HOENN_PREFIX = f"https://raw.githubusercontent.com/SocomSeal/The-PMon-World-Project/{HOENN_REV}/" + quote("The Pokémon World Project - Hoenn") + "/"
HOENN = [(7, "Littleroot Town", "littleroot"), (101, "Route 101", "route_101")]
SINNOH = [(194, "Twinleaf Town", "twinleaf"), (193, "Route 201", "route_201")]
SINNOH_CONTRACT = "ea3aaf9687a4cb08a98235b574dd4e0e39374b1a"


def stock_source(hoenn):
    tree = json.loads((ROOT/"data/regions/hoenn-install-tree.json").read_text(encoding="utf-8"))
    require(tree["revision"] == HOENN_REV and tree["sha"] == HOENN_TREE and tree["truncated"] is False,
            "Hoenn audited manifest identity changed")
    entries = {r["path"]: r for r in tree["tree"]}
    def fetch(rel):
        row = entries[rel]
        size = row["size"]
        require(row["type"] == "blob" and 0 < size < 4_000_000 and
                re.fullmatch(r"(?:Data/[A-Za-z0-9]+\.rxdata|Graphics/(?:Tilesets|Autotiles)/[A-Za-z0-9 _.-]+\.png)", rel),
                "Hoenn source outside narrow allowlist")
        url = HOENN_PREFIX + quote(rel, safe="/")
        with urlopen(Request(url,headers={"User-Agent": "Blue-MapID-Lab"}),timeout=30) as f:
            data = f.read(size+1)
        require(len(data) == size and hashlib.sha1(b"blob "+str(size).encode()+b"\0"+data).hexdigest() == row["sha"],
                "Hoenn source bytes differ")
        path = hoenn / rel
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open("xb") as f:
            f.write(data)
        return data
    configs = loads(fetch("Data/Tilesets.rxdata"))
    fetch("Data/MapInfos.rxdata")
    assets = set()
    for id_,_,_ in HOENN:
        m = loads(fetch("Data/"+map_file(id_)))
        palette = configs[m.attrs["@tileset_id"]].attrs
        assets.add("Graphics/Tilesets/"+text(palette["@tileset_name"])+".png")
        assets.update("Graphics/Autotiles/"+text(n)+".png" for n in palette["@autotile_names"] if n)
    for path in sorted(assets):
        fetch(path)


def inspect_source(root, rows, region, revision):
    info = loads((root/"Data/MapInfos.rxdata").read_bytes())
    out = []
    for n,name,key in rows:
        require(text(info[n].attrs["@name"]) == name, "unexpected exact source map name")
        raw = (root/"Data"/map_file(n)).read_bytes()
        out.append(dict(source_id=n,name=name,stable=key,region=region,profile="original_"+region,
                        revision=revision,**summarize(raw)))
    return out


def add_sinnoh(archive, stage, plan):
    """Use the project's existing authored-atlas compactor; no donor events."""
    info_file = stage/"Data/MapInfos.rxdata"
    tiles_file = stage/"Data/Tilesets.rxdata"
    infos = loads(info_file.read_bytes())
    palettes = loads(tiles_file.read_bytes())
    old_count, old_palettes = len(infos), copy.deepcopy(palettes)
    with verified_archive(archive,"maps") as z:
        pref = MAP_ROOT
        source_idx = loads(member(z, pref+"Data/MapInfos.rxdata"))
        palette = loads(member(z, pref+"Data/Tilesets.rxdata"))[24]
        require(palette.attrs["@tileset_name"]==b"outdoors","unexpected Sinnoh palette")
        native_tables = {k:table(palette.attrs[k],7880) for k in ("@passages","@priorities","@terrain_tags")}
        preserved, used = [], set()
        for item in plan["samples"]:
            n = item["source_id"]
            raw = member(z,pref+"Data/"+map_file(n))
            world = loads(raw)
            values = map_cells(world,(item["width"],item["height"]))
            preserved.append((item,world,values))
            used.update(i for i in values if i)
        png, mapping = compact_atlas(member(z,pref+"Graphics/Tilesets/outdoors.png"),used)
        w,h = dims(png)
        require(w==256 and 0<h<=4096 and len(mapping)==len(used), "compact Sinnoh atlas outside QA bounds")
        a = palette.attrs
        index = len(palettes)
        a["@id"] = index
        a["@name"] = b"BlueLab_sinnoh outdoors"
        a["@tileset_name"] = b"BlueLab_sinnoh_outdoors"
        names = []
        for i, name in enumerate(a["@autotile_names"], 1):
            if not name:
                names.append(b"")
                continue
            checked = text(name)
            require(re.fullmatch(r"[A-Za-z0-9 _().-]+",checked) and checked not in (".",".."),"bad autotile name")
            raw = member(z,pref+"Graphics/Autotiles/"+checked+".png")
            dims(raw)
            output = f"BlueLab_sinnoh_auto_{i}"
            path = stage/"Graphics/Autotiles"/(output+".png")
            with path.open("xb") as f:
                f.write(raw)
            names.append(output.encode("ascii"))
        a["@autotile_names"] = names
        for key in ("@panorama_name","@fog_name","@battleback_name"):
            a[key] = b""
        size=384+((len(mapping)+7)//8)*8
        for k, raw in native_tables.items():
            slots=list(raw[:384])+[15 if k=="@passages" else 0]*(size-384)
            for source,dest in mapping.items():
                slots[dest]=raw[source]
            require(all(slots[dest]==raw[source] for source,dest in mapping.items()),"tile semantics changed")
            a[k]=table1(slots)
        palettes.append(palette)
        require(palettes[:len(old_palettes)]==old_palettes,"an earlier palette changed")
        (stage/"Graphics/Tilesets/BlueLab_sinnoh_outdoors.png").write_bytes(png)
        order=max(r.attrs["@order"] for r in infos.values())
        for i,(item,world,cells) in enumerate(preserved,1):
            target = item["lab_id"]
            require(target not in infos,"Sinnoh target collision")
            a=world.attrs
            nx,ny=a["@width"],a["@height"]
            count=nx*ny*3
            new_cells=[mapping[i] if i else 0 for i in cells]
            reverse={k:v for v,k in mapping.items()}
            require([reverse[i] if i else 0 for i in new_cells]==list(cells),"tile geometry changed")
            a.update({"@tileset_id":index,"@data":RubyData("Table",pack("<5I",3,nx,ny,3,count)+pack(f"<{count}H",*new_cells)),
                "@events":{},"@encounter_list":[],"@autoplay_bgm":False,"@autoplay_bgs":False})
            for k in ("@bgm","@bgs"):
                a[k].attrs["@name"]=b""
            with (stage/"Data"/map_file(target)).open("xb") as f:
                f.write(serialize(world))
            idx=source_idx[item["source_id"]]
            idx.attrs.update({"@name":b"BlueLab_sinnoh_"+idx.attrs["@name"],"@parent_id":0,"@order":order+i})
            infos[target]=idx
    require(len(infos)==old_count+2,"Sinnoh index count mismatch")
    info_file.write_bytes(serialize(infos))
    tiles_file.write_bytes(serialize(palettes))
    return [w,h]


def run(known, source_reports, temporary, report, fully_composed=None):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve()
    require(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
            all(p.resolve().parent == runner for p in (known,source_reports,temporary,report)),
            "only isolated hosted Windows allowed")
    temporary.mkdir()
    rec = json.loads(source_reports.read_text(encoding="utf-8"))
    require(rec["marker"]=="MAPID_W05_GEOMETRY_COMPOSE_OK", "verified Kanto and Johto receipts missing")
    hashes = rec["staged"]["sha256"]
    for rel,val in hashes.items():
        require(hashlib.sha256((known/rel).read_bytes()).hexdigest()==val, "earlier terrain stage changed")
    info_raw = (known/"Data/MapInfos.rxdata").read_bytes()
    palettes_raw = (known/"Data/Tilesets.rxdata").read_bytes()
    existing = loads(info_raw)
    hoenn = temporary/"hoenn"
    stock_source(hoenn)
    hs = inspect_source(hoenn,HOENN,"hoenn",HOENN_REV)
    hp = plan_dry_run(hs,existing)
    product = compose({"hoenn":hoenn},hp,info_raw,palettes_raw,temporary/"new-staged")
    require(set(product["maps"])=={2000,2001} and product["stock_index_preserved"]==212,
            "unexpected Hoenn allocation or original records lost")
    archive = temporary/"sinnoh-exact-source.zip"
    with archive.open("xb+") as stream:
        retry_download("maps",stream)
    s = []
    with verified_archive(archive,"maps") as z:
        infos = loads(member(z, MAP_ROOT+"Data/MapInfos.rxdata"))
        palettes = loads(member(z, MAP_ROOT+"Data/Tilesets.rxdata"))
        for n,name,key in SINNOH:
            require(text(infos[n].attrs["@name"])==name, "Sinnoh map name changed")
            raw = member(z,MAP_ROOT+"Data/"+map_file(n))
            s.append(dict(source_id=n,name=name,stable=key,region="sinnoh",profile="original_sinnoh",
                          revision=SINNOH_CONTRACT,**summarize(raw)))
        palette = palettes[s[0]["tileset"]].attrs
        require(palette["@tileset_name"] == b"outdoors" and all(r["tileset"]==24 for r in s),
                "Sinnoh authored palette changed")
        atlas = member(z,MAP_ROOT+"Graphics/Tilesets/outdoors.png")
        require(atlas[:8]==b"\x89PNG\r\n\x1a\n", "invalid authored atlas")
        dimensions = list(unpack_from(">II",atlas,16))
        require(dimensions==[256,29984], "Sinnoh atlas dimensions changed")
    projected = plan_dry_run(s,loads(product["contents"]["Data/MapInfos.rxdata"]))
    require(set(projected["index"])=={3000,3001},"unexpected Sinnoh assigned IDs")
    result = {"marker":"MAPID_W05_EXTRA_SOURCE_SAMPLE_OK", "hoenn":hs, "sinnoh":s,
              "sinnoh_atlas":dimensions,"sinnoh_render_status":"compact atlas required; safe IDs only",
              "discarded_outputs_not_published":True,
              "scope":"Hoenn composed terrain bytes; Sinnoh original typed audit and allocation only"}
    if fully_composed is not None:
        require(fully_composed.resolve().parent==runner and not fully_composed.exists(),"unsafe combined folder")
        shutil.copytree(known,fully_composed)
        for name, data in product["contents"].items():
            dest = fully_composed/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            require(not dest.exists() or name in ("Data/MapInfos.rxdata","Data/Tilesets.rxdata"),
                    "Hoenn collision in combined profile")
            dest.write_bytes(data)
        compacted = add_sinnoh(archive,fully_composed,projected)
        for name,digest in hashes.items():
            if name not in ("Data/MapInfos.rxdata","Data/Tilesets.rxdata"):
                require(hashlib.sha256((fully_composed/name).read_bytes()).hexdigest()==digest,"Kanto/Johto bytes changed")
        sources = {p.relative_to(fully_composed).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in fully_composed.rglob("*") if p.is_file()}
        result.update(marker="MAPID_W05_FOUR_REGION_STAGE_OK", staged={"sha256":sources},
                      sinnoh_compact_dimensions=compacted, sinnoh_render_status="compact atlas staged; native test follows",
                      scope="four regions' staged terrain samples, no imported story")
    report.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(result["marker"])


if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
