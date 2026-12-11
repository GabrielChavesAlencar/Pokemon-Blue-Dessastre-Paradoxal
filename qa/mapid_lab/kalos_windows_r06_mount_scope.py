"""Temporary R06 mount boundary for the hosted Windows gameplay probe; never an installer."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import os

from scripts.mapid_windows.deployment import need, plain
from server.ruby_marshal import loads

BASE = {
    "Data/Map5022.rxdata": "388dff5bfc9051edab1268d35e0169d7e2344b7ee67d396aaa25407b0c433163",
    "Data/Map5106.rxdata": "72408540f221715e6fac2360877469833ef73a8be4bd0c4c74afaf8f3150f211",
    "Data/Map5110.rxdata": "c24f30598ee9a2cfd401f8f164ddb843eb66d7aa9003bdbbc2ce9673ac112b2d",
    "Data/Map5111.rxdata": "aaa93f60e59ef7edaa223280e8c4c375f46718dec19443360e036120c64421de",
    "Data/Map5112.rxdata": "000afde66b33720536a1be302efc07c3cffbae346b1599f164086167b2fe15fc",
    "Data/Map5139.rxdata": "eefbc3f6ff4d194694010cf688dc3961fe6f7b919bc5024ae269718ea7e8e45a",
    "Data/Tilesets.rxdata": "c307746a66ba7dd2bc8b40f3d007028c940aec08daa806ea3f4a3717c7ec1903",
    "Data/blue-mapid-kalos-r05-stage/KalosCamphrier.rb": "4f40d80445471f8a4818483f7f27426e0894a21cc9510fd7d8c6e45ac4ee263b"
}
CANDIDATE = {
    "Data/Map5022.rxdata": "9aeba88afe1129798963d1f90fb1fc12dcbea7524b1449954403181576f4df64",
    "Data/Map5106.rxdata": "1828d7b21493c579d1bdea3591646435994ee7600e6fcf867b80a4e4cf44693a",
    "Data/Map5110.rxdata": "538163997e393b872ee3034077526f2a526bea21260e52597fc3ae758edd2dff",
    "Data/Map5111.rxdata": "fd4dc5120cb298e38b5fd54773154190e2cdfdd85db3b318cd0ccfd2770835b0",
    "Data/Map5112.rxdata": "fa963f48e0aa18ab9a588eee512c9248fe9b67c046dba8ac439c48b37a0d857b",
    "Data/Map5139.rxdata": "b67d421c4c40857823e9f32703adeba09ba8aa611aa9aa1bc8659659ca529faf",
    "Data/Tilesets.rxdata": "84ac2f01bb389f2fbd534464c96a05559babd3df65181befc642c70e52675e4e",
    "Graphics/Tilesets/QA_Kalos_R06_5022.png": "1e99ae46b90d77fb1d17084bf9a29aacb0cb1207b7f5e93b26ef9b3cb32c5220",
    "Graphics/Tilesets/QA_Kalos_R06_5106.png": "06fdfe8283a9eacbe9698a6ec69086bfac0c1f47b245105273f40720acd9a219",
    "Graphics/Tilesets/QA_Kalos_R06_5111.png": "9b424892b6d575c1b767610ff37cd6539c6856d6aa787eb95714ab9b42bb8123",
    "Graphics/Tilesets/QA_Kalos_R06_5112.png": "c2265908b1f8eacb5db54e8bd3c2c81ffe85813ca27f4cbc0c525abf6fd69d92",
    "Graphics/Tilesets/QA_Kalos_R06_5139.png": "d6f465f4b5a1df1c1241603bf30c1e2fc205bdb9fe46f4393c04639a73dbaa62"
}
IDX_SHA = "abed2b5d5968b21443308daf9e3d00575b5841e294bd9dea0baae5b4479ea15b"
PROVIDER_REL = "Data/blue-mapid-kalos-r05-stage/KalosCamphrier.rb"
PROVIDER_SHA = "ec44cc8f4c5d1e002cf23836cbfbf182be7a56eee64c86665d715b91fa40c49e"
MAP_INFOS = "Data/MapInfos.rxdata"
TRAINER = {"Data/trainers.dat":"be0698519ec672aeedd5166a2f546c6aee87758cb11b322eee40a11f2d15defc",
           "Data/trainer_types.dat":"c1bdfc1e46b991d2304d889ff28d2ffd04aa3297777eca3cff667a4592d239af"}

def h(raw):
    return sha256(raw).hexdigest()

@contextmanager
def mounted(scratch, game, recipe, provider, head):
    """Restore each touched test file even if owned MKXP run fails. No stable paths or saves."""
    home=Path(os.environ["LOCALAPPDATA"]).resolve(strict=True)
    game=game.resolve(strict=True)
    recipe=recipe.resolve(strict=True)
    scratch=scratch.resolve(strict=True)
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-windows-kalos-r05-source" and
         os.getenv("GITHUB_WORKFLOW")=="MapID Windows Kalos - caminhada R06 descartável" and
         os.getenv("GITHUB_SHA")==head and
         recipe.parent.parent==home/"BlueMapIDLabSetupCache" and scratch==recipe.parent/"scratch" and
         game.is_relative_to(recipe/".blue-work") and
         not (home/"BlueMapIDLabDeployment").exists(),"refusing unowned game mount")
    pinned_provider=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)/(
        "kalos-r06-provider-"+os.environ["GITHUB_RUN_ID"]+".rb")
    need(provider.resolve(strict=True)==pinned_provider and not pinned_provider.is_symlink(),
         "QA provider not at the owned staging path")
    patches={rel:plain(scratch/"kalos-r06-overlay-packet"/rel).read_bytes() for rel in CANDIDATE}
    need(all(h(raw)==CANDIDATE[rel] for rel,raw in patches.items()),"Windows packet differs from green job")
    patches[PROVIDER_REL]=plain(pinned_provider).read_bytes()
    need(h(patches[PROVIDER_REL])==PROVIDER_SHA,"guardian provider differs from reviewed byte identity")
    preserved={rel:plain(game/rel).read_bytes() for rel in BASE}
    need(all(h(data)==BASE[rel] for rel,data in preserved.items()),"compiled R05 preimage drift")
    index=plain(game/MAP_INFOS).read_bytes()
    need(len(loads(index))==991 and h(index)==IDX_SHA and
         all(h(plain(game/rel).read_bytes())==stamp for rel,stamp in TRAINER.items()),
         "index or compiled encounters/trainer boundary drift")
    need(all(not (game/rel).exists() and not (game/rel).is_symlink()
             for rel in patches if rel not in preserved),"overlay would replace another atlas")
    written=[]
    try:
        for rel,raw in sorted(patches.items()):
            p=plain(game/rel)
            need(p.resolve().is_relative_to(game),"overlay escaped disposable game")
            if rel in preserved:
                written.append(rel)
                with p.open("wb") as stream:
                    stream.write(raw)
            else:
                with p.open("xb") as stream:
                    written.append(rel)
                    stream.write(raw)
            need(plain(p).read_bytes()==raw,"failed exact QA readback")
        need(plain(game/MAP_INFOS).read_bytes()==index,"mounted overlay altered registry bytes")
        yield {rel:h(raw) for rel,raw in patches.items()}
    finally:
        errors=[]
        for rel in reversed(written):
            try:
                p=plain(game/rel)
                if rel in preserved:
                    p.write_bytes(preserved[rel])
                    need(p.read_bytes()==preserved[rel],"QA rollback readback failed")
                else:
                    p.unlink()
                    need(not p.exists(),"QA atlas rollback failed")
            except (OSError,ValueError) as error:
                errors.append(f"{rel}: {error}")
        need(not errors and plain(game/MAP_INFOS).read_bytes()==index and
             not (home/"BlueMapIDLabDeployment").exists(),"isolated R06 rollback failed: "+repr(errors))
