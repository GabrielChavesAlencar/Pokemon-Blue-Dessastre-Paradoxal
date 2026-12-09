"""Check the exact handoff allowlist without reading or producing music files."""
from qa.mapid_lab.android_integrated_compile_handoff import allowed
from qa.mapid_lab.android_kanto_overworld_music import MANIFEST
from qa.mapid_lab.android_integrated_compile_receipt import KANTO_MARKERS, KANTO_RUNTIME

if __name__ == "__main__":
    approved = "Audio/BGM/Kanto/1-06. Pallet Town.mp3"
    assert MANIFEST not in KANTO_RUNTIME and MANIFEST not in KANTO_MARKERS
    assert not allowed(MANIFEST, KANTO_RUNTIME)
    assert allowed(MANIFEST, KANTO_RUNTIME | {MANIFEST, approved})
    assert allowed(approved, KANTO_RUNTIME | {MANIFEST, approved})
    assert not allowed("Data/blue-unrelated.txt", KANTO_RUNTIME | {MANIFEST})
    print("MAPID_ANDROID_KANTO_OVERWORLD_TRANSPORT_QA_OK synthetic=true native=false released=false")
