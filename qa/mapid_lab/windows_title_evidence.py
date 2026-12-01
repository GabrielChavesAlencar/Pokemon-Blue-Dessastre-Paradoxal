"""W07b2a: externally attest a rendered stock title, never accept window liveness alone."""
import ctypes
import struct
import time
import zlib
from ctypes import wintypes
from pathlib import Path


ART_SIZE = (512, 384)
ART_SHA256 = "f7a92f8ab80d14ef7c4d1cb07b667dd8e310a64f4a08f391846de3c650c9f58f"
# Opaque 5×5-neighborhood anchors sampled from the pinned title.png. Upper
# and lower quadrants span six rows/five columns; y<300 excludes the flashing
# prompt. Differing stock splash pixels and extra logo colors reject a blank,
# uniform orange surface, either intro splash, and a merely alive window.
ANCHORS = (
    (51, 13, 248, 192, 0), (146, 43, 248, 240, 40), (251, 13, 248, 192, 0),
    (376, 48, 248, 240, 40), (451, 13, 248, 192, 0), (51, 78, 255, 155, 0),
    (111, 78, 255, 155, 0), (241, 98, 255, 155, 0), (351, 78, 248, 240, 40),
    (451, 78, 255, 155, 0), (51, 128, 255, 155, 0), (151, 133, 255, 155, 0),
    (251, 128, 255, 155, 0), (351, 128, 255, 155, 0), (451, 128, 255, 155, 0),
    (51, 168, 255, 155, 0), (151, 168, 255, 155, 0), (261, 188, 246, 172, 41),
    (351, 178, 255, 155, 0), (446, 183, 255, 155, 0), (51, 228, 255, 155, 0),
    (151, 228, 255, 155, 0), (211, 228, 255, 189, 0), (351, 228, 255, 155, 0),
    (451, 228, 255, 155, 0), (51, 278, 255, 155, 0), (151, 278, 255, 155, 0),
    (281, 258, 189, 90, 49), (351, 278, 255, 155, 0), (451, 278, 255, 155, 0),
    (10, 20, 0, 0, 0), (500, 12, 248, 192, 0), (262, 68, 248, 240, 40),
    (282, 268, 246, 172, 41), (250, 218, 255, 238, 213), (204, 214, 255, 189, 0),
)
MIN_MATCHES = 33
MIN_PALETTE = 6
TOLERANCE = 8


