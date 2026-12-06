#!/usr/bin/env bash
# Official GitHub-hosted disposable VM only. Verified official Termux only in an isolated Android guest; no games or accounts.
set -eEuo pipefail
stage=host_gate
trap 'printf "M03_GUEST_PREFLIGHT_FAILED stage=%s line=%s\n" "$stage" "$LINENO" >&2' ERR
[[ "${GITHUB_ACTIONS:-}" == true && "${RUNNER_ENVIRONMENT:-}" == github-hosted ]]
[[ "${RUNNER_OS:-}" == Linux && "${RUNNER_ARCH:-}" == X64 ]]
[[ $(id -u) != 0 ]]
[[ -c /dev/kvm && ! -L /dev/kvm ]] || { echo "No actual KVM device"; exit 1; }
stage=sdk_shell_tools
sdk=${ANDROID_SDK_ROOT:-${ANDROID_HOME:?official hosted SDK missing}}
[[ -x "$sdk/platform-tools/adb" ]]
sdkmanager="$sdk/cmdline-tools/latest/bin/sdkmanager"
avdmanager="$sdk/cmdline-tools/latest/bin/avdmanager"
if [[ ! -x "$sdkmanager" || ! -x "$avdmanager" ]]; then
  sdkmanager=$(command -v sdkmanager)
  avdmanager=$(command -v avdmanager)
  [[ "$(realpath "$sdkmanager")" == "$sdk/"* && "$(realpath "$avdmanager")" == "$sdk/"* ]]
fi
[[ -x "$sdkmanager" && -x "$avdmanager" ]]
emu="$sdk/emulator/emulator"
adb="$sdk/platform-tools/adb"
working=$(mktemp -d "${RUNNER_TEMP:?}/m03-kvm-boot.XXXXXXXX")
export ANDROID_HOME="$sdk" ANDROID_SDK_ROOT="$sdk"
export ANDROID_AVD_HOME="$working/avd" ANDROID_USER_HOME="$working/user"
unset ANDROID_ADB_SERVER_PORT ADB_SERVER_SOCKET
# The official emulator auto-registers with the default local ADB server.
# This is a fresh GitHub-hosted runner, not a connected device.
mkdir -- "$ANDROID_AVD_HOME" "$ANDROID_USER_HOME"
boot_log="$working/emulator.log"
serial=emulator-5556
pid=
acl_changed=0
cleanup() {
  local code=$?
  trap - EXIT
  if [[ $code != 0 ]]; then
    "$adb" devices | sed -n "/^${serial}[[:space:]]/p" || true
    if [[ "$stage" == package_service_ready ]]; then
      timeout 8 "$adb" -s "$serial" logcat -d -b crash -t 40 |
        grep -E 'FATAL EXCEPTION|system_server|Caused by:|[A-Za-z]+Exception:' |
        tail -n 12 | cut -c1-225 || true
    fi
    if [[ -s "$boot_log" ]]; then
      grep -Ei "panic|failed|fatal|sys.boot_completed|system_server|boot_progress|adbd" "$boot_log" | tail -n 45 | cut -c1-240 || true
    fi
  fi
  if [[ -n "$pid" ]]; then kill "$pid" 2>/dev/null || true; fi
  "$adb" kill-server >/dev/null 2>&1 || true
  if [[ $acl_changed == 1 ]]; then sudo -n setfacl --restore="$working/kvm.acl"; fi
  exit "$code"
}
trap cleanup EXIT
stage=runner_kvm_access
if [[ ! -r /dev/kvm || ! -w /dev/kvm ]]; then
  for op in getfacl setfacl; do command -v "$op" >/dev/null || { echo "Missing $op on hosted runner"; exit 1; }; done
  getfacl -p /dev/kvm >"$working/kvm.acl"
  sudo -n setfacl -m "u:$(id -un):rw" /dev/kvm
  acl_changed=1
