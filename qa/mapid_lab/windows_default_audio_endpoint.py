"""Read only the exact Windows render-role lookup observed in OpenAL WASAPI."""
import ctypes as C
import os
from uuid import UUID

S_OK = 0x00000000
S_FALSE = 0x00000001
E_NOTFOUND = 0x80070490
RPC_E_CHANGED_MODE = 0x80010106
HRESULT = C.c_int32

# IMMDeviceEnumerator::GetDefaultAudioEndpoint(eRender, eMultimedia).
# No endpoint name, ID, property store, service changes, or endpoint activation.
class GUID(C.Structure):
    _fields_ = (("data1", C.c_uint32), ("data2", C.c_uint16),
                ("data3", C.c_uint16), ("data4", C.c_ubyte * 8))


def _guid(s):
    return GUID.from_buffer_copy(UUID(s).bytes_le)


def _method(obj, slot, result, *args):
    table = C.cast(obj, C.POINTER(C.POINTER(C.c_void_p))).contents
    return C.WINFUNCTYPE(result, C.c_void_p, *args)(table[slot])


def status_label(result, device_found):
    code = result & 0xffffffff
    if code == S_OK and device_found:
        return "present"
    if code == E_NOTFOUND and not device_found:
        return "no_default_endpoint"
    return "endpoint_query_failed"


def query_default_render_endpoint():
    if os.name != "nt":
        raise RuntimeError("Windows MMDevice preflight is not available on this host")
    ole = C.WinDLL("ole32")
    ole.CoInitializeEx.argtypes = (C.c_void_p, C.c_uint32)
    ole.CoInitializeEx.restype = HRESULT
    ole.CoUninitialize.argtypes = ()
    ole.CoUninitialize.restype = None
    ole.CoCreateInstance.argtypes = (C.POINTER(GUID), C.c_void_p, C.c_uint32,
                                     C.POINTER(GUID), C.POINTER(C.c_void_p))
    ole.CoCreateInstance.restype = HRESULT
    init = ole.CoInitializeEx(None, 0) & 0xffffffff  # COINIT_MULTITHREADED
    if init not in (S_OK, S_FALSE, RPC_E_CHANGED_MODE):
        return {"state": "endpoint_query_failed", "stage": "CoInitializeEx", "hresult": f"0x{init:08x}"}
    enumerator, endpoint = C.c_void_p(), C.c_void_p()
    try:
        cls = _guid("BCDE0395-E52F-467C-8E3D-C4579291692E")
        iid = _guid("A95664D2-9614-4F35-A746-DE8DB63617E6")
        status = ole.CoCreateInstance(C.byref(cls), None, 1, C.byref(iid),
                                      C.byref(enumerator)) & 0xffffffff  # CLSCTX_INPROC_SERVER
        if status != S_OK or not enumerator.value:
            return {"state": "endpoint_query_failed", "stage": "CoCreateInstance",
                    "hresult": f"0x{status:08x}"}
        f = _method(enumerator, 4, HRESULT, C.c_int, C.c_int, C.POINTER(C.c_void_p))
        status = f(enumerator, 0, 1, C.byref(endpoint)) & 0xffffffff  # eRender, eMultimedia
        return {"state": status_label(status, bool(endpoint.value)),
                "stage": "GetDefaultAudioEndpoint", "hresult": f"0x{status:08x}"}
    finally:
        if endpoint.value:
            _method(endpoint, 2, C.c_uint32)(endpoint)
        if enumerator.value:
            _method(enumerator, 2, C.c_uint32)(enumerator)
        if init in (S_OK, S_FALSE):
            ole.CoUninitialize()
