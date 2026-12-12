"""G01E: recover exact per-cell visual recipes from the original donor, never from the map raster."""
from hashlib import sha256
from pathlib import Path
from collections import Counter, defaultdict
import json
import struct
import subprocess
import sys

import galar_approved_opening_b01 as opening
import galar_approved_opening_b01c_art as auth
import galar_postwick_pilot as gon

ATLAS_SIZE = (256,16064)
PHASES = ("nn16_top_left","nn16_top_right","nn16_bottom_left","nn16_bottom_right")
NAME = "Graphics/Tilesets/Outside.png"
ORIGINAL_MATCH_COUNTS = {7000:8,7011:0,7001:0}


def pixels(rows,channels,x,y):
    block = b"".join(r[x*channels:(x+32)*channels] for r in rows[y:y+32])
    if channels == 4:
        return block
    expanded = bytearray(b"\xff"*4096)
    for c in range(3):
        expanded[c::4] = block[c::3]
    return bytes(expanded)


def samples(px,phase):
    xs,ys = phase%2,phase//2
    return b"".join(px[4*(y*32+x):4*(y*32+x+1)]
                    for y in range(ys,32,2) for x in range(xs,32,2))


def expand(px):
    out = []
    for y in range(16):
        r = b"".join(px[i:i+4]*2 for i in range(y*64,y*64+64,4))
        out.extend((r,r))
    return b"".join(out)


def recipes(rows,channels):
    base, overlay, physical = {},{},{}
    for y in range(0,ATLAS_SIZE[1],32):
        for x in range(0,ATLAS_SIZE[0],32):
            px = pixels(rows,channels,x,y)
            tid = 384 + y//32*8+x//32
            source = {"tile_id":tid,"crop":[x,y,x+32,y+32]}
            alpha = px[3::4]
            if set(alpha)=={255}:
                physical.setdefault(px,[]).append({**source,"transform":"identity_32px"})
            if all(a==0 for a in alpha):
                continue
            for i,t in enumerate(PHASES):
                sm = samples(px,i)
                sel = sm[3::4]
                colors = set(sel)
                if colors=={255}:
                    base.setdefault(sm,[]).append({**source,"transform":t})
                elif colors=={0,255}:
                    # Compare visible color; discard hidden RGB only on completely transparent pixels.
                    arr = bytearray(sm)
                    for j,a in enumerate(sel):
                        if a==0:
                            arr[j*4:j*4+4] = b"\0"*4
                    overlay.setdefault(bytes(arr),[]).append({**source,"transform":t})
    return base,overlay,physical


def position_index(patterns):
    """Map exact pixel values at each of 256 positions to an arbitrary-length bit set."""
    counters = [defaultdict(int) for _ in range(256)]
    for i,patch in enumerate(patterns):
        for pos,rgba in enumerate(struct.unpack("<256I",patch)):
            counters[pos][rgba] |= 1 << i
    return counters


def narrow(require,index):
    # Start with the tightest pixel constraint and stop immediately at empty.
    masks = sorted((index[pos].get(color,0) for pos,color in require),key=int.bit_count)
    candidates = masks[0]
    for b in masks[1:]:
        if not candidates:
            break
        candidates &= b
    return candidates


def match_layered(patches,base,overlay):
    if not patches:
        return {}
    desired = list(patches)
    opaques = list(base)
    top_ix, bot_ix = position_index(desired),position_index(opaques)
    found = {}
    for top,topsrc in overlay.items():
        top_pix = struct.unpack("<256I",top)
        applied = [(i,p) for i,p in enumerate(top_pix) if p>>24 == 255]
        holes = [i for i,p in enumerate(top_pix) if p == 0]
        selected = narrow(applied,top_ix)
        while selected:
            bit = selected & -selected
            selected ^= bit
            patch = desired[bit.bit_length()-1]
            # Prefer first exact recipe; list ordering is deterministic, no native ID inference.
            if patch in found:
                continue
            px = struct.unpack("<256I",patch)
            bottom_bits = narrow([(i,px[i]) for i in holes],bot_ix)
            if not bottom_bits:
                continue
            bottom = opaques[(bottom_bits & -bottom_bits).bit_length()-1]
            composed = bytes(p for i in range(0,1024,4)
                             for p in (top[i:i+4] if top[i+3]==255 else bottom[i:i+4]))
            auth.check(composed==patch,"alpha-composition proof mismatched pixels")
            found[patch] = (base[bottom],topsrc,bottom,top,bottom_bits.bit_count())
    return found


def layer(options,render,alternates=None):
    return {**options[0],"source_alias_count":len(options),
            "source_alias_sample":options[:4],
            "equivalent_bottom_patterns":alternates,
            "layer_rgba_sha256":sha256(render).hexdigest()}


