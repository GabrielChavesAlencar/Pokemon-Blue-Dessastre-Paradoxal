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

Original wild 010 on all eleven authored maps if a battle occurs, with South Province natural wild 021 and wild victory 011. Generic Trainer battle 039 and victory 040. The [SV catalog](https://www.enls.eu/prelooped/album/?game=SV) establishes these track indices. Only the signed v2 Story.rb opponents on exact maps get named cues, matching single NPCTrainer type and name: Nemona 007 on 8000/8012 and Arven 019 on 8028. The cave story stages Houndoom without starting its battle, so special battle track 016 is not bound. Existing per-map explicit cues and mutes, pending battle/victory script cues, known Paldea battle cues, and deliberate silence retain priority. Built-in generic foreign defaults with no explicit override are replaced only within the defined Paldea scope. Battle audio does not create encounters. Any additional encounter maps require an authored explicit allowlist. No gym, campaign-wide or DLC audio claim.

After existing POCO audio overlays and after successful native Paldea bind plus entries, before the first game-map setup, load the SHA-pinned candidate Ruby file and call `BluePocoPaldeaAudio.install!(port_crypto, pins)`. The isolated package's trusted cue manifest must pin original OGG bytes by numeric indices `3 4 7 9 10 11 15 19 21 26 27 28 32 39 40`; filenames are `Audio/BGM/Blue_Paldea_SV_NNN.ogg`. The candidate does not classify non-Paldea names explicitly set by scripted nextBattle values as generic fallback: no such assignment was found in the sealed Paldea Story.rb. Installed game/session scripts outside that file were not collectively audited. If any pin, OggS signature, exact native owner, or required implementation hook is missing, report not ready and install no audio hooks. No original media included here. Keep the old package as a rollback, use a test-only clone and disposable save, and verify working original overworld, early/wild Southern battles, and return to overworld. Actual playback in JoiPlay is not validated by the Ruby fixture.

Source seams: archived POCO `6cb753e6f3b2bd5835b89a03ca71e958193d6bf5` files `blue-mapid-poco-av/Audio.rb` and `blue-unova-poco/BattleAudio.rb` show the exact `BlueMusic.apply_map`, runtime/private resolver and relative victory-audio conventions. The archived v6 boot `dd189222d8495457a0a7b667a89eac5fcce8792e` identifies loading and seal order.
