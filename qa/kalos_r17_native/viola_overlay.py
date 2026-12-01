"""Detach the real Viola NPC and trainer PBS for a throwaway native battle."""
from pathlib import Path
import struct
import sys

from build_johto_events import EVENT_CLASSES
from dry_overlay import BASE_INDEX,digest,need,read
from kalos_opening_battle_data import bind_battles,trainer_pbs_fragments
from server.ruby_marshal import loads
from stage import serialize

GEOMETRY="KALOS_R03_SANTALUNE_GYM_NATIVE_OK:3_MAPS_4_TRANSFERS_120_STEPS_2_CLOSED"


def stage(base, prior, out):
    base,prior=(p.resolve(strict=True) for p in (base,prior))
    out=out.absolute()
    need(base.name=="BlueFontes" and prior.name=="kalos-santalune-corridor-overlay" and
         out.name=="kalos-viola-battle-overlay" and base.parent==prior.parent==out.parent and not out.exists(),
         "Only the original game recipe and its own proven Santalune fixture")
    orig=read(base,"Data/MapInfos.rxdata")
    need(digest(orig)==BASE_INDEX and read(prior,"native-proof.txt").decode("ascii")==GEOMETRY,
         "Exact original Santalune proof is required")
    infos=loads(orig)
    staged=loads(read(prior,"MapInfos.rxdata"))
    need(set(staged)-set(infos)=={297,298,299} and all(staged[k]==v for k,v in infos.items()),"Wrong prior maps")
    names={p.name.casefold() for p in (base/"Data").iterdir()}
    need(not names & {"map297.rxdata","map298.rxdata","map299.rxdata"},"Occupied scratch maps")
    files={n:read(prior,n) for n in ("MapInfos.rxdata","Map297.rxdata","Map298.rxdata","Map299.rxdata")}
    gym=loads(files["Map299.rxdata"])
    a=gym.attrs
    need((a["@width"],a["@height"])==(23,20) and set(a["@events"])=={1},"Not the authored city Gym")
    palette=loads(read(base,"Data/Tilesets.rxdata"))[a["@tileset_id"]].attrs
    passage=palette["@passages"].data
    tiles=[t for (t,) in struct.iter_unpack("<H",a["@data"].data[20:])]
    need(not any(tiles[23*20:]),"The authored Gym has regular single-layer tiles")
    walkable={(i%23,i//23) for i,t in enumerate(tiles[:23*20]) if struct.unpack_from("<H",passage,20+2*t)[0]&15==0}
    note=None
    for graphic in ("Object sign","sign","Object ball"):
        p=base/f"Graphics/Characters/{graphic}.png"
        if p.is_file() and read(base,p.relative_to(base)).startswith(b"\x89PNG\r\n\x1a\n"):
            note=graphic
            break
    need(note,"No installed neutral material for fixture NPC action")
    binds=bind_battles(gym,"GINASIO",walkable,[{"standing":[11,18],"trigger":[11,19]}],note)
    need(any(row=={"event":211,"tile":(11,2),"name":"KALOS_VIOLA"} for row in binds),"Authored Viola missing")
    files["Map299.rxdata"]=serialize(gym,EVENT_CLASSES)
    files.update(trainer_pbs_fragments(base))
    qa=Path(__file__).resolve().parent
    files["KalosOpeningStory.rb"]=read(qa,"KalosOpeningStory.rb")
    need(set(files)=={"MapInfos.rxdata","Map297.rxdata","Map298.rxdata","Map299.rxdata",
                      "PBS/trainers_kalos_opening.txt","PBS/trainer_types_kalos_opening.txt",
                      "KalosOpeningBattle.rb","KalosOpeningStory.rb"},"Unexpected fixture payload")
    for rel in files:
        if rel.startswith("PBS/"):
            need(not (base/rel).exists() and not (base/rel).is_symlink(),"Trainer fragment already installed")
    out.mkdir()
    (out/"PBS").mkdir()
    for name,body in files.items():
        (out/name).write_bytes(body)
    need(read(base,"Data/MapInfos.rxdata")==orig,"Source changed")
    print("KALOS_VIOLA_PRODUCTION_EVENT_PBS_OVERLAY_ONLY")


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
