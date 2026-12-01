"""Read-only stock load-menu oracle and a single hosted, exact-owned physical confirmation."""
import ctypes
from ctypes import wintypes
import hashlib
import os
import time

from crash_recovery import file_bytes, is_dir
from native_modular_title import blob_sha, rgba_rows
from windows_boot import need


MARKER = "MAPID_W07B2B_WINDOWS_NATIVE_LOAD_MENU_RENDERED_OK"
PLUGIN = "Plugins/Auto Multi Save/Auto Multi Save.rb"
PLUGIN_SHA = "a4ef19231e504157ce39ab3161a416bcb840d719"
ART = {
    "Graphics/UI/Load/bg.png": ((512, 384), "effad6ba612c45b86cdc37c5c99607ef4c448f01",
                                "11782ad6ed4fadb9700ba9bbb1a6264e987f852ca49155029bc20bfec3e2ea6f"),
    "Graphics/UI/Load/panels.png": ((408, 536), "3f4266e0b6e141bec970955a3c776f4efd66f590",
                                    "2543100cbe4c8a985648277fc66081bef02e74711719bc608dd56b503d363208"),
}


class EmptyMenuOracle:
    """Pinned UI_Load: painted New Game and two other 46px rows at 32/80/128."""
    def __init__(self, assets, *, continue_mode=False):
        try:
            bg, panels = (rgba_rows(assets[path], dims) for path, (dims, _, _) in ART.items())
        except KeyError as error:
            raise ValueError("missing native load menu art") from error

        def pixel(rows, x, y):
            return rows[y][4*x:4*x+4]

        groups = {}
        # Exact wallpaper and both sides of the frame; no menu text/menus
        # outside these bounded regions need to be captured.
        bg_coords = [(x, y) for y in range(4,384,16) for x in (12,28,468,484,500)]
        bg_coords += [(x,y) for y in ((26,254,303,351) if continue_mode else (26,79,127,175))
                      for x in (52,92,156,220,284,348,412,452)]
        groups["background_and_gaps"] = [((x,y),tuple(pixel(bg,x,y)[:3])) for x,y in bg_coords]
        regular=(("plain_new_game",256,444),("plain_options",304,444)) if continue_mode else (
                 ("selected_new_game",32,490),("plain_options",80,444),("plain_third_row",128,444))
        if continue_mode:
            for label, ys in (("continue_top_edge",(1,2,4,6,9,10,11)),
                              ("continue_bottom_edge",(209,211,213,215,217,219,220))):
                groups[label]=[((48+dx,32+dy),tuple(source[:3])) for dy in ys
                               for dx in range(4,408,4)
                               if (source:=pixel(panels,dx,222+dy))[3]==255]
        for label,y0,py0 in regular:
            anchors = []
            for dy in (1,2,4,6,11,16,23,30,36,40,42,44):
                for dx in (3,7,13,18,25,47,78,106,151,192,247,308,347,365,377,389,398,404):
                    # Ignore native string glyphs across the panel middle.
                    if 25<dx<347 and 6<dy<39:
                        continue
                    source = pixel(panels,dx,py0+dy)
                    if source[3] == 255:
                        anchors.append(((48+dx,y0+dy),tuple(source[:3])))
            groups[label] = anchors
        need(all(len(rows)>=22 and len({rgb for _,rgb in rows})>=2 for rows in groups.values()),
             "insufficient independent anchors in pinned menu art")
        self.groups = groups
        self.points = tuple(dict.fromkeys(xy for rows in groups.values() for xy,_ in rows))

    @classmethod
    def from_runtime(cls,runtime,*,continue_mode=False):
        raw = {path:file_bytes(runtime/path) for path in ART}
        need(all(blob_sha(raw[path])==blob and hashlib.sha256(raw[path]).hexdigest()==sha
                 for path,(_,blob,sha) in ART.items()), "native load menu art changed")
        source = file_bytes(runtime/PLUGIN)
        need(PLUGIN_SHA in {blob_sha(source),blob_sha(source.replace(b"\r\n",b"\n"))},
             "native load menu implementation changed")
        return cls(raw,continue_mode=continue_mode)

    def score(self,frame):
        groups = {}
        for name, references in self.groups.items():
            seen = [(xy,rgb) for xy,rgb in references if frame.get(xy) is not None
                    and max(abs(a-b) for a,b in zip(frame[xy],rgb))<=5]
            rows = len({xy[1] for xy,_ in seen})
            colors = len({rgb for _,rgb in seen})
            groups[name] = {"anchors":len(references),"matched":len(seen),"rows":rows,"colors":colors,
                            "match":len(seen)>=len(references)-3 and rows>=5 and colors>=2}
        return {"groups":groups, "match":all(g["match"] for g in groups.values())}


