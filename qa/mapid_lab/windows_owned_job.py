"""Explicit Windows ownership for one launcher and its own descendants."""
import ctypes
import hashlib
from ctypes import wintypes
import os
import re
import subprocess
import time


def require(ok):
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())


class Limits(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
        ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
        ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD),
    ]


class IoCounters(ctypes.Structure):
    _fields_ = [(name, ctypes.c_ulonglong) for name in (
        "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
        "ReadTransferCount", "WriteTransferCount", "OtherTransferCount",
    )]


class ExtendedLimits(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", Limits), ("IoInfo", IoCounters),
        ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


class PidList(ctypes.Structure):
    _fields_ = [("assigned", wintypes.DWORD), ("count", wintypes.DWORD), ("pids", ctypes.c_size_t*16)]


def sanitized(text):
    """Allow small app captions, not tokens, paths, or arbitrary dialog text."""
    token = text.strip().lower()
    if token == "blue mapid lab":
        return "Blue MapID Lab"
    if token in ("error", "warning", "fatal error", "script error", "rgss player", "mkxp-z"):
        return token
    for cue in ("script", "exception", "syntaxerror", "runtimeerror", "error"):
        if cue in token:
            return "other caption containing " + cue
    return "other titled window" if token else "untitled window"


DIALOG_CUES = (
    "failed to load", "unable to", "script syntax", "cannot load", "no such file", "missing",
    "exception", "syntaxerror", "runtimeerror", "nameerror", "typeerror", "loaderror", "mkxperror",
    "renderer", "opengl", "directx", "compiler", "invalid", "different app identity", "path differs",
    "pluginerror", "script error", "script", "occurred", "stack overflow", "assertion",
    "access violation", "shader", "framebuffer", "freeze", "transition", "rounding",
    "debug", "ruby", "rgss", "sdl", "gallium", "mesa", "llvmpipe", "font", "sound",
    "gpu", "graphics", "texture", "bitmap", "surface", "audio", "openal", "ogg",
    "message", "code", "press", "continue", "warning", "window", "restart", "quit",
    "hanging", "hung", "not responding", "taking too long", "stuck", "responded",
    "taking longer", "failed", "could not", "cannot", "attempt", "bad", "not defined",
    "not found", "line", "would", "did not", "will now", "now stop", "force quit",
    "expected", "problem", "unsupported", "unable", "interrupt", "open", "load",
)
DIALOG_PATTERNS = {
    "mkxp-ruby-exception-format": re.compile(r"script '[^'\r\n]{1,120}' line [0-9]{1,5}: [a-z0-9_:]+ occurred\.", re.I),
    "rgss-stuck-notice": re.compile(r"the rgss script seems to be stuck", re.I),
    "rgss-script-hanging": re.compile(r"(?:script|rgss).{0,45}(?:hang(?:ing)?|hung|stuck|not responding|taking too long)", re.I|re.S),
    "rgss-stock-hangup": re.compile(r"the script is taking too long\. the game will restart\.", re.I),
    "script-reference-failure": re.compile(r"(?:script|scripts).{0,50}(?:not found|does not exist|failed to load|cannot be loaded)", re.I|re.S),
    "mkxp-missing-script-file": re.compile(r"no script file has been specified|unable to load scripts from", re.I),
    "ruby-initialization-failed": re.compile(r"an error occurred while initializing ruby", re.I),
}
READ_ERRORS = {0:"empty-or-unknown", 5:"access-denied", 1400:"window-gone", 1460:"timeout"}


def windows_for(pids):
    """Only ask about top-level windows belonging to the exact private job."""
    win = ctypes.WinDLL("User32", use_last_error=True)
    proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    win.EnumWindows.argtypes = (proc, wintypes.LPARAM)
    win.EnumWindows.restype = wintypes.BOOL
    win.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
    win.GetWindowThreadProcessId.restype = wintypes.DWORD
    win.GetWindowTextW.argtypes = (wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
    win.GetWindowTextW.restype = ctypes.c_int
    win.GetClassNameW.argtypes = (wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
    win.GetClassNameW.restype = ctypes.c_int
    win.IsWindowVisible.argtypes = (wintypes.HWND,)
    win.IsWindowVisible.restype = wintypes.BOOL
    win.EnumChildWindows.argtypes = (wintypes.HWND, proc, wintypes.LPARAM)
    win.EnumChildWindows.restype = wintypes.BOOL
    win.SendMessageTimeoutW.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
                                       wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t))
    win.SendMessageTimeoutW.restype = wintypes.LPARAM
    out = set()

    def dialog_details(parent):
        result, format_matches, observed, fingerprints = set(), set(), [], set()
        eligible = 0

        @proc
        def child(hwnd, _):
            nonlocal eligible
            if eligible >= 8:
                return False
            pid = wintypes.DWORD()
            win.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            klass = ctypes.create_unicode_buffer(80)
            win.GetClassNameW(hwnd, klass, len(klass))
            kind = klass.value.lower()
            if pid.value not in pids or kind not in ("static", "button", "edit"):
                return True
            eligible += 1
            local = ctypes.create_unicode_buffer(768)
            chars = ctypes.c_size_t()
            ctypes.set_last_error(0)
            ok = win.SendMessageTimeoutW(hwnd, 0x000D, len(local), ctypes.addressof(local), 0x0023,
                                         200, ctypes.byref(chars))  # WM_GETTEXT, block/abort on hang/error on exit
            if not ok:
                observed.append((kind, READ_ERRORS.get(ctypes.get_last_error(), "other-failure"), 0))
                return True
            value = local.value
            observed.append((kind, "text" if value else "empty-text", min(len(value),len(local)-1)))
            if kind != "button" and value:
                text = value.lower()
                fingerprints.add(hashlib.sha256(" ".join(text.split()).encode("utf-8", "replace")).hexdigest())
                result.update(word for word in DIALOG_CUES if word in text)
                format_matches.update(label for label,pattern in DIALOG_PATTERNS.items() if pattern.search(value))
            return True

        win.EnumChildWindows(parent, child, 0)
        return tuple(sorted(result)), tuple(sorted(format_matches)), tuple(sorted(observed)), tuple(sorted(fingerprints))

    @proc
    def callback(hwnd, _):
        pid = wintypes.DWORD()
        win.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids and win.IsWindowVisible(hwnd):
            title, klass = ctypes.create_unicode_buffer(256), ctypes.create_unicode_buffer(80)
            win.GetWindowTextW(hwnd, title, len(title))
            win.GetClassNameW(hwnd, klass, len(klass))
            category = "dialog" if klass.value == "#32770" else (
                "SDL game window" if klass.value.upper().startswith("SDL") else "other window")
            cues, formats, controls, fingerprints = dialog_details(hwnd) if category == "dialog" else ((),(),(),())
            out.add((pid.value, category, sanitized(title.value), cues, formats, controls, fingerprints))
        return True

    win.EnumWindows(callback, 0)
    return [{"pid": p, "type": k, "caption": c, "message_cues": list(words),
             "known_format": list(formats), "body_fingerprints": list(fingerprints),
             "control_reads": [{"class":cls,"result":status,"text_length":length}
                               for cls,status,length in controls]}
            for p,k,c,words,formats,controls,fingerprints in sorted(out)]


class OwnedWindowsJob:
    """Create the launcher suspended, attach it to a job, then resume it.

    Nothing is selected by filename, global PID or taskkill. Closing this sole
    non-inheritable job handle stops only the launcher's own tree.
    """

    CREATE_SUSPENDED = 0x00000004
    JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
    TERMINATED = 167

    def __init__(self):
        if os.name != "nt":
            raise OSError("Windows process job required")
        import _winapi
        self.api = _winapi
        self.win = ctypes.WinDLL("kernel32", use_last_error=True)
        self.job = self.process = None
        self.pid = 0
        h, d, ptr, b = wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.BOOL
        declarations = {
            "CreateJobObjectW": ((ptr, wintypes.LPCWSTR), h),
            "SetInformationJobObject": ((h, ctypes.c_int, ptr, d), b),
            "AssignProcessToJobObject": ((h, h), b),
            "QueryInformationJobObject": ((h, ctypes.c_int, ptr, d, ctypes.POINTER(d)), b),
            "TerminateJobObject": ((h, wintypes.UINT), b),
            "ResumeThread": ((h,), d),
        }
        for symbol, (args, result) in declarations.items():
            op = getattr(self.win, symbol)
            op.argtypes, op.restype = args, result

    def __enter__(self):
        self.job = self.win.CreateJobObjectW(None, None)
        require(self.job)
        try:
            limits = ExtendedLimits()
            limits.BasicLimitInformation.LimitFlags = self.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            require(self.win.SetInformationJobObject(self.job, 9, ctypes.byref(limits), ctypes.sizeof(limits)))
        except OSError:
            self.api.CloseHandle(self.job)
            self.job = None
            raise
        return self

    def start(self, exe, cwd, env, out, args):
        import msvcrt
        sa = subprocess.STARTUPINFO()
        sa.dwFlags |= subprocess.STARTF_USESTDHANDLES
        current = self.api.GetCurrentProcess()
        thread = None
        with open(os.devnull, "rb") as inp:
            handles = []
            try:
                for stream in (inp, out):
                    handle = self.api.DuplicateHandle(
                        current, msvcrt.get_osfhandle(stream.fileno()), current, 0, True,
                        self.api.DUPLICATE_SAME_ACCESS,
                    )
                    handles.append(handle)
                sa.hStdInput, sa.hStdOutput = handles
                sa.hStdError = sa.hStdOutput
                sa.lpAttributeList = {"handle_list": handles}
                self.process, thread, self.pid, _ = self.api.CreateProcess(
                    str(exe), subprocess.list2cmdline([str(exe), *args]), None, None, True,
                    self.CREATE_SUSPENDED, env, str(cwd), sa,
                )
                try:
                    require(self.win.AssignProcessToJobObject(self.job, self.process))
                    require(self.win.ResumeThread(thread) != 0xFFFFFFFF)
                except OSError:
                    self.api.TerminateProcess(self.process, self.TERMINATED)
                    self.api.WaitForSingleObject(self.process, 10_000)
                    raise
            finally:
                if thread is not None:
                    self.api.CloseHandle(thread)
                for handle in handles:
                    self.api.CloseHandle(handle)
        return self.pid

    def poll(self, millis=0):
        result = self.api.WaitForSingleObject(self.process, millis)
        if result == self.api.WAIT_TIMEOUT:
            return None
        if result != self.api.WAIT_OBJECT_0:
            raise OSError(f"unexpected launcher wait status: {result}")
        return self.api.GetExitCodeProcess(self.process)

    def pids(self):
        pids = PidList()
        require(self.win.QueryInformationJobObject(self.job, 3, ctypes.byref(pids), ctypes.sizeof(pids), None))
        return set(pids.pids[:pids.count])

    def stop(self):
        require(self.win.TerminateJobObject(self.job, self.TERMINATED))
        deadline = time.monotonic()+10
        while self.pids():
            if time.monotonic() >= deadline:
                raise RuntimeError("owned Windows process job did not drain")
            time.sleep(.025)

    def __exit__(self, typ, exc, tb):
        if self.job is not None:
            # The kernel kill-on-close policy covers every assigned process
            # even on unexpected verifier termination; no external cleanup.
            self.api.CloseHandle(self.job)
            self.job = None
        if self.process is not None:
            self.api.CloseHandle(self.process)
            self.process = None