def score(frame):
    if len(frame) != len(ANCHORS):
        return {"anchors": len(ANCHORS), "matches": 0, "matched_colors": 0, "quadrants": 0, "match": False}
    matches = [row for row, observed in zip(ANCHORS, frame)
               if observed is not None and max(abs(a-b) for a,b in zip(row[2:], observed)) <= TOLERANCE]
    palette = {row[2:] for row in matches}
    sections = {(row[0]>=ART_SIZE[0]//2, row[1]>=ART_SIZE[1]//2) for row in matches}
    return {"anchors": len(ANCHORS), "matches": len(matches), "matched_colors": len(palette),
            "quadrants": len(sections),
            "match": len(matches)>=MIN_MATCHES and len(palette)>=MIN_PALETTE and len(sections)==4}

SPLASHES = {
    "splash1": ((297,192),(119,263),(173,124),(392,263),(232,252),(350,124),
                (256,135),(192,198),(320,252),(157,231),(346,214),(240,183),
                (187,263),(281,267),(298,125),(258,215),(221,124),(212,223)),
    "splash2": ((210,192),(412,346),(452,106),(101,346),(75,90),(285,56),
                (346,234),(259,314),(81,227),(134,149),(313,149),(477,197),
                (176,62),(394,178),(232,107),(363,96),(160,244),(430,244)),
}
DARK_BORDER = ((12,12),(498,12),(12,368),(498,368),(250,12),(250,368))
# Stock title uses start.png at y=322. These points are diagnostic only;
# none participates in the unchanged background proof.
PROMPT = (
    (169,323,248),(340,330,192),(268,323,248),(218,330,192),(318,323,248),
    (290,330,192),(233,324,248),(195,326,216),(176,329,192),(244,329,192),
    (302,326,216),(210,323,248),(339,324,248),(265,330,192),(315,330,192),
    (283,325,248),(329,327,216),(188,323,248),(295,323,248),
)
PROMPT_BLACK = ((10,324),(150,324),(226,325),(246,327),(274,326),(307,326),(360,329),(490,329),(250,331))
ART_POINTS = tuple((x,y) for x,y,*_ in ANCHORS) + tuple(
    p for points in SPLASHES.values() for p in points) + DARK_BORDER + tuple((x,y) for x,y,_ in PROMPT) + PROMPT_BLACK


def classify(values, oracle=None, menu_oracle=None, map_oracle=None):
    exact = score([values.get((x,y)) for x,y,*_ in ANCHORS])
    known = {}
    border = sum(values.get(xy) is not None and max(values[xy])<=28 for xy in DARK_BORDER)
    for label, points in SPLASHES.items():
        alternate=next(other for name,other in SPLASHES.items() if name!=label)
        lit=sum(values.get(xy) is not None and min(values[xy])>=220 for xy in points)
        contrast=sum(values.get(xy) is not None and max(values[xy])<=28 for xy in alternate)
        known[label]={"white":lit,"opposite_black":contrast,"border_black":border,
                      "match":lit>=16 and contrast>=16 and border==len(DARK_BORDER)}
    pairs=[label for label, s in known.items() if s["match"]]
    visible=[v for v in values.values() if v is not None]
    white=sum(values.get((x,y)) is not None and max(abs(c-v) for c in values[(x,y)])<=8 for x,y,v in PROMPT)
    black=sum(values.get(xy) is not None and max(values[xy])<=8 for xy in PROMPT_BLACK)
    modular=oracle.score(values) if oracle is not None else None
    title_match=modular["stable_logos"] if modular is not None else exact["match"]
    menu=menu_oracle.score(values) if menu_oracle is not None else None
    map_scene=map_oracle.score(values) if map_oracle is not None else None
    return {"title":exact,"modular_title":modular,"load_menu":menu,"checkpoint_map":map_scene,"splashes":known,"prompt":{"text_samples":white,"black_samples":black,
                                                     "exact":white==len(PROMPT) and black==len(PROMPT_BLACK)},
            "scene":"title" if title_match else "load_menu" if menu and menu["match"] else "checkpoint_map" if map_scene and map_scene["match"] else pairs[0] if len(pairs)==1 else
                    "blank" if visible and all(max(v)<=14 for v in visible) else
                    "unrecognized" if visible else "unavailable",
            "available_points":len(visible),"distinct_sample_colors":len(set(visible))}


def small_png(rows,w=64,h=48):
    """Diagnostic thumbnails only; no complete assets or raw desktop frame."""
    def atom(kind,data):
        return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
    if len(rows)!=h or any(len(row)!=3*w for row in rows):
        raise ValueError("unexpected private diagnostic geometry")
    return (b"\x89PNG\r\n\x1a\n"+atom(b"IHDR",struct.pack(">2I5B",w,h,8,2,0,0,0))+
            atom(b"IDAT",zlib.compress(b"".join(b"\0"+row for row in rows)))+atom(b"IEND",b""))


class BitmapInfoHeader(ctypes.Structure):
    _fields_=[("size",wintypes.DWORD),("width",wintypes.LONG),("height",wintypes.LONG),
              ("planes",wintypes.WORD),("bits",wintypes.WORD),("compression",wintypes.DWORD),
              ("image_size",wintypes.DWORD),("xppm",wintypes.LONG),("yppm",wintypes.LONG),
              ("colors",wintypes.DWORD),("important",wintypes.DWORD)]


class BitmapInfo(ctypes.Structure):
    _fields_=[("head",BitmapInfoHeader),("unused_pixel",wintypes.DWORD)]


class ForegroundTitle:
    """Read sampled pixels only after confirming exact visible native HWND/process."""

    def __init__(self, executable, oracle, menu_oracle=None, map_oracle=None):
        self.expected = executable.resolve(strict=True)
        self.oracle = oracle
        self.menu_oracle = menu_oracle
        self.map_oracle = map_oracle
        self.points = tuple(dict.fromkeys(ART_POINTS+oracle.points+(menu_oracle.points if menu_oracle else ())+
                                         (map_oracle.points if map_oracle else ())))
        if not all(0 <= x < ART_SIZE[0] and 0 <= y < ART_SIZE[1] for x,y in self.points):
            raise ValueError("visual oracle sample outside the reference client bounds")
        self.win = ctypes.WinDLL("User32", use_last_error=True)
        self.gdi = ctypes.WinDLL("Gdi32", use_last_error=True)
        self.kernel = ctypes.WinDLL("Kernel32", use_last_error=True)
        self.dwm = ctypes.WinDLL("Dwmapi", use_last_error=True)
        self.preview_candidates = {}
        self._last_capture = {}
        h, b, d = wintypes.HWND, wintypes.BOOL, wintypes.DWORD
        self.enum_type = ctypes.WINFUNCTYPE(b,h,wintypes.LPARAM)
        for api, names in ((self.win, {
            "EnumWindows": ((self.enum_type,wintypes.LPARAM),b),
            "IsWindowVisible": ((h,),b), "IsIconic": ((h,),b),
            "GetForegroundWindow": ((),h),
            "GetWindowThreadProcessId": ((h,ctypes.POINTER(d)),d),
            "GetWindowTextW": ((h,wintypes.LPWSTR,ctypes.c_int),ctypes.c_int),
            "GetClassNameW": ((h,wintypes.LPWSTR,ctypes.c_int),ctypes.c_int),
            "GetClientRect": ((h,ctypes.POINTER(wintypes.RECT)),b),
            "ClientToScreen": ((h,ctypes.POINTER(wintypes.POINT)),b),
            "WindowFromPoint": ((wintypes.POINT,),h),
            "GetDC": ((h,),wintypes.HDC),
            "ReleaseDC": ((h,wintypes.HDC),ctypes.c_int),
        }), (self.gdi, {
            "GetPixel": ((wintypes.HDC,ctypes.c_int,ctypes.c_int),d),
            "CreateCompatibleDC": ((wintypes.HDC,),wintypes.HDC),
            "DeleteDC": ((wintypes.HDC,),b),
            "CreateDIBSection": ((wintypes.HDC,ctypes.POINTER(BitmapInfo),wintypes.UINT,
                                  ctypes.POINTER(ctypes.c_void_p),wintypes.HANDLE,d),wintypes.HANDLE),
            "SelectObject": ((wintypes.HDC,wintypes.HANDLE),wintypes.HANDLE),
            "DeleteObject": ((wintypes.HANDLE,),b),
            "BitBlt": ((wintypes.HDC,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,
                        wintypes.HDC,ctypes.c_int,ctypes.c_int,d),b),
        }), (self.dwm, {"DwmFlush": ((),ctypes.c_long)}), (self.kernel, {
            "OpenProcess": ((d,b,d),wintypes.HANDLE),
            "QueryFullProcessImageNameW": ((wintypes.HANDLE,d,wintypes.LPWSTR,ctypes.POINTER(d)),b),
            "CloseHandle": ((wintypes.HANDLE,),b),
        })):
            for name,(args,result) in names.items():
                f=getattr(api,name)
                f.argtypes,f.restype=args,result

    def owner(self, hwnd):
        pid=wintypes.DWORD()
        self.win.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
        return pid.value

    def native_game(self, pid):
        proc=self.kernel.OpenProcess(0x1000,False,pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not proc:
            return False
        try:
            value=ctypes.create_unicode_buffer(2048)
            size=wintypes.DWORD(len(value))
            return bool(self.kernel.QueryFullProcessImageNameW(proc,0,value,ctypes.byref(size))) and (
                Path(value.value) == self.expected)
        finally:
            self.kernel.CloseHandle(proc)

    def window(self, pids, launcher):
        found=[]
        @self.enum_type
        def read(hwnd,_):
            pid=self.owner(hwnd)
            if pid not in pids or pid==launcher or not self.win.IsWindowVisible(hwnd) or self.win.IsIconic(hwnd):
                return True
            title, klass=ctypes.create_unicode_buffer(120),ctypes.create_unicode_buffer(80)
            self.win.GetWindowTextW(hwnd,title,len(title))
            self.win.GetClassNameW(hwnd,klass,len(klass))
            if title.value=="Blue MapID Lab" and klass.value.upper().startswith("SDL") and self.native_game(pid):
                found.append((hwnd,pid))
            return True
        self.win.EnumWindows(read,0)
        return found[0] if len(found)==1 else (None,None)

    @staticmethod
    def rgb(value):
        if value==0xFFFFFFFF:
            return None
        return value&255,(value>>8)&255,(value>>16)&255

    def pixels(self, hwnd, coords, use_desktop):
        dc_owner=None if use_desktop else hwnd
        dc=self.win.GetDC(dc_owner)
        if not dc:
            return []
        try:
            return [self.rgb(self.gdi.GetPixel(dc,x,y)) for x,y in coords]
        finally:
            self.win.ReleaseDC(dc_owner,dc)

    def capture(self, dc_owner, w, h, left, top, *, layered):
        # Paired bulk blits allow comparable reads of one animation period.
        # No GDI pixel-by-pixel fallback unless a bulk method is unavailable.
        screen=self.win.GetDC(dc_owner)
        if not screen:
            return None
        mem=dib=old=None
        try:
            mem=self.gdi.CreateCompatibleDC(screen)
            address=ctypes.c_void_p()
            info=BitmapInfo()
            info.head.size=ctypes.sizeof(BitmapInfoHeader)
            info.head.width=w
            info.head.height=-h
            info.head.planes=1
            info.head.bits=32
            dib=self.gdi.CreateDIBSection(screen,ctypes.byref(info),0,ctypes.byref(address),None,0)
            if not mem or not dib or not address.value:
                return None
            old=self.gdi.SelectObject(mem,dib)
            if not old or old==ctypes.c_void_p(-1).value:
                return None
            flags=0x40CC0020 if layered else 0x00CC0020
            if not self.gdi.BitBlt(mem,0,0,w,h,screen,left,top,flags):
                return None
            return ctypes.string_at(address,w*h*4)
        finally:
            if old and old!=ctypes.c_void_p(-1).value:
                self.gdi.SelectObject(mem,old)
            if dib:
                self.gdi.DeleteObject(dib)
            if mem:
                self.gdi.DeleteDC(mem)
            self.win.ReleaseDC(dc_owner,screen)

    @staticmethod
    def dib_pixel(raw,w,x,y):
        p=4*(y*w+x)
        return raw[p+2],raw[p+1],raw[p]

    def stash_preview(self, key, hwnd, pid):
        captured=self._last_capture
        if (not captured or captured["hwnd"]!=hwnd or captured["pid"]!=pid or
            self.win.GetForegroundWindow()!=hwnd or self.owner(hwnd)!=pid):
            return False
        w,h,x0,y0=(captured[k] for k in ("w","h","x0","y0"))
        raw=captured["raw"]
        picture=[]
        for iy in range(48):
            row=bytearray()
            for ix in range(64):
                x,y=(2*ix+1)*w//128,(2*iy+1)*h//96
                color=(0,0,0)
                if self.owner(self.win.WindowFromPoint(wintypes.POINT(x0+x,y0+y)))==pid:
                    color=self.dib_pixel(raw,w,x,y)
                row.extend((v//16)*16 for v in color)
            picture.append(bytes(row))
        if self.win.GetForegroundWindow()!=hwnd or self.owner(hwnd)!=pid:
            return False
        self.preview_candidates[key]={"png":small_png(picture),
                                      "class":captured["scene"],"method":captured["source"]}
        return True

    def sample(self, hwnd, pid):
        self._last_capture={}
        rect=wintypes.RECT()
        if self.win.GetForegroundWindow()!=hwnd or self.owner(hwnd)!=pid:
            return {"status":"owned SDL window not foreground"}
        if not self.win.GetClientRect(hwnd,ctypes.byref(rect)):
            return {"status":"client rectangle unavailable"}
        w,h=rect.right-rect.left,rect.bottom-rect.top
        if not (300<=w<=2048 and 200<=h<=1536 and abs(3*w-4*h)<=6):
            return {"status":"unexpected client ratio", "width":w,"height":h}
        origin=wintypes.POINT(0,0)
        if not self.win.ClientToScreen(hwnd,ctypes.byref(origin)):
            return {"status":"screen coordinates unavailable"}
        relative=[((2*x+1)*w//(2*ART_SIZE[0]),(2*y+1)*h//(2*ART_SIZE[1])) for x,y in self.points]
        global_=[(x+origin.x,y+origin.y) for x,y in relative]
        if not all(self.owner(self.win.WindowFromPoint(wintypes.POINT(x,y)))==pid for x,y in global_):
            return {"status":"owned client partly obscured", "width":w, "height":h}
        began=time.perf_counter_ns()
        dwm=self.dwm.DwmFlush()==0
        whole, times={},{}
        for name, dc_owner, x0, y0, layered in (
                ("owned_window_bitblt",hwnd,0,0,False),
                ("owned_desktop_bitblt",None,origin.x,origin.y,True)):
            before=time.perf_counter_ns()
            buf=self.capture(dc_owner,w,h,x0,y0,layered=layered)
            times[name]=round((time.perf_counter_ns()-before)/1_000_000,3)
            if buf:
                whole[name]=buf
        candidates={key:classify(dict(zip(self.points,
                                  (self.dib_pixel(buf,w,x,y) for x,y in relative))),self.oracle,self.menu_oracle,self.map_oracle)
                    for key,buf in whole.items()}
        for bulk, fallback, coords in (("owned_window_bitblt","window_client_dc",relative),
                                       ("owned_desktop_bitblt","desktop_dc_getpixel",global_)):
            if bulk not in whole:
                candidates[fallback]=classify(dict(zip(self.points,self.pixels(hwnd,coords,fallback.startswith("desktop")))),self.oracle,self.menu_oracle,self.map_oracle)
        if self.win.GetForegroundWindow()!=hwnd or self.owner(hwnd)!=pid:
            return {"status":"foreground changed during capture"}
        priority={"checkpoint_map":7,"load_menu":6,"title":5,"splash1":4,"splash2":4,"unrecognized":3,"blank":2,"unavailable":1}
        def ranking(name):
            row=candidates[name]
            state=row["modular_title"]
            return (priority[row["scene"]],state["prompt_seen"],
                    sum(state["assets"][k]["matched"] for k in ("logo1","logo2")))
        method=max(candidates,key=ranking)
        result=candidates[method]
        classified={row["scene"] for row in candidates.values() if row["scene"] in ("checkpoint_map","load_menu","title","splash1","splash2")}
        if whole:
            # Pick the source with most useful exact evidence, or if both are
            # unknown use the owned client surface by deterministic insertion.
            full=max(whole,key=ranking)
            self._last_capture={"raw":whole[full],"hwnd":hwnd,"pid":pid,"w":w,"h":h,"x0":origin.x,"y0":origin.y,
                                "scene":candidates[full]["scene"],"source":full}
        return {"status":"samples available","method":method,"width":w,"height":h,"dwm_flush":dwm,
                "capture_ms":times,"total_capture_ms":round((time.perf_counter_ns()-began)/1_000_000,3),
                "captured_methods":candidates,"scene":result["scene"] if len(classified)<=1 else "capture_disagreement",
                "legacy_title":result["title"],"modular_title":result["modular_title"],"load_menu":result["load_menu"],"checkpoint_map":result["checkpoint_map"],
                "matches":sum(result["modular_title"]["assets"][k]["matched"] for k in ("logo1","logo2")),
                "match":result["scene"]=="title" and len(classified)==1}
