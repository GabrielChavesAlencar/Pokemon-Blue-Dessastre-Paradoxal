"""Read-only atlas reference inventory. Never emits runtime points or assets."""
import argparse
import collections
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import subprocess
import zipfile

RAID_COMMIT="6beb6601e95fcd220807eb2bb9b0698dc20d2226"
LOCATION_COMMIT="95a9d43196354e62679eab04b0ae37ea67dfb9be"
REGISTRY_COMMIT="805e780c8aae55d5f7aeacb28a024696a46837dd"
KM_EDITOR_COMMIT="79d71b0a58c97042f2d81f0ff5c20b4cd1aba2f1"
PROFILE_PATH="src/KM.SV/HabitatCoordinates/SvHabitatCoordinatesProfiles.cs"
LOCATION_PATH="PKHeX.Core/Resources/text/locations/gen9/text_sv_00000_en.txt"
MAP_MAGIC="RaidCrawler.Core/Structures/MapMagic.cs"
HOSTS={
    "paldea": ("Base","paldea","base", "75cbfec9610445583fe088a6adcd835c7291f504",
        "ec6ba6fec3addcee3507d45697404239167788e7",300,(5000,5000,5500)),
    "kitakami": ("Kitakami","kitakami","kitakami","bdbf958f3a8cee702b9098367278ad659a0efa1f",
        "9212e5cb77dfdbfa2baf91f35943e080cd90486c",401,(2000,2000,2000)),
    "terrarium": ("Blueberry","blueberry","blueberry","e833701b7fb71963647fdf616626cbb6a611f93c",
        "8ae0708bc1dd96d364b0fd59d822b9423b0fced4",240,(2000,2000,2000)),
}
ZIPS={
    8082: ("savanna_biome","Savanna Biome",174,16921599647,"297817e58a4d8c2d4ac0859451798fab06d33410d2600facdae5d6d8f1f71241",
           "Data/Map8082.rxdata","Data/blue-paldea-habitat/Savanna8082.json"),
    8083: ("coastal_biome","Coastal Biome",176,16927108702,"5fd055d48440b8d15e230ed8540ca962e119ec37c1398e563908f6d81ccd7bee",
           "qa_Map8083.rxdata","Coastal8083.json"),
    8084: ("canyon_biome","Canyon Biome",178,16921449696,"bfeb4062bfd0c496a08ee9a07e97ad1f0bc2410fc587adab8b59f89293549fd7",
           "Data/Map8084.rxdata","Data/blue-paldea-habitat/Canyon8084.json"),
    8085: ("polar_biome","Polar Biome",180,16921484708,"4fadf8f29be6de9b2cfa267e005fed2190144fcb092f8e471a5bf4b79d9cff36",
           "Data/Map8085.rxdata","Data/blue-paldea-habitat/Polar8085.json"),
}

def git(repo, text):
    if Path(repo).joinpath(".git").exists():
        return subprocess.check_output(["git","-C",str(repo),"show",text])
    raise ValueError("Expected pinned source checkout")

def exact(repo,commit,path,rev):
    data=git(repo,commit+":"+path)
    assert hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()==rev,path
    return data

def choose(z,path,limit):
    names=[v for v in z.infolist() if not v.is_dir() and
           (v.filename==path or v.filename.endswith("/"+path)) and "/preimage/" not in "/"+v.filename]
    assert len(names)==1 and 0<names[0].file_size<=limit,(path,[v.filename for v in names])
    return z.read(names[0])

def inspect_native(zroot,registry,locations):
    results={}
    for mid,(slug,title,location,artifact,sha,map_path,json_path) in ZIPS.items():
        pinned=registry[f"paldea:sv:{slug}"]
        assert pinned["id"]==mid and pinned["owner"]=="paldea"
        assert locations[location]==title
        source=zroot/f"{artifact}.zip"
        assert hashlib.sha256(source.read_bytes()).hexdigest()==sha
        with zipfile.ZipFile(source) as z:
            raw=choose(z,map_path,1024*1024)
            cfg=json.loads(choose(z,json_path,1024*1024))
        local=[m for m in cfg["maps"] if m["map_id"]==mid]
        assert cfg["format"]==1 and len(local)==1
        proof=local[0]
        assert proof["map_sha256"]==hashlib.sha256(raw).hexdigest()
        width,height=proof["shape"]
        safe={tuple(p) for p in proof["reserved"]}
        count=collections.Counter()
        used=set()
        for habitat in proof["habitats"]:
            for p in habitat["cells"]:
                px,py=p
                assert 0<=px<width and 0<=py<height and tuple(p) not in safe|used
                count[habitat["method"]]+=1
                used.add(tuple(p))
        assert used
        results[str(mid)]={"label":title,"physical_namespace":"paldea",
            "central_registry_state":pinned["state"],
            "native_body_verified":True,"body_sha256":proof["map_sha256"],"artifact":artifact,
            "source_location_label_index":location,"habitat_counts":dict(count),
            "native_local_dimensions":[width,height],"atlas_logical_index":None,"atlas_logical_point":None,
            "reference_pixel":None,"fly":None}
    return results

