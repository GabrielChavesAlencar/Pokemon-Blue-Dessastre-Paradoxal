#!/usr/bin/env bash
# Official GitHub-hosted disposable VM only. Official signed APK install and isolated preview staging; no game launch.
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
  sudo -n env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends libpulse0 tesseract-ocr tesseract-ocr-eng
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

    stage=signed_pair_install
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

    stage=signed_pair_install
    pair="$RUNNER_TEMP/m03-guest-official-copy/output"
    [[ -d "$pair" && "$(realpath "$pair")" == "$pair" ]]
    printf '%s  %s\n' \
      9adcd60012a2369fabd48d16d115791159b605508fe459485fc9d9fa7d16012c "$pair/joiplay.apk" \
      40a1e4ba5e327278c596da29fa33e5cc3f9a53fa56b58fecb8242394827e4236 "$pair/rpgmaker.apk" | sha256sum --check --status
    timeout 90 "$adb" -s "$serial" install "$pair/joiplay.apk"
    timeout 90 "$adb" -s "$serial" install "$pair/rpgmaker.apk"
    installed_pkgs=$("$adb" -s "$serial" shell pm list packages -3 | tr -d '\r' | sort)
    expected_pkgs=$(printf '%s\n' package:cyou.joiplay.joiplay package:cyou.joiplay.runtime.rpgmaker | sort)
    [[ "$installed_pkgs" == "$expected_pkgs" ]]
    "$adb" -s "$serial" shell dumpsys package cyou.joiplay.joiplay | grep -E 'versionName=1\.21\.000(-patreon)?[[:space:]]*$' >/dev/null
    "$adb" -s "$serial" shell dumpsys package cyou.joiplay.runtime.rpgmaker | grep -E 'versionName=1\.22\.00(-patreon)?[[:space:]]*$' >/dev/null
    echo 'M03_GUEST_SIGNED_PAIR_INSTALLED packages=2 x86_64=true launched=false exported=false'
    stage=isolated_game_storage
    candidate="$RUNNER_TEMP/m03-playable-qa-native/candidate"
    shopt -s nullglob
    games=("$candidate"/BlueMapID-Android-Preview-*)
    [[ ${#games[@]} -eq 1 ]]
    game=${games[0]}
    name=${game##*/}
    [[ "$name" =~ ^BlueMapID-Android-Preview-[0-9a-f]{24}$ && "$(realpath "$game")" == "$game" ]]
    target="/storage/emulated/0/Download/$name"
    [[ -z "$(ls -A "$game/MapID-Preview-Saves")" ]]
    required_kib=$(du -sk "$game" | cut -f1)
    free_kib=$("$adb" -s "$serial" shell df -Pk /storage/emulated/0 | tr -d '\r' | awk 'NR == 2 {print $4}')
    [[ "$required_kib" =~ ^[0-9]+$ && "$free_kib" =~ ^[0-9]+$ ]]
    (( free_kib >= required_kib + 262144 ))
    "$adb" -s "$serial" shell "test ! -e '$target' && mkdir '$target'"
    tar -cf - -C "$game" . | timeout 240 "$adb" -s "$serial" shell -T "cd '$target' && tar -xf -"
    verify_rel=(Data/Map10000.rxdata Data/MapInfos.rxdata Data/Scripts.rxdata Game.ini mkxp.json)
    for file in "${verify_rel[@]}"; do
      actual=$("$adb" -s "$serial" shell "cd '$target' && sha256sum '$file'" | awk '{print $1}')
      local_sha=$(sha256sum "$game/$file" | awk '{print $1}')
      [[ "$actual" == "$local_sha" ]]
    done
    "$adb" -s "$serial" shell "cd '$target' && test \"\$(pwd -P)\" = '$target' && test -z \"\$(ls -A MapID-Preview-Saves)\""
    echo 'M03_GUEST_STAGED_PREVIEW_OK owner_path=true hashes=5 slots=0 game_launched=false'

    stage=disposable_shared_filesystem_probe
    compiler=
    shopt -s nullglob
    for tool in "$sdk"/ndk/*/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android35-clang; do
      if [[ -x "$tool" ]]; then compiler=$tool; fi
    done
    if [[ -n "$compiler" ]]; then
      fs_probe="$working/m03-shared-rename-probe"
      "$compiler" -Wall -Wextra -Werror -O2 -o "$fs_probe" qa/mapid_lab/android_m03_guest_rename_probe.c -ldl
      probe_guest="/data/local/tmp/m03-shared-rename-probe"
      "$adb" -s "$serial" shell "test ! -e '$probe_guest'"
      "$adb" -s "$serial" push "$fs_probe" "$probe_guest"
      "$adb" -s "$serial" shell "chmod 700 '$probe_guest'"
      if ! timeout 20 "$adb" -s "$serial" shell "$probe_guest"; then
        echo 'M03_ANDROID_SHARED_RENAME_NOT_PROVEN source_installer=false'
      fi
      "$adb" -s "$serial" shell "rm '$probe_guest'"
    else
      echo 'M03_ANDROID_SHARED_RENAME_NOT_PROVEN reason=official_runner_ndk_tool_missing'
    fi
    stage=signed_joiplay_launcher_observation
    if ! /usr/bin/python3 -c 'import PIL' >/dev/null 2>&1; then
      sudo -n apt-get update -qq
      sudo -n apt-get install -y --no-install-recommends python3-pil
    fi
    /usr/bin/python3 -B qa/mapid_lab/android_m03_title_pattern.py "$game"
    M03_HOST_TITLE_ASSETS="$game" /usr/bin/python3 -B qa/mapid_lab/android_m03_guest_observe_joiplay.py "$adb"
    exit 0
  fi
  sleep 5
done
echo "Timed out waiting for Android boot"
exit 3
