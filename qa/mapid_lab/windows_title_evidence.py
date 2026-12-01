"""W07b2a: externally attest a rendered stock title, never accept window liveness alone."""
import ctypes
from ctypes import wintypes
from pathlib import Path


ART_SIZE = (512, 384)
LOGO_SHA256 = {
    "Graphics/MODTS/logo1.png": "d08d0578264b11e3b81eac505deeb376f8fae52967621d39f7f549b680d6854d",
    "Graphics/MODTS/logo2.png": "0987ec4dcc5a2266857ad65cb5141b9be4395942a30a835f4d24d8e57870e6e7",
}
# The pinned ModularTitle config centers its two sprites at (246, 50).
# logo1 sits above that point and logo2 below it. Use only opaque source
# pixels so the changing rainbow background cannot affect the measurement.
LAYERS = (
    (
        (75, 12, 63, 27, 27), (67, 24, 255, 159, 30), (137, 12, 63, 27, 27),
        (141, 24, 255, 159, 30), (202, 12, 63, 27, 27), (195, 23, 255, 160, 30),
        (265, 12, 63, 27, 27), (263, 24, 255, 159, 30), (319, 12, 63, 27, 27),
        (312, 24, 255, 159, 30), (373, 12, 63, 27, 27), (385, 24, 255, 159, 30),
    ),
    (
        (103, 64, 63, 27, 27), (113, 82, 255, 154, 30), (135, 64, 63, 27, 27),
        (131, 76, 255, 160, 30), (161, 64, 63, 27, 27), (156, 77, 255, 158, 30),
        (252, 64, 63, 27, 27), (251, 76, 255, 160, 30), (311, 64, 63, 27, 27),
        (356, 76, 255, 160, 30), (347, 64, 63, 27, 27), (382, 64, 63, 27, 27),
    ),
)
ANCHORS = tuple(anchor for layer in LAYERS for anchor in layer)
MIN_PER_LAYER = 11
TOLERANCE = 8


def score(frame):
    samples = iter(frame if len(frame) == len(ANCHORS) else ())
    counts = []
    for layer in LAYERS:
        matches = 0
        for _, _, *expected in layer:
            observed = next(samples, None)
            if observed is not None and max(abs(a-b) for a, b in zip(expected, observed)) <= TOLERANCE:
                matches += 1
        counts.append(matches)
    return {"anchors": len(ANCHORS), "matches": sum(counts), "layer_matches": counts,
            "sampled_colors": len({pixel for pixel in frame if pixel is not None}),
            "match": all(count >= MIN_PER_LAYER for count in counts)}


class ForegroundTitle:
    """Read sampled pixels only after confirming exact visible native HWND/process."""

    def __init__(self, executable):
        self.expected = executable.resolve(strict=True)
        self.win = ctypes.WinDLL("User32", use_last_error=True)
        self.gdi = ctypes.WinDLL("Gdi32", use_last_error=True)
        self.kernel = ctypes.WinDLL("Kernel32", use_last_error=True)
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
        }), (self.gdi, {"GetPixel": ((wintypes.HDC,ctypes.c_int,ctypes.c_int),d)}), (self.kernel, {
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

    def sample(self, hwnd, pid):
        rect=wintypes.RECT()
        if self.win.GetForegroundWindow()!=hwnd or self.owner(hwnd)!=pid:
            return {"status":"owned SDL window not foreground"}
        if not self.win.GetClientRect(hwnd,ctypes.byref(rect)):
            return {"status":"client rectangle unavailable"}
        w,h=rect.right-rect.left,rect.bottom-rect.top
        if not (300<=w<=4096 and 200<=h<=4096 and abs(3*w-4*h)<=6):
            return {"status":"unexpected client ratio", "width":w,"height":h}
        origin=wintypes.POINT(0,0)
        if not self.win.ClientToScreen(hwnd,ctypes.byref(origin)):
            return {"status":"screen coordinates unavailable"}
        relative=[((2*x+1)*w//(2*ART_SIZE[0]),(2*y+1)*h//(2*ART_SIZE[1])) for x,y,*_ in ANCHORS]
        global_=[(x+origin.x,y+origin.y) for x,y in relative]
        if not all(self.owner(self.win.WindowFromPoint(wintypes.POINT(x,y)))==pid for x,y in global_):
            return {"status":"owned client partly obscured", "width":w, "height":h}
        candidates={}
        for name, points in (("window client", relative),("visible owned client rectangle",global_)):
            candidates[name]=score(self.pixels(hwnd,points,name!="window client"))
        if self.win.GetForegroundWindow()!=hwnd or self.owner(hwnd)!=pid:
            return {"status":"foreground changed during capture"}
        method=max(candidates,key=lambda n:(candidates[n]["match"],candidates[n]["matches"]))
        return {"status":"samples available","method":method,"width":w,"height":h, **candidates[method]}