def read_refs(raw,registry_src,game,profiles,zroot):
    magic=exact(raw,RAID_COMMIT,MAP_MAGIC,"265553c5382bff74b457b2be913c302d331abc7a").decode()
    regions={}
    for label,(part,stem,den,img_sha,den_sha,n,scales) in HOSTS.items():
        sub=f"RaidCrawler.Core/Resources/{part}/"
        image=exact(raw,RAID_COMMIT,sub+stem+".png",img_sha)
        assert image[:8]==b"\x89PNG\r\n\x1a\n" and image[12:16]==b"IHDR"
        dims=struct.unpack_from(">II",image,16)
        assert dims==(512,512)
        lines=json.loads(exact(raw,RAID_COMMIT,sub+"den_locations_"+den+".json",den_sha))
        sx,sz,zo=scales
        p=re.search(fr"MapMagic {part} = new\(\)\s+\{{\s*ScaleX = (\d+),\s*ScaleZ = (\d+),\s*OffsetZ = (\d+),",magic)
        assert p and tuple(map(int,p.groups()))==scales
        assert len(lines)==n
        assert all(re.fullmatch(r"\d+-\d+-\d+",k) for k in lines)
        pixels=[]
        for xyz in lines.values():
            assert len(xyz)==3 and all(isinstance(q,(int,float)) and math.isfinite(q) for q in xyz)
            x,_elevation,z=xyz
            px,pz=512*x/sx,512*(z+zo)/sz
            assert 0<=px<512 and 0<=pz<512  # no clamping or forced point
            pixels.append((px,pz))
        regions[label]={"image_git_blob":img_sha,"image_dimensions":dims,"image_sha256":hashlib.sha256(image).hexdigest(),
            "raid_reference_only_git_blob":den_sha,"raid_reference_pixels_verified":n,
            "reference_pixel_bounds":[[min(z),max(z)] for z in zip(*pixels)],"original_world_xz_calibration":{"scale_x":sx,"scale_z":sz,"offset_z":zo}}
    labels=exact(game,LOCATION_COMMIT,LOCATION_PATH,"cf1ced511a09b4a903fe14d73601b0f9702c27a1").decode("utf-8-sig").splitlines()
    registry=json.loads(exact(registry_src,REGISTRY_COMMIT,"qa/mapid_lab/extended_registry.json","0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11"))["maps"]
    native=inspect_native(zroot,registry,labels)
    profile=git(profiles,KM_EDITOR_COMMIT+":"+PROFILE_PATH).decode("utf-8-sig")
    token=r'"world/data/ui/pokedex/(distribution_data(?:_dlc[12])?/distribution_data(?:_dlc[12])?_array\.bin)",\s*"([A-F0-9]{64})"'
    ms=re.findall(token,profile)
    assert len(ms)==3 and len(set(ms))==3
    missing_tables=[{"romfs_path":"world/data/ui/pokedex/"+path,"known_4_0_0_profile_sha256":sha.lower(),
        "bytes_available":False,"not_a_mapid_coordinate_source":True} for path,sha in ms]
    return {"scope":"read-only reference claim, no native runtime positions", "references":regions,
            "physical_habitats":native,"original_distribution_tables_reference_only":missing_tables,
            "runtime_point_receipt_written":False,"activated_points":0,
            "missing":"Exact correspondence from a native MapID habitat tile to same original named terrain landmark/XZ, then verified TownMap entry and calibrated pixel-to-logical-grid in target."}

def main():
    p=argparse.ArgumentParser()
    for key in ("raw","registry","game","profiles","zroot","output"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    result=read_refs(a.raw,a.registry,a.game,a.profiles,a.zroot)
    a.output.write_text(json.dumps(result,indent=2)+"\n")
    print("PALDEA_ORIGINAL_ATLAS_REFERENCE_INVENTORY_OK",json.dumps(result,separators=(",",":")))

if __name__=="__main__":
    main()
