"""Inspect the pinned southeast Hills road mouth without opening any gate."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_postwick_pilot as native
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell
import galar_g04_hammerlocke_hills_gate_stage as hills

def require(test, label):
    if not test:
        raise ValueError(label)

def stage(art, hills_dry, mirror_dry, north_pair, stony_pair, out):
    rt=Path(os.environ["RUNNER_TEMP"]).resolve()
    folders=(hills_dry,mirror_dry,north_pair,stony_pair,out)
    require(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and
            all(p.resolve().parent==rt and not p.is_symlink() for p in folders),
            "isolated runner scratch only")
    hd,md,np,sp=(json.loads((d/"receipt.json").read_bytes()) for d in folders[:-1])
    require(hd["map"]==7055 and md["map"]==7052 and hd["southwest_sealed"] and
            md["north"]==[[16,0],[16,1],8] and not np["armed"] and not sp["guard_mounted"] and
            all(not d["native"] for d in (hd,md,np,sp)),"wrong sealed source")
    raw_h=load_checked(north_pair,"Map7055.candidate.rxdata",np["maps"]["7055"])
    raw_m=load_checked(stony_pair,"Map7052.candidate.rxdata",sp["maps"]["7052"])
    role_h=native.loads(load_checked(hills_dry,"role.rxdata",hd["role_sha256"]))[1]
    role_m=native.loads(load_checked(mirror_dry,"role.rxdata",md["role_sha256"]))[1]
    check_cell(raw_h,role_h,(28,2),(28,3),8)
    check_cell(raw_m,role_m,(16,0),(16,1),8)
    require(set(native.loads(raw_h).attrs["@events"])=={7557} and
            set(native.loads(raw_m).attrs["@events"])=={7571},"prior paired pages changed")

    image=(art/(hills.SLUG+".png")).read_bytes()
    meta=(art/(hills.SLUG+".json")).read_bytes()
    hmeta=json.loads(meta)
    require(tuple(map(hills.blob,(meta,image)))==hills.PINS and
            ["SE","Giant’s Mirror",95,80,"descida"] in hmeta["geometria"]["walk_intent"],
            "approved Hills southeast destination changed")
    mmeta=json.loads((art/"40-giants-mirror-v2.json").read_bytes())
    require(["N","Hammerlocke Hills",54,0,"encosta"] in mmeta["geometria"]["walk_intent"],
            "approved north Mirror destination changed")

    im=Image.open(io.BytesIO(image)).convert("RGBA")
    pix=im.load()
    road=pix[28*32,4*32+16][:3]
    hmap=native.loads(raw_h)
    width,height=(hmap.attrs[k] for k in ("@width","@height"))
    _,ids=native.table_values(hmap.attrs["@data"])
    _,masks=native.table_values(role_h.attrs["@passages"])
    require((width,height)==(56,28),"approved bounds changed")
    def metrics(pt):
        x,y=pt
        flags=[masks[t]&15 for z in range(3) if (t:=ids[z*width*height+y*width+x])]
        n=sum(all(abs(a-b)<=9 for a,b in zip(pix[32*x+i,32*y+j][:3],road))
              for i in range(32) for j in range(32))
        return {"xy":[x,y],"paved_pixels":n,"flags":flags}
    metrics_rows=[metrics((x,y)) for y in range(19,26) for x in range(49,56)]
    for i in metrics_rows:
        print("HILLS_MIRROR_PAINT",json.dumps(i,separators=(",",":")))
    require(any(r["xy"]==[52,21] and r["flags"] and min(r["flags"])<15 for r in metrics_rows),
            "verified southeast footpath is not within surveyed area")
    out.mkdir()
    receipt={"source_maps":{"7055":sha256(raw_h).hexdigest(),"7052":sha256(raw_m).hexdigest()},
        "prior_pages":{"7055":[7557],"7052":[7571]},"mirror_north":md["north"],
        "hills_southeast_cells":metrics_rows,"new_transfers":0,"gates_armed":False,"native":False}
    (out/"receipt.json").write_text(json.dumps(receipt,sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G05_MIRROR_HILLS_PAINT_SURVEY_OK surveyed=49 gates_armed=false native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
