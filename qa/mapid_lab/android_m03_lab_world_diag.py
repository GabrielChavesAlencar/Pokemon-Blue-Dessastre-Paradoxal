"""Host-only diagnostics for Lab entry after a verified normal menu selection."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
import re
import subprocess

from PIL import Image


GRASS = ((124,186,119), (131,200,126), (149,216,145))
TOKENS = (
    "new game", "mapid lab preview", "continue", "name", "keyboard", "error",
    "exception", "loading", "would you like", "press enter", "confirm",
    "select", "choose", "professor", "pokemon", "boy", "girl", "settings",
)


def _summary(frame):
    if type(frame) is not bytes or not 1 <= len(frame) <= 1500000:
        return None
    with Image.open(BytesIO(frame), formats=("PNG",)) as opened:
        if opened.size != (640, 320):
            return None
        return opened.convert("RGB")


def _floor(c):
    if c[1] < 170 or c[1] < c[2]+45 or c[1] < c[0]+40:
        return False
    return min(sum(abs(a-b) for a,b in zip(c,rgb)) for rgb in GRASS) <= 14


def floor_envelope(img):
    pts=img.load()
    rows=Counter()
    cols=Counter()
    for y in range(0,320,3):
        for x in range(0,640,3):
            if _floor(pts[x,y]):
                rows[y]+=1
                cols[x]+=1
    active_rows=[y for y,n in rows.items() if n>=50]
    active_cols=[x for x,n in cols.items() if n>=27]
    if len(active_rows) < 60 or len(active_cols) < 100:
        return None
    return min(active_cols),min(active_rows),min(640,max(active_cols)+3),min(320,max(active_rows)+3)


def candidates_for_world(frame, views):
    # Fixed/neighboring crops are mere hypotheses. FixtureVisual must still
    # independently match the actual source floor, tree event and Red anatomy.
    img=_summary(frame)
    if img is None:
        return tuple(views)
    bounds=floor_envelope(img)
    if bounds is None:
        return tuple(views)
    l,t,r,b=bounds
    if b-t < 265:
        return tuple(views)
    center=106
    # Left boundary is stable even if the map ends early on the right.
    offsets=(l-2,l-1,l,l+1,center-1,center,center+1)
    ext=tuple((x,0,x+427,320) for x in offsets if 0<=x<=640-427)
    return tuple(dict.fromkeys((*ext,*views)))[:18]


def log_world(frame, views, fixture, sample):
    img=_summary(frame)
    if img is None:
        return
    p=img.load()
    grid=[p[x,y] for y in range(3,320,8) for x in range(3,640,8)]
    center=[p[x,y] for y in range(35,285,8) for x in range(130,510,8)]
    def counts(samples):
        return {"n":len(samples),"floor":sum(_floor(c) for c in samples),
                "dark":sum(max(c)<=8 for c in samples),"bright":sum(min(c)>=160 for c in samples)}
    trees=[]
    for v in views[:5]:
        crop=img.crop(v).resize((512,384),Image.Resampling.NEAREST)
        count=fixture._trees(crop.load())
        trees.append({"view":v,"tree_shape_centers":count[:5]})
    labels=[]
    try:
        stream=BytesIO()
        img.resize((1280,640),Image.Resampling.NEAREST).save(stream,"PNG")
        r=subprocess.run(["/usr/bin/tesseract","stdin","stdout","--psm","11","-l","eng"],
                         input=stream.getvalue(),capture_output=True,timeout=8,check=True)
        plain=" "+re.sub(r"[^a-z0-9]+"," ",r.stdout.decode("utf-8","replace").lower())+" "
        labels=[t for t in TOKENS if " "+t+" " in plain]
    except (subprocess.SubprocessError,OSError):
        pass
    print("M03_LAB_POST_CONFIRM_GRAPHICS " + json.dumps({
        "sample":sample, "sha256":sha256(frame).hexdigest(), "full":counts(grid),
        "center":counts(center),"floor_envelope":floor_envelope(img),"trees":trees,
        "allowlisted_labels":labels,"image_or_text_dumped":False
    },sort_keys=True),flush=True)
