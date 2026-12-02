"""JR05: mount 74 original terrain files in scratch, never install a campaign."""
import json
from pathlib import Path
import subprocess
import sys

from compose_audit import JOHTO_ARCHIVE_SHA256, binary, read_donor, sha
from geometry_compose import ASSET_NAME, compose, serialize
from johto_lab_projection import MARKER as PROJECTION
from projection import map_file, parse_map_file
from verify_fixture import loads, require, text

QA = Path(__file__).resolve().parent
AUTHOR_ROOT = "Remastered Kanto Johto Map Pack"
MARKER = "MAPID_JOHTO_JR05_74_TERRAIN_FILES_STAGED_OK"


def extract(tool, archive, source, paths):
    require(source.name == AUTHOR_ROOT and source.parent.is_dir(), "unexpected extraction root")
    member_paths = [AUTHOR_ROOT + "/" + p for p in sorted(set(paths))]
    require(bool(member_paths), "empty extraction plan")
    subprocess.run([str(tool),"x",str(archive),"-o"+str(source.parent),*member_paths,"-y","-bd"],
                   check=True,timeout=60)
    missing = [p for p in paths if not (source/p).is_file() or (source/p).is_symlink()
               or not (source/p).resolve().is_relative_to(source.resolve())]
    require(not missing,"missing or unsafe author members: "+repr(missing))


def needed_art(source, palette_ids):
    palettes = loads((source/"Data/Tilesets.rxdata").read_bytes())
    names = set()
    for i in sorted(palette_ids):
        rec = palettes[i].attrs
        autotiles = rec["@autotile_names"]
        require(len(autotiles)==7,"unexpected terrain palette shape")
        items = [("Tilesets",text(rec["@tileset_name"]))]
        items.extend(("Autotiles",text(x)) for s,x in enumerate(autotiles)
                     if not (s==6 and text(x)=="R49Water"))
        for folder,n in items:
            if not n:
                continue
            require(ASSET_NAME.fullmatch(n) and n not in (".","..") and
                    not n.endswith((".", " ")), "unreviewed art filename")
            names.add("Graphics/"+folder+"/"+n+".png")
    return sorted(names)


