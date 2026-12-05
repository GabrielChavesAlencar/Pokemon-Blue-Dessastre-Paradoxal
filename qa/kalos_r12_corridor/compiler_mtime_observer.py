"""Pure classifier for the parked Kalos R12 991 mtime experiment; no engine access."""
import re

# Exact suffix strings from the pinned DebugConsole/Compiler/PluginManager.
# A GUI build, localized output, or a failed/aborted run can leave no evidence.
ANSI = re.compile(r"\x1b\[[0-9;]*m")
MESSAGES = {
    "game": {"Game data was not compiled": "skipped",
             "Successfully compiled all game data": "compiled"},
    "plugins": {"Plugins were not compiled": "reused",
                "Compiling plugin scripts...": "rebuild_started"},
}


def decisions(chunks):
    """Yield only allowlisted categorical strings, never native log content.

    Call only after the unchanged native nonce and geography receipt pass.
    Plugin rebuild starts before its write; use the post-run cache as a
    separate witness, not merely a 'rebuild_started' line.
    """
    found = {key: [] for key in MESSAGES}
    for chunk in chunks:
        if len(chunk) > 16 * 1024 * 1024:
            raise ValueError("native log too large")
        for line in ANSI.sub("", chunk.decode("utf8", "replace")).splitlines():
            line = line.strip()
            if line.startswith("-> "):
                line = line[3:]
            for key, mapping in MESSAGES.items():
                if line in mapping:
                    found[key].append(mapping[line])
    return {key: ("unknown" if not values else
                  "ambiguous" if len(values) != 1 else values[0])
            for key, values in found.items()}


def check_pbs_threshold(before_a, before_b, time_a, time_b):
    """Require identical full install inventory and exact one-domain mtimes.

    Inputs are the frozen recipe's inventory and independent nanosecond stat
    records (only files, mtime only), sampled at the same pre-native checkpoint.
    Every top-level PBS .txt (a superset of the compiled subset) receives the
    same artificial time in its arm; all Data .dat times remain unchanged.
    """
    if not (before_a and before_a == before_b and
            time_a.keys() == time_b.keys() == before_a.keys()):
        raise ValueError("pre-native paths, bytes, or inventory coverage differ")
    pbs = {p for p in time_a if re.fullmatch(r"PBS/[^/]+\.txt", p, re.I)}
    data = {p for p in time_a if re.fullmatch(r"Data/[^/]+\.dat", p, re.I)}
    if not (pbs and data and {p for p in time_a if time_a[p] != time_b[p]} == pbs):
        raise ValueError("not exclusively top-level PBS mtimes")
    if len({time_a[p] for p in pbs}) != 1 or len({time_b[p] for p in pbs}) != 1:
        raise ValueError("PBS arm times differ within a treatment")
    a = max(time_a[p] for p in pbs) // 1_000_000_000
    b = min(time_b[p] for p in pbs) // 1_000_000_000
    # Put A below even the oldest .dat, and B above even the newest. This
    # spans every nonempty compiler subset without assuming newest overall
    # is the newest recognized table.
    low = min(time_a[p] for p in data) // 1_000_000_000
    high = max(time_a[p] for p in data) // 1_000_000_000
    if not (a + 2 <= low <= high <= b - 2):
        raise ValueError("PBS does not bracket all staged Data mtimes")
    return a, low, high, b