fi
python3 - <<'PY'
import fcntl, os
fd = os.open("/dev/kvm", os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
try:
    assert fcntl.ioctl(fd, 0xAE00, 0) == 12, "Unexpected KVM API"
finally:
    os.close(fd)
PY
stage=official_emulator_tool
if [[ ! -x "$emu" ]]; then
  echo "Installing missing official Android SDK emulator package"
  "$sdkmanager" --sdk_root="$sdk" --install emulator
fi
[[ -x "$emu" ]]
stage=official_emulator_host_linkage
# The SDK launcher configures search paths for its bundled qemu libraries.
# Check only the observed distro library here; verify real linkage through the launcher.
if ! ldconfig -p | grep -F 'libpulse.so.0' >/dev/null; then
  echo "Installing missing libpulse0 from Ubuntu for the official emulator"
  sudo -n apt-get update -qq
  sudo -n env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends libpulse0
fi
ldconfig -p | grep -F 'libpulse.so.0' >/dev/null
stage=official_emulator_tool
"$emu" -version
stage=official_acceleration_check
check=$("$emu" -accel-check)
printf '%s\n' "$check"
grep -Eq 'KVM.*(usable|can be used)' <<<"$check"
printf '%s\n' 'M03_GUEST_HOST_ACCEL_OK'
stage=official_android_image
pkg='system-images;android-35;google_apis;x86_64' # independent Android 15 control
"$sdkmanager" --sdk_root="$sdk" --install "$pkg"
stage=avd_creation
"$avdmanager" create avd -n m03-ci-kvm -k "$pkg" <<<no
stage=isolated_guest_userdata_capacity
config="$ANDROID_AVD_HOME/m03-ci-kvm.avd/config.ini"
[[ -f "$config" && ! -L "$config" ]]
host_storage_kib=$(df -Pk "$working" | awk 'NR == 2 {print $4}')
[[ "$host_storage_kib" =~ ^[0-9]+$ ]] && (( host_storage_kib >= 7340032 )) || { echo "Insufficient runner disk for disposable Android data"; exit 1; }
sed -i '/^disk\.dataPartition\.size[[:space:]]*=/d' "$config"
printf '\ndisk.dataPartition.size=6144M\n' >> "$config"
printf 'M03_GUEST_STORAGE_CONFIG host_free_kib=%s requested_userdata_mib=6144\n' "$host_storage_kib"
stage=adb_start
listeners=$(ss -H -lnt "( sport = :5037 or sport = :5556 or sport = :5557 )")
[[ -z "$listeners" ]] || { echo "Existing ADB or emulator listener; refusing to launch"; exit 1; }
"$adb" start-server
[[ -z $("$adb" devices | sed -n "2,\$p" | sed "/^$/d") ]]
stage=guest_memory_budget
available=$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)
[[ "$available" =~ ^[0-9]+$ ]] && (( available >= 6291456 )) || { echo "Insufficient hosted memory for a 4096 MiB guest"; exit 1; }
printf "M03_GUEST_MEMORY host_available_kib=%s guest_mib=4096\n" "$available"
stage=boot_android
"$emu" -avd m03-ci-kvm -port 5556 -accel on -memory 4096 -cores 2 -partition-size 6144 -no-window -no-audio -no-snapshot -no-boot-anim -show-kernel -gpu swiftshader >"$boot_log" 2>&1 &
pid=$!
until_seconds=$((SECONDS + 420))
last_state=unseen
while (( SECONDS < until_seconds )); do
  kill -0 "$pid" 2>/dev/null || { echo "Emulator exited before Android boot"; exit 2; }
  if grep -Fq "Kernel panic - not syncing" "$boot_log"; then
    echo "Android kernel panicked before boot; stopping diagnostic without retry"
    exit 4
  fi
  state=$(timeout 5 "$adb" -s "$serial" get-state 2>/dev/null || :)
  [[ -n "$state" ]] || state=unregistered
  if [[ "$state" != "$last_state" ]]; then
    printf "M03_GUEST_ADB_STATE %s\n" "$state"
    last_state=$state
  fi
  boot=$(timeout 6 "$adb" -s "$serial" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || :)
  if [[ "$boot" == 1 ]]; then
    abi=$(timeout 8 "$adb" -s "$serial" shell getprop ro.product.cpu.abilist64 | tr -d '\r')
    [[ ",$abi," == *,x86_64,* ]]
    response=$(timeout 8 "$adb" -s "$serial" shell echo m03-adb-ok | tr -d '\r')
    [[ "$response" == m03-adb-ok ]]
    echo 'M03_GUEST_BOOT_ABI_OK abi=x86_64 adb=true apps_installed=false gameplay=false'

    stage=termux_guest_data
    guest_data_kib=$("$adb" -s "$serial" shell df -Pk /data | tr -d '\r' | awk 'NR == 2 {print $4}')
    [[ "$guest_data_kib" =~ ^[0-9]+$ ]]
    printf 'M03_GUEST_DATA_FREE kib=%s\n' "$guest_data_kib"
    (( guest_data_kib >= 2617344 )) || { echo "Guest data volume cannot fit the apps and candidate"; exit 1; }
    [[ "$GITHUB_REF" == refs/heads/qa/mapid-m03-source-bootstrap ]]
    [[ "$("$adb" devices | sed -n '2,$p' | sed '/^$/d' | cut -f1)" == "$serial" ]]
    [[ "$("$adb" -s "$serial" shell getprop ro.kernel.qemu | tr -d '\r')" == 1 ]]

    stage=package_service_ready
    stable=0
    previous_pid=
    until_packages=$((SECONDS + 150))
    while (( SECONDS < until_packages )); do
      if probe=$(timeout 8 "$adb" -s "$serial" shell 'getprop sys.boot_completed; pidof system_server; pm path android && pm list packages -3' 2>/dev/null); then
        clean=$(tr -d '\r' <<<"$probe")
        mapfile -t state_lines <<<"$clean"
        server_pid=${state_lines[1]:-}
        if [[ "${state_lines[0]:-}" == 1 && "$server_pid" =~ ^[0-9]+$ && "${state_lines[2]:-}" == package:/* ]]; then
          if [[ "$server_pid" == "$previous_pid" ]]; then stable=$((stable + 1)); else stable=1; fi
          previous_pid=$server_pid
          if (( stable >= 4 )); then break; fi
        else
          stable=0
          previous_pid=
        fi
      else
        stable=0
        previous_pid=
      fi
      sleep 5
    done
    (( stable >= 4 )) || { echo "Android package manager did not stabilize after guest boot"; exit 5; }
    fresh=$("$adb" -s "$serial" shell pm list packages -3)
    [[ -z "$(tr -d '\r' <<<"$fresh")" ]]
    echo 'M03_GUEST_PACKAGE_SERVICE_STABLE checks=4 empty=true'

    stage=official_termux_only
    [[ "$GITHUB_REF" == refs/heads/qa/mapid-m03-source-bootstrap ]]
    [[ "$("$adb" devices | sed -n '2,$p' | sed '/^$/d' | cut -f1)" == "$serial" ]]
    [[ "$("$adb" -s "$serial" shell getprop ro.kernel.qemu | tr -d '\r')" == 1 ]]
    shopt -s nullglob
    apk_files=("$RUNNER_TEMP"/mapid-termux-asset.*/termux-app_v0.118.3+github-debug_x86_64.apk)
    [[ ${#apk_files[@]} == 1 ]]
    apk=${apk_files[0]}
    printf '%s  %s\n' 3550e61f4d9eb49b712fd1bd9519dc37085a4d8eb597c57a340f0a64859b7144 "$apk" |
      sha256sum --check --status
    timeout 90 "$adb" -s "$serial" install "$apk"
    [[ "$("$adb" -s "$serial" shell pm list packages -3 | tr -d '\r')" == package:com.termux ]]
    "$adb" -s "$serial" shell dumpsys package com.termux | grep -E 'versionName=0\.118\.3[[:space:]]*$' >/dev/null
    echo 'M03_OFFICIAL_TERMUX_INSTALLED guest_only=true launch_pending=true'
    stage=termux_front_door
    termux_activity=$("$adb" -s "$serial" shell cmd package resolve-activity --brief \
      -a android.intent.action.MAIN -c android.intent.category.LAUNCHER com.termux | tr -d '\r' | tail -n 1)
    [[ "$termux_activity" =~ ^com\.termux/[A-Za-z0-9._]+$ ]]
    timeout 25 "$adb" -s "$serial" shell am start -W -a android.intent.action.MAIN \
      -c android.intent.category.LAUNCHER -n "$termux_activity" | tee "$working/termux-front-door.log"
    grep -Eq '^Status: ok' "$working/termux-front-door.log"
    stage=termux_visible_terminal
    focus=
    ui_ready=0
    ui_path=/data/local/tmp/mapid-termux-ui.xml
    deadline=$((SECONDS+85))
    while (( SECONDS < deadline )); do
      activity=$(timeout 8 "$adb" -s "$serial" shell dumpsys activity activities 2>/dev/null || true)
      windows=$(timeout 8 "$adb" -s "$serial" shell dumpsys window windows 2>/dev/null || true)
      focus=$(printf '%s\n%s\n' "$activity" "$windows" |
          grep -E 'topResumedActivity=.*com\.termux/|mResumedActivity=.*com\.termux/|mCurrentFocus=.*com\.termux/' |
          head -n 1 || true)
      if timeout 12 "$adb" -s "$serial" shell uiautomator dump "$ui_path" >/dev/null 2>&1; then
        ui=$(timeout 6 "$adb" -s "$serial" shell cat "$ui_path" 2>/dev/null || true)
        if [[ -z "$focus" && "$windows" == *GrantPermissionsActivity* && ! -e "$working/notification-denied" ]]; then
          button=$(printf '%s' "$ui" | python3 -c '
import re,sys
import xml.etree.ElementTree as ET
raw = sys.stdin.read(280000)
if not raw.startswith("<?xml") or "<!DOCTYPE" in raw: raise SystemExit(1)
allowed = {"com.android.permissioncontroller", "com.google.android.permissioncontroller"}
nodes = [n.attrib for n in ET.fromstring(raw).iter("node") if n.get("package") in allowed]
messages = [a for a in nodes if a.get("resource-id") == "com.android.permissioncontroller:id/permission_message"
            and a.get("text") == "Allow Termux to send you notifications?"]
choices = [a for a in nodes if a.get("resource-id") == "com.android.permissioncontroller:id/permission_deny_button"
           and a.get("text", "").replace(chr(8217), chr(39)) == "Don"+chr(39)+"t allow"
           and a.get("enabled") == "true" and a.get("clickable") == "true"]
if len(messages) != 1 or len(choices) != 1: raise SystemExit(1)
m = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", choices[0].get("bounds", ""))
if m is None: raise SystemExit(1)
x1,y1,x2,y2 = map(int,m.groups())
if not (0<=x1<x2<=3000 and 0<=y1<y2<=3000): raise SystemExit(1)
print((x1+x2)//2,(y1+y2)//2)
' 2>/dev/null || true)
          if [[ "$button" =~ ^([0-9]+)[[:space:]]+([0-9]+)$ ]]; then
            "$adb" -s "$serial" shell input tap "${BASH_REMATCH[1]}" "${BASH_REMATCH[2]}"
            printf '%s\n' denied > "$working/notification-denied"
            echo 'M03_TERMUX_OPTIONAL_NOTIFICATION_DENIED guest_only=true'
          fi
        fi
        if [[ -n "$focus" ]] &&
           [[ "$ui" == *'class="com.termux.view.TerminalView"'* || "$ui" == *'resource-id="com.termux:id/terminal_view"'* ]]; then
          ui_ready=1
          break
        fi
      fi
      sleep 3
    done
    if [[ -n "$focus" ]]; then
      printf 'M03_OFFICIAL_TERMUX_FOREGROUND_OK scope=discardable resumed="%s"\n' "$focus"
    fi
    if (( ui_ready == 1 )); then
      echo 'M03_OFFICIAL_TERMUX_TERMINAL_VIEW_OK terminal_command=false source_installed=false'
    else
      echo 'M03_OFFICIAL_TERMUX_TERMINAL_VIEW_NOT_PROVEN terminal_command=false source_installed=false'

      printf '%s\n%s\n' "$activity" "$windows" |
        grep -E 'topResumedActivity=|mResumedActivity=|mCurrentFocus=|mFocusedApp=' |
        head -n 16 | cut -c1-245 || true
      if [[ -n "${ui:-}" ]]; then
        printf '%s' "$ui" | python3 -c '
import json, sys
import xml.etree.ElementTree as ET
raw = sys.stdin.read(280000)
if not raw.startswith("<?xml") or "<!DOCTYPE" in raw:
    raise SystemExit(1)
allowed = {"android", "com.android.systemui", "com.google.android.permissioncontroller",
           "com.android.permissioncontroller", "com.termux", "com.google.android.setupwizard"}
seen = [(n.get("package"), n.get("resource-id", "")[:100],
         (n.get("text") or n.get("content-desc") or "")[:100])
        for n in ET.fromstring(raw).iter("node") if n.get("package") in allowed]
print("M03_TERMUX_GUEST_UI " + json.dumps(seen[:30], ensure_ascii=True))
' || true
      fi
      timeout 8 "$adb" -s "$serial" logcat -d -b crash -t 30 |
        grep -E 'FATAL EXCEPTION|Process: com\.termux|Caused by:' | tail -n 12 | cut -c1-240 || true
      exit 6
    fi

    stage=termux_official_dependencies
    token=$(python3 -c 'import secrets; print("M03DEPS_" + secrets.token_hex(10))')
    python3 - "$adb" "$serial" "$token" <<'PY'
import re
import shlex
import subprocess
import sys
adb, serial, token = sys.argv[1:]
if serial != "emulator-5556" or not re.fullmatch(r"M03DEPS_[0-9a-f]{20}", token):
    raise SystemExit("unexpected dependency smoke target")
line = ("pkg install -y python git && python --version && git --version && "
        "/system/bin/log -p i -t MapIDTermux " + token)
subprocess.run([adb, "-s", serial, "shell", "input text " + shlex.quote(line.replace(" ", "%s"))],
               check=True, timeout=25)
subprocess.run([adb, "-s", serial, "shell", "input", "keyevent", "66"], check=True, timeout=10)
PY
    deadline=$((SECONDS+185))
    while (( SECONDS < deadline )); do
      log=$("$adb" -s "$serial" logcat -b main -d -s MapIDTermux:I '*:S' 2>/dev/null || true)
      if grep -F "$token" <<<"$log" >/dev/null; then
        echo 'M03_TERMUX_OFFICIAL_DEPENDENCIES_OK python=true git=true source_installed=false'
        stage=termux_code_only_entry
        python3 qa/mapid_lab/android_m03_termux_source_transfer.py "$adb"
        stage=termux_storage_prompt_observation
        focus=$("$adb" -s "$serial" shell dumpsys activity activities |
          grep -E 'topResumedActivity=.*com\.termux/|mResumedActivity=.*com\.termux/' | head -n 1 || true)
        [[ -n "$focus" ]]
        "$adb" -s "$serial" shell input text termux-setup-storage
        "$adb" -s "$serial" shell input keyevent 66
        sleep 4
        "$adb" -s "$serial" shell uiautomator dump "$ui_path"
        "$adb" -s "$serial" shell cat "$ui_path" | python3 -c '
import json,sys
import xml.etree.ElementTree as ET
raw=sys.stdin.read(280000)
if not raw.startswith("<?xml") or "<!DOCTYPE" in raw: raise SystemExit(1)
allowed={"android","com.termux","com.android.permissioncontroller","com.google.android.permissioncontroller",
         "com.android.settings","com.google.android.settings"}
labels=[(a.get("package"), a.get("resource-id","")[:100],
          (a.get("text") or a.get("content-desc") or "")[-150:])
         for a in ET.fromstring(raw).iter("node") if a.get("package") in allowed]
print("M03_TERMUX_STORAGE_SCREEN " + json.dumps(labels[:40],ensure_ascii=True))
'
        echo 'M03_TERMUX_STORAGE_OBSERVED grant_clicked=false source_installed=false'
        exit 0
      fi
      sleep 5
    done
    echo 'M03_TERMUX_OFFICIAL_DEPENDENCIES_NOT_PROVEN source_installed=false'
    if timeout 12 "$adb" -s "$serial" shell uiautomator dump "$ui_path" >/dev/null 2>&1; then
      "$adb" -s "$serial" shell cat "$ui_path" | python3 -c '
import json,sys
import xml.etree.ElementTree as ET
raw=sys.stdin.read(280000)
if not raw.startswith("<?xml") or "<!DOCTYPE" in raw: raise SystemExit(1)
rows=[((a.get("text") or a.get("content-desc") or "")[-2500:]) for a in ET.fromstring(raw).iter("node")
      if a.get("package") == "com.termux" and (a.get("text") or a.get("content-desc"))]
print("M03_TERMUX_DEPENDENCY_SCREEN " + json.dumps(rows[-10:],ensure_ascii=True))
' || true
    fi
    exit 7
  fi
  sleep 5
done
echo "Timed out waiting for Android boot"
exit 3
