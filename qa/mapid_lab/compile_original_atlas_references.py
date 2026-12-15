"""Build original graphics-layer references, never publish a usable TownMap pack."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import tarfile
import zlib

KANTO = {
    "graphics/region_map/region_map.png": "4e2d06c82cd140eac48898614bb254a728378e47",
    "graphics/region_map/kanto.bin": "a8b0c176e37939a04dcfc489cf4d251725edd5c2",
    "graphics/region_map/region_map.pal": "b223aac5e3b4c16f5376f528821a2a2bca2738f8",
    "src/data/region_map/region_map_layout_kanto.h": "80fb433eb8cb0ad52898d373ed10d6a0a8d4f49b",
    "src/region_map.c": "d65f99fefa2c3a4bff11a69e674894bfd9a51374",
}
HOENN = {
    "graphics/pokenav/region_map/map.png": "08df6eb295f1c69f6976a0ba3bb4a8cf3248d481",
    "graphics/pokenav/region_map/map.bin": "889fd6d363f3c4700f0103305ffe09c141695393",
    "graphics/pokenav/region_map/map.pal": "78ffc009a345c22c9c27b1e9dc888eeeddac7eda",
    "src/data/region_map/region_map_sections.json": "49426128b8b75a640f47361f19296a33c82f3f71",
    "src/data/region_map/region_map_layout.h": "32ce91724d978d966f32d8d418f3e4bb124d06fb",
    "src/region_map.c": "8989cccd678c7fd951e2b688b9b4a3a533938d03",
}
ARCHIVE = "ac9252d9b986ececdd53ff2e9ee26f7bd0000e71b532af35a8b8631c0bcfbd72"
RUBY = r"""require 'json'
module RPG; class MapInfo; end; end
x=Marshal.load(STDIN.binmode.read)
abort 'invalid map infos' unless x.is_a?(Hash)
puts JSON.generate(x.transform_values { |v|
  abort 'invalid MapInfo' unless v.is_a?(RPG::MapInfo)
  v.instance_variable_get(:@name).to_s.dup.force_encoding('UTF-8').scrub
})
"""

def digest(blob):
    return hashlib.sha256(blob).hexdigest()

def read_exact(root, pins):
    source = {}
    for p, blob in pins.items():
        # Some donor .pal files have worktree line-ending conversion. Check
        # the exact source object at its pinned path, not normalized bytes.
        data = subprocess.check_output(["git", "-C", str(root), "show", "HEAD:"+p])
        assert hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == blob, p
        source[p] = data
    return source

def chunk(name, data):
    return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))

def packed_png(width, height, rows):
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(b"\0"+row for row in rows), 9)) + chunk(b"IEND", b""))

def indices(png):
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    offset, stream = 8, bytearray()
    while offset < len(png):
        size = struct.unpack_from(">I", png, offset)[0]
        kind = png[offset+4:offset+8]
        data = png[offset+8:offset+8+size]
        assert zlib.crc32(kind + data) == struct.unpack_from(">I", png, offset+8+size)[0]
        if kind == b"IHDR":
            width, height, depth, color, cm, fm, im = struct.unpack(">IIBBBBB", data)
            assert (depth,color,cm,fm,im) == (8,3,0,0,0)
        if kind == b"IDAT":
            stream.extend(data)
        offset += size + 12
    raw = zlib.decompress(stream)
    assert len(raw) == height * (width + 1)
    rows = [bytes(width)]
    for y in range(height):
        off = y * (width + 1)
        mode, bits = raw[off], bytearray(raw[off+1:off+1+width])
        assert mode in range(5)
        for x, value in enumerate(bits):
            a = bits[x-1] if x else 0
            b = rows[-1][x]
            c = rows[-1][x-1] if x else 0
            if mode == 4:
                p = a + b - c
                d = (abs(p-a), abs(p-b), abs(p-c))
                delta = (a,b,c)[d.index(min(d))]
            else:
                delta = (0, a, b, (a+b)//2)[mode]
            bits[x] = (value + delta) & 255
        rows.append(bits)
    return width, height, rows[1:]

def palette(raw):
    lines = raw.decode("ascii").splitlines()
    assert lines[:2] == ["JASC-PAL","0100"]
    rows = [tuple(map(int, row.split())) for row in lines[3:]]
    assert len(rows) == int(lines[2]) and all(len(row) == 3 and all(0 <= v <= 255 for v in row) for row in rows)
    return rows

def render(source, kind):
    if kind == "KANTO":
        base, tiles, rawmap, palfile, stride, rows, sixteen = "graphics/region_map/", "region_map.png", "kanto.bin", "region_map.pal", 30, 20, True
    else:
        base, tiles, rawmap, palfile, stride, rows, sixteen = "graphics/pokenav/region_map/", "map.png", "map.bin", "map.pal", 64, 64, False
    width, height, tex = indices(source[base+tiles])
    assert width % 8 == height % 8 == 0
    pal = palette(source[base+palfile])
    tilemap = list(struct.unpack("<600H", source[base+rawmap])) if sixteen else list(source[base+rawmap])
    assert len(tilemap) == stride * rows
    img = [bytearray() for _ in range(rows*8)]
    used = collections.Counter()
    for i, word in enumerate(tilemap):
        tile = word & 0x3ff if sixteen else word
        assert tile < (width//8)*(height//8), (kind, i, tile)
        horiz, vert = sixteen and word & 0x400, sixteen and word & 0x800
        bank = word >> 12 if sixteen else 0
        for v in range(8):
            by = tile // (width//8)*8 + (7-v if vert else v)
            for u in range(8):
                bx = tile % (width//8)*8 + (7-u if horiz else u)
                pixel = tex[by][bx]
                if sixteen:
                    local = pixel & 15
                    pi = bank*16+local
                    visible = local != 0
                else:
                    pi = pixel - 112  # native GBA BG_PLTT_ID(7)
                    visible = pixel != 0
                if visible:
                    assert pi in range(len(pal)), (kind, i, tile, pixel, pi)
                    used[pi] += 1
                    img[i//stride*8+v].extend((*pal[pi],255))
                else:
                    img[i//stride*8+v].extend((0,0,0,0))
    assert len(used) >= 10, (kind,used)
    return packed_png(stride*8, rows*8, img), {"canvas_pixels":[stride*8, rows*8],"source_color_entries":len(used),
        "rgba_pixel_sha256":digest(b"".join(img)),"visible_pixels":sum(used.values()),"tile_entries":len(tilemap)}

def layout(source, path, width, height):
    text = source[path].decode()
    if "[LAYER_MAP]" in text:
        text = text.split("[LAYER_MAP] =",1)[1].split("[LAYER_DUNGEON]",1)[0]
    rows = [tuple(row.split(", ")) for row in re.findall(r"\{(MAPSEC_[A-Z0-9_, ]+)\}", text)]
    assert len(rows) == height and all(len(row)==width for row in rows), (path,len(rows),[len(r) for r in rows])
    out = collections.defaultdict(list)
    for y,row in enumerate(rows):
        for x,section in enumerate(row):
            if section != "MAPSEC_NONE":
                out[section].append([x,y])
    return out

def pocorecords(archive, manifest):
    assert digest(archive.read_bytes()) == ARCHIVE
    expected = json.loads(manifest.read_text())["files"]
    def checked(tar, name):
        info = tar.getmember(name)
        assert info.isfile() and info.size == expected[name]["bytes"]
        data = tar.extractfile(info).read()
        assert digest(data) == expected[name]["sha256"], name
        return data
    with tarfile.open(archive, "r:gz") as tar:
        result = subprocess.run(["ruby","-e",RUBY],input=checked(tar,"Data/MapInfos.rxdata"),capture_output=True,check=True)
        names = json.loads(result.stdout)
        bodies = {}
        for name in expected:
            match = re.fullmatch(r"Data/Map(\d+)\.rxdata",name)
            if match:
                mid = match[1].lstrip("0")
                assert mid in names, mid
                bodies[int(mid)] = digest(checked(tar,name))
        return names,bodies

def classify(mid, exact_names, section, layer, names, bodies, region):
    label = names.get(str(mid))
    graphics_cells = layer.get(section, [])
    return {"region":region,"map_id":mid,"exact_index_label":label,"original_section":section,
        "original_section_cells":graphics_cells,"map_body_sha256":bodies.get(mid),
        "owned_section_reference":bool(label in exact_names and mid in bodies and graphics_cells),
        "section_ref_only_not_runtime_position":True,"armed_fly":False,"fly_location":None}

def main():
    p=argparse.ArgumentParser()
    for key in ("kanto", "hoenn", "archive", "manifest", "out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    kanto,hoenn=read_exact(a.kanto,KANTO),read_exact(a.hoenn,HOENN)
    kgeom = layout(kanto,"src/data/region_map/region_map_layout_kanto.h",22,15)
    hgeom = layout(hoenn,"src/data/region_map/region_map_layout.h",28,15)
    hg = {row["id"]: row for row in json.loads(hoenn["src/data/region_map/region_map_sections.json"])["map_sections"]}
    assert [hg["MAPSEC_LITTLEROOT_TOWN"][x] for x in ("x","y")]==[4,11]
    assert hgeom["MAPSEC_LITTLEROOT_TOWN"] == [[4,11]]
    assert kgeom["MAPSEC_LAVENDER_TOWN"] == [[18,6]]
    names,bodies=pocorecords(a.archive,a.manifest)
    proposal=[
        ("KANTO",347,{"Route 9","Rota 9","Kanto Route 9","Kanto - Route 9","Kanto - Rota 9"}, "MAPSEC_ROUTE_9"),
        ("KANTO",348,{"Route 10","Rota 10","Kanto Route 10","Kanto - Route 10","Kanto - Rota 10"}, "MAPSEC_ROUTE_10"),
        ("KANTO",352,{"Lavender Town","Lavender","Cidade de Lavender","Kanto - Lavender Town"}, "MAPSEC_LAVENDER_TOWN"),
        ("HOENN",2000,{"Littleroot Town","Littleroot","Cidade de Littleroot","Hoenn - Littleroot Town","Hoenn - Littleroot","BlueLab_hoenn_Littleroot Town"}, "MAPSEC_LITTLEROOT_TOWN"),
    ]
    # Exact explicit signed native label matches, never an ID/range guess.
    hoenn_more=(
        (2001, "BlueLab_hoenn_Route 101", "MAPSEC_ROUTE_101", [[4,10]]),
        (2006, "BlueLab_hoenn_Oldale Town", "MAPSEC_OLDALE_TOWN", [[4,9]]),
        (2010, "BlueLab_hoenn_Petalburg City", "MAPSEC_PETALBURG_CITY", [[1,9]]),
        (2035, "BlueLab_hoenn_Mauville City", "MAPSEC_MAUVILLE_CITY", [[8,6],[9,6]]),
        (2042, "BlueLab_hoenn_Verdanturf Town", "MAPSEC_VERDANTURF_TOWN", [[4,6]]),
        (2047, "BlueLab_hoenn_Fallarbor Town", "MAPSEC_FALLARBOR_TOWN", [[3,0]]),
        (2052, "BlueLab_hoenn_Lavaridge Town", "MAPSEC_LAVARIDGE_TOWN", [[5,3]]),
        (2058, "BlueLab_hoenn_Fortree City", "MAPSEC_FORTREE_CITY", [[12,0]]),
        (2077, "BlueLab_hoenn_Sootopolis City", "MAPSEC_SOOTOPOLIS_CITY", [[21,7]]),
        (2095, "BlueLab_hoenn_Route 102", "MAPSEC_ROUTE_102", [[2,9],[3,9]]),
    )
    for mid,label,sec,cells in hoenn_more:
        assert hgeom[sec]==cells and mid in bodies
        proposal.append(("HOENN",mid,{label},sec))
    proposed = [classify(mid,nn,sec,kgeom if region=="KANTO" else hgeom,names,bodies,region) for region,mid,nn,sec in proposal]
    # Independent same-project native attestation; source lanes are not merged.
    # The physical Map372 body was read/checked elsewhere, never extracted here.
    assert kgeom["MAPSEC_CELADON_CITY"] == [[11,6]]
    proposed.append({"region":"KANTO","map_id":372,"attested_label":"Celadon City",
        "older_archive_index_label":names.get("372"),"original_section":"MAPSEC_CELADON_CITY",
        "original_section_cells":kgeom["MAPSEC_CELADON_CITY"],
        "map_body_sha256":"94d4af3d059064456f45a28e3430d1e8ddce5e664a3d093c13bce0baa6125bac",
        "body_provenance":"independent_read_only_poco_and_original_FireRed_donor_114_layout_60x49",
        "corroborating_source_commit":"2739f357ee966f0204f90b056773c6a605dc988b",
        "corroborating_static_run":49630065275,"owned_section_reference":True,
        "section_ref_only_not_runtime_position":True,"armed_fly":False,"fly_location":None})
    all_supported=(2000,)+tuple(row[0] for row in hoenn_more)+(372,)
    assert tuple(r["map_id"] for r in proposed if r["owned_section_reference"]) == all_supported
    assert all(not r["armed_fly"] and r["fly_location"] is None for r in proposed)
    out={"format":1,"scope":"nonboot original graphics references, no packaged game and no native joins",
         "native_town_map_written":False,"fly_points_armed":0,"map_positions_written":False,
         "mapinfo_archive_sha256":ARCHIVE,"section_reference_proposals":proposed,
         "regions":{}}
    for region,source,geometry in (("KANTO",kanto,kgeom),("HOENN",hoenn,hgeom)):
        bitmap,report=render(source,region)
        # Do not publish the donor's graphics or create a live Graphics folder.
        expected={"KANTO":"2215f71d35c1942e310b3d6daebe7056592f81882aa917e6bdded26d0b96ee62",
                  "HOENN":"2dd9ee2fd204b1a8750d4ee1d88af22cf87ab3db38d8f3f14455ae6d6706d7ad"}
        assert report["rgba_pixel_sha256"]==expected[region], region
        report["rendered_rgba_png_sha256"]=digest(bitmap)
        report["section_count"]=len(geometry)
        report["source_blobs"]=KANTO if region=="KANTO" else HOENN
        out["regions"][region]=report
        (a.out / (region.lower()+"-section-layout-reference.json")).write_text(json.dumps(geometry,indent=2)+"\n")
    (a.out/"original-atlas-evidence.json").write_text(json.dumps(out,indent=2)+"\n")
    print("MAPID_ORIGINAL_ATLAS_REFERENCES_OK",json.dumps(out,separators=(",",":")))

if __name__=="__main__":
    main()
