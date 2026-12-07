"""Pure paired menu delta for one already-authenticated disposable QA screen.

Not a title or input authorization tool. Accepts no devices and sends no keys.
The caller must establish the pinned before image, independent coarse menu
rectangles, focused normal game, and source-bound/strict exact menu label.
"""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO

from PIL import ImageOps

from qa.mapid_lab.android_m03_selection_visual import PreviewSwap, _label_mask, _read


KNOWN_NORMAL_MENU = "9d02685c6a8ecad07853b28d421d3519f87b72064e43cab9f9c807c46c4bb075"
GOLD = ((255, 155, 0), (255, 223, 0))
GRAY = ((96, 96, 96), (232, 232, 232))
ROWS = (32, 80)
COLS = (236, 261, 285, 312, 341, 369, 395, 421)


def _d(a, b):
    return abs(a[0]-b[0]) + abs(a[1]-b[1]) + abs(a[2]-b[2])


def _box(v):
    if type(v) is not tuple or len(v) != 4 or any(type(x) is not int for x in v):
        return False
    l,t,r,b=v
    return 0 <= l < r <= 640 and 0 <= t < b <= 320 and 320 <= r-l and 240 <= b-t


def _palette(color, choices):
    ds = tuple(_d(color, ref) for ref in choices)
    return min(ds), ds.index(min(ds))


def _distance_to_opaque_gold(rgb):
    # At most small filtering error from a segment between the stock amber
    # colors, while white/gray/slate and brown backgrounds remain excluded.
    r,g,b=rgb
    if not (r >= 217 and 115 <= g <= 246 and b <= 37):
        return 999
    return abs(255-r) + b + max(155-g,0,g-223)


def _distance_to_opaque_gray(rgb):
    if max(rgb)-min(rgb) > 18 or not 72 <= min(rgb) <= 249:
        return 999
    return _palette(rgb,GRAY)[0]


def _region(before,after,xs,ys,reversed_state):
    lines=[]
    for y in ys:
        hit=0
        gsum=0
        gray_levels=set()
        for x in xs:
            g,z=(after[x,y],before[x,y]) if reversed_state else (before[x,y],after[x,y])
            gd,nd=_distance_to_opaque_gold(g),_distance_to_opaque_gray(z)
            if gd <= 59 and nd <= 94 and _d(g,z) >= 124:
                hit+=1
                gsum+=g[1]
                gray_levels.add(_palette(z,GRAY)[1])
        if hit>=7:
            lines.append((y,hit, round(gsum/hit), min(gray_levels)))
    # Require more than one wide horizontal line. Reject a flat strip
    # without a secondary rail shade (native resampling may blend shades).
    if len(lines)<2 or max(t[0] for t in lines)-min(t[0] for t in lines)>5:
        return None
    if max(t[2] for t in lines)-min(t[2] for t in lines)<15 and len({t[3] for t in lines})<2:
        return None
    return lines


def _left_stays(before,after,point):
    regions=(((14,24,35),(88,107,133,151,177),"red"),
             ((14,24,35),(304,325,349,368),"slate"))
    for xs,ys,key in regions:
        good=0
        for x in xs:
            for y in ys:
                p=point(x,y);a,b=before[p],after[p]
                if key=="red":
                    actual=(a[0]>=65 and a[0]>=a[1]+24 and a[0]>=a[2]+18)
                else:
                    actual=(a[2]>=46 and a[2]>=a[0]+8 and a[1]>=35)
                if actual and _d(a,b)<=18:
                    good+=1
        if good/ (len(xs)*len(ys)) < .66:
            return False
    return True


@dataclass(frozen=True)
class DeltaCandidate:
    selection: PreviewSwap
    vote_count: int
    rail_y: tuple   # Four tuples of physical rows: top1/bottom1/top2/bottom2
    phase_cost: int


def _matched(before, after, viewport):
    l,t,r,b=viewport
    sx,sy=(r-l)/512,(b-t)/384
    point=lambda x,y:(min(r-1,l+int((x+.5)*sx)), min(b-1,t+int((y+.5)*sy)))
    if not _left_stays(before,after,point):
        return None
    xs=[point(x,0)[0] for x in COLS]
    bands=[]
    phase=0
    for idx,y in enumerate(ROWS):
        for d in (0,40):
            center=point(0,y+d+2)[1]
            low,high=point(0,y+d)[1]-3,point(0,y+d+5)[1]+4
            lines=_region(before,after,xs,range(max(0,low),min(320, high)), idx==1)
            if lines is None:
                return None
            bands.append(lines)
            phase+=abs(center-round(sum(t[0] for t in lines)/len(lines)))
    means=[sum(t[0] for t in group)/len(group) for group in bands]
    d0,d1,d2,d3=means
    if (abs(d1-d0-40*sy)>4 or abs(d3-d2-40*sy)>4 or
            abs(d2-d0-48*sy)>4 or abs(d3-d1-48*sy)>4):
        return None
    return sum(p[1] for group in bands for p in group), tuple(tuple(p[0] for p in g) for g in bands), phase


def paired_menu_delta(first: bytes, second: bytes, coarse_viewports, *,
                      baseline_sha256=KNOWN_NORMAL_MENU) -> tuple[DeltaCandidate, ...]:
    """Return bounded row-two crops only after a four-rail complementary swap.

    A positive result proves the second row's selection, not the command text
    or gameplay. A caller must separately establish the second-row label
    through exact prepared source or strict literal/OCR visual verification.
    """
    if (type(first) is not bytes or not 1<=len(first)<=1500000 or
            type(second) is not bytes or not 1<=len(second)<=1500000 or first==second or
            type(baseline_sha256) is not str or sha256(first).hexdigest()!=baseline_sha256):
        return ()
    if type(coarse_viewports) not in (tuple,list) or not 1<=len(coarse_viewports)<=40:
        return ()
    a,b=_read(first),_read(second)
    if a is None or b is None:
        return ()
    pa,pb=a.load(),b.load()
    views={v for v in coarse_viewports if _box(v)}
    hits=[]
    for rect in views:
        m=_matched(pa,pb,rect)
        if m is not None:
            votes,ys,phase=m
            hits.append((phase,-votes,rect,ys))
    # The same physical rail lines may fit multiple small coordinate models.
    # Prefer low sampling phase error, take no more than 4 unique crops.
    out=[]
    for phase,negative,rect,ys in sorted(hits)[:4]:
        label=_label_mask(b.crop(rect))
        data=BytesIO()
        ImageOps.invert(label).save(data,format="PNG")
        out.append(DeltaCandidate(PreviewSwap(rect,2,data.getvalue()),-negative,ys,phase))
    return tuple(out)
