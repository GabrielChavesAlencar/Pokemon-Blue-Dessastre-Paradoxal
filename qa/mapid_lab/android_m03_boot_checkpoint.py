"""Read-only-in-game boot comparison for a disposable MapID profile.

Design only: no device interaction or export. The caller must use the pinned
archive builder and Ruby syntax checks. Neither variant enters the game.
"""
from pathlib import Path
import re
import zlib

from android_m03_inert_observer_assembly import rows_
from android_m03_supervised_archive import LABEL, guard_source
from windows_boot import RubyString, dump, need

KNOWN_PHASE = {"archive": "archive-loaded", "save_bind": "save-bind-ready"}
BOOT = re.compile(r"[0-9a-f]{24}", re.ASCII)
PUBLIC_NONCE = "01" * 12
PUBLIC_TOKEN = "02" * 12
PROOF = "MAPID_M03_BOOT_CHECK_SYNTAX"

def checkpoint(root, token, marker):
    need(marker in KNOWN_PHASE.values(), "unknown checkpoint")
    return f"""
dir = File.join("{root}", "M03-Evidence")
raise "Not the isolated evidence directory" unless File.lstat(dir).directory? &&
  File.realpath(dir) == dir
path = File.join(dir, "boot-check-{token}-{marker}.txt")
File.open(path, File::WRONLY | File::CREAT | File::EXCL, 0600) do |f|
  f.write("M03_BOOT_CHECK {token} {marker} no_gameplay\\n")
end
exit(0)
""".encode("ascii")

def compose(stock, helper, nonce, token, phase, check):
    from hashlib import sha256
    from windows_boot import SCRIPT_SHA
    from android_m03_pinned_save_bind import SAVE_SECTION, rewrite_section

    need(sha256(stock).hexdigest() == SCRIPT_SHA, "unexpected original")
    need(BOOT.fullmatch(nonce) and BOOT.fullmatch(token) and nonce != token, "invalid diagnostic identity")
    need(phase in KNOWN_PHASE, "unknown phase")
    root = f"/storage/emulated/0/Download/BlueMapIDM03-{nonce}"
    rows = rows_(stock)
    index = [i for i,r in enumerate(rows) if r[1] == b"SaveData" and r[0] == SAVE_SECTION]
    need(len(index) == 1 and sum(r[1] == b"Main" for r in rows) == 1, "archive layout changed")
    i = index[0]
    marker = checkpoint(root, token, KNOWN_PHASE[phase])
    guard = guard_source(helper, root, nonce, "new", None)
    if phase == "archive":
        guard += marker
    else:
        row = rows[i]
        body, _ = rewrite_section(zlib.decompress(row[2]), helper, nonce, "new")
        prefix = helper.rstrip() + b"\n\n"
        need(body.startswith(prefix), "expected helper prefix")
        body = body[len(prefix):] + marker
        check(body)
        rows[i] = [*row[:2], RubyString(zlib.compress(body))]
    check(guard)
    ids = {r[0] for r in rows}
    guard_id = max(ids) + 1
    need(guard_id < 2**30, "section ID exceeds known range")
    # Main is disabled as a second safety boundary, even if a checkpoint is not reached.
    for n, row in enumerate(rows):
        if row[1] == b"Main":
            refusal = b'raise "MapID boot check never runs Main"\n'
            check(refusal)
            rows[n] = [*row[:2], RubyString(zlib.compress(refusal))]
    payload = [[guard_id, RubyString(LABEL), RubyString(zlib.compress(guard))]] + rows
    data = b"\x04\x08" + dump(payload)
    need(rows_(data) == payload, "archive verification failed")
    return data