def main(tool, archive, source, jr04, output, report):
    require(not output.exists() and not report.exists(), "outputs already exist")
    require(archive.stat().st_size==8_330_075 and sha(archive.read_bytes())==JOHTO_ARCHIVE_SHA256,
            "author archive unchanged check failed")
    contract = json.loads((QA/"johto_lab_candidate.json").read_text(encoding="utf-8"))
    proof = json.loads(jr04.read_text(encoding="utf-8"))
    targets = set(range(1000,1074))
    require(proof["marker"]==PROJECTION and set(proof["ids"])==targets and
            proof["mapped"]==74 and len(proof["index_model"])==74 and proof["legacy_aliases"]==[] and
            contract["author_sha256"]==JOHTO_ARCHIVE_SHA256,"exact projected candidate missing")
    rows = contract["maps"]
    require(len(rows)==74 and {r["id"] for r in rows}==targets,"johto candidate mismatch")
    for r in rows:
        p = source/"Data"/map_file(r["source_id"])
        require(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==r["sha256"],
                "projected source changed: "+p.name)
    palette_ids = {r["tileset"] for r in rows}
    require(palette_ids=={22,23,24}, "unexpected source palette ids")
    extract(tool,archive,source,["Data/Tilesets.rxdata"])
    art = needed_art(source,palette_ids)
    print("JR05 exact palette members:", json.dumps(art,ensure_ascii=True))
    extract(tool,archive,source,art)
    old_index, stock_index_bytes, palettes_blob = read_donor()
    stock_palettes = binary(palettes_blob)
    require(set(old_index).isdisjoint(targets),"candidate would overwrite base")
    plan = {"samples":[{"region":"johto","source_id":r["source_id"],"lab_id":r["id"]} for r in rows]}
    result = compose({"johto":source},plan,stock_index_bytes,stock_palettes,output)
    contents = result.pop("contents")
    # Geometry composition uses a flat terrain staging index by default. The
    # JR04 model owns the full author hierarchy in this isolated candidate.
    # Only candidate metadata is reparented; original stock stays unchanged.
    index_file = output/"Data/MapInfos.rxdata"
    final_index = loads(index_file.read_bytes())
    parent_by_id = {int(n):record["parent_id"] for n,record in proof["index_model"].items()}
    require(set(parent_by_id)==targets and
            all(type(parent) is int and (parent==0 or parent in targets) for parent in parent_by_id.values()),
            "unowned projected map parent")
    for child in sorted(targets):
        seen=set()
        n=child
        while n:
            require(n not in seen,"projected hierarchy cycle")
            seen.add(n)
            n=parent_by_id[n]
        final_index[child].attrs["@parent_id"]=parent_by_id[child]
    contents["Data/MapInfos.rxdata"]=serialize(final_index)
    index_file.write_bytes(contents["Data/MapInfos.rxdata"])
    final_index=loads(index_file.read_bytes())
    old_palettes = loads(stock_palettes)
    final_palettes = loads((output/"Data/Tilesets.rxdata").read_bytes())
    require(set(final_index)==set(old_index)|targets and all(final_index[k]==v for k,v in old_index.items()) and
            final_palettes[:len(old_palettes)]==old_palettes and
            len(final_palettes)==len(old_palettes)+3,"original index or palettes rewritten")
    paths = {p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()}
    require(paths==set(contents) and len({p.casefold() for p in paths})==len(paths),"stage inventory drift")
    new_paths = {parse_map_file(Path(p).name) for p in paths if p.startswith("Data/Map") and
                 p!="Data/MapInfos.rxdata"}
    require(new_paths==targets,"staged map files and projected IDs disagree")
    source_palettes = loads((source/"Data/Tilesets.rxdata").read_bytes())
    exact = {}
    for r in rows:
        n = r["id"]
        source_map = loads((source/"Data"/map_file(r["source_id"])).read_bytes()).attrs
        stage_map = loads((output/"Data"/map_file(n)).read_bytes()).attrs
        planned = proof["index_model"][str(n)]
        require(planned["file"]==map_file(n) and planned["parent_id"]==final_index[n].attrs["@parent_id"],
                "staged tree does not match projected hierarchy")
        require(all(stage_map[k]==source_map[k] for k in ("@data","@width","@height")) and
                stage_map["@events"]=={} and stage_map["@encounter_list"]==[],
                "geometry changed or campaign entered terrain stage")
        a = source_palettes[r["tileset"]].attrs
        b = final_palettes[stage_map["@tileset_id"]].attrs
        require(all(a[k]==b[k] for k in ("@passages","@terrain_tags","@priorities")),
                "terrain movement table changed")
        exact[str(n)] = {"source": r["source_id"], "map_sha256": sha((output/"Data"/map_file(n)).read_bytes())}
    report_data = {"marker":MARKER,"author_sha256":JOHTO_ARCHIVE_SHA256,"reindexed":74,
                   "native_previously_verified":2,"stock_original_index_entries":207,
                   "palettes":sorted(palette_ids),"art_count":len(art),"legacy_aliases":[],
                   "events_in_stage":0,"non_root_projected_maps":sum(n!=0 for n in parent_by_id.values()),
                   "sha256_files":{p:sha(raw) for p,raw in contents.items()},
                   "maps":exact,"engine_tested_in_run":False}
    with report.open("x",encoding="utf-8") as f:
        json.dump(report_data,f,indent=2,sort_keys=True)
        f.write("\n")
    print(MARKER,"staged=74 native_previously_verified=2 base_index_preserved=207", "projected_parents="+str(sum(n!=0 for n in parent_by_id.values())))


if __name__ == "__main__":
    main(*(Path(p) for p in sys.argv[1:]))
