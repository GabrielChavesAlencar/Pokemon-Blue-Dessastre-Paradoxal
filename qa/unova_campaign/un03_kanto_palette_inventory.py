"""Read FRLG palette identities for the authored UN03 geometry, without importing maps."""
import json
import os
import re
import struct
import subprocess
from hashlib import file_digest, sha256
from pathlib import Path

from source_inventory import ROOT, REGISTRY, loads, require, source_json

PREFIX="Essentials FRLG/"
ARCHIVE_SHA="48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683"
TILESET_TABLE_SHA="580cf7c888cd318c7e87e595fd215ba09923306ecbf3abe103660c32e1d66c14"
# Source IDs only. These files are read for their tileset index; no terrain or events are imported.
ROLES={"outdoor_pallet":5,"outdoor_pewter":25,"wooded_viridian":24,"gym_pewter":28}

def main(archive):
    require(os.environ.get("GITHUB_ACTIONS")=="true" and
            os.environ.get("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.environ.get("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified",
            "Unova source QA branch only")
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    require(archive==temp/"blue-unova-un03-frlg.rar" and archive.is_file() and not archive.is_symlink() and
            archive.stat().st_size==155411292,"unexpected source archive")
    with archive.open("rb") as f:
        require(file_digest(f,"sha256").hexdigest()==ARCHIVE_SHA,"unexpected source archive bytes")
    claims={v["id"]:v for v in source_json((ROOT/REGISTRY).read_bytes())["maps"].values()}
    for n in (4018,4040,4047,4066,4067):
        require(claims.get(n,{}).get("owner")=="unova" and claims[n]["state"]=="reserved",
                "do not project without reconciling MapID ownership")
    require(4078 not in claims,"Bianca QA id must remain out of the central registry")
    def member(path,cap):
        b=subprocess.check_output(["7z","x","-so",str(archive),PREFIX+path],stderr=subprocess.PIPE,timeout=35)
        require(0<len(b)<=cap,"missing or oversized member: "+path)
        return b
    table_bytes=member("Data/Tilesets.rxdata",150000)
    require(sha256(table_bytes).hexdigest()==TILESET_TABLE_SHA,"wrong FRLG tile table")
    tilesets=loads(table_bytes)
    report={}
    for role,n in ROLES.items():
        source=loads(member(f"Data/Map{n:03d}.rxdata",550000))
        require(source.name=="RPG::Map","source map identity mismatch")
        slot=source.attrs["@tileset_id"]
        require(type(slot) is int and 0<slot<len(tilesets),"invalid source tile slot")
        table=tilesets[slot]
        require(table.name=="RPG::Tileset","source tile slot is not a tileset")
        name=table.attrs["@tileset_name"]
        if isinstance(name,bytes): name=name.decode("ascii")
        require(isinstance(name,str) and re.fullmatch(r"[A-Za-z0-9_ -]{1,60}",name),"unexpected image name")
        png=member("Graphics/Tilesets/"+name+".png",4_000_000)
        require(png[:8]==b"\x89PNG\r\n\x1a\n" and png[12:16]==b"IHDR","source image is not PNG")
        w,h=struct.unpack(">II",png[16:24])
        require(w==256 and h>=32 and h%32==0,"unexpected source image dimensions")
        auto=table.attrs["@autotile_names"]
        require(isinstance(auto,list) and len(auto)==7,"unexpected autotile associations")
        report[role]={"donor_only_map":n,"source_tileset_slot":slot,"source_image":name+".png",
                      "dimensions":[w,h],"png_sha256":sha256(png).hexdigest(),
                      "populated_autotiles":sum(bool(a) for a in auto),
                      "source_map_content_transferred":False}
    print("UNOVA_UN03_KANTO_PALETTE_IDENTITIES_SOURCE_ONLY",json.dumps({
          "candidates":report,"source_credit":"Pokémon Essentials development team",
          "source_archive_sha256":ARCHIVE_SHA,"archived_bitmap_files_emitted":0,
          "campaign_access_opened":False,"map_ids_allocated":0,"motor_tested":False,
          "published":False},sort_keys=True))

if __name__=="__main__":
    import sys
    main(Path(sys.argv[1]).resolve(strict=True))
