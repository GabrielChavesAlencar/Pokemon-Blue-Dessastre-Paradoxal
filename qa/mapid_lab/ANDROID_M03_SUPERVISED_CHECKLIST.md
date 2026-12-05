# M03 JoiPlay: supervised save and cold Continue

Status: hosted preflight passed, native gameplay unproven. This protocol is not an
installer. Do not use a personal save or the installed game directory.

1. With explicit device scope, prepare a new synthetic QA folder under Downloads
   and a separate JoiPlay entry using the already installed RPG Maker (mkxp-z).
   Build only from the authorized pinned sources; no donor binary publication.
   Verify the owner marker, phase archive hashes and empty synthetic save folder.
   First launch uses only the diagnostic archive and must exit before entering
   the game. Read only its exclusive nonce-bound M03-Evidence/ui-preflight.txt.
   Missing report or path refusal ends this round without opening gameplay.
2. Before gameplay, check that the host can observe the RPG Maker runtime process
   (not merely the launcher) over the previously authorized USB ADB connection.
   Restrict sampling to the package and, once matched, the engine PID reported by
   the nonce-bound observer. Pair that PID with the kernel process start time
   while it is still alive, and record the observed absence of the runtime after
   normal close. A stale PID, permission denial, ambiguous process, disconnected
   USB or absence inferred from file transfer is not a valid witness. Never
   root the device, alter app settings, or collect bulk logs.
3. On the same isolated entry, start at map 999, (10,6). Face east from (11,6)
   and use Action on the forward door. The next five doors are reached from
   (3,6) by walking to (11,6) and pressing Action facing east. In 10000, stop
   at (5,6), face north and press Action to turn on event 3's self-switch A.
   Save using the pause menu. Read the synthetic slot hash only, not its contents.
4. After exit and confirmed absence of the runtime, replace only the owned
   Scripts.rxdata with the Continue build bound to that slot hash. Recheck
   immutable files, new archive hash, and slot hash. Reopen the same JoiPlay
   entry, establish the new runtime PID/start time, and use title Continue.
   Require the same slot hash, map 10000, position (5,6), and self-switch A on.
5. Verify raw receipts and host observations independently before using
   verify_android_cold_continue.py with --manifest-pair. The CLI checks
   consistency; it never declares that a test was native. Test return to 999
   and full supported updater/plug-in behavior separately. A plug-in-free
   proof alone is not a release condition.

The personal installation stays untouched. No broad ADB commands, file uploads
of saves, or new release links are part of the diagnostic.
