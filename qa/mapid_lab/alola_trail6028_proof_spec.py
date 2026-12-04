"""AP04b pinned Mahalo outer trail itinerary; no actual metadata is enabled."""
from hashlib import sha256
from pathlib import Path

from alola_mahalo_stage import ID, load_plan, draw, verify

HERE=Path(__file__).resolve().parent
PINS={
    "alola_mahalo_layout.json":"d11dbd2235344e502ea8147b091cc75d3c02928c3e8653043306f08bcbb45dbe",
    "alola_mahalo_stage.py":"7f98db833241808fabf4f07f640a5578692bdb6b67e34f6d072a71de263c2cd9",
    "alola_opening_topology.json":"e4cb977ee552d7e3d1314085136356132df55eaaadab22170a524611162f8f35",
    "alola_iki_stage.py":"c180991476fd7eeab93af028046b69e28846f8fdfc69fad3a279e3e7de0c4b9f",
}
WALK=(
    ("B",2),("M",18,22),("M",10,22),("M",10,18),("M",12,18),("B",8),
    ("M",10,18),("M",10,14),("M",16,14),("M",16,11),("M",14,11),("B",8),
    ("M",16,11),("M",16,6),("M",13,6),("M",13,1),("B",8),
    ("M",13,6),("M",16,6),("M",16,14),("M",10,14),("M",10,22),
    ("M",18,22),("M",18,29),
)
STEPS=98
BLOCKS=4
START=(18,29)
RAVINE=(22,8,6)


def digest(raw):
    return sha256(raw.replace(b"\r\n",b"\n")).hexdigest()


def contract():
    for file,sha in PINS.items():
        if digest((HERE/file).read_bytes()) != sha:
            raise ValueError("pinned AP04b source drift: "+file)
    doc,donor=load_plan()
    layers,blocked,tread=draw(doc)
    if verify(doc,layers,blocked,tread)!=138:
        raise ValueError("authored tread changed")
    at=START
    steps,bump=[],[]
    for op,*args in WALK:
        if op=="B":
            offset={2:(0,1),8:(0,-1)}[args[0]]
            solid=tuple(a+b for a,b in zip(at,offset))
            if at in blocked or solid not in blocked:
                raise ValueError("bad authored cap/side probe")
            bump.append((at,solid))
            continue
        dest=tuple(args)
        if len(dest)!=2 or not sum(a==b for a,b in zip(at,dest))==1:
            raise ValueError("itinerary contains nonaxial position")
        axis=0 if dest[0]!=at[0] else 1
        delta=1 if dest[axis]>at[axis] else -1
        for i in range(at[axis]+delta,dest[axis]+delta,delta):
            pos=(i,at[1]) if axis==0 else (at[0],i)
            if pos in blocked:
                raise ValueError("native itinerary data crosses a solid cell")
            steps.append(pos)
        at=dest
    if (at != START or len(steps)!=STEPS or len(bump)!=BLOCKS or
            set(bump)!={((18,29),(18,30)),((12,18),(12,17)),((14,11),(14,10)),((13,1),(13,0))} or
            (23,8) not in blocked or (22,8) in blocked or
            not all(p in steps for p in ((10,16),(10,17),(16,9),(16,10),(11,14)))):
        raise ValueError("route/cap counts, exact stair treads or ravine proof drift")
    raw=("".join(" ".join(map(str,row))+"\n" for row in WALK)).encode("ascii")
    return doc,donor,layers,blocked,tread,raw


if __name__=="__main__":
    _,donor,_,blocked,tread,raw=contract()
    print(f"MAPID_ALOLA_AP04B_MAHALO_INPUT_HASHES_AND_WALK_SPEC_OK map={ID} donor={donor}"
          f" tread={len(tread)} solid={len(blocked)} steps={STEPS} blocked={BLOCKS}"
          f" recipe_sha256={sha256(raw).hexdigest()}")
