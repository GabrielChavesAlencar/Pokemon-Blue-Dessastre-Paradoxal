"""Visual-only calibration for the signed disposable JoiPlay display, not the game."""
from io import BytesIO
from pathlib import Path
import json

from PIL import Image
from qa.mapid_lab.android_m03_menu_pattern import Menu
from qa.mapid_lab.android_m03_selection_visual import BG, ATLAS, BACKGROUND, ROWS, MODES, _fit, _read, _crop_ok, SelectionVisual


def score_menu_groups(model, raw, viewport):
    im = _read(raw)
    if im is None or not _crop_ok(viewport):
        return None
    crop = im.crop(viewport)
    w,h = crop.size
    got = crop.load()
    def target(pts):
        return {(int((x+.5)*w/512), int((y+.5)*h/384)) for x,y in pts}
    cols=(249,286,325,374,424)
    bg=[target(g) for g in BACKGROUND]
    rows=[[target(g) for g in (
        [(x,y+d) for x in cols for d in range(5)],
        [(x,y+d) for x in cols for d in range(40,46)],
        [(x,y+d) for x in (64,65) for d in (8,13,20,27,34,38)],
        [(x,y+d) for x in (357,380,403,425) for d in (8,16,21,28,35)],
    )] for y in ROWS]
    out=[]
    for mode in MODES:
        a=model.templates[1].resize((w,h),mode).load()
        b=model.templates[2].resize((w,h),mode).load()
        def frac(g,t):
            return _fit(got,a,g,t)
        rates=[[frac(g,t) for g,t in zip(row,(55,55,62,47))] for row in rows]
        margins=[[rates[j][i]-_fit(got,b,g,55) for i,g in enumerate(row[:2])] for j,row in enumerate(rows)]
        out.append({"mode":mode.name,"bg":[round(frac(g,t),2) for g,t in zip(bg,(47,43,36))],
                    "row":[[round(z,2) for z in row] for row in rates],
                    "rail_margin":[[round(z,2) for z in row] for row in margins]})
    return {"rect":viewport,"profiles":out}


def geometry(png, asset_root, *, preselection_only=False):
    # The older, independently green full-menu witness seeds the search.
    # No candidate may reach input control without the stronger row witness.
    asset_root = Path(asset_root).resolve(strict=True)
    menu = Menu(asset_root)
    if not menu.visible(png):
        return None
    select = SelectionVisual((asset_root / BG[0]).read_bytes(), (asset_root / ATLAS[0]).read_bytes())
    with Image.open(BytesIO(png), formats=("PNG",)) as im:
        if im.size != (640, 320):
            return None
        img = im.convert("RGB")
    rgb = img.load()
    width, height = img.size
    thresholds = (.66, .66, .60, .60)
    groups = (menu.red, menu.slate, menu.gold, menu.gray)

    def row_score(rect):
        l,t,r,b = rect
        if not (0 <= l < r <= width and 0 <= t < b <= height and r-l >= 312 and b-t >= 238):
            return None
        sw,sh=(r-l)/512,(b-t)/384
        rates=[]
        for points, cap, minimum in zip(groups, (49,40,75,57), thresholds):
            n,p_total=0,0
            for px,py,ref in points:
                x,y=round(l+px*sw),round(t+py*sh)
                distance=min(sum(abs(a-c) for a,c in zip(rgb[x, yy],ref))
                             for yy in range(max(t,y-2),min(b,y+3)))
                n += distance <= cap
                p_total += distance
            rate=n/len(points)
            if rate < minimum:
                return None
            rates.append((rate, p_total/len(points)))
        return tuple(rates)

    def quality(rates):
        return (sum(a for a,b in rates), -sum(b for a,b in rates))

    coarse={}
    fit=min(width/512,height/384)
    spans={(width,height), (427,320)} | {(round(512*fit*i/100),round(384*fit*i/100)) for i in range(76,101,2)}
    for sw,sh in sorted(spans):
        dx,dy=width-sw,height-sh
        for x in {0,dx,dx//2} | {i for i in range(dx//2-24,dx//2+25,6) if 0<=i<=dx}:
            for y in {0,dy,dy//2} | {i for i in range(dy//2-30,dy//2+31,6) if 0<=i<=dy}:
                rect=(x,y,x+sw,y+sh)
                score=row_score(rect)
                if score is not None:
                    coarse[rect]=score
    seeds=sorted(coarse,key=lambda v: (quality(coarse[v]),v),reverse=True)[:10]
    if preselection_only:
        # Only crop hypotheses for the paired-frame test. Group near-identical
        # rectangles so ties in flat colors cannot exclude a distinct fit.
        picked = []
        for v in sorted(coarse, key=lambda v:(quality(coarse[v]),v), reverse=True):
            if not any(max(abs(a-b) for a,b in zip(v,w))<=3 for w in picked):
                picked.append(v)
            if len(picked)==36:
                break
        return tuple(picked)
    fine=dict(coarse)
    for l,t,r,b in seeds:
        for x in range(l-2,l+3):
            for y in range(t-2,t+3):
                for right in range(r-2,r+3):
                    for bottom in range(b-2,b+3):
                        rect=(x,y,right,bottom)
                        if rect in fine:
                            continue
                        rate=row_score(rect)
                        if rate is not None:
                            fine[rect]=rate
    # Only full (both panels and all backgrounds) visual evidence counts.
    candidates=sorted(
        (v for v in fine if v[2]-v[0]>=400 and v[3]-v[1]>=290),
        key=lambda v:(quality(fine[v]),v),reverse=True)[:40]
    strong=[v for v in candidates if select.calibrate_first(png,witnessed_viewport=v)==v]
    diagnostic=[]
    for v in (seeds[:4]+candidates[:6]):
        diagnostic.append({"view":v,"rates":tuple(round(a,3) for a,b in fine[v]),
                           "mean_dist":tuple(round(b,1) for a,b in fine[v]),"strong":v in strong})
    print("M03_LAB_MENU_VIEWPORT_DIAGNOSTIC " + json.dumps({
        "coarse_count":len(coarse),"candidate_count":len(candidates),"strong_count":len(strong),
        "top":diagnostic,"strong_groups":[score_menu_groups(select,png,v) for v in candidates[:4]],
        "no_inputs":True}, sort_keys=True), flush=True)
    if not strong or any(max(abs(x-y) for x,y in zip(v,strong[0]))>3 for v in strong[1:]):
        return None
    return strong[0]
