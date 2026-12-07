from pathlib import Path

p = Path("qa/mapid_lab/android_m03_termux_guest_bootstrap.sh")
original = p.read_text()
start = original.index('line = ("pkg install -y python git')
end = original.index('subprocess.run([adb, "-s", serial', start)
replacement = '''line = ("/system/bin/log -p i -t MapIDTermux BEGIN_" + token +
        "; timeout 145 pkg install -y -o Acquire::Retries=2 -o Acquire::https::Timeout=25 python git"
        " >$HOME/.m03-deps-qa 2>&1; rc=$?;"
        ' if [ "$rc" -eq 0 ]; then python --version && git --version; rc=$?; fi;'
        ' if [ "$rc" -eq 0 ]; then /system/bin/log -p i -t MapIDTermux ' + token +
        '; else reason=other;'
        ' if [ "$rc" -eq 124 ]; then reason=timeout;'
        ' elif grep -Eqi "Could not resolve|Failed to fetch|Connection timed out|Could not connect|TLS connection" $HOME/.m03-deps-qa; then reason=network;'
        ' elif grep -Eqi "not signed|NO_PUBKEY|signatures were invalid" $HOME/.m03-deps-qa; then reason=signature;'
        ' elif grep -Eqi "interrupted|lock" $HOME/.m03-deps-qa; then reason=package_state; fi;'
        ' /system/bin/log -p i -t MapIDTermux FAIL_' + token + '_${rc}_${reason}; fi')
'''
# Do not let a BEGIN/FAIL record satisfy the existing success criterion.
before = '      if grep -F "$token" <<<"$log" >/dev/null; then'
after = '''      if grep -F "FAIL_$token" <<<"$log" >/dev/null; then
        grep -oE "FAIL_${token}_[0-9]+_(timeout|network|signature|package_state|other)" <<<"$log" | tail -1
        exit 7
      fi
      if grep -E ": ${token}$" <<<"$log" >/dev/null; then'''
fallback = "    echo 'M03_TERMUX_OFFICIAL_DEPENDENCIES_NOT_PROVEN source_installed=false'"
diagnostic = '''    if grep -F "BEGIN_$token" <<<"$log" >/dev/null; then
      echo "M03_TERMUX_DEPENDENCY_COMMAND_RECEIVED receipt=false"
    else
      echo "M03_TERMUX_DEPENDENCY_COMMAND_NOT_CONFIRMED receipt=false"
    fi
''' + fallback
if original.count(before) != 1 or original.count(fallback) != 1:
    raise SystemExit("Unexpected dependency harness")
p.write_text((original[:start] + replacement + original[end:]).replace(before, after).replace(fallback, diagnostic))
print("M03_TERMUX_DEPENDENCY_RECEIPT_DIAGNOSTICS_READY")
