"""Read-only Galar B01C art-role provenance; no map files or atlas are emitted."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import struct
import subprocess
import zlib

import galar_approved_opening_b01 as opening
import galar_postwick_pilot as gon

FRLG_SHA = "48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683"
FRLG_PREFIX = "Essentials FRLG/"
ACTORS = {
    7000: {"role": "Hop e Leon", "candidate_actor": [42,15], "survey_standing": [42,16]},
    7001: {"role": "Estação", "candidate_actor": [14,41], "survey_standing": [14,42]},
}
# Layouts cannot be accepted until reviewed layer/passage source exists and its
# content is pinned here. These names are intake requests, not known artifacts.
REQUESTS = {
    7000: ("Map7000.approved-layers.json", "Map7000.approved-passages.json"),
    7011: ("Map7011.approved-layers.json", "Map7011.approved-passages.json"),
    7001: ("Map7001.approved-layers.json", "Map7001.approved-passages.json"),
}


def hash_file(path):
    digest = sha256()
    with path.open("rb") as stream:
        while block := stream.read(1048576):
            digest.update(block)
    return digest.hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def decode_png(raw, size):
    """Decode the two exact 8-bit, noninterlaced source PNG formats; no guessing."""
    check(raw[:8] == b"\x89PNG\r\n\x1a\n","not a PNG")
    cursor = 8
    compressed = []
    channels = 0
    final = False
    while cursor + 12 <= len(raw):
        n, typ = struct.unpack_from(">I4s",raw,cursor)
        end = cursor+8+n
        check(end+4 <= len(raw),"PNG truncated")
        data = raw[cursor+8:end]
        crc = struct.unpack_from(">I",raw,end)[0]
        check(zlib.crc32(typ+data) == crc,"bad PNG CRC")
        if typ == b"IHDR":
            check(not channels and n == 13 and cursor == 8,"invalid IHDR")
            w,h,depth,color,compression,filtration,interlace = struct.unpack(">IIBBBBB",data)
            check((w,h) == size and depth == 8 and color in (2,6) and
                  (compression,filtration,interlace) == (0,0,0),"unsupported pinned PNG format")
            channels = {2:3,6:4}[color]
        elif typ == b"IDAT":
            check(channels > 0,"IDAT before IHDR")
            compressed.append(data)
        elif typ == b"IEND":
            check(n == 0 and end+4 == len(raw),"wrong IEND")
            final = True
            break
        cursor = end+4
    check(final and compressed and channels,"missing PNG data")
    stride = w*channels
    limit = (stride+1)*h
    dec = zlib.decompressobj()
    source = dec.decompress(b"".join(compressed), limit+1)
    check(dec.eof and not dec.unused_data and not dec.unconsumed_tail and len(source) == limit,
          "wrong PNG decoded length")
    rows = []
    prev = bytearray(stride)
    for y in range(h):
        start = y*(stride+1)
        mode = source[start]
        check(mode <= 4,"bad PNG filter")
        row = bytearray(source[start+1:start+stride+1])
        if mode:
            for i in range(stride):
                left = row[i-channels] if i>=channels else 0
                up = prev[i]
                up_left = prev[i-channels] if i>=channels else 0
                if mode == 1:
                    pred = left
                elif mode == 2:
                    pred = up
                elif mode == 3:
                    pred = (left+up)//2
                else:
                    p = left+up-up_left
                    a,b,c = abs(p-left),abs(p-up),abs(p-up_left)
                    pred = left if a<=b and a<=c else (up if b<=c else up_left)
                row[i] = (row[i]+pred)&255
        rows.append(bytes(row))
        prev = row
    return rows,channels


def cells(rows, channels, size):
    for y in range(0,size[1],32):
        for x in range(0,size[0],32):
            sample = b"".join(row[x*channels:(x+32)*channels] for row in rows[y:y+32])
            if channels == 4:
                if any(alpha != 255 for alpha in sample[3::4]):
                    yield (x//32,y//32),None
                    continue
                rgb = bytearray(3072)
                for i in range(3):
                    rgb[i::3] = sample[i::4]
                sample = bytes(rgb)
            yield (x//32,y//32),sample


def original_input(archive, tar):
    check(archive.is_file() and not archive.is_symlink() and hash_file(archive)==FRLG_SHA,
          "wrong original FRLG archive")
    def member(rel,limit):
        p = subprocess.run([tar,"-xOf",str(archive),FRLG_PREFIX+rel],check=True,
                           stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
        check(not p.stderr and 0 < len(p.stdout) <= limit,"unexpected original archive member")
        return p.stdout
    native_pallet = gon.loads(member("Data/Map005.rxdata",4_000_000))
    roles = gon.loads(member("Data/Tilesets.rxdata",8_000_000))
    slot = native_pallet.attrs["@tileset_id"]
    check(native_pallet.name == "RPG::Map" and type(slot) is int and 0 < slot < len(roles) and
          roles[slot].name == "RPG::Tileset","wrong original source role")
    role = roles[slot].attrs
    name = role["@tileset_name"].decode("ascii")
    check(name == "Outside" and role["@id"] == slot,"wrong original Outside slot")
    atlas = member("Graphics/Tilesets/"+name+".png",gon.PNG_SIZE)
    check(len(atlas) == gon.PNG_SIZE and sha256(atlas).hexdigest()==gon.PNG_SHA and
          all(sha256(role[k].data).hexdigest() == value for k,value in gon.TABLE_SHA.items()),
          "original Outside image or passage/priority/tag role does not match Lab's pin")
    size = (256,16064)
    rows,ch = decode_png(atlas,size)
    _, passage = gon.table_values(role["@passages"])
    _, priority = gon.table_values(role["@priorities"])
    if not len(passage) == len(priority) or len(passage)<384+(size[0]//32)*(size[1]//32):
        raise ValueError("original role tables too short")
    matches = {}
    for (x,y),data in cells(rows,ch,size):
        if data is None:
            continue
        tile = 384 + y*8+x
        matches.setdefault(sha256(data).digest(),[]).append((tile,passage[tile]&15,priority[tile]))
    check(len(matches)>0,"no opaque tile candidates")
    return matches,{"status":"authenticated","official_archive_sha256":FRLG_SHA,
                    "png_sha256":gon.PNG_SHA,"table_sha256":gon.TABLE_SHA,
                    "source_role":slot,"opaque_patterns":len(matches)}


def audit(base,output,archive=None,tar="tar"):
    opening.registry()
    design = opening.geometry(base)
    paths,grass = opening.terrain(design)
    # Do not reuse the G01A placeholder palette or emit a detached Map*.rxdata.
    prefix_audit = [(".png","approved reference render"),(".json","approved visual geometry")]
    table = None
    donor = {"status":"missing","needed":"authorized original FRLG archive or authenticated read-only donor role",
             "official_archive_sha256":FRLG_SHA,"png_sha256":gon.PNG_SHA,"table_sha256":gon.TABLE_SHA}
    if archive:
        try:
            table,donor = original_input(archive,tar)
        except (ValueError,OSError,subprocess.SubprocessError) as e:
            donor["status"] = "rejected"
            donor["reason"] = str(e) if isinstance(e,ValueError) else type(e).__name__
    receipts = {}
    for mid,(stem,blob,pnghash,(w,h),_,rev) in opening.PINS.items():
        size = (w*32,h*32)
        raws = (base/f"{stem}.png").read_bytes()
        geomraw = (base/f"{stem}.json").read_bytes()
        rows,ch = decode_png(raws,size)
        whole,opaque,matches,path_compatible,nonmatches = 0,0,0,0,[]
        for xy,data in cells(rows,ch,size):
            whole += 1
            opaque += int(data is not None)
            if table is None:
                continue
            exact = table.get(sha256(data).digest(),[]) if data is not None else []
            if exact:
                matches += 1
                if xy in paths[mid] and any(mask == 0 and pri == 0 for _,mask,pri in exact):
                    path_compatible += 1
            elif len(nonmatches)<8:
                nonmatches.append(xy)
        check(whole==w*h and opaque>0,"wrong archived cell census")
        required = {
            REQUESTS[mid][0]: {"status":"missing_unpinned_reviewed_source",
                               "format":"three donor-index layers, dimensions, authorized asset provenance, RGB reconstruction receipt",
                               "sha256":None},
            REQUESTS[mid][1]: {"status":"missing_unpinned_reviewed_source",
                               "format":"role tables, direction, floor/height, explicitly owned reciprocal caps and blocked unrelated frontiers",
                               "sha256":None},
        }
        row = {"approved_revision":rev,"approved_geometry_blob":blob,
               "approved_geometry_sha256":sha256(geomraw).hexdigest(),
               "approved_png_sha256":pnghash,"expected_reference_files":{stem+ext:kind for ext,kind in prefix_audit},
               "needs_reviewed_inputs":required,"dimensions":[w,h],"reference_cells":whole,
               "reference_opaque_cells":opaque,
               "exact_single_donor_tile_cells":matches if table is not None else None,
               "unmatched_single_tile_cells":whole-matches if table is not None else None,
               "sample_unmatched": nonmatches if table is not None else None,
               "structural_dry_cells":len(paths[mid]),
               "compatible_single_tile_dry_cells":path_compatible if table is not None else None,
               "encounter_grass_reference_cells":len(grass) if mid==7011 else 0,
               "mount_allowed":False}
        if mid in ACTORS:
            actor=ACTORS[mid]
            square=[(x,y,sx,sy) for name,x,y,sx,sy,_ in design[mid]["site_footprints"] if name==actor["role"]]
            check(len(square)==1,"ambiguous authored actor footprint")
            x,y,sx,sy=square[0]
            a,standing=actor["candidate_actor"],actor["survey_standing"]
            check(x<=a[0]<x+sx and a[1]==y+sy and tuple(standing) in paths[mid],
                  "approved visual actor roles shifted")
            row["actor_survey"]={**actor,"binding_state":"not_mounted_no_native_event"}
        receipts[mid]=row
        print(f"Map{mid} {rev} grid={w}x{h} exact_donor={row['exact_single_donor_tile_cells']}/{whole} "
              f"layer_source=missing mount_allowed=false")
    data = {"marker":"MAPID_GALAR_G01C_ART_COVERAGE_GATE_OK","scope":"locked_reference_intake_only",
            "native":False,"mounted":False,"map_files_written":0,"saves_changed":0,
            "donor":donor,"maps":receipts,
            "closed_optional_caps":opening.SEALED,"mount_allowed":False,
            "next_input":"approved native layers and exact passage roles; do not slice the composited reference into a replacement atlas"}
    check(not output.exists() and output.parent.is_dir() and
          not output.resolve().is_relative_to(gon.ROOT),"receipt output must be new runner scratch")
    with output.open("x",encoding="utf-8") as stream:
        stream.write(json.dumps(data,indent=2)+"\n")
    print(f"{data['marker']} maps=3 donor={donor['status']} locked_layer_inputs_missing=3 native=false mounted=false")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("approved_exteriors",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("--original-frlg-archive",type=Path)
    cli.add_argument("--tar",default="tar")
    args=cli.parse_args()
    audit(args.approved_exteriors,args.output,args.original_frlg_archive,args.tar)
