"""W07b2a: externally attest a rendered stock title, never accept window liveness alone."""
import ctypes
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
