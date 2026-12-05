"""Original provisional pixel art for the disposable Unova BW1 profile.

No image inputs, traced frames, dependencies, downloads or donor pixels.
Each figure is drawn from geometric primitives and a role-specific palette.
"""
import json
import struct
import zlib
from hashlib import sha256

# Hair, outfit, trim, skin, legwear, accessory. No stock sprite is sampled.
ROLES = {
    "Bianca": ("a7662e","5b9a7a","e9bb42","ffd5ad","e7d1ab","beret"),
    "Cheren": ("2e364f","526f9a","e46260","efbc94","46445a","glasses"),
    "Juniper": ("734c3d","f1ead7","279f8f","edbf9c","554b61","coat"),
    "Mom": ("744352","ad6080","f8bc9e","edb58e","634258","bun"),
    "Father": ("625458","546e62","cb955a","dea581","535867","vest"),
    "N": ("39755e","ddd8be","ad8442","f1bd96","394759","cap"),
    "Ghetsis": ("667a62","4d4264","e3b457","e0b69a","302b45","cloak"),
}
ORIGIN = {
    b"NPC_B1W1_Bianca": "Bianca", b"NPC_B1W1_Cheren":"Cheren",
    b"NPC_DPP_Professor_Oak":"Juniper", b"NPC_FRLG_Daisy_Oak":"Mom",
    b"NPC_FRLG_Gentleman":"Father", b"NPC_FRLG_Ruin_Maniac":"N",
    b"NPC_FRLG_Mr_Fuji":"Ghetsis",
}
PORTRAITS = ("Bianca","Cheren","N")
INK = "252339"

def stem(role):
    return "BlueUnovaQA_" + role

class Canvas:
    def __init__(self, width, height, scale):
        self.w,self.h,self.scale=width,height,scale
        self.data=bytearray(width*height*4)

    def rect(self, x,y,w,h,color):
        v=bytes.fromhex(color+"ff")
        for line in range(y*self.scale,(y+h)*self.scale):
            i=(line*self.w+x*self.scale)*4
            self.data[i:i+w*self.scale*4]=v*(w*self.scale)

    def steps(self,x,y,rows,color):
        for dy,(dx,w) in enumerate(rows):
            self.rect(x+dx,y+dy,w,1,color)

    def png(self):
        def chunk(key,raw):
            return struct.pack(">I",len(raw))+key+raw+struct.pack(">I",zlib.crc32(key+raw))
        stride=self.w*4
        raw=b"".join(b"\x00"+self.data[i:i+stride] for i in range(0,len(self.data),stride))
        return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",self.w,self.h,8,6,0,0,0))+
                chunk(b"IDAT",zlib.compress(raw,9))+chunk(b"IEND",b""))

def walk_frame(c, role, x,y, face, phase):
    hair,cloth,trim,skin,legs,detail=ROLES[role]
    def r(a,b,w,h,col): c.rect(x+a,y+b,w,h,col)
    s=(-1,0,1,0)[phase]
    # Dark contour, separated shoes, then coat, arms and head.
    r(9,19,6,9+s,INK); r(17,19,6,9-s,INK)
    r(10,21,4,5+s,legs); r(18,21,4,5-s,legs)
    r(9,16,14,8,INK); r(7,18,18,4,INK); r(10,17,12,6,cloth)
    r(8,19,2,2,skin); r(22,19,2,2,skin); r(10,22,12,1,trim)
    c.steps(x+7,y+6,[(4,10),(2,14),(1,16),(0,18)],INK)
    r(7,10,18,5,INK); r(9,15,14,3,INK); r(10,8,12,8,hair)
    if face==3:
        r(10,12,12,4,hair); r(14,16,4,1,skin)
    else:
        side=(-3,0,3)[(1,0,2)[face]]
        f=13+side
        r(f-2,11,10,5,skin); r(f,16,7,1,skin)
        r(f+(0 if face==1 else 5),12,1,2,INK)
        if face==0: r(f,12,1,2,INK)
        if detail=="glasses": r(f-1,12,8,1,INK)
    if detail in ("cap","beret"):
        r(10,7,12,2,trim); r(8,9,16,2,cloth)
        if face!=3: r(11 if face==1 else 16,10,8,1,trim)
    if detail=="bun": r(18,5,5,4,hair)
    if detail=="coat": r(14,17,4,5,trim)
    if detail=="cloak": r(8,20,2,5,trim); r(22,20,2,5,trim)
    if detail=="vest": r(14,17,3,5,trim)

def walking(role):
    c=Canvas(256,256,2)
    for direction in range(4):
        for step in range(4):
            walk_frame(c,role,step*32,direction*32,direction,step)
    return c.png()

