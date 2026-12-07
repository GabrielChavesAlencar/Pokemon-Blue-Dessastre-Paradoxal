"""Attach the Lab-start proof only to the live, patched disposable observer."""
import os
from pathlib import Path

ROOT = Path(__file__).parent
def change(name, replacements):
    path = ROOT / name
    content = path.read_bytes()
    for previous, after in replacements:
        a,b = previous.encode(), after.encode()
        if content.count(a) != 1 or b in content:
            raise RuntimeError(f"Unexpected exact Lab-start binding in {name}")
        content = content.replace(a,b,1)
    path.write_bytes(content)

def main():
    if not (os.getenv("GITHUB_ACTIONS") == "true" and
            os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
            os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-m03-source-bootstrap"):
        raise ValueError("disposable GitHub Actions only")
    change("android_m03_guest_observe_joiplay.py", [
        ("        menu_verified = False\n", "        menu_verified = False\n        accepted_menu = None\n"),
        ("            nonlocal menu_verified, title_confirm, title_viewport, confirm_iteration\n",
         "            nonlocal menu_verified, title_confirm, title_viewport, confirm_iteration, accepted_menu\n"),
        ("                                menu_verified = True\n",
         "                                menu_verified = True\n                                accepted_menu = frame\n"),
        ("                time.sleep(2)\n        observe()\n        if not frames and seen and seen[-1][1] == APP + \"/.activities.MainActivity\":","                if menu_verified and os.getenv(\"M03_ALLOW_DISPOSABLE_LAB_START\") == \"yes\":\n                    return\n                time.sleep(2)\n        observe()\n        if not frames and seen and seen[-1][1] == APP + \"/.activities.MainActivity\":\n"),
        ("        # Neither a resumed component nor a frame digest establishes gameplay/menu.\n",
         '''        if os.getenv("M03_ALLOW_DISPOSABLE_LAB_START") == "yes":
            need(termux_root is not None and menu_verified and accepted_menu is not None and not trace_token,
                 "cannot start Lab without normal Termux install and visible menu")
            from qa.mapid_lab.android_m03_lab_paired_entry import verify_entry
            receipt = verify_entry(adb, termux_root, os.environ["M03_LAB_INSTALL_RECEIPT"],
                                   accepted_menu, title_asset_root)
            need((receipt.x, receipt.y) == (10, 6), "unexpected Lab entrance position")
            print("M03_SAME_GUEST_LAB_START_OK " + json.dumps({
                "viewport": receipt.calibrated_viewport, "label_method": receipt.label_method,
                "x": receipt.x, "y": receipt.y, "layout": receipt.layout,
                "first_frame": receipt.first_lab_sha256, "second_frame": receipt.second_lab_sha256,
                "numeric_map_not_asserted": True, "save_not_tested": True, "release": False,
            }, sort_keys=True), flush=True)
        # Neither a resumed component nor a frame digest establishes gameplay/menu.
'''),
    ])
    sh_anchor = '          M03_HOST_TITLE_ASSETS="$assets" /usr/bin/python3 -B qa/mapid_lab/android_m03_guest_observe_joiplay.py "$adb" "$preview" | tee "$working/joiplay-only-receipt.log"\n'
    sh_before = '''          if [[ "${M03_ALLOW_DISPOSABLE_LAB_START:-}" == yes ]]; then
            M03_LAB_INSTALL_RECEIPT=$(grep -Fx "M03_TERMUX_INSTALL_TRACE M03_TERMUX_PREVIEW_SOURCE_INSTALLED ruby_required=false release=false root=${installed_root[0]}" "$working/termux-source-receipt.log")
            [[ "$M03_LAB_INSTALL_RECEIPT" != *$'\\n'* ]]
            export M03_LAB_INSTALL_RECEIPT
          fi
'''
    change("android_m03_termux_guest_bootstrap.sh", [(sh_anchor, sh_before + sh_anchor)])
    print("M03_LAB_START_ATTACH_READY test_only=true stock_archive_unchanged=true")

if __name__ == "__main__":
    main()
