"""Inspect the signed JoiPlay launcher in the disposable preview guest.

Launch only the exported normal launcher. Do not click through storage, network, account, permission or installation dialogs.
Only the designated disposable guest may confirm the already observed terms if explicitly authorized. The exported
report contains only scoped UI control labels; never APKs or game files.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

APP = "cyou.joiplay.joiplay"
RPG = "cyou.joiplay.runtime.rpgmaker"
REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH = "refs/heads/qa/mapid-m03-source-bootstrap"
SERIAL = "emulator-5556"
ANDROID_UI = {"com.google.android.documentsui", "com.android.documentsui", "com.android.permissioncontroller", "com.android.systemui", "com.android.documentsui",
              "com.google.android.permissioncontroller", "com.google.android.documentsui",
              "com.android.settings", "com.google.android.settings", "android"}

def need(ok, message):
    if not ok:
        raise ValueError(message)

def inspect(adb):
    def cmd(*args, timeout=20):
        return subprocess.check_output([str(adb), "-s", SERIAL, *args], timeout=timeout,
                                       stderr=subprocess.STDOUT).decode("utf-8", "replace").strip()
    need(cmd("shell", "getprop", "ro.kernel.qemu") == "1" and
         cmd("shell", "getprop", "sys.boot_completed") == "1", "not the verified disposable guest")
    installed = cmd("shell", "pm", "list", "packages", "-3").splitlines()
    need(sorted(installed) == sorted(["package:"+APP, "package:"+RPG]), "guest app scope changed")
    found = cmd("shell", "cmd", "package", "resolve-activity", "--brief", "-a", "android.intent.action.MAIN",
                "-c", "android.intent.category.LAUNCHER", APP).splitlines()
    expected = re.compile(re.escape(APP) + r"/[.$A-Za-z0-9_]+")
    matches = [line.strip() for line in found if expected.fullmatch(line.strip())]
    need(len(matches) == 1, "official launcher component unresolved")
    component = matches[0]
    result = cmd("shell", "am", "start", "-W", "-a", "android.intent.action.MAIN",
                 "-c", "android.intent.category.LAUNCHER", "-n", component, timeout=25)
    need(re.search(r"(?m)^Status: ok\b", result) is not None, "JoiPlay launcher did not start normally")
    path = "/data/local/tmp/mapid-m03-joiplay-first.xml"
    cmd("shell", "test", "!", "-e", path)

    def snapshot(packages=None):
        packages = packages if packages is not None else ({APP} | ANDROID_UI)
        for _ in range(4):
            time.sleep(2)
            try:
                cmd("shell", "uiautomator", "dump", path, timeout=18)
                raw = cmd("shell", "cat", path, timeout=6)
                need(len(raw) < 300_000 and raw.startswith("<?xml") and "<!DOCTYPE" not in raw,
                     "unsupported UI dump")
                ui = ET.fromstring(raw)
                nodes = [n.attrib for n in ui.iter("node") if n.attrib.get("package") in packages]
                top = cmd("shell", "dumpsys", "activity", "activities")
                foreground = next((line.strip() for line in top.splitlines()
                                   if ("mResumedActivity" in line or "topResumedActivity" in line)
                                   and any(p + "/" in line for p in packages)), None)
                if nodes and foreground:
                    return nodes, foreground
            except (subprocess.SubprocessError, ET.ParseError):
                pass
        raise ValueError("JoiPlay launch returned without an inspectable screen")

    def tap(node):
        coords = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", node.get("bounds", ""))
        need(coords is not None, "no visible bounds for the allowed control")
        l, t, r, b = map(int, coords.groups())
        need(0 <= l < r <= 3000 and 0 <= t < b <= 3000, "tap coordinate outside verified window")
        cmd("shell", "input", "tap", str((l+r)//2), str((t+b)//2))

    nodes, foreground = snapshot()
    remarks = []
    fullscreen_title = [a for a in nodes if a.get("package") == "android" and
                        a.get("resource-id") == "android:id/immersive_cling_title" and
                        a.get("text") == "Viewing full screen"]
    fullscreen_button = [a for a in nodes if a.get("package") == "android" and
                         a.get("resource-id") == "android:id/ok" and a.get("text") == "Got it" and
                         a.get("clickable") == "true" and a.get("enabled") == "true"]
    if len(fullscreen_title) == len(fullscreen_button) == 1 and APP + "/.activities.IntroActivity" in foreground:
        tap(fullscreen_button[0])
        remarks.append("dismissed Android full-screen tutorial")
        nodes, foreground = snapshot()
    intro_slides = ("Welcome to JoiPlay", "Easy-to-use", "High Compatibility", "Built-in Cheats")
    def text_of(a):
        return (a.get("text") or a.get("content-desc") or "").strip()
    for expected_title in intro_slides:
        titles = [a for a in nodes if a.get("package") == APP and a.get("resource-id") == APP + ":id/title"]
        skip_safe = all(a.get("package") == APP or not text_of(a) for a in nodes)
        onboarding_next = [a for a in nodes if a.get("package") == APP and
                           a.get("resource-id") == APP + ":id/next" and text_of(a) == "NEXT" and
                           a.get("enabled") != "false"]
        intro_resumed = APP + "/.activities.IntroActivity" in foreground
        if not (len(titles) == len(onboarding_next) == 1 and text_of(titles[0]) == expected_title and
                intro_resumed and skip_safe):
            break
        tap(onboarding_next[0])
        remarks.append("advanced the observed informational slide: " + expected_title)
        nodes, foreground = snapshot()
    if os.getenv("M03_ALLOW_JOIPLAY_TERMS_ON_DISPOSABLE_GUEST") == "yes":
        def select(resource):
            return [a for a in nodes if a.get("package") == APP and
                    a.get("resource-id") == APP + ":id/" + resource]
        title, label, checks = select("tosTitleText"), select("tosCheckBoxText"), select("tosCheckBox")
        if (len(title) == len(label) == len(checks) == 1 and text_of(title[0]) == "Terms & Conditions"
                and text_of(label[0]) == "I accept Terms & Conditions."
                and APP + "/.activities.IntroActivity" in foreground):
            check = checks[0]
            need(check.get("clickable") == "true" and check.get("enabled") == "true" and
                 check.get("checkable") == "true" and check.get("checked") == "false",
                 "the observed JoiPlay terms checkbox is not fresh and enabled")
            tap(check)
            nodes, foreground = snapshot()
            title, label, checks = select("tosTitleText"), select("tosCheckBoxText"), select("tosCheckBox")
            next_button = select("next")
            need(len(title) == len(label) == len(checks) == len(next_button) == 1 and
                 text_of(title[0]) == "Terms & Conditions" and
                 text_of(label[0]) == "I accept Terms & Conditions." and checks[0].get("checked") == "true" and
                 text_of(next_button[0]) == "NEXT" and next_button[0].get("enabled") == "true" and
                 APP + "/.activities.IntroActivity" in foreground, "terms checkbox result was not verified")
            tap(next_button[0])
            remarks.append("accepted JoiPlay terms in the disposable guest only")
            print("M03_JOIPLAY_GUEST_TERMS_ACCEPTED scope=disposable account_used=false", flush=True)
            nodes, foreground = snapshot()
    if os.getenv("M03_ALLOW_JOIPLAY_PRIVACY_ON_DISPOSABLE_GUEST") == "yes":
        def privacy_control(resource):
            return [a for a in nodes if a.get("package") == APP and
                    a.get("resource-id") == APP + ":id/" + resource]
        title, label, checks = (privacy_control(name) for name in ("tosTitleText", "tosCheckBoxText", "tosCheckBox"))
        if (len(title) == len(label) == len(checks) == 1 and text_of(title[0]) == "Privacy Policy"
                and text_of(label[0]) == "I accept Privacy Policy."
                and APP + "/.activities.IntroActivity" in foreground):
            check = checks[0]
            need(check.get("clickable") == "true" and check.get("enabled") == "true" and
                 check.get("checkable") == "true" and check.get("checked") == "false",
                 "the observed JoiPlay privacy checkbox is not fresh and enabled")
            tap(check)
            nodes, foreground = snapshot()
            title, label, checks, next_button = (privacy_control(name) for name in
                                                 ("tosTitleText", "tosCheckBoxText", "tosCheckBox", "next"))
            need(len(title) == len(label) == len(checks) == len(next_button) == 1 and
                 text_of(title[0]) == "Privacy Policy" and
                 text_of(label[0]) == "I accept Privacy Policy." and checks[0].get("checked") == "true" and
                 text_of(next_button[0]) == "NEXT" and next_button[0].get("enabled") == "true" and
                 APP + "/.activities.IntroActivity" in foreground, "privacy checkbox result was not verified")
            tap(next_button[0])
            remarks.append("accepted JoiPlay privacy policy in the disposable guest only")
            print("M03_JOIPLAY_GUEST_PRIVACY_ACCEPTED scope=disposable account_used=false", flush=True)
            nodes, foreground = snapshot()
    permission_slide = [a for a in nodes if a.get("package") == APP and
                        a.get("resource-id") == APP + ":id/title" and text_of(a) == "Permissions"]
    description = [a for a in nodes if a.get("package") == APP and
                   a.get("resource-id") == APP + ":id/description" and
                   text_of(a) == "JoiPlay only requires storage permission to read and write game data."]
    info_ok = [a for a in nodes if a.get("package") == APP and a.get("resource-id") == APP + ":id/done" and
               text_of(a) == "OK" and a.get("enabled") == "true"]
    if (len(permission_slide) == len(description) == len(info_ok) == 1 and
            APP + "/.activities.IntroActivity" in foreground and
            all(a.get("package") == APP or not text_of(a) for a in nodes)):
        tap(info_ok[0])
        remarks.append("opened the Android permission selector; no permission granted")
        nodes, foreground = snapshot()
    notify_message = [a for a in nodes if a.get("package") == APP and
                      a.get("resource-id") == APP + ":id/md_text_message" and
                      text_of(a).startswith("JoiPlay uses notifications to notify users about application and game updates.")]
    notify_deny = [a for a in nodes if a.get("package") == APP and
                   a.get("resource-id") == APP + ":id/md_button_negative" and
                   text_of(a).replace(chr(8217), chr(39)) == "DON'T SHOW" and
                   a.get("enabled") == "true" and a.get("clickable") == "true"]
    if len(notify_message) == len(notify_deny) == 1 and APP + "/.activities.MainActivity" in foreground:
        tap(notify_deny[0])
        remarks.append("declined optional JoiPlay update notifications")
        nodes, foreground = snapshot()
    if os.getenv("M03_ALLOW_JOIPLAY_STORAGE_ON_DISPOSABLE_GUEST") == "yes":
        storage_message = [a for a in nodes if a.get("package") == APP and
                           a.get("resource-id") == APP + ":id/md_text_message" and text_of(a) ==
                           "Storage permissions are needed to read/write game files. Please allow JoiPlay to read/write external storages to continue."]
        storage_allow = [a for a in nodes if a.get("package") == APP and a.get("resource-id") ==
                         APP + ":id/md_button_positive" and text_of(a) == "ALLOW" and
                         a.get("clickable") == a.get("enabled") == "true"]
        if len(storage_message) == len(storage_allow) == 1 and APP + "/.activities.MainActivity" in foreground:
            tap(storage_allow[0])
            remarks.append("opened the authorized storage request in the disposable guest")
            nodes, foreground = snapshot()
        ctl = {"com.android.permissioncontroller", "com.google.android.permissioncontroller"}
        permitted = {
            "Allow JoiPlay to access music and audio on this device?": ("READ_MEDIA_AUDIO",),
            "Allow JoiPlay to access photos and videos on this device?": ("READ_MEDIA_IMAGES", "READ_MEDIA_VIDEO"),
            "Allow JoiPlay to access photos, videos, music, audio, and other files on this device?":
                ("READ_EXTERNAL_STORAGE", "WRITE_EXTERNAL_STORAGE"),
            "Allow JoiPlay to access files on this device?": ("READ_EXTERNAL_STORAGE", "WRITE_EXTERNAL_STORAGE"),
        }
        seen_prompts = set()
        for _ in permitted:
            storage_prompt = [a for a in nodes if a.get("package") in ctl and a.get("resource-id") ==
                              "com.android.permissioncontroller:id/permission_message" and text_of(a) in permitted]
            if not ("GrantPermissionsActivity" in foreground and len(storage_prompt) == 1):
                break
            caption = text_of(storage_prompt[0])
            buttons = {("permission_allow_button", "Allow")}
            if caption == "Allow JoiPlay to access photos and videos on this device?":
                # Android 15 offers a separate limited-media picker. This test guest
                # contains only QA files; select the precise approved all-media action.
                buttons = {("permission_allow_all_button", "Allow all"),
                           ("permission_allow_button", "Allow all photos and videos")}
            storage_button = [a for a in nodes if a.get("package") in ctl and
                              any(a.get("resource-id") == "com.android.permissioncontroller:id/" + identity
                                  and text_of(a) == label for identity, label in buttons) and
                              a.get("enabled") == a.get("clickable") == "true"]
            if len(storage_button) != 1:
                break
            if caption in seen_prompts:
                break
            seen_prompts.add(caption)
            tap(storage_button[0])
            nodes, foreground = snapshot()
            perms = cmd("shell", "dumpsys", "package", APP)
            granted = [name for name in permitted[caption] if
                       re.search(r"android\.permission\." + re.escape(name) + r": granted=true\b", perms)]
            need(granted, "authorized storage prompt did not grant the expected permission")
            print("M03_JOIPLAY_GUEST_STORAGE_GRANTED scope=disposable permissions=" + ",".join(granted), flush=True)
            remarks.append("confirmed the exact JoiPlay guest media/storage prompt")
        all_files_message = [a for a in nodes if a.get("package") == APP and
                             a.get("resource-id") == APP + ":id/md_text_message" and
                             text_of(a) == "All files access permission is required to read/write game files. Please allow JoiPlay to access all files to continue."]
        all_files_ok = [a for a in nodes if a.get("package") == APP and
                        a.get("resource-id") == APP + ":id/md_button_positive" and
                        text_of(a) == "OK" and a.get("enabled") == a.get("clickable") == "true"]
        if len(all_files_message) == len(all_files_ok) == 1 and APP + "/.activities.MainActivity" in foreground:
            tap(all_files_ok[0])
            remarks.append("opened exact JoiPlay all-files settings on the disposable guest")
            nodes, foreground = snapshot()
        settings = {"com.android.settings", "com.google.android.settings"}
        own_label = [a for a in nodes if a.get("package") in settings and text_of(a) == "JoiPlay"]
        all_files = [a for a in nodes if a.get("package") in settings and
                     text_of(a) == "Allow access to manage all files"]
        switches = [a for a in nodes if a.get("package") in settings and a.get("class") in
                    {"android.widget.Switch", "android.widget.CompoundButton"}
                    and a.get("checkable") == "true" and a.get("checked") == "false"
                    and a.get("enabled") == "true"]
        version = [a for a in nodes if a.get("package") in settings and text_of(a) == "1.21.000-patreon"]
        heading = [a for a in nodes if a.get("package") in settings and text_of(a) == "All files access"]
        if (any(p + "/.spa.SpaActivity" in foreground for p in settings) and
                len(own_label) == len(all_files) == len(version) == len(heading) == 1):
            # Android 15 Spa exposes the switch as a Compose row rather than a
            # standalone android.widget.Switch. Only use the ancestor of this
            # exact label, never a screen coordinate or an unrelated control.
            raw = cmd("shell", "cat", path, timeout=6)
            need(len(raw) < 300_000 and raw.startswith("<?xml") and "<!DOCTYPE" not in raw,
                 "unsupported Settings UI dump")
            ui = ET.fromstring(raw)
            parent = {child: node for node in ui.iter() for child in node}
            labels = [n for n in ui.iter("node") if n.get("package") in settings and
                      text_of(n.attrib) == "Allow access to manage all files"]
            if not switches and len(labels) == 1:
                node = labels[0]
                while node in parent:
                    node = parent[node]
                    a = node.attrib
                    if a.get("package") not in settings:
                        break
                    visible_text = {text_of(n.attrib) for n in node.iter("node") if text_of(n.attrib)}
                    if not visible_text.issubset({"Allow access to manage all files", "Off", "On"}):
                        break
                    if (a.get("clickable") == a.get("enabled") == "true" and
                            a.get("checked") != "true" and "On" not in visible_text):
                        switches = [a]
                        break
            before = cmd("shell", "cmd", "appops", "get", "--user", "0", APP, "MANAGE_EXTERNAL_STORAGE")
            # Android's read-only appops get prints a separate UID override.
            # When present it takes precedence over the direct package entry.
            def storage_mode(output):
                status = r"MANAGE_EXTERNAL_STORAGE:[ \t]*(allow|ignore|deny|default|foreground)(?=[;\s]|$)"
                uid = re.findall(r"(?m)^Uid mode:[ \t]+" + status, output)
                package = re.findall(r"(?m)^" + status, output)
                matches = uid or package
                need(len(matches) <= 1, "ambiguous JoiPlay app-op result")
                return matches[0] if matches else "unreported"
            before_mode = storage_mode(before)
            if len(switches) == 1 and before_mode != "allow":
                tap(switches[0])
                nodes, foreground = snapshot()
                status = cmd("shell", "cmd", "appops", "get", "--user", "0", APP, "MANAGE_EXTERNAL_STORAGE")
                after_mode = storage_mode(status)
                print(f"M03_JOIPLAY_STORAGE_MODE before={before_mode} after={after_mode}", flush=True)
                need(after_mode == "allow", "authorized storage toggle was not verified for JoiPlay")
                print("M03_JOIPLAY_GUEST_STORAGE_GRANTED scope=disposable appop=MANAGE_EXTERNAL_STORAGE", flush=True)
                remarks.append("enabled the verified JoiPlay all-files switch in the disposable guest")
                if any(p + "/" in foreground for p in settings):
                    cmd("shell", "input", "keyevent", "4")
                    nodes, foreground = snapshot()
    # This is the observed informational About dialog, not another consent.
    # Use Back only; do not open links or involve an account.
    about_title = [a for a in nodes if a.get("package") == APP and
                   a.get("resource-id") == APP + ":id/aboutTitle" and text_of(a) == "JoiPlay 1.21.000-patreon"]
    about_text = [a for a in nodes if a.get("package") == APP and
                  a.get("resource-id") == APP + ":id/aboutText" and
                  text_of(a).startswith("This app contains Ruffle and other free softwares")]
    about_license = [a for a in nodes if a.get("package") == APP and
                     a.get("resource-id") == APP + ":id/aboutLicensesButton" and text_of(a) == "Licenses"]
    if (APP + "/.activities.MainActivity" in foreground and all(a.get("package") == APP for a in nodes) and
            len(about_title) == len(about_text) == len(about_license) == 1):
        cmd("shell", "input", "keyevent", "4")
        remarks.append("dismissed the observed JoiPlay informational About dialog")
        nodes, foreground = snapshot()
    toolbar_add = [a for a in nodes if a.get("package") == APP and
                   a.get("resource-id") == APP + ":id/actionbar_add" and text_of(a) == "Add" and
                   a.get("class") == "android.widget.Button" and
                   a.get("clickable") == a.get("enabled") == "true"]
    library = [a for a in nodes if a.get("package") == APP and
               a.get("resource-id") == APP + ":id/gameListView" and a.get("class") == "android.widget.GridView"]
    if (APP + "/.activities.MainActivity" in foreground and all(a.get("package") == APP for a in nodes) and
            len(toolbar_add) == len(library) == 1):
        tap(toolbar_add[0])
        remarks.append("opened the observed JoiPlay library Add menu")
        nodes, foreground = snapshot()
    game_menu = [a for a in nodes if a.get("package") == APP and
                 a.get("resource-id") == APP + ":id/title" and
                 a.get("class") == "android.widget.TextView" and a.get("enabled") == "true"]
    # The popup's exact four TextView labels identify the observed native menu.
    # In this build Android marks its rows non-clickable in the dump, but the
    # center of each text label itself is inside that menu item's active area.
    if (APP + "/.activities.MainActivity" in foreground and all(a.get("package") == APP for a in nodes) and
            [text_of(a) for a in game_menu] ==
            ["Add Game", "Install Package", "Import RGA File", "Import Archive File"]):
        tap(game_menu[0])
        remarks.append("opened the observed JoiPlay Add Game action, not package or archive import")
        nodes, foreground = snapshot()
    choose_caption = [a for a in nodes if a.get("package") == APP and
                      a.get("resource-id") == APP + ":id/md_text_message" and
                      text_of(a) == "Please choose executable file which is used for starting the game. EXE, SH, PY and HTML files are supported."]
    choose_button = [a for a in nodes if a.get("package") == APP and
                     a.get("resource-id") == APP + ":id/md_button_positive" and
                     text_of(a) == "CHOOSE" and a.get("clickable") == a.get("enabled") == "true"]
    if (APP + "/.activities.MainActivity" in foreground and all(a.get("package") == APP for a in nodes) and
            len(choose_caption) == len(choose_button) == 1):
        found = cmd("shell", "find", "/storage/emulated/0/Download", "-mindepth", "1",
                    "-maxdepth", "1", "-type", "d", "-name", "BlueMapID-Android-Preview-*").splitlines()
        need(len(found) == 1 and re.fullmatch(r"/storage/emulated/0/Download/BlueMapID-Android-Preview-[a-f0-9]{24}", found[0]),
             "a unique staged MapID preview must be present before opening the picker")
        cmd("shell", "test", "-f", found[0] + "/Game.exe")
        tap(choose_button[0])
        remarks.append("opened the JoiPlay executable picker for the staged preview")
        nodes, foreground = snapshot()
        root_name = found[0].rsplit("/", 1)[-1]

        def picker_rows(titles, row_name):
            if not (APP + "/.activities.MainActivity" in foreground and
                    all(a.get("package") == APP for a in nodes)):
                return []
            heading = [a for a in nodes if a.get("resource-id") == APP + ":id/md_text_title"]
            lists = [a for a in nodes if a.get("resource-id") == APP + ":id/list"]
            if len(heading) != 1 or text_of(heading[0]) not in titles or len(lists) != 1:
                return []
            return [a for a in nodes if a.get("resource-id") == APP + ":id/name" and
                    text_of(a) == row_name and a.get("enabled") == "true"]

        download = picker_rows({"Internal Storage"}, "Download")
        if len(download) == 1:
            tap(download[0])
            remarks.append("navigated the documented picker to Download")
            nodes, foreground = snapshot()
            previews = picker_rows({"Download", "/storage/emulated/0/Download", "Internal Storage/Download"},
                                   root_name)
            if len(previews) == 1:
                tap(previews[0])
                remarks.append("opened the unique verified staged preview directory")
                nodes, foreground = snapshot()
                titles = {root_name, found[0], "Download/" + root_name, "Internal Storage/Download/" + root_name}
                executable = picker_rows(titles, "Game.exe")
                seen_views = set()
                for _ in range(7):
                    if executable:
                        break
                    headings = [a for a in nodes if a.get("package") == APP and
                                a.get("resource-id") == APP + ":id/md_text_title" and text_of(a) in titles]
                    lists = [a for a in nodes if a.get("package") == APP and
                             a.get("resource-id") == APP + ":id/list"]
                    labels = tuple(text_of(a) for a in nodes if a.get("package") == APP and
                                   a.get("resource-id") == APP + ":id/name")
                    if not (APP + "/.activities.MainActivity" in foreground and len(headings) == len(lists) == 1
                            and all(a.get("package") == APP for a in nodes) and labels and labels not in seen_views):
                        break
                    coords = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", lists[0].get("bounds", ""))
                    need(coords is not None, "staged preview picker has no list bounds")
                    l, t, r, b = map(int, coords.groups())
                    need(0 <= l < r <= 3000 and 0 <= t < b <= 3000 and b-t >= 160,
                         "staged preview list bounds changed")
                    seen_views.add(labels)
                    x = (l+r)//2
                    cmd("shell", "input", "swipe", str(x), str(t+(b-t)*4//5),
                        str(x), str(t+(b-t)//5), "400")
                    nodes, foreground = snapshot()
                    executable = picker_rows(titles, "Game.exe")
                if seen_views:
                    remarks.append(f"scrolled the verified preview file list {len(seen_views)} time(s)")
                def picker_choose(state):
                    return [a for a in nodes if a.get("package") == APP and
                            a.get("resource-id") == APP + ":id/md_button_positive" and
                            text_of(a) == "CHOOSE" and a.get("clickable") == "true" and
                            a.get("enabled") == state]

                if len(executable) == len(picker_choose("false")) == 1:
                    tap(executable[0])
                    remarks.append("selected only Game.exe in the verified staged preview directory")
                    nodes, foreground = snapshot()
                    choose_on = picker_choose("true")
                    if len(picker_rows(titles, "Game.exe")) == len(choose_on) == 1:
                        tap(choose_on[0])
                        remarks.append("confirmed the unique Game.exe after Choose changed from disabled to enabled")
                        nodes, foreground = snapshot()
    if remarks and remarks[-1] == "confirmed the unique Game.exe after Choose changed from disabled to enabled":
        title = [a for a in nodes if a.get("package") == APP and
                 a.get("resource-id") == APP + ":id/joiAddGameViewTitleEdit" and
                 text_of(a) == "Pokemon Decades 3.0.0" and a.get("enabled") == "true"]
        helper = [a for a in nodes if a.get("package") == APP and
                  a.get("resource-id") == APP + ":id/textinput_helper_text" and
                  text_of(a) == "Please enter a name for the game."]
        next_step = [a for a in nodes if a.get("package") == APP and
                     a.get("resource-id") == APP + ":id/md_button_positive" and
                     text_of(a) == "NEXT" and a.get("enabled") == a.get("clickable") == "true"]
        if (APP + "/.activities.MainActivity" in foreground and all(a.get("package") == APP for a in nodes) and
                len(title) == len(helper) == len(next_step) == 1):
            tap(next_step[0])
            remarks.append("accepted the auto-detected game name for this disposable preview")
            nodes, foreground = snapshot()
    if remarks and remarks[-1] == "accepted the auto-detected game name for this disposable preview":
        version_wrap = [a for a in nodes if a.get("package") == APP and
                        a.get("resource-id") == APP + ":id/dialog_addgame_version_textinput"]
        version_edit = [a for a in nodes if a.get("package") == APP and
                        a.get("resource-id") == APP + ":id/joiAddGameViewTitleEdit" and
                        text_of(a) == "Version" and a.get("enabled") == a.get("clickable") == "true"]
        version_help = [a for a in nodes if a.get("package") == APP and
                        a.get("resource-id") == APP + ":id/textinput_helper_text" and
                        text_of(a) == "Please enter version of the game."]
        if (APP + "/.activities.MainActivity" in foreground and all(a.get("package") == APP for a in nodes) and
                len(version_wrap) == len(version_edit) == len(version_help) == 1):
            tap(version_edit[0])
            cmd("shell", "input", "text", "0.0.3")
            cmd("shell", "input", "keyevent", "4")  # close this field's keyboard
            nodes, foreground = snapshot()
            entered = [a for a in nodes if a.get("package") == APP and
                       a.get("resource-id") == APP + ":id/joiAddGameViewTitleEdit" and text_of(a) == "0.0.3"]
            version_next = [a for a in nodes if a.get("package") == APP and
                            a.get("resource-id") == APP + ":id/md_button_positive" and
                            text_of(a) == "NEXT" and a.get("enabled") == a.get("clickable") == "true"]
            if (APP + "/.activities.MainActivity" in foreground and all(a.get("package") == APP for a in nodes) and
                    len(entered) == len(version_next) == 1):
                tap(version_next[0])
                remarks.append("confirmed a QA-only version label in the disposable JoiPlay catalog")
                nodes, foreground = snapshot()
    if remarks and remarks[-1] == "confirmed a QA-only version label in the disposable JoiPlay catalog":
        optional_icon = [a for a in nodes if a.get("package") == APP and
                         a.get("resource-id") == APP + ":id/dialog_addgame_icon_textview" and
                         text_of(a) == "Please choose an image for game icon. PNG, JPG, ICO and WEBP files are supported. (Optional)"]
        skip_icon = [a for a in nodes if a.get("package") == APP and
                     a.get("resource-id") == APP + ":id/md_button_positive" and
                     text_of(a) == "NEXT" and a.get("enabled") == a.get("clickable") == "true"]
        if (APP + "/.activities.MainActivity" in foreground and all(a.get("package") == APP for a in nodes) and
                len(optional_icon) == len(skip_icon) == 1):
            tap(skip_icon[0])
            remarks.append("skipped the optional catalog icon without selecting files")
            nodes, foreground = snapshot()
    if remarks and remarks[-1] == "skipped the optional catalog icon without selecting files":
        card = [a for a in nodes if a.get("package") == APP and
                a.get("resource-id") == APP + ":id/card_game_container" and
                a.get("enabled") == a.get("clickable") == "true"]
        name = [a for a in nodes if a.get("package") == APP and
                a.get("resource-id") == APP + ":id/card_game_title" and
                text_of(a) == "Pokemon Decades 3.0.0"]
        need(APP + "/.activities.MainActivity" in foreground and
             all(a.get("package") == APP for a in nodes) and
             len(card) == len(name) == 1, "unique verified preview card missing")
        tap(card[0])
        seen = []
        frames = []
        menu_verified = False
        title_confirm = False
        title_viewport = None
        confirm_iteration = -1
        title_asset_root = os.getenv("M03_HOST_TITLE_ASSETS")
        title_witness = None
        if title_asset_root:
            from android_m03_title_pattern import Title
            host_base = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) / "m03-playable-qa-native" / "candidate"
            actual = Path(title_asset_root)
            need(actual.is_dir() and actual.resolve() == actual and actual.parent == host_base and
                 re.fullmatch(r"BlueMapID-Android-Preview-[a-f0-9]{24}", actual.name),
                 "unexpected title pattern asset root")
            title_witness = Title(actual)
        # SDL has no accessible title nodes. Observe the resumed activity
        # independently of the filtered launcher UI; never act on a new prompt.
        def engine_activity(value):
            return bool(value and value.startswith(RPG + "/") and not value.endswith(".PermissionActivity"))

        def observe(attempts=15):
            nonlocal menu_verified, title_confirm, title_viewport, confirm_iteration
            labels_seen = set()
            for i in range(attempts):
                top = cmd("shell", "dumpsys", "activity", "activities")
                matches = re.findall(r"(?:topResumedActivity|mResumedActivity)[^\n]*? ([a-zA-Z0-9_.]+/[.$a-zA-Z0-9_]+)", top)
                value = next((v for v in matches if v.startswith(RPG + "/")), matches[0] if matches else None)
                if not seen or seen[-1][1] != value:
                    seen.append((i, value))
                if engine_activity(value) and (len(frames) < 3 or (i % 2 == 0 and not menu_verified)):
                    frame = subprocess.check_output([str(adb), "-s", SERIAL, "exec-out",
                                                     "screencap", "-p"], timeout=10)
                    if frame.startswith(b"\x89PNG\r\n\x1a\n") and len(frame) < 8_000_000:
                        if len(frames) < 3:
                            frames.append({"at": i, "bytes": len(frame),
                                           "sha256": hashlib.sha256(frame).hexdigest()})
                        if i % 2 == 0 and not menu_verified:
                            # Ephemeral OCR of exact in-game title commands. Do not store
                            # images, log raw OCR, tap menus, or read Android files.
                            ocr_frame = frame
                            if title_confirm:
                                from android_m03_title_pattern import Image, BytesIO, encoded
                                with Image.open(BytesIO(frame)) as shot:
                                    image = shot.convert("RGB")
                                    if title_viewport is not None:
                                        image = image.crop(title_viewport)
                                    ratio = min(2.5, 1900 / image.width, 1600 / image.height)
                                    if ratio > 1.0:
                                        image = image.resize((round(image.width * ratio), round(image.height * ratio)),
                                                             Image.Resampling.NEAREST)
                                    ocr_frame = encoded(image)
                            scan = subprocess.run(["/usr/bin/tesseract", "stdin", "stdout",
                                                   "-l", "eng", "--psm", "11", "--dpi", "150"],
                                                  input=ocr_frame, capture_output=True, timeout=9)
                            normalized = re.sub(r"[^a-z0-9]+", " ",
                                                scan.stdout.decode("utf-8", "replace").lower())
                            if scan.returncode == 0:
                                matches = set(re.findall(
                                    r"\b(?:map\s*id|preview|new game|novo jogo|continue|decades|essentials|loading|error|script)\b",
                                    normalized))
                                title_prompt = bool(re.search(
                                    r"\b(?:press (?:enter|start|confirm)|pressione (?:enter|start))\b", normalized))
                                if title_prompt:
                                    matches.add("press_confirm")
                                if matches - labels_seen:
                                    labels_seen |= matches
                                    print("M03_JOIPLAY_SCOPED_SCREEN_LABELS " + json.dumps(
                                        {"at": i, "labels": sorted(labels_seen)}), flush=True)
                            if scan.returncode == 0 and (
                                    re.search(r"\bmap\s*id lab preview\b", normalized) and
                                    re.search(r"\b(?:new game|novo jogo)\b", normalized)):
                                menu_verified = True
                                print("M03_JOIPLAY_PREVIEW_MENU_VERIFIED labels=mapid_lab_preview,new_game scope=disposable",
                                      flush=True)
                            # Pinned Decades UI_SplashesAndTitleScreen: normal boot
                            # waits for C/Enter on its flashing title screen.
                            # Do not press anything at the launcher, another activity,
                            # an unreadable/unrelated dialog, or the resulting menu.
                            exact = (title_witness.match(frame) if not title_confirm and not menu_verified and
                                     title_witness is not None and value == RPG + "/.MainActivity" and
                                     "launched the exact staged preview once after verified plugin storage grant" in remarks
                                     else None)
                            # The validated guest showed its timed Decades credits and
                            # then an explicit Press Enter/Start instruction in the RPG
                            # runtime. The tiny prompt need not produce separate OCR
                            # word boxes. No key on the catalog, a system dialog, an
                            # unknown frame, an error, or an identified game menu.
                            observed_prompt = (
                                scan.returncode == 0 and title_prompt and
                                not title_confirm and not menu_verified and
                                value == RPG + "/.MainActivity" and
                                "decades" in labels_seen and "error" not in labels_seen and
                                "new game" not in matches and "novo jogo" not in matches and
                                "launched the exact staged preview once after verified plugin storage grant" in remarks)
                            if exact is not None or observed_prompt:
                                again = cmd("shell", "dumpsys", "activity", "activities")
                                looked = re.findall(
                                    r"(?:topResumedActivity|mResumedActivity)[^\n]*? ([a-zA-Z0-9_.]+/[.$a-zA-Z0-9_]+)", again)
                                if looked and looked[0] == RPG + "/.MainActivity" and set(looked) == {RPG + "/.MainActivity"}:
                                    try:
                                        help_text = cmd("shell", "cmd", "input", "help")
                                    except subprocess.CalledProcessError as error:
                                        help_text = (error.output or b"").decode("utf-8", "replace")
                                    # The engine samples key state once per frame; an
                                    # instantaneous down/up can be missed. Keep the
                                    # single verified confirm key down, if supported.
                                    hold = ("--duration", "180") if "--duration" in help_text else (
                                            ("--longpress",) if "--longpress" in help_text else ())
                                    if hold:
                                        cmd("shell", "input", "keyboard", "keyevent", *hold, "66")
                                        title_confirm = True
                                        confirm_iteration = i
                                        title_viewport = exact
                                        criterion = ("pinned_title_and_prompt_pattern" if exact is not None
                                                     else "decades_credits_then_rpg_press_instruction")
                                        print(f"M03_JOIPLAY_TITLE_CONFIRM scope=disposable guarded={criterion} hold={hold[0]}",
                                              flush=True)
                                    else:
                                        raise ValueError("Android input help did not advertise a held single key")
                            if title_confirm and i - confirm_iteration in (2, 6, 12):
                                print("M03_JOIPLAY_AFTER_TITLE_CONFIRM " + json.dumps({
                                    "relative_tick": i - confirm_iteration,
                                    "frame_sha256": hashlib.sha256(frame).hexdigest(),
                                    "press_prompt_still_seen": scan.returncode == 0 and title_prompt,
                                    "menu_verified": menu_verified,
                                }), flush=True)
                time.sleep(2)
        observe()
        if not frames and seen and seen[-1][1] == APP + "/.activities.MainActivity":
            nodes, foreground = snapshot()
            extracted = [a for a in nodes if a.get("package") == APP and
                         a.get("resource-id") == APP + ":id/md_text_message" and
                         text_of(a) == "Runtime package is extracted successfully."]
            acknowledge = [a for a in nodes if a.get("package") == APP and
                           a.get("resource-id") == APP + ":id/md_button_positive" and
                           text_of(a) == "OK" and a.get("enabled") == a.get("clickable") == "true"]
            if (APP + "/.activities.MainActivity" in foreground and
                    all(a.get("package") == APP for a in nodes) and
                    len(extracted) == len(acknowledge) == 1):
                tap(acknowledge[0])
                remarks.append("dismissed the verified runtime extraction success notice")
                observe()
                if not frames and seen and seen[-1][1] == APP + "/.activities.MainActivity":
                    nodes, foreground = snapshot()
                    restarted_card = [a for a in nodes if a.get("package") == APP and
                                      a.get("resource-id") == APP + ":id/card_game_container" and
                                      a.get("enabled") == a.get("clickable") == "true"]
                    restarted_title = [a for a in nodes if a.get("package") == APP and
                                       a.get("resource-id") == APP + ":id/card_game_title" and
                                       text_of(a) == "Pokemon Decades 3.0.0"]
                    dialogs = [a for a in nodes if ":id/md_" in a.get("resource-id", "")]
                    if (APP + "/.activities.MainActivity" in foreground and
                            all(a.get("package") == APP for a in nodes) and not dialogs and
                            len(restarted_card) == len(restarted_title) == 1):
                        tap(restarted_card[0])
                        remarks.append("retried the verified card once after first-run extraction")
                        observe()
        # Gabriel authorized only RPG Maker Plugin audio on this disposable guest.
        # Other permissions and apps are deliberately not handled here.
        if seen and (seen[-1][1] or "").endswith(
                "/com.android.permissioncontroller.permission.ui.GrantPermissionsActivity"):
            nodes, foreground = snapshot()
            pc = "com.google.android.permissioncontroller"
            audio_message = [a for a in nodes if a.get("package") == pc and
                             a.get("resource-id") == "com.android.permissioncontroller:id/permission_message" and
                             text_of(a) == "Allow RPG Maker Plugin for JoiPlay to access music and audio on this device?"]
            audio_allow = [a for a in nodes if a.get("package") == pc and
                           a.get("resource-id") == "com.android.permissioncontroller:id/permission_allow_button" and
                           text_of(a) == "Allow" and a.get("enabled") == a.get("clickable") == "true"]
            if pc + "/com.android.permissioncontroller.permission.ui.GrantPermissionsActivity" in foreground and (
                    all(a.get("package") == pc for a in nodes) and len(audio_message) == len(audio_allow) == 1):
                def granted():
                    return re.findall(r"(?m)^\s*android\.permission\.READ_MEDIA_AUDIO: granted=(true|false)\b",
                                      cmd("shell", "dumpsys", "package", RPG))
                need(granted() == ["false"], "RPG runtime audio permission state not verified before grant")
                tap(audio_allow[0])
                for _ in range(5):
                    if granted() == ["true"]:
                        break
                    time.sleep(1)
                else:
                    raise ValueError("RPG runtime audio permission not verified after UI approval")
                print("M03_RPG_GUEST_AUDIO_GRANTED scope=disposable permission=READ_MEDIA_AUDIO", flush=True)
                remarks.append("granted the exact RPG Maker Plugin music/audio permission in the disposable guest")
                observe()
        if (remarks and remarks[-1] ==
                "granted the exact RPG Maker Plugin music/audio permission in the disposable guest" and
                seen and (seen[-1][1] or "").endswith(
                    "/com.android.permissioncontroller.permission.ui.GrantPermissionsActivity")):
            nodes, foreground = snapshot()
            pc = "com.google.android.permissioncontroller"
            visual_prompt = [a for a in nodes if a.get("package") == pc and
                             a.get("resource-id") == "com.android.permissioncontroller:id/permission_message" and
                             text_of(a) == "Allow RPG Maker Plugin for JoiPlay to access photos and videos on this device?"]
            allow_visual = [a for a in nodes if a.get("package") == pc and
                            a.get("resource-id") == "com.android.permissioncontroller:id/permission_allow_all_button" and
                            text_of(a) == "Allow all" and a.get("enabled") == a.get("clickable") == "true"]
            # Gabriel approved this one comparison only in this disposable guest.
            if pc + "/com.android.permissioncontroller.permission.ui.GrantPermissionsActivity" in foreground and (
                    all(a.get("package") == pc for a in nodes) and len(visual_prompt) == len(allow_visual) == 1):
                def visual_state():
                    output = cmd("shell", "dumpsys", "package", RPG)
                    return sorted(re.findall(r"(?m)^\s*android\.permission\.READ_MEDIA_(IMAGES|VIDEO): granted=(true|false)\b", output))
                deny_both = [("IMAGES", "false"), ("VIDEO", "false")]
                allow_both = [("IMAGES", "true"), ("VIDEO", "true")]
                need(visual_state() == deny_both, "plugin visual permission baseline not verified")
                tap(allow_visual[0])
                for i in range(5):
                    if visual_state() == allow_both:
                        break
                    time.sleep(1)
                else:
                    raise ValueError("plugin visual grant not verified after exact UI action")
                print("M03_RPG_GUEST_VISUAL_MEDIA_GRANTED scope=disposable permissions=READ_MEDIA_IMAGES,READ_MEDIA_VIDEO", flush=True)
                remarks.append("granted the exact approved RPG Maker Plugin photos/videos permission in the disposable guest")
                observe()
                if not frames and seen and seen[-1][1] == APP + "/.activities.MainActivity":
                    nodes, foreground = snapshot()
                    replay_card = [a for a in nodes if a.get("package") == APP and
                                   a.get("resource-id") == APP + ":id/card_game_container" and
                                   a.get("enabled") == a.get("clickable") == "true"]
                    replay_title = [a for a in nodes if a.get("package") == APP and
                                    a.get("resource-id") == APP + ":id/card_game_title" and
                                    text_of(a) == "Pokemon Decades 3.0.0"]
                    if (APP + "/.activities.MainActivity" in foreground and
                            all(a.get("package") == APP and ":id/md_" not in a.get("resource-id", "") for a in nodes)
                            and len(replay_card) == len(replay_title) == 1):
                        tap(replay_card[0])
                        remarks.append("made one comparison launch after visual media approval")
                        observe()
        # Gabriel authorized the exact RPG Maker Plugin all-files prompt for this
        # disposable GitHub emulator only (not another package/device).
        if (seen and seen[-1][1] == RPG + "/.PermissionActivity" and
                "granted the exact approved RPG Maker Plugin photos/videos permission in the disposable guest" in remarks):
            nodes, foreground = snapshot({RPG} | ANDROID_UI)
            rationale = [a for a in nodes if a.get("package") == RPG and
                         a.get("resource-id") == "android:id/message" and
                         text_of(a) == "JoiPlay needs all files access permission to read/write game files. Please enable this permission to continue."]
            confirm = [a for a in nodes if a.get("package") == RPG and
                       a.get("resource-id") == "android:id/button1" and text_of(a) == "OK" and
                       a.get("enabled") == a.get("clickable") == "true"]
            if (RPG + "/.PermissionActivity" in foreground and
                    all(a.get("package") == RPG for a in nodes) and len(rationale) == len(confirm) == 1):
                def plugin_storage_mode():
                    result = cmd("shell", "cmd", "appops", "get", "--user", "0", RPG, "MANAGE_EXTERNAL_STORAGE")
                    pattern = r"MANAGE_EXTERNAL_STORAGE:[ \t]*(allow|ignore|deny|default|foreground)(?=[;\s]|$)"
                    matches = re.findall(r"(?m)^Uid mode:[ \t]+" + pattern, result) or re.findall(r"(?m)^" + pattern, result)
                    need(len(matches) <= 1, "ambiguous RPG plugin storage state")
                    return matches[0] if matches else "unreported"
                before = plugin_storage_mode()
                need(before != "allow", "unexpected pre-existing plugin grant")
                tap(confirm[0])
                nodes, foreground = snapshot({RPG} | ANDROID_UI)
                settings = {"com.android.settings", "com.google.android.settings"}
                label = "Allow access to manage all files"
                def settings_label(*values):
                    return [a for a in nodes if a.get("package") in settings and text_of(a) in values]
                app_label = settings_label("RPG Maker Plugin for JoiPlay", "RPG Maker Plugin")
                verified_settings = (any(p + "/.spa.SpaActivity" in foreground for p in settings) and
                                     len(app_label) == len(settings_label("All files access")) ==
                                     len(settings_label(label)) == 1)
                if verified_settings:
                    raw = cmd("shell", "cat", path, timeout=6)
                    need(len(raw) < 300_000 and raw.startswith("<?xml") and "<!DOCTYPE" not in raw,
                         "unsupported plugin Settings UI dump")
                    ui = ET.fromstring(raw)
                    parent = {child: node for node in ui.iter() for child in node}
                    labels = [n for n in ui.iter("node") if n.get("package") in settings and text_of(n.attrib) == label]
                    if len(labels) == 1:
                        node = labels[0]
                        while node is not None and node.get("package") in settings:
                            visible = {text_of(n.attrib) for n in node.iter("node") if text_of(n.attrib)}
                            if not visible.issubset({label, "Off", "On"}) or "On" in visible:
                                break
                            if (node.get("enabled") == node.get("clickable") == "true" and node.get("checked") != "true"):
                                tap(node.attrib)
                                nodes, foreground = snapshot({RPG} | ANDROID_UI)
                                need(plugin_storage_mode() == "allow", "plugin all-files UI toggle not verified")
                                print(f"M03_RPG_GUEST_ALL_FILES_GRANTED scope=disposable before={before} after=allow", flush=True)
                                remarks.append("enabled verified RPG plugin all-files access in the disposable guest")
                                if any(p + "/.spa.SpaActivity" in foreground for p in settings):
                                    cmd("shell", "input", "keyevent", "4")
                                observe()
                                break
                            node = parent.get(node)
                if not remarks or remarks[-1] != "enabled verified RPG plugin all-files access in the disposable guest":
                    print("M03_RPG_GUEST_ALL_FILES_SETTINGS_UNVERIFIED " + json.dumps({
                        "foreground": foreground[:180],
                        "labels": sorted({text_of(a) for a in nodes if a.get("package") in settings and text_of(a)})[:35],
                    }), flush=True)
        # Settings returns to the library, without automatically reopening the game.
        # Use exactly the verified game card once, after the approved grant.
        if (not frames and seen and seen[-1][1] == APP + "/.activities.MainActivity" and
                remarks and remarks[-1] == "enabled verified RPG plugin all-files access in the disposable guest"):
            nodes, foreground = snapshot()
            card = [a for a in nodes if a.get("package") == APP and
                    a.get("resource-id") == APP + ":id/card_game_container" and
                    a.get("enabled") == a.get("clickable") == "true"]
            title = [a for a in nodes if a.get("package") == APP and
                     a.get("resource-id") == APP + ":id/card_game_title" and
                     text_of(a) == "Pokemon Decades 3.0.0"]
            if (APP + "/.activities.MainActivity" in foreground and
                    all(a.get("package") == APP and ":id/md_" not in a.get("resource-id", "") for a in nodes) and
                    len(card) == len(title) == 1 and plugin_storage_mode() == "allow"):
                tap(card[0])
                remarks.append("launched the exact staged preview once after verified plugin storage grant")
                print("M03_RPG_GUEST_POST_STORAGE_LAUNCH scope=disposable", flush=True)
                observe(attempts=45)
                if not frames:
                    exits = cmd("shell", "dumpsys", "activity", "exit-info", RPG)
                    # Report only Android's reason codes, not logs or device files.
                    print("M03_RPG_GUEST_EXIT_REASONS " + json.dumps(
                        re.findall(r"\breason=(\d+)(?:\s*\(([A-Za-z _-]+)\))?", exits)[:8]), flush=True)
        trace_token = os.getenv("M03_DISPOSABLE_TITLE_TRACE_TOKEN")
        if trace_token and title_confirm:
            need(re.fullmatch(r"[a-f0-9]{32}", trace_token) and
                 re.fullmatch(r"BlueMapID-Android-Preview-[a-f0-9]{24}", root_name),
                 "unexpected title trace identity")
            stage_names = ("close_entered", "before_bgm_stop", "after_bgm_stop", "fade_returned",
                           "load_scene_created", "load_panels_created", "menu_panels")
            milestones = []
            pids = set()
            for stage in stage_names:
                receipt = ("/storage/emulated/0/Download/" + root_name +
                           "/qa-m03-title-" + trace_token + "-" + stage + ".txt")
                try:
                    cmd("shell", "test", "-f", receipt)
                except subprocess.CalledProcessError:
                    continue
                cmd("shell", "test", "!", "-L", receipt)
                m = re.fullmatch(r"M03_QA_TITLE " + trace_token + r" ([1-9][0-9]{0,8}) " + stage,
                                 cmd("shell", "cat", receipt))
                need(m is not None, "invalid diagnostic title receipt")
                pids.add(m[1])
                milestones.append(stage)
            need(len(pids) <= 1 and tuple(milestones) == stage_names[:len(milestones)],
                 "diagnostic receipts indicate different executions or invalid order")
            print("M03_QA_TITLE_TRACE_RESULT " + json.dumps({"stages": milestones,
                  "diagnostic_only": True, "save_not_tested": True}, sort_keys=True), flush=True)
        # Neither a resumed component nor a frame digest establishes gameplay/menu.
        print("M03_JOIPLAY_FIRST_START " + json.dumps({
            "components": seen, "frames": frames, "title_confirm": title_confirm, "menu_verified": menu_verified
        }, ensure_ascii=True), flush=True)
        if seen and engine_activity(seen[-1][1]):
            return
        # PermissionActivity may display its own rationale, not Android's
        # permission controller. Inspect exact signed package, never click here.
        if (seen and seen[-1][1] == RPG + "/.PermissionActivity" and
                "granted the exact approved RPG Maker Plugin photos/videos permission in the disposable guest" in remarks):
            nodes, foreground = snapshot({RPG} | ANDROID_UI)
            print("M03_RPG_GUEST_PERMISSION_SCREEN component=PermissionActivity game_launched=false", flush=True)
        else:
            nodes, foreground = snapshot()
    shown = []
    for node in nodes:
        label = node.get("text") or node.get("content-desc") or ""
        identity = node.get("resource-id") or ""
        if not label and not identity and node.get("clickable") != "true":
            continue
        shown.append({"package": node["package"], "id": identity[:160], "label": label[:140],
                      "class": node.get("class"), "checked": node.get("checked"),
                      "clickable": node.get("clickable"), "enabled": node.get("enabled")})
    need(shown, "JoiPlay launch UI not visible")
    print(f"M03_JOIPLAY_LAUNCHER_OBSERVED game_launched=false input_actions={len(remarks)}", flush=True)
    print(json.dumps({"component": component, "foreground": foreground[:220],
                      "actions": remarks, "controls": shown[:55]}, ensure_ascii=True), flush=True)

if __name__ == "__main__":
    need(os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
         os.getenv("GITHUB_REPOSITORY") == REPO and os.getenv("GITHUB_REF") == BRANCH and
         os.getenv("RUNNER_OS") == "Linux" and len(sys.argv) == 2, "disposable runner required")
    sdk = Path(os.environ.get("ANDROID_SDK_ROOT") or os.environ["ANDROID_HOME"]).resolve(strict=True)
    adb = Path(sys.argv[1]).resolve(strict=True)
    need(adb == (sdk/"platform-tools/adb").resolve(strict=True), "official host adb expected")
    inspect(adb)
