#!/usr/bin/env bash
# Inspect the maintainer's versioned GitHub-only APK for isolated emulator QA.
# Do not install it here, copy it to the user's phone, or export it.
set -eEuo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${RUNNER_ENVIRONMENT:-}" == github-hosted &&
   "${RUNNER_OS:-}" == Linux && "${RUNNER_ARCH:-}" == X64 &&
   "${GITHUB_REPOSITORY:-}" == GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal &&
   "${GITHUB_REF:-}" == refs/heads/qa/mapid-m03-source-bootstrap ]]
sdk=${ANDROID_SDK_ROOT:-${ANDROID_HOME:?Android SDK missing}}
jar="$sdk/build-tools/36.0.0/lib/apksigner.jar"
[[ -f "$jar" ]] || sdkmanager --sdk_root="$sdk" --install 'build-tools;36.0.0'
printf '%s  %s\n' 3716d9311e55d2b0918a2fd9d54ba9e406c5f6abeea700b287f11259bc163dec "$jar" |
  sha256sum --check --status
work=$(mktemp -d "${RUNNER_TEMP:?}/mapid-termux-asset.XXXXXXXX")
fetch() {
  curl --proto '=https' --proto-redir '=https' --tlsv1.2 --retry 2 --max-time 90 \
       --location --fail --silent --show-error "$1" -o "$2"
}
base=https://github.com/termux/termux-app/releases/download/v0.118.3
leaf='termux-app_v0.118.3+github-debug_x86_64.apk'
encoded='termux-app_v0.118.3%2Bgithub-debug_x86_64.apk'
fetch "$base/termux-app_v0.118.3%2Bgithub-debug_sha256sums" "$work/checksums"
fetch "$base/$encoded" "$work/$leaf"
[[ $(stat -c '%s' "$work/$leaf") == 35189933 ]]
expected=$(awk -v f="$leaf" '$2 == f || $2 == "*" f {print $1}' "$work/checksums")
[[ "$expected" == 3550e61f4d9eb49b712fd1bd9519dc37085a4d8eb597c57a340f0a64859b7144 ]]
printf '%s  %s\n' "$expected" "$work/$leaf" | sha256sum --check --status
java -jar "$jar" verify --print-certs "$work/$leaf" > "$work/signature.txt"
grep -xF 'Signer #1 certificate SHA-256 digest: b6da01480eefd5fbf2cd3771b8d1021ec791304bdd6c4bf41d3faabad48ee5e1' "$work/signature.txt"
if grep -qF 'Signer #2 certificate SHA-256 digest:' "$work/signature.txt"; then exit 1; fi
python3 - "$work/$leaf" <<'PY'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    assert "AndroidManifest.xml" in z.namelist()
    assert any(p.startswith("lib/x86_64/") and p.endswith(".so") for p in z.namelist())
PY
echo "M03_TERMUX_OFFICIAL_GITHUB_ASSET_QA_OK version=0.118.3 abi=x86_64 release_sha256=$expected installed=false exported=false"
