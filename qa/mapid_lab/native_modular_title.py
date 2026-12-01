"""Exact PNG/palette oracle for the pinned donor's active Modular Title Screen."""
import hashlib
import struct
import zlib

from crash_recovery import file_bytes
from windows_boot import need


ROOT = "Plugins/Modular Title Screen v21/"
PINNED_SOURCES = {
    ROOT+"Config.rb": "bb7c21764e0c6202d438e0d4cd3bbc69b5ac8f60",
    ROOT+"[000] Scripts/Scene Intro.rb": "8e243fc8d679b8d8107de4e64ae3b7cf8c534844",
    ROOT+"[000] Scripts/Main Class.rb": "384e38774cb917e9a3158b2ff76779b933f0b545",
    ROOT+"[000] Scripts/Logo.rb": "c88a32abfe30cc0e8d5d4146b8d69b1cf94b7ab5",
    ROOT+"[000] Scripts/Intro Animation.rb": "597bdc2fdcd4a228cdc5dc966940327accd781dd",
    ROOT+"[000] Scripts/Backgrounds.rb": "2f01ef2a6b4a3caaab55125dc964e36aa23c54b2",
    ROOT+"[000] Scripts/Misc.rb": "0f68a696b0cce7cced62f5ebd86221e7f5f15af8",
}
ASSET_PACKAGE = {
    "Graphics/MODTS/logo1.png": "16ce97ac1377538f029c1a796d467afef1171274",
    "Graphics/MODTS/logo2.png": "80183f18bab76230927baeb6e87e2160b6617d8e",
    "Graphics/MODTS/logo3.png": "5c86521f68e4df19ae2087d06b1b5bb65e524587",
    "Graphics/MODTS/start.png": "7560166cf624fcd32da1938b67b9d7a7be6d130b",
    "Graphics/MODTS/Backgrounds/rainbow.png": "33ef787311e69e90d566d3b9963801871c3eb4f5",
    "Graphics/Pokemon/Front/RAICHU_3.png": "8082d8c32046dd914a02fd6d04d2a60878598995",
}
# Physical positions derive from the exact pinned Config/Logo/Main Class:
# Logo X=512/2-10, common baseline Y=50. First part is bottom-anchored,
# second is top-anchored. start centered at x250,y370. No guessed shift.
COMPOSITION = {
    "logo1": ((389,54),(52,-4),"d08d0578264b11e3b81eac505deeb376f8fae52967621d39f7f549b680d6854d",177),
    "logo2": ((305,52),(94,50),"0987ec4dcc5a2266857ad65cb5141b9be4395942a30a835f4d24d8e57870e6e7",106),
    "start": ((200,14),(150,363),"0a68457ca36e818690e9bebb23729de530796d6d02ed5474a64181cae03c6aa8",39),
}
ANIMATED_BACKGROUND = ((20,112),(482,116),(18,180),(490,188),(28,260),(488,256),
                       (25,320),(485,320),(62,345),(454,348))


