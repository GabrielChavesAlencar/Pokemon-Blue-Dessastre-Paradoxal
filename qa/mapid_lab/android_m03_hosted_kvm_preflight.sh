#!/usr/bin/env bash
# Official GitHub-hosted disposable VM only. No APK, game or secret access.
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
export ANDROID_ADB_SERVER_PORT=5048
mkdir -- "$ANDROID_AVD_HOME" "$ANDROID_USER_HOME"
boot_log="$working/emulator.log"
serial=emulator-5556
pid=
acl_changed=0
cleanup() {
  local code=$?
  trap - EXIT
  if [[ $code != 0 && -s "$boot_log" ]]; then tail -n 65 "$boot_log"; fi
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
qemu="$sdk/emulator/qemu/linux-x86_64/qemu-system-x86_64"
[[ -x "$qemu" ]]
links=$(ldd "$qemu")
if grep -Eq 'libpulse\.so\.0[[:space:]]+=>[[:space:]]+not found' <<<"$links"; then
  echo "Installing missing libpulse0 from Ubuntu for the official emulator"
  sudo -n apt-get update -qq
  sudo -n env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends libpulse0
  links=$(ldd "$qemu")
fi
if grep -q 'not found' <<<"$links"; then
  grep 'not found' <<<"$links" >&2
  exit 1
fi
stage=official_emulator_tool
"$emu" -version
stage=official_acceleration_check
check=$("$emu" -accel-check)
printf '%s\n' "$check"
grep -Eq 'KVM.*(usable|can be used)' <<<"$check"
printf '%s\n' 'M03_GUEST_HOST_ACCEL_OK'
stage=official_android_image
pkg='system-images;android-36.1;google_apis;x86_64'
"$sdkmanager" --sdk_root="$sdk" --install "$pkg"
stage=avd_creation
"$avdmanager" create avd -n m03-ci-kvm -k "$pkg" <<<no
stage=adb_start
"$adb" start-server
stage=boot_android
"$emu" -avd m03-ci-kvm -port 5556 -accel on -no-window -no-audio -no-snapshot -no-boot-anim -gpu swiftshader_indirect >"$boot_log" 2>&1 &
pid=$!
until_seconds=$((SECONDS + 420))
while (( SECONDS < until_seconds )); do
  kill -0 "$pid" 2>/dev/null || { echo "Emulator exited before Android boot"; exit 2; }
  boot=$(timeout 6 "$adb" -s "$serial" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || :)
  if [[ "$boot" == 1 ]]; then
    abi=$(timeout 8 "$adb" -s "$serial" shell getprop ro.product.cpu.abilist64 | tr -d '\r')
    [[ ",$abi," == *,x86_64,* ]]
    response=$(timeout 8 "$adb" -s "$serial" shell echo m03-adb-ok | tr -d '\r')
    [[ "$response" == m03-adb-ok ]]
    echo 'M03_GUEST_BOOT_ABI_OK abi=x86_64 adb=true apps_installed=false gameplay=false'
    exit 0
  fi
  sleep 5
done
echo "Timed out waiting for Android boot"
exit 3
