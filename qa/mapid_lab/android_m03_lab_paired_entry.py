"""Disposable-only proof of first Lab entry; no save or movement."""
from hashlib import sha256
from pathlib import Path
from time import sleep

from qa.mapid_lab.android_m03_fixture_visual import FLOOR, RED, TREE, FixtureVisual
from qa.mapid_lab.android_m03_guarded_lab_start import (
    LabSpawnReceipt, StageRefused, _Guest, _assets, _gate, _install_root,
    _need, _ocr,
)
from qa.mapid_lab.android_m03_lab_source_order import expected_archive
from qa.mapid_lab.android_m03_lab_world_diag import candidates_for_world, log_world
from qa.mapid_lab.android_m03_lab_viewport import geometry
from qa.mapid_lab.android_m03_menu_delta import KNOWN_NORMAL_MENU, paired_menu_delta
from qa.mapid_lab.android_m03_selection_visual import ATLAS, BG, LiteralPreviewGlyphs, SelectionVisual


def verify_entry(adb, termux_root, install_receipt_line, normal_menu_png, title_assets):
    import os
    _gate(os.environ, adb)
    nonce = _install_root(termux_root, install_receipt_line)
    _need(type(normal_menu_png) is bytes and 1 <= len(normal_menu_png) <= 1500000 and
          sha256(normal_menu_png).hexdigest() == KNOWN_NORMAL_MENU, "unrecognized normal menu baseline")
    expected_assets = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) / "m03-termux-title-assets"
    _need(Path(title_assets) == expected_assets and expected_assets.resolve(strict=True) == expected_assets,
          "unexpected menu evidence assets")
    candidates=geometry(normal_menu_png, expected_assets, preselection_only=True)
    _need(bool(candidates), "normal menu independent art witnesses refused")
    menu = SelectionVisual(*_assets("m03-termux-title-assets", [(BG[0], 20000), (ATLAS[0], 20000)]))
    font, *world = _assets("m03-lab-input-assets", [("Fonts/power green.ttf", 30000)] +
                          [(p[0], p[3]) for p in (TREE, RED, FLOOR)])
    literal = LiteralPreviewGlyphs(menu, font)
    lab = FixtureVisual(*world)
    guest = _Guest(adb, termux_root, nonce)
    guest.identify()
    wanted = expected_archive(termux_root, nonce)
    script = termux_root + "/Data/Scripts.rxdata"
    guest.sh("test", "-f", script)
    guest.sh("test", "!", "-L", script)
    _need(guest.sh("sha256sum", script).split()[0:1] == [wanted],
          "normal installed script archive not identical to authenticated menu source")
    _need(guest.frame() == normal_menu_png, "normal menu changed before Down")
    print(f"M03_LAB_SOURCE_AND_BASELINE_BOUND candidates={len(candidates)}", flush=True)
    guest.key(20)
    chosen = None
    choice_layouts = ()
    label_method = None
    for _ in range(6):
        sleep(1.0)
        frame = guest.frame()
        hits=paired_menu_delta(normal_menu_png, frame, candidates)
        if not hits:
            continue
        positive = [h for h in hits if literal.matches(h.selection)]
        if positive:
            label_method="pinned_literal_glyphs"
        else:
            positive = [h for h in hits if h.selection.confirms_label(_ocr(h.selection.label_crop_png))]
            if positive:
                label_method="strict_second_row_ocr"
            else:
                # Exact compiled code only, tested for a clean/no-save menu in preflight.
                # The external paired image independently proved the focus moved to row 2.
                positive=hits
                label_method="exact_installed_row_order_and_paired_rails"
        chosen = frame
        choice_layouts=tuple(dict.fromkeys(h.selection.viewport for h in (*positive,*hits)))
        break
    _need(chosen is not None and bool(choice_layouts), "complementary swap of four menu rails not witnessed")
    _need(guest.frame() == chosen, "selected menu changed before Enter")
    print(f"M03_LAB_SWAP_OK method={label_method} viewports={len(choice_layouts)}", flush=True)
    guest.key(66)

    # Same engine surface, but the absence of fixed panel art admits a few
    # neighboring viewport crops. No fallback unless the actual spawn is seen.
    base_probes = tuple(dict.fromkeys((*choice_layouts, (106,0,533,320), (0,0,640,320), *candidates[:6])))
    previous={}
    for sample in range(10):
        sleep(1.5)
        frame = guest.frame()
        probes=candidates_for_world(frame,base_probes)
        if sample in (0,3,8):
            log_world(frame,probes,lab,sample)
        confirmed=[]
        next_prev={}
        for view in probes:
            obs=lab.observe(frame,view)
            if obs is None or (obs.x,obs.y)!=(10,6) or not obs.east_visible or obs.west_visible or \
                    obs.layout not in ("first-layout","first-or-intermediate"):
                continue
            next_prev[view]=(obs,frame)
            if view in previous and obs == previous[view][0]:
                confirmed.append((view,obs,previous[view][1]))
        if confirmed:
            view,obs,old=confirmed[0]
            guest.pristine()
            return LabSpawnReceipt(sha256(normal_menu_png).hexdigest(),sha256(chosen).hexdigest(),
                                   sha256(old).hexdigest(),sha256(frame).hexdigest(),
                                   view,label_method,obs.layout,obs.x,obs.y)
        previous=next_prev
    raise StageRefused("no confirmed Lab spawn; no retry or movement")
