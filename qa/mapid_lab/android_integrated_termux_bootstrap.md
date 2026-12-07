# Standalone Termux entry (unpublished QA template)

This file does not stage, copy, compile, install, or publish the Android
game directly. Do not deliver the template to the user: its revision is
deliberately unset. The owning installer first integrates its core CLI,
tests the exact candidate, then stamps the exact official project commit
into a separate reviewed bootstrap copy.

After that cutover, the user repeats the same command in Termux:

```sh
python /storage/emulated/0/Download/ATUALIZAR-MAPID-ANDROID.py
```

The bootstrap only requires Python and Git. The core still owns the game
source dependencies, USB/device choices, storage permissions and actual
status. With a fresh compatible core, the first invocation prepares its
temporary workshop. If it asks the user to open a specific Game.exe in
JoiPlay, repeat the exact command afterwards. It does not bypass any
manual native test or invent installation success.

The only Git URL is the official project origin. Each pinned commit uses
`$HOME/.cache/BlueMapID-Android-Integrado-bootstrap/<revision>/project`.
The adjacent private `bootstrap-owner.json` binds schema 1, channel
`android-mapid-integrated-bootstrap`, official origin and exact revision.
A private revision lock covers the invocation. Tracked/ignored/untracked
changes, an indirect path, wrong origin, or a different revision fail
without overwriting the working tree. A checkout restarted after download
can use its already-fetched commit. No alternate URL or full-clone fallback.

The private, exact shallow checkout runs the official module:

```text
python -E -s -B -u -m qa.mapid_lab.android_integrated_termux_launcher REV --bootstrap-protocol 1 --project-cache AUTHENTICATED_PROJECT_DIRECTORY
```

The core independently validates the checkout and attaches an exact
local worktree for its internal disposable session. The bootstrap never
performs a second fetch to compensate for an old core and never touches a
stable game or save. The synthetic harness proves initial prepare intent
and a subsequent finish intent with one shallow local-fixture fetch. It
does not validate Termux, JoiPlay, FUSE, a native compile, or final
installation on a real Android device.
