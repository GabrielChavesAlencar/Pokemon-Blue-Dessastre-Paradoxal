"""Reference the pinned Kanto placeholders without importing new images."""
from source_inventory import git_blob, require

PINS={
    "Graphics/Characters/NPC_FRLG_Lass.png":("7edcf29025f696a979eaf49e446ac29dfca8787f",7570),
    "Graphics/Trainers/KANTOIAN_FRLG_LASS.png":("07ae026cdd525bf1ef0abc98474dac9eadaed4b0",2537),
    "Graphics/Characters/NPC_LGPE_Super_Nerd.png":("f552f247ac530fec2cf6b1280f984ee14cc2b6b6",7598),
    "Graphics/Trainers/KANTOIAN_LGPE_SUPER_NERD.png":("536b9a8d5421e3c5cbaab5751ae6e4b3ebbffadf",2625),
}
ACTORS={
    b"NPC_B1W1_Bianca":(b"NPC_FRLG_Lass",{4000,4004,4047,4078}),
    b"NPC_B1W1_Cheren":(b"NPC_LGPE_Super_Nerd",{4000,4004}),
}

def attest_art(game):
    for rel,(blob,size) in PINS.items():
        require(len(blob)==40 and all(c in "0123456789abcdef" for c in blob),
                "invalid pinned Git blob format: "+rel)
        path=game/rel
        require(path.is_file() and not path.is_symlink(),"placeholder not in original source: "+rel)
        payload=path.read_bytes()
        require(len(payload)==size and git_blob(payload)==blob,"placeholder changed in the runtime: "+rel)


def substitute_map_art(world,number,counts):
    for event in world.attrs["@events"].values():
        for page in event.attrs["@pages"]:
            graphic=page.attrs["@graphic"]
            old=graphic.attrs["@character_name"]
            if old in ACTORS:
                actor,owners=ACTORS[old]
                require(number in owners,"BW1 art outside the approved map scope")
                graphic.attrs["@character_name"]=actor
                counts[old]+=1
