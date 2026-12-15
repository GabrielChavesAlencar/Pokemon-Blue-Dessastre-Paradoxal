# Paldea opening: POCO original audio candidate

This isolated, source-only overlay targets the exact active eleven-map `BluePocoPaldeaNative` adapter from `da66aea0ea72e594ebdcd1a7b0dba73321a02499`; it neither deploys to Android nor changes the save, encounters, title, travel, or other regions.

| MapIDs | SV cue |
|---|---|
| 8000 | 004 Cabo Poco |
| 8001 / 8003 | 026 Los Platos |
| 8002 | 028 Mesagoza |
| 8012–8014 | 027 South Province walking |
| 8027 | 003 Home |
| 8028 | 009 Poco Path |
| 8029 | 015 cove traverse (candidate adaptation of original scripted traversal as field cue) |
| 8031 | 032 Academy |

Poco Path natural wild 010, South Province natural wild 021, wild victory 011. Generic Trainer battle 039 and victory 040. The [SV catalog](https://www.enls.eu/prelooped/album/?game=SV) establishes these track indices. Nemona 007, Arven 019, and cave battles 016 are not bound by map-ID guessing. When those exact actor/event bindings are separately verified, preserve/delegate actual scripted cues or use a separately authenticated adapter. Existing per-map explicit cues and mutes, pending battle/victory script cues, known Paldea battle cues, and deliberate silence retain priority. Built-in generic foreign defaults with no explicit override are replaced only within the defined Paldea scope. Battle audio does not create encounters. Any additional encounter maps require an authored explicit allowlist. No gym, campaign-wide or DLC audio claim.

After existing POCO audio overlays and after successful native Paldea bind plus entries, before the first game-map setup, load the SHA-pinned candidate Ruby file and call `BluePocoPaldeaAudio.install!(port_crypto, pins)`. The isolated package's trusted cue manifest must pin original OGG bytes by numeric indices `3 4 9 10 11 15 21 26 27 28 32 39 40`; filenames are `Audio/BGM/Blue_Paldea_SV_NNN.ogg`. If any pin, OggS signature, exact native owner, or required implementation hook is missing, report not ready and install no audio hooks. No original media included here. Keep the old package as a rollback, use a test-only clone and disposable save, and verify working original overworld, early/wild Southern battles, and return to overworld. Actual playback in JoiPlay is not validated by the Ruby fixture.

Source seams: archived POCO `6cb753e6f3b2bd5835b89a03ca71e958193d6bf5` files `blue-mapid-poco-av/Audio.rb` and `blue-unova-poco/BattleAudio.rb` show the exact `BlueMusic.apply_map`, runtime/private resolver and relative victory-audio conventions. The archived v6 boot `dd189222d8495457a0a7b667a89eac5fcce8792e` identifies loading and seal order.
