"""Stage only pinned, non-rescaled follower sheets in isolated Actions scratch."""
import hashlib,io,json,os,sys
from pathlib import Path
from PIL import Image

SOURCE="0434b8ac0d4ac587d622ce66abf473f1cf09bafd"
CREDITS="0c9881b82227e4366464fa68d9a668f6d6f32f95"
SHEETS={
    "SKWOVET": "1f7205c752d729604267b4d00f42afc2064086b6",
    "ROOKIDEE": "d2726a94ff2872b7087e7c00f139df6d20ced863",
    "WOOLOO": "a84305320f8b42240387b7cb2b1a2a10d86ea58f",
    "NICKIT": "028b9d09b4ad613e233526a2011bd99e865ac77b",
}
def blob(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,why):
    if not ok: raise ValueError(why)
def stage(src,out):
    cwd=Path.cwd().resolve()
    need(os.getenv("GITHUB_ACTIONS")=="true" and out.parent.is_dir() and not out.exists()
        and not out.resolve().is_relative_to(cwd),"require isolated output")
    readme=(src/"README.md").read_bytes()
    need(blob(readme)==CREDITS and all(x.encode() in readme for x in
        ("SageDeoxys","Wolfang62","LarryTurbo","tammyclaydon")),"missing pinned pack attribution")
    out.mkdir()
    rows={}
    for species,pin in SHEETS.items():
        raw=(src/"Graphics"/"Characters"/"Followers"/(species+".png")).read_bytes()
        need(blob(raw)==pin,"sheet git identity differs")
        source=Image.open(io.BytesIO(raw)).convert("RGBA")
        need(source.size==(256,256),"sheet is not four directions by four frames")
        body=source.getchannel("A")
        frame_dims=[]
        for y in range(4):
            for x in range(4):
                stamp=body.crop((x*64,y*64,(x+1)*64,(y+1)*64))
                bounds=stamp.getbbox()
                need(bounds and stamp.getextrema()[0]==0 and
                    0<bounds[0]<bounds[2]<64 and 0<=bounds[1]<bounds[3]<=64,"empty, opaque or clipped frame")
                frame_dims.append(bounds)
        stem="BlueGalarR01Field_"+species
        (out/(stem+".png")).write_bytes(raw)
        rows[species]={"stem":stem,"sha256":sha(raw),"blob":pin,"source_frame_bounds":frame_dims}
    (out/"receipt.json").write_text(json.dumps({"source_commit":SOURCE,"credits_blob":CREDITS,"sheets":rows,
        "verify_credits_before_distribution":True,"images_changed":False,"native":False,"installer":False},
        sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G01B_ROUTE1_PINNED_FOLLOWER_SHEETS_OK species=4 original_pixels=true native=false installer=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