class KeyboardRecord(ctypes.Structure):
    _fields_ = [("vk",wintypes.WORD),("scan",wintypes.WORD),("flags",wintypes.DWORD),
                ("time",wintypes.DWORD),("extra",ctypes.c_size_t)]


class MouseRecord(ctypes.Structure):
    _fields_ = [("dx",wintypes.LONG),("dy",wintypes.LONG),("mouse_data",wintypes.DWORD),
                ("flags",wintypes.DWORD),("time",wintypes.DWORD),("extra",ctypes.c_size_t)]


class InputRecord(ctypes.Union):
    _fields_ = [("keyboard",KeyboardRecord),("mouse",MouseRecord)]


class InputPacket(ctypes.Structure):
    _fields_ = [("kind",wintypes.DWORD),("record",InputRecord)]


def press_space(reader,job,launcher,hwnd,pid,save,*,slot_sha=None):
    """One physical Space at the exact foreground disposable native engine."""
    from verify_windows_launcher import OWNER, OWNER_BYTES
    from windows_owned_job import windows_for

    def owns_target():
        pids=job.pids()
        return (pid in pids and launcher in pids and
                reader.window(pids,launcher)==(hwnd,pid) and
                reader.win.GetForegroundWindow()==hwnd and reader.owner(hwnd)==pid and
                not any(w["type"]=="dialog" for w in windows_for(pids)))

    if slot_sha:
        from windows_continue_state import check_slot
        check_slot(save,slot_sha)
    else:
        need(is_dir(save) and file_bytes(save/OWNER)==OWNER_BYTES and
             not any(p.suffix.lower()==".rxdata" for p in save.iterdir()),
             "not an empty owned Lab save namespace")
    need(not any(os.path.lexists(root/f"keybindings.mkxp{major}")
                 for root in (save,reader.expected.parent) for major in (1,2,3)),
         "custom native bindings present; refusing to assume Space")

    win = reader.win
    win.SendInput.argtypes = (wintypes.UINT,ctypes.POINTER(InputPacket),ctypes.c_int)
    win.SendInput.restype = wintypes.UINT
    win.GetAsyncKeyState.argtypes = (ctypes.c_int,)
    win.GetAsyncKeyState.restype = wintypes.SHORT
    need(ctypes.sizeof(InputPacket)==40, "unexpected native Windows INPUT layout")
    vk_space,physical_scan,key_scancode,key_up=0x20,0x39,8,2
    need(owns_target() and not any(win.GetAsyncKeyState(k)&0x8000
                                   for k in (vk_space,0x10,0x11,0x12,0x5B,0x5C)),
         "foreground or modifier state changed before physical Space")

    def send(flags):
        record=InputPacket(1,InputRecord(keyboard=KeyboardRecord(0,physical_scan,key_scancode|flags,0,0)))
        return win.SendInput(1,ctypes.byref(record),ctypes.sizeof(record))==1

    # MKXP maps SDL_SCANCODE_SPACE to Input::C regardless of RGSS version.
    # Use physical scancode transport and require the OS to observe the
    # key down during the hold; SendInput success alone is not delivery.
    need(owns_target() and send(0), "physical Space down refused")
    held_on_target=True
    down_seen=False
    try:
        hold_until=time.monotonic()+.320
        while time.monotonic()<hold_until:
            held_on_target=owns_target()
            if not held_on_target:
                break
            down_seen |= bool(win.GetAsyncKeyState(vk_space)&0x8000)
            time.sleep(.015)
    finally:
        # Neutralize the single key even on focus loss, but never refocus
        # a window, press another key, or count a changed focus as proof.
        released=send(key_up)
    release_until=time.monotonic()+.120
    while (released and owns_target() and win.GetAsyncKeyState(vk_space)&0x8000 and
           time.monotonic()<release_until):
        time.sleep(.01)
    need(released and held_on_target and down_seen and owns_target() and
         not win.GetAsyncKeyState(vk_space)&0x8000,
         "physical Space was not observed held and released on the same foreground Lab child")
    return {"key":"Space","scancode":physical_scan,"count":1,"owned_native_pid":pid,
            "hold_target_ms":320,"os_key_down_observed":True,"down_and_up_accepted":True,
            "os_key_released_observed":True,"foreground_unchanged":True}