def blob_sha(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii")+data).hexdigest()


def verify_modular_package(runtime):
    for path, wanted in PINNED_SOURCES.items():
        data=file_bytes(runtime/path)
        need(wanted in {blob_sha(data),blob_sha(data.replace(b"\r\n",b"\n"))}, f"active title plugin changed: {path}")
    for path, wanted in ASSET_PACKAGE.items():
        data=file_bytes(runtime/path)
        need(data.startswith(b"\x89PNG\r\n\x1a\n") and blob_sha(data)==wanted,f"active title sprite changed: {path}")
    return {"plugin_source_git_blobs":PINNED_SOURCES,"composition_asset_git_blobs":ASSET_PACKAGE}


def rgba_rows(data, dims):
    """Decode only these pre-verified RGBA8, non-interlaced PNGs; stdlib only."""
    need(data.startswith(b"\x89PNG\r\n\x1a\n") and
         struct.unpack(">IIBBBBB",data[16:29])==(*dims,8,6,0,0,0),"unexpected pinned PNG format")
    encoded=[]
    i=8
    while i+12<=len(data):
        n=struct.unpack_from(">I",data,i)[0]
        key=data[i+4:i+8]
        need(i+12+n<=len(data),"truncated title PNG chunk")
        if key==b"IDAT":
            encoded.append(data[i+8:i+8+n])
        if key==b"IEND":
            break
        i+=12+n
    w,h=dims
    stride=4*w
    stream=zlib.decompress(b"".join(encoded))
    need(len(stream)==(stride+1)*h,"wrong title PNG decompressed geometry")
    out=[]
    prev=bytes(stride)
    for y in range(h):
        offset=(stride+1)*y
        f=stream[offset]
        line=bytearray(stream[offset+1:offset+1+stride])
        need(f in range(5),"unsupported pinned PNG filter")
        for x in range(stride):
            left=line[x-4] if x>=4 else 0
            up=prev[x]
            cross=prev[x-4] if x>=4 else 0
            if f==0:
                continue
            if f==1:
                correction=left
            elif f==2:
                correction=up
            elif f==3:
                correction=(left+up)//2
            else:
                pred=left+up-cross
                delta=(abs(pred-left),abs(pred-up),abs(pred-cross))
                correction=(left,up,cross)[min(range(3),key=delta.__getitem__)]
            line[x]=(line[x]+correction)&255
        prev=bytes(line)
        out.append(prev)
    return tuple(out)


class ModularOracle:
    def __init__(self, imgs):
        groups={}
        for label,(dim,at,sha,count) in COMPOSITION.items():
            data=imgs[label]
            need(hashlib.sha256(data).hexdigest()==sha,f"unverified MODTS {label}")
            rows=rgba_rows(data,dim)
            points=[]
            for y in range(4,384,8):
                for x in range(4,512,8):
                    u,v=x-at[0],y-at[1]
                    if not (0<=u<dim[0] and 0<=v<dim[1]):
                        continue
                    r,g,b,alpha=rows[v][4*u:4*u+4]
                    if alpha==255:
                        points.append(((x,y),(r,g,b)))
            need(len(points)==count,"the position-derived MODTS opaque anchor count changed")
            groups[label]=points
        self.groups=groups
        self.points=tuple(dict.fromkeys(p for sub in groups.values() for p,_ in sub))+ANIMATED_BACKGROUND

    @classmethod
    def from_runtime(cls, runtime):
        return cls({name:file_bytes(runtime/f"Graphics/MODTS/{name}.png") for name in COMPOSITION})

    def score(self, frame, *, quantized_test=False):
        # 8-bit output channels may differ by rounding, but coverage for
        # both independently located logo assets remains mandatory.
        # The prompt fades, so allow up to 16 levels only on that known
        # prompt geometry. Never let it substitute for the actual logos.
        result={}
        for label,points in self.groups.items():
            channels=16 if label=="start" else 6
            matched=[]
            for xy,rgb in points:
                current=frame.get(xy)
                if current is None:
                    continue
                if quantized_test:
                    keep=(current==tuple(x//16*16 for x in rgb)) if label!="start" else max(abs(a-b) for a,b in zip(rgb,current))<=16
                else:
                    keep=max(abs(a-b) for a,b in zip(rgb,current))<=channels
                if keep:
                    matched.append(rgb)
            need_count=len(points)-2 if label=="start" else len(points)-3
            tones=len({tuple(x//16 for x in rgb) for rgb in matched})
            result[label]={"samples":len(points),"matched":len(matched),"colors":tones,
                           "match":len(matched)>=need_count and tones>=(2 if label=="start" else 3)}
        observed=[frame.get(p) for p in ANIMATED_BACKGROUND]
        bg=(hashlib.sha256(bytes(c//16 for pix in observed for c in pix)).hexdigest()
            if all(p is not None for p in observed) else None)
        return {"assets":result,"stable_logos":result["logo1"]["match"] and result["logo2"]["match"],
                "prompt_seen":result["start"]["match"],"animation_signature":bg}
