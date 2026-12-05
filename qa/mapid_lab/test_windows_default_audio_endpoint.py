"""Mocked Windows COM controls; Linux never opens or changes an audio device."""
import ctypes as C
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from qa.mapid_lab import windows_default_audio_endpoint as endpoint


class Call:
    def __init__(self, callback):
        self.callback = callback

    def __call__(self, *args):
        return self.callback(*args)


class EndpointTests(unittest.TestCase):
    def mock_query(self, *, init=0, create=0, endpoint_status=0, device=True):
        calls = []

        def create_enumerator(cls, aggregate, context, iid, out):
            calls.append(("create", context))
            if create == 0:
                C.cast(out, C.POINTER(C.c_void_p))[0] = 1
            return create

        def invoke_method(obj, index, ret, *arg_types):
            if index == 2:
                return lambda this: calls.append(("release", this.value))
            self.assertEqual((obj.value, index, ret), (1, 4, endpoint.HRESULT))

            def query(this, flow, role, out):
                calls.append(("query", flow, role))
                if device:
                    C.cast(out, C.POINTER(C.c_void_p))[0] = 2
                return endpoint_status

            return query

        ole = SimpleNamespace(
            CoInitializeEx=Call(lambda *_: init),
            CoCreateInstance=Call(create_enumerator),
            CoUninitialize=Call(lambda: calls.append(("uninitialize",))),
        )
        with patch.object(endpoint, "os", SimpleNamespace(name="nt")), \
             patch.object(endpoint.C, "WinDLL", return_value=ole, create=True), \
             patch.object(endpoint, "_method", side_effect=invoke_method):
            result = endpoint.query_default_render_endpoint()
        return result, calls

    def test_matching_default_render_role_and_balanced_release(self):
        result, calls = self.mock_query()
        self.assertEqual(result, {"state": "present", "hresult": "0x00000000",
                                  "stage": "GetDefaultAudioEndpoint"})
        self.assertEqual(calls, [("create", 1), ("query", 0, 1), ("release", 2),
                                 ("release", 1), ("uninitialize",)])

    def test_no_default_endpoint_is_unavailable_not_a_pass(self):
        result, calls = self.mock_query(endpoint_status=endpoint.E_NOTFOUND, device=False)
        self.assertEqual((result["state"], result["hresult"]), ("no_default_endpoint", "0x80070490"))
        self.assertIn(("release", 1), calls)
        self.assertNotIn(("release", 2), calls)

    def test_unknown_hresult_is_not_inferred_as_missing_hardware(self):
        result, calls = self.mock_query(endpoint_status=0x80004005, device=False)
        self.assertEqual((result["state"], result["hresult"]), ("endpoint_query_failed", "0x80004005"))
        self.assertIn(("uninitialize",), calls)

    def test_existing_different_apartment_is_not_uninitialized(self):
        result, calls = self.mock_query(init=endpoint.RPC_E_CHANGED_MODE)
        self.assertEqual(result["state"], "present")
        self.assertNotIn(("uninitialize",), calls)

    def test_failure_to_create_does_not_query_or_release_a_null_pointer(self):
        result, calls = self.mock_query(create=0x80040154)
        self.assertEqual((result["state"], result["stage"]), ("endpoint_query_failed", "CoCreateInstance"))
        self.assertEqual(calls, [("create", 1), ("uninitialize",)])


if __name__ == "__main__":
    unittest.main()