def collect(ref,base,overlay,physical,design):
    paths,grass = opening.terrain(design)
    result, totals = {}, Counter()
    for mid,(stem,blob,pnghash,(width,height),_,rev) in opening.PINS.items():
        rows,ch = auth.decode_png((ref/(stem+".png")).read_bytes(),(width*32,height*32))
        raw,remaining = [],{}
        counts = Counter()
        for y in range(height):
            for x in range(width):
                px = pixels(rows,ch,x*32,y*32)
                original = physical.get(px)
                if original:
                    raw.append(((x,y),"identity",px,[layer(original,px)]))
                    continue
                sm = samples(px,0)
                if expand(sm)!=px or any(v!=255 for v in sm[3::4]):
                    counts["not_opaque_exact_2x"] += 1
                    continue
                if sm in base:
                    raw.append(((x,y),"normalized_nn",px,[layer(base[sm],expand(sm))]))
                    continue
                remaining.setdefault(sm,[]).append((x,y))
        proposed = match_layered(remaining,base,overlay)
        for sm,(bottomsrc,topsrc,bottom,top,alternates) in proposed.items():
            for xy in remaining[sm]:
                raw.append((xy,"normalized_two_layers",expand(sm),
                            [layer(bottomsrc,expand(bottom),alternates),layer(topsrc,expand(top))]))
        entries, proof_areas = [], Counter()
        for (x,y),tier,px,layers in sorted(raw,key=lambda s:(s[0][1],s[0][0])):
            # Re-read the exact destination reference at receipt creation.
            auth.check(px==pixels(rows,ch,x*32,y*32),"exact 32x32 RGBA proof changed")
            counts[tier] += 1
            for use,hit in (("dry_survey",(x,y) in paths[mid]),
                            ("grass_survey",mid==7011 and (x,y) in grass)):
                if hit:
                    proof_areas[use] += 1
            entries.append({"xy":[x,y],"proof":tier,"reference_rgba_sha256":sha256(px).hexdigest(),
                            "visual_layers":layers,"native_passability":None})
        auth.check(counts["identity"]==ORIGINAL_MATCH_COUNTS[mid],"identity baseline changed")
        unknown = width*height-len(entries)
        auth.check(unknown >= 0 and len({tuple(e["xy"]) for e in entries})==len(entries),"cell overlap")
        totals["proved"] += len(entries)
        totals["native_grid"] += width*height
        totals["unmatched"] += unknown
        totals["improvement"] += len(entries)-counts["identity"]
        result[mid] = {"size_tiles":[width,height],"approved_revision":rev,"geometry_blob":blob,
                       "reference_png_sha256":pnghash,"matches":dict(counts),"candidate_count":len(entries),
                       "unknown_cells":unknown,"survey_overlap":dict(proof_areas),
                       "visual_candidate_layers":entries,"mount_allowed":False}
        print(f"Map{mid} exact_visual={len(entries)}/{width*height} "
              f"identity={counts['identity']} normalized_nn={counts['normalized_nn']} "
              f"two_layer={counts['normalized_two_layers']} unknown={unknown} "
              f"dry_survey={proof_areas['dry_survey']} grass_survey={proof_areas['grass_survey']}")
    return result,totals


def main(ref,archive,output,tar):
    opening.registry()
    design = opening.geometry(ref)
    _, provenance = auth.original_input(archive,tar)
    atlas = subprocess.run([tar,"-xOf",str(archive),auth.FRLG_PREFIX+NAME],
                           check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
    auth.check(not atlas.stderr and len(atlas.stdout)==gon.PNG_SIZE and
               sha256(atlas.stdout).hexdigest()==gon.PNG_SHA,"Outside.png identity changed")
    rows,ch = auth.decode_png(atlas.stdout,ATLAS_SIZE)
    base,overlay,physical = recipes(rows,ch)
    auth.check(bool(base and overlay and physical),"donor has no pixels in an expected category")
    # Small direct algorithm proof, including a mutated visible pixel and an empty 2x2 sample.
    bg,fg = bytes([1,2,3,255])*256,bytes([7,8,9,255])+bytes(1020)
    composed = fg[:4]+bg[4:]
    miss = bytes([6,8,9,255])+bg[4:]
    auth.check(set(match_layered([composed,miss],{bg:[{}]},{fg:[{}]}))=={composed} and
               all(samples(expand(bg),i)==bg for i in range(4)), "layer reconstruction self-test")
    maps,totals = collect(ref,base,overlay,physical,design)
    d = {"schema":"galar-g01e-donor-only-exact-visual-recipes-v1","native":False,"mounted":False,
         "map_files_written":0,"saves_changed":0,"mount_allowed":False,"donor":provenance,
         "atlas":NAME,"transforms":{t:{"decimate_factor":2,"take_pixel_xy":[i%2,i//2],
         "upsample_nearest":2} for i,t in enumerate(PHASES)},
         "search_limits":["opaque identity tile, opaque normalized tile or 2-layer normalized binary alpha",
                          "no recolor, alpha blending, placement offsets, reference-derived atlas, or collision",
                          "visual matches may have alternative donor IDs and are not native layer approvals"],
         "duplicates_resolved_for_visual_recipe_only":True,"maps":maps,"totals":dict(totals)}
    auth.check(not output.exists() and output.parent.is_dir() and
               not output.resolve().is_relative_to(gon.ROOT),"need unoccupied runner scratch output")
    with output.open("x",encoding="utf-8") as stream:
        json.dump(d,stream,ensure_ascii=False,separators=(",",":"))
        stream.write("\n")
    print(f"MAPID_GALAR_G01E_EXACT_VISUAL_RECOVERY_OK maps=3 candidates={totals['proved']} "
          f"improvement={totals['improvement']} unknown={totals['unmatched']} native=false mounted=false")


if __name__ == "__main__":
    if len(sys.argv)!=5:
        raise SystemExit("usage: galar_approved_opening_b01e_layers.py APPROVED INPUT_RAR OUT TAR")
    ref,archive,out,tar = map(Path,sys.argv[1:])
    main(ref,archive,out,str(tar))
