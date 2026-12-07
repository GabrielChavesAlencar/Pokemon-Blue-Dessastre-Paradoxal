"""In-memory controls for the guarded Lab-start state machine; no adb."""
from types import SimpleNamespace
import unittest

from qa.mapid_lab.android_m03_guarded_lab_start import (
    INSTALL_PREFIX, RPG, WINDOW, WINDOW_LONG, StageRefused, _Guest, _in_runtime, _install_root, _observe,
)


VIEW = (106, 0, 533, 320)
ONE, TWO, LAB1, LAB2, UNKNOWN = b"one", b"two", b"lab1", b"lab2", b"unknown"


class Guest:
    def __init__(self, frames):
        self.frames = iter(frames)
        self.keys = []
        self.checked = 0

    def frame(self):
        return next(self.frames, UNKNOWN)

    def key(self, key):
        self.keys.append(key)

    def pristine(self):
        self.checked += 1


class Menu:
    def calibrate_first(self, first, *, witnessed_viewport):
        return VIEW if first == ONE else None

    def swapped(self, first, second, *, witnessed_viewport):
        if first != ONE or second != TWO or witnessed_viewport != VIEW:
            return None
        return SimpleNamespace(label_crop_png=b"narrow crop",
                               confirms_label=lambda text: text == "MapID Lab (Preview)")


class Label:
    def __init__(self, passes):
        self.passes = passes

    def matches(self, _):
        return self.passes


class Lab:
    def __init__(self, x=10, y=6, east=True, west=False, vary=False):
        self.x, self.y, self.east, self.west, self.vary = x, y, east, west, vary

    def observe(self, frame, viewport):
        if frame not in (LAB1, LAB2) or viewport != VIEW:
            return None
        return SimpleNamespace(x=self.x, y=self.y, east_visible=self.east, west_visible=self.west,
                               layout="first-or-intermediate", anchor=frame if self.vary else "stable")


def run(guest, *, initial=ONE, lab=None, glyph=True, ocr=""):
    return _observe(guest, Menu(), Label(glyph), lab or Lab(), initial, None,
                    sleep=lambda _: None, read_label=lambda _: ocr)


class GuardedLabTest(unittest.TestCase):
    def test_only_one_down_one_enter_when_every_gate_passes(self):
        for glyph, ocr, method in ((True, "", "pinned_literal_glyphs"),
                                   (False, "MapID Lab (Preview)", "strict_second_row_ocr")):
            guest = Guest([ONE, TWO, TWO, LAB1, LAB2])
            out = run(guest, glyph=glyph, ocr=ocr)
            self.assertEqual(guest.keys, [20, 66])
            self.assertEqual(guest.checked, 1)
            self.assertEqual((out.x, out.y, out.calibrated_viewport, out.label_method), (10, 6, VIEW, method))
            self.assertNotEqual(out.first_lab_sha256, out.second_lab_sha256)

    def test_withdraw_before_either_key_when_menu_changes(self):
        for frames, first, allowed in (([ONE], UNKNOWN, []), ([UNKNOWN], ONE, []),
                                       ([ONE, ONE, ONE], ONE, [20]), ([ONE, TWO, UNKNOWN], ONE, [20])):
            guest = Guest(frames)
            with self.assertRaises(StageRefused):
                run(guest, initial=first)
            self.assertEqual(guest.keys, allowed)

    def test_near_miss_ocr_and_unstable_spawn_never_get_extra_input(self):
        guest = Guest([ONE] + [TWO]*15)
        with self.assertRaises(StageRefused):
            run(guest, glyph=False, ocr="ManTD Lab (Preview)")
        self.assertEqual(guest.keys, [20])
        for lab in (Lab(x=9), Lab(y=5), Lab(east=False), Lab(west=True), Lab(vary=True)):
            guest = Guest([ONE, TWO, TWO] + [LAB1, LAB2]*6)
            with self.assertRaises(StageRefused):
                run(guest, lab=lab)
            self.assertEqual(guest.keys, [20, 66])

    def test_current_focus_requires_only_exact_runtime(self):
        top_line = "  topResumedActivity=ActivityRecord{3ab u0 " + WINDOW + " t11}\n"
        focus_line = "  mCurrentFocus=Window{062aec u0 " + WINDOW + "}\n"
        self.assertTrue(_in_runtime(top_line, focus_line))
        self.assertTrue(_in_runtime(top_line, focus_line.replace(WINDOW, WINDOW_LONG)))
        for a, b in ((top_line.replace(".MainActivity", ".PermissionActivity"), focus_line),
                     (top_line, focus_line.replace(RPG, "com.android.permissioncontroller")),
                     (top_line, focus_line + focus_line),
                     (top_line + top_line.replace(RPG, "com.android.permissioncontroller"), focus_line),
                     (top_line, "mCurrentFocus=null"), ("", focus_line)):
            self.assertFalse(_in_runtime(a, b))

    def test_exact_install_acknowledgment_root_and_real_guest_key_allowlist(self):
        name = "BlueMapID-Android-Preview-" + "a"*24
        root = "/storage/emulated/0/Download/" + name
        self.assertEqual(_install_root(root, INSTALL_PREFIX + name), "a"*24)
        for path, msg in ((root+"/", INSTALL_PREFIX+name), (root, INSTALL_PREFIX+name+"\n"),
                          (root, INSTALL_PREFIX+name.replace("a","b")), (root, name)):
            with self.assertRaises(StageRefused):
                _install_root(path, msg)

        class PureGuest(_Guest):
            def pristine(self):
                pass

            def focus(self):
                pass

            def sh(self, *cmd):
                observed.append(cmd)

        observed = []
        guest = PureGuest(None, root, "a"*24)
        for key in (66, 19, 20, 20, 21, 66, 66, 20, 22):
            if (not guest.attempted_keys and key == 20) or (guest.attempted_keys == [20] and key == 66):
                guest.key(key)
            else:
                with self.assertRaises(StageRefused):
                    guest.key(key)
        self.assertEqual(observed, [("input","keyboard","keyevent","--duration","180","20"),
                                    ("input","keyboard","keyevent","--duration","180","66")])


if __name__ == "__main__":
    unittest.main()