def compile_against_hosted(stock, helper, nonce, token, phase, reference):
    """Accept only Ruby-checked source with exact rebinding of four string contexts."""
    from hashlib import sha256
    from windows_boot import SCRIPT_SHA
    need(reference.get("marker") == PROOF and reference.get("stock_sha256") == SCRIPT_SHA,
         "invalid syntax proof")
    need(phase in KNOWN_PHASE and BOOT.fullmatch(nonce) and BOOT.fullmatch(token)
         and nonce != token and not {nonce, token} & {PUBLIC_NONCE, PUBLIC_TOKEN},
         "invalid private diagnostic identity")
    sources = []
    compose(stock, helper, PUBLIC_NONCE, PUBLIC_TOKEN, phase, sources.append)
    wanted = reference["phases"][phase]
    need([sha256(x).hexdigest() for x in sources] == wanted, "hosted Ruby syntax proof does not match")
    marker = KNOWN_PHASE[phase].encode("ascii")
    a, b = PUBLIC_NONCE.encode("ascii"), PUBLIC_TOKEN.encode("ascii")
    bindings = [
        (b'"/storage/emulated/0/Download/BlueMapIDM03-' + a + b'"', a, nonce.encode("ascii")),
        (b'"' + a + b'"', a, nonce.encode("ascii")),
        (b'"boot-check-' + b + b'-' + marker + b'.txt"', b, token.encode("ascii")),
        (b'"M03_BOOT_CHECK ' + b + b' ' + marker + b' no_gameplay\\n"', b, token.encode("ascii")),
    ]
    expected = []
    for part in sources:
        for literal, before, after in bindings:
            part = part.replace(literal, literal.replace(before, after, 1))
        need(a not in part and b not in part, "unrecognized diagnostic placeholder")
        expected.append(part)
    observed = []
    result = compose(stock, helper, nonce, token, phase, observed.append)
    need(observed == expected, "private diagnostic differs from the Ruby-checked sources")
    return result


def main():
    import argparse
    from hashlib import sha256
    import json
    import subprocess
    from tempfile import TemporaryDirectory
    from android_m03_inert_observer_assembly import compile_check
    from windows_boot import SCRIPT_SHA

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock", type=Path)
    stock = parser.parse_args().stock.read_bytes()
    helper = Path(__file__).with_name("android_m03_explicit_save_root.rb").read_bytes()
    nonce, token = PUBLIC_NONCE, PUBLIC_TOKEN
    proof = {"marker": PROOF, "stock_sha256": SCRIPT_SHA, "phases": {}}
    baseline = rows_(stock)
    for phase, marker in KNOWN_PHASE.items():
        checked = []
        def check(source):
            compile_check(source)
            checked.append(source)
        result = rows_(compose(stock, helper, nonce, token, phase, check))
        need(len(result)==len(baseline)+1 and [r[:2] for r in result[1:]]==[r[:2] for r in baseline], "layout drift")
        changes = {a[1] for a,b in zip(baseline,result[1:]) if a[2]!=b[2]}
        expected = {b"Main", b"SaveData"} if phase=="save_bind" else {b"Main"}
        need(changes == expected, "other stock section changed")
        need(sum(("M03_BOOT_CHECK "+token+" "+marker).encode() in x for x in checked)==1, "checkpoint ambiguous")
        need(b"never runs Main" in zlib.decompress(next(r[2] for r in result if r[1]==b"Main")), "Main must refuse")
        proof["phases"][phase] = [sha256(x).hexdigest() for x in checked]
        compile_against_hosted(stock, helper, "71"*12, "82"*12, phase, proof)
        with TemporaryDirectory() as work:
            run = subprocess.run(["ruby"], cwd=work, input=zlib.decompress(result[0][2]), capture_output=True, timeout=10)
            need(run.returncode==42 and run.stderr.strip()==b"MAPID_M03_SUPERVISED_BOOT_REFUSED"
                 and not run.stdout and not list(Path(work).iterdir()), "non-owned root did not refuse")
    for a,n,t,m in [(stock+b"x",nonce,token,"archive"),(stock,nonce,nonce,"archive"),
                    (stock,nonce,"../../not-owned","archive"),(stock,nonce,token,"live")]:
        try:
            compose(a,helper,n,t,m,compile_check)
        except ValueError:
            continue
        raise AssertionError("invalid input accepted")
    print(json.dumps(proof, sort_keys=True))
    print(json.dumps({"marker":"MAPID_M03_BOOT_CHECKS_HOSTED_OK","modes":list(KNOWN_PHASE),
                      "refusals":6,"native":False,"gameplay":False,"exports":0}, sort_keys=True))

if __name__ == "__main__":
    main()
