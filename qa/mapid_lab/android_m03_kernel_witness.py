"""Parse evidence already collected from the exact QA runtime PID. No ADB I/O."""
import re

NONCE = re.compile(rb"[a-f0-9]{24}")
DECIMAL = re.compile(rb"[1-9][0-9]{0,11}")
PROCESS = re.compile(rb"[a-zA-Z0-9_.]+(?::[a-zA-Z0-9_]+)?")


def witness(receipt, stat, cmdline, *, expected_run, expected_boot, expected_mode, process_name):
    if any(type(arg) is not bytes for arg in
           (receipt, stat, cmdline, expected_run, expected_boot, expected_mode, process_name)):
        raise ValueError("invalid evidence type")
    if (not NONCE.fullmatch(expected_run) or not NONCE.fullmatch(expected_boot)
            or expected_run == expected_boot or expected_mode not in (b"new", b"continue")
            or not PROCESS.fullmatch(process_name) or len(process_name) > 150):
        raise ValueError("invalid pinned witness parameters")
    match = re.fullmatch(rb"([a-f0-9]{24}),([a-f0-9]{24}),([1-9][0-9]{0,11}),(new|continue)\n", receipt)
    if not match or (match[1], match[2], match[4]) != (expected_run, expected_boot, expected_mode):
        raise ValueError("boot receipt not bound to this run")
    pid = match[3]
    if not 0 < len(stat) <= 4096 or b"\n" in stat.rstrip(b"\n") or not stat.startswith(pid + b" ("):
        raise ValueError("unexpected kernel PID")
    tail = stat.rpartition(b") ")[2].split()
    # Field 22 is index 19 after the parenthesized comm (fields 1 and 2).
    if len(tail) <= 19 or tail[0] not in (b"R", b"S", b"D", b"I", b"T", b"t") or not DECIMAL.fullmatch(tail[19]):
        raise ValueError("process is not live or kernel start time unavailable")
    if not 0 < len(cmdline) <= 4096 or not cmdline.endswith(b"\x00") or cmdline.split(b"\x00", 1)[0] != process_name:
        raise ValueError("not the expected Android runtime process")
    return {"pid": int(pid), "start_ticks": int(tail[19])}