def portrait(role):
    hair,cloth,trim,skin,legs,detail=ROLES[role]
    c=Canvas(160,160,2)
    r=c.rect
    c.steps(14,47,[(16,20),(12,29),(9,35),(5,42),(3,46),(1,50)],INK)
    r(14,53,52,26,INK); r(16,55,48,22,cloth); r(21,55,4,22,legs); r(56,55,4,22,legs)
    r(35,47,12,9,skin); r(36,57,9,20,trim); r(16,75,48,2,legs)
    c.steps(19,5,[(14,17),(9,27),(6,32),(4,36),(3,39),(2,41),(1,43)],INK)
    r(18,12,45,28,INK); r(21,13,38,26,hair)
    r(26,25,29,17,skin); r(29,41,24,5,skin); r(34,46,15,2,skin)
    r(26,20,10,10,hair); r(36,19,13,6,hair); r(53,23,6,13,hair)
    r(31,30,5,2,INK); r(45,30,5,2,INK); r(33,33,2,4,INK); r(47,33,2,4,INK)
    r(40,37,3,3,"bd856d"); r(36,43,9,1,"825365")
    if detail=="glasses":
        for x in (29,44):
            r(x,29,9,1,INK); r(x,37,9,1,INK); r(x,29,1,9,INK); r(x+8,29,1,9,INK)
        r(38,32,6,1,INK)
    if detail in ("cap","beret"):
        r(24,9,33,5,trim); r(21,14,39,6,cloth)
        r(29 if detail=="beret" else 38,18,30,4,trim)
    if role=="Bianca": r(21,58,7,14,trim); r(17,66,15,10,trim); r(19,67,11,2,cloth)
    if role=="N": r(56,51,5,7,trim); r(57,57,3,3,INK)
    return c.png()

def assets():
    return {**{f"Graphics/Characters/{stem(role)}.png":walking(role) for role in ROLES},
            **{f"Graphics/Trainers/{stem(role)}.png":portrait(role) for role in PORTRAITS}}

def substitute(world, counts):
    for event in world.attrs["@events"].values():
        for page in event.attrs["@pages"]:
            graphic=page.attrs["@graphic"]
            role=ORIGIN.get(graphic.attrs["@character_name"])
            if role:
                graphic.attrs["@character_name"]=stem(role).encode("ascii")
                counts[role]+=1

def audit():
    files=assets()
    assert len(files)==10 and len({sha256(b).digest() for b in files.values()})==10
    for path,data in files.items():
        edge=256 if "/Characters/" in path else 160
        assert struct.unpack(">IIBBBBB",data[16:29])==(edge,edge,8,6,0,0,0)
        size=struct.unpack(">I",data[33:37])[0]
        raw=zlib.decompress(data[41:41+size])
        stride=edge*4+1
        assert len(raw)==edge*stride and all(raw[y*stride]==0 for y in range(edge))
        side=edge//4 if edge==256 else edge
        for y in range(0,edge,side):
            for x in range(0,edge,side):
                alpha=[raw[j*stride+4*i+4] for j in range(y,y+side) for i in range(x,x+side)]
                assert 0 in alpha and 255 in alpha and set(alpha)=={0,255}
    return {"sheets":len(ROLES),"portraits":len(PORTRAITS),"donor_images_read":0,
            "sha256":{p:sha256(b).hexdigest() for p,b in files.items()}}

if __name__=="__main__":
    from base64 import b64encode
    from pathlib import Path
    import os
    import sys
    report=audit()
    if len(sys.argv)==2:
        out=Path(sys.argv[1]).resolve()
        assert os.environ.get("GITHUB_ACTIONS")=="true"
        assert out==Path(os.environ["RUNNER_TEMP"]).resolve()/"blue-unova-original-sprites-preview"
        out.mkdir()
        selected=assets()
        panels=[]
        for i,role in enumerate(ROLES):
            x=16+(i%4)*180
            y=36+(i//4)*186
            panels.append(f'<text x="{x}" y="{y}" fill="#ffeac8">{role}</text>')
            gif=b64encode(selected[f"Graphics/Characters/{stem(role)}.png"]).decode("ascii")
            panels.append(f'<image x="{x}" y="{y+6}" width="128" height="128" href="data:image/png;base64,{gif}"/>')
            if role in PORTRAITS:
                png=b64encode(selected[f"Graphics/Trainers/{stem(role)}.png"]).decode("ascii")
                panels.append(f'<image x="{x+94}" y="{y+96}" width="74" height="74" href="data:image/png;base64,{png}"/>')
        svg='<svg xmlns="http://www.w3.org/2000/svg" width="736" height="422" style="font:16px sans-serif;image-rendering:pixelated"><rect width="736" height="422" fill="#24283c"/>'+''.join(panels)+'</svg>'
        (out/"unova-sprites-provisorios.svg").write_text(svg,encoding="utf-8")
        (out/"unova-sprites-hashes.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("UNOVA_UN01_ORIGINAL_PLACEHOLDERS_SOURCE_ONLY",json.dumps(report,sort_keys=True))
