"""Test-only Termux entry for the Android Kanto music QA core; no stable install.

Run with --snapshot /private/... only once. Open the new compile Game.exe in
JoiPlay; then run with --resume to continue that same private checkout and nonce.
Never opens an earlier recovery namespace, moves a snapshot, or launches JoiPlay.
"""
import argparse
import base64
import hashlib
import re
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import zlib


CORE_REVISION = "ae59ea2cc336110049185386883434a81ea9acef"
CORE_LAUNCHER_BLOB = "89aa1c196f1adfc6b2b35b189626abb77c4daa60"
CORE_WORKSHOP_BLOB = "8a818813a82fccd80081e3359b3de5cf3afd53b8"
BOOTSTRAP_BLOB = "f4a54bbbdc7620ba09cebab8811f71a3746fb90e"
BOOTSTRAP_SHA256 = "f46a3767a26cfed860621c74365b7304c1c9c5c57886e34bcfce8c0dd9f43f4c"
BOOTSTRAP_SIZE = 11013
BUILD_CACHE = "BlueMapID-Android-Integrado-build"
CORE_ENTRY = "qa.mapid_lab.android_integrated_termux_launcher"
NATIVE_PBS = frozenset((
    "moves.txt", "moves_Gen_9_Pack.txt", "pokemon.txt", "pokemon_base_Gen_9_Pack.txt",
    "pokemon_forms.txt", "pokemon_forms_Gen_9_Pack.txt",
))

SNAPSHOT_HASHES = {
    "moves.txt": "a6e36357fa417d216f61b560c2fa5afdd2f868ec660e7fc8016fb9e1cf99b3e5",
    "moves_Gen_9_Pack.txt": "1c2bed0b81f42fa44083c1961f334092ff4f2c8061a032d8ba2681c7ee173689",
    "pokemon.txt": "916bf3555cadd4c3b49edb5c1d7d22008c5b7db843b3cb0a4fbbaed4b77e5187",
    "pokemon_base_Gen_9_Pack.txt": "74f1eacfd2b5c96b9219ada134e3fceb7baab49c3489d25abe15aa636f610e7d",
    "pokemon_forms.txt": "47e3c71ae5de1c41cbc25b0edf7042d7b442ac9e78dac8f629caf2ae5233394a",
    "pokemon_forms_Gen_9_Pack.txt": "264e034130c6a64287a3ad6fe822119b253f3335d65cdc70305518870d121e9b"
}
MAX_SNAPSHOT_TOTAL = 24_000_000

# Exact, unchanged bootstrap from the verified core checkout, compressed only.
# Execute its helpers under a non-main module name; its legacy public entry never runs.
_BOOTSTRAP = (
    "eNq9Wktz28i13vNX9O2pupccgyClsefBBJXIMm0rkUmVpMwjHgfVBJokhiCAoAE9rsf/5aaySGWRVXbZ6o/d73Q3XiRlzyIV"
    "VdnE4/Tp7vP8zmlwzq8KkYQiThPpMJWWeSCHWZQkMmTXMt+Wd2yRpoUqcpGxZZqz53Ep2RuRnb1gJ0mYp1Ho9nrTu0zm0VYm"
    "hYhZlBRylYsCHGQYFVGa6IGCbUVS4r0dxgqpCpddykyKghVr2VNiK1mQbkEXgoud32XXa3qcY31JSpSRYmF6m8SpCGXusFAG"
    "UShV73YtwSVnRcqyXGYil5jzNs03ap1mDltGSaTWLCochtWAIM0LECziNNjI3O1xznvLPN1iKmzgroijBYu2mso+wbrESuY9"
    "+3QZJEVshqyFWrfo1VocVVQ/qTSprlNlyDNRtMkvcFuR5LJXMymLKK7vClHU1+Uiy9NAKlU/uVe9Xu/ibDabvvAvp9+eXZ3N"
    "Z8xj/Onxs28W8sujhfhKLkUgnorxkRzLb8ZffPH02fjo+FjK4Kk4fsZ788uzV2d6zLooMjUZjVZRsS4XLhQyeiUWeSTj07W4"
    "keoklkkg8tFFupHbNBmSRQxfYDUCViKHFyIXYXonYhcMeG86u778gdj+WbhbkUWhH4uFK4wN+I2t+IXWNt6WSQA18t7F5fx6"
    "fjo/p8FHvHf6+gTb03d29FDzGzY8hrWpgvzk9PWUiGl52l6H1vCGZ2ZAmLbp59/NppdEXz8bwsZgGKRA3ns9f0PccknyyKJY"
    "9nM+CkUhRv3fTOj351LJfPR2PPzm3RN97YfS3g5GGPOjazY4WmKwGq3Trfzxj3zQg7Z2+b4VwyUNfP90/EHTzP2rk5c0farc"
    "uX96Pp9+Pz1lP5vb2fzl/Px8/l1zP3t+Pj/9PQwilEtw/nMZ5bIPGzbO6LAt6WolB5Mew1+01G5VvzdP6S8XkZLsWwEBTvM8"
    "zfvVQMs6y6MbiN0Po7xPJu2wzx0W5HBn6b0UsYLDLoSy181shqKZhoa62w1x2aah9MbpV+Oxw+RdpAo/3XjXeYkpiVIVkIEm"
    "j8kf+uZptUP9IlK+WKg0LgvZHzAKJPpxLvHsRvah2CgoDEvmGWaaivi5V/7Z1YuzS1C5mJoWM6hXSX+GkN6ViF+e1sdKFhJ3"
    "djKSZDOa/Tfrj9Px8TFtm0TBJCTB8OirrwZOhzUPBKwecc3G1uThryl7+DsrtwKLxOqMtEPBq00XZZ7o9VttKLGUvkxu+lbS"
    "n7ETRnY4XMXpAmEX3khKXkYrB8EVHhZRhIYyQoTtCARrGWcUTy/uizViNubMizKzvLSgEDf/cHmOuW9pMNuWUIi2nXWaYl+F"
    "jdNsIaNkBQXKAGpAfiAWWBmU934zudHZYOPcUIiHAPEiytPEBcet6ncEbk1z4+q1qFsEpH6fvzq79rnDL364fj2f8YER/EZT"
    "giPev/av57+fzkAD0td/eG5vBx+qhbhlBpeVfeJ0Op+9PHvlvzqfPz859+DT8maUlHHMHdZ6ffXD1fX0Ted1R334a1HP5hX9"
    "kWVzPb18czY7OfcR1N5cXHt8fJjBxcmr6aUHYygw8PzUPznHmk67OscGoPIgFkqxV1FhtE0W4COcRoXv95WMl46Vv1jEUjsm"
    "8pyI/WV0ByZdn9SuhSFuMwKqam5qos+QkhXln8yksyS+d5HVowTWn8gb5F4Rx+mtQlrVs8FgolWUuN1ZOgvBRJ37Xr2bvEzs"
    "RpDsfpIB8vbnIl8phxVAGmlZeF88c8yEMvT6Y2fQ2s6qFDk8lL3tOtlwmKRDpP5YAOWkC+KqdhTBhwEMB1MWaZDGrubv6c19"
    "nFBnTUsu4ltx/wnGlAYsOWdPYLZ2EBn9ATHpwMHNOgaHGJPjufDDjSI44T1mqC1iUWIlebz0lmQLj9MtFbJ8VKT5pwjLBGkT"
    "YCo8pVj2EWqSlYudKKQb7/X19cXoyD06SAmog0BaQlQ5rDFXH+O6lEWwruiuqoHqIyNWgRaC13bGd036k6qMKeM0eMslo3y7"
    "4yvO59raHD485Q4STN/a68DR9vpuz9H3/uDRXhO+kUNFRkr3YeRZabJVY/X216HUoDaeSSa9Vsg063ZNtAgoDdnQaH1l0lnP"
    "Z2yWMkhhTVkAcYfgOjawzQoK9yIGakkQK8F1m+IHwowXULLbYbKHFDgCEyNVoKJANJCFyAQjOyeJvB2/wxWHzeOHBLa34gG9"
    "H7h80FKGjn2GsgkSEMTBINEKBXakVhqpryI0dEgtIZi4KCIwb5+XxXL4NXck7UJ53OAFTmR5lPUJ+fx2pxrQy0ikr2AfEF6f"
    "8ryDWW8iurULWYYGvaWZNBSjfkXxhJOrb+DVFt5dTk+uKzB3+eK7S1wbAOgAOXw5HhuhFPl9K3oXhv1Sw6Jl2JabAUc1vrmc"
    "vmrjmxamSeIo2RCqOfo00Nkz6T3go+3S4YgIN4JgjcE3Fazpgpm9/WiRUXnlLkk22JFjbgnY+tPvIZLW/ex5w0beBRKm+5yG"
    "AYSczbU9MqHozeQTRvu7h7+wNf6VVARSFZo2gCxPQ3rgshPt7UA7gPNRInJYKdNVHSao+d+jWjJCQtkJl2ntDaIMYsAlrSYD"
    "3VBo+FSvJoXWU8t8HJtCrRkt0vAemu5TTeKG5TZT/fdcQbBbwSdHCMNrgco95hNbLDncDOcT8+vwijGfVFcfHo1PCkne38h7"
    "ZSKQoppaFOQXfQRPh09gszJRFKmECqLIwOon/McEDiMT41D6jdXzVuQotSmi0i7ZiOmia9+cO95iBjnWHeaz8x9qhzBcrcpf"
    "IqHO0uJlWiah1udkzwnISEVyb4RMgDOnomMwcCz6VnJLQStaQO+SIgrMVIYilL8yhgs4HWFdCGLgd5MqU6NAbVK1LJlgqnbG"
    "UK//0D6+u6R9/Nz4u7mcfn96/rP1dePqDr9dwL5gvghSXfOlqKVxeJ+sYrD3bhmXat3feU4h4j4J+poAAktSbN9IEUly8tge"
    "4H88twuhIl9su2vpxh9DscP/Px2QHg9KlpleI/4L+zHFZJLhkyNdFNL1Yacw7kOmgLRm7aN4+EsepTshDngIqSpDTS2ZSKto"
    "wpvKGbk0KHzUZL6pyeq0ZB3eoXqtVclRPgX3YAPNMZILarcCiRtbpJ4XtbMUYbR7Fqnkf5C7yxzuBuPMzbJMvu5U7GbCEdd9"
    "GqMksxafNEeVdptiZN7xphBvER+sx/+NGt6tlfXMZS4e/kbCJtnU4o8SbA54w+7oM3YpaRPUNszDISJYARElQVyGEqUElbOA"
    "d6qIilJDH1pGmRAYsyWMqYqVZbaQSypw8SKmEpdm1q6im5KVfqqOJS3SdjtCtqBpIUaDoyw7EYa6uYgSSulyimpoJKUbWdCY"
    "JWURZVRHcRhChyY6KMbKAtF4OCRNGATaUs3AMVVPtWdNmYgt6h/Mp+9iBDFeISE9mUaKVK4vDLJvzAvb34rCYnfUqJaAZiLl"
    "Nk8WyGfNXZyuwDOXS1N579ZGFVm0SvATCNUamuEB4CgyZplEQTWHEaNrC8wyjw881QUBN1W/CArqPXtajq7K4qiABqXasVkK"
    "BUoWfUM+0OGAntl7Y6XNe/Zrz8jKOWiUNAGMB0AHocjYJ+/OR+okDFurEwGGjJQEAM2odXo7LNIsRt0Xc72aToHRdQtBkOZ/"
    "u+5go1GylPkn526ZkrZ9fQUfHAoqIw+IfOB55m4vAh/YFw2mmgv8tLoqaFIz2dsNPUZGTpdRQP2pek/LNDKFiUGQJqRWzudT"
    "1zbcQeE6muouiJnKM91uG1+5PgRZyZHmodtYNlDa2MlOIQFEUrBW5rXMhxVvihMbl04P2sIt7jNZQ/wBgjIpTpvP5fRbd4nC"
    "HG4UrBsSyAP2gpgZixCAlaw+UoJwCLUA67yzjO7Ejh6tCmAbtoeP4ST/bgOBpraqa3XTODnuZDTa6ylY2cPdNXrXekS+sbrg"
    "VT+WZOR10ooubmq5225w08Ldg7o1qQW6Nk9ps9lhrQeMuH3J95lTKM3TeDd18Z0+N9G4GrqpVtu2ehEpX91vKTH1B49DSDtB"
    "G0Qyrp2tSicP/6A6Qiejh38SQiC/TIMyExoItD2lE9ApS2jPw4TSXBVym8W01Y+Nqz0MSaXxrl2xPgY7rAsS6Giq6zWho44Q"
    "qPr2DkzdDlpIDtGSMsvr6cmLP72nA72o+MCdVqvu6PjrwSO1/W5BbuuHqgA/3OCA7Y9Ni2yGUrxnN4tMmpANmW10zwrsS2oY"
    "z/TRZ8cRTZwpKPiUqGBr90MdQMGcApDt/9S6DGIpEupmiu0iFBNtUntRkCy4NCk4S/NAxkj83s2RflB3z3QeV54JusOhyYmh"
    "p+MFQMeO9+t5+61Vkx0//H3bFCk2VKZUQzQpKVW2qGnZa9KU5NGyFiBiF4moMYNNAi8+iEVEYUEIH8Jya9d+VPOYRTNr6/K/"
    "oMudTgAV8AU5gVZYLpKV7H8xmOxB9L0ewqPOYqBB18sAkpAFjHZCVJRr76jlR/Vm6u7zl+PBwckWCEubvTe2Su03/Qan1Ve8"
    "Nkyndxl0Gg4O9itaQqukAbs/njzaXtxvcLywx+YsbKUUOj/NqeMXUXvjmspZltIh4bYuXGDNN4KO9+XBbsfjiOKwQSDlcxMW"
    "SMD1Yb6xRwTh8o6O7g/lvIPKrFL/jj5DVAGk5D3NHT8dd33IBAiSZp3UKStY1zoIbjoLQL5YpHEUABMsO4ugCNgKfEfOYNAy"
    "dc87+iXAqR1bIwVMqPkNG0xOEIoXyIK7Te60KRlzoVKGmoY+GOho/wBANKr5hINX+qt12q4f6hJwLY76S0vL3hOSNteDDz+O"
    "+W6P6Il9567lXQj4oVBRel6tvp29KZRUqCQ0LDT8dyvvLXv4v4NW9AvzYPuc1b5uxUQK8CbbaPwZJTfpRvpUsjS1/E4XWB+i"
    "1uCEjVhffx3h2hOpPnchWGCxJ9zN7vkvPvM+dLjteftH25+ow2GO+wXFrpno1EIxg3AgAdUKnVdpxS77kSaY/kyg1cqz3a5B"
    "q72kP0FqgprIIs88M82aZ8dPj7/+Zr9qA93g155++7Xe2QLu0nzLUZ27cX0QkkU1iVXG0FRn9u2OHCSdv9eiQM6mgk5fBjLC"
    "qyZOPvyLalSbWRciupORxu9KrkoaFTz8M4tEy88wynurUJK2zpP4cErOrjPRc/qvpP+23NHW4hx2CHZ4u071FY2zt9fOWdU7"
    "25GovrWiEodqfcWiQhFqZzcijkJRN0myNX3PoGSM0Xjmspk+AKbzoapXIqiYoh4VS+MQ7+A4OXU4RMFu0zIOmc7CjKRDX580"
    "/ZO25+0cvlmZOcFt6FVutnN81j4Xa0Vb66fmuHrSsR/fD+WiXPm+3pku3Xa+pfpIBbdLuW87ssJi5oMORt4X6xYzfQInf9W2"
    "KHP80LI2UJHc5KqyGvpyCCGBTnlduu4PDgaAzgbp66XWkknxNJQ63/YrDdZZZ5Laj+8csyrc/y6NLmJRRSWKnDaame/U3Nt1"
    "BM686SW2QIEhbcVMh8+aGUzVS5hDNznT7YRlm5V9rL9bqcN2Uwvq5Rsv0qjX23uL2s/aeatOdPQHSY2A9Ec53bF60Eh/PrZf"
    "YZqwtnvat2sCrW+brInmslRAAIeaFDuDHQihllkLKmOJqJn5ZWUXP8FQqqaSy01ZRHPYLwVquio+m08iAfCRY/TRQGtXLXc7"
    "lMZ2twdPiuhrE+oiwmcAm7jvk1/5Pp/sn+bkgWecrn1a059fGRB8GA9f1Zf61T4gNtj26h5Wu53eQWS89d1UlZ0mjD8hW8dI"
    "K8m9YXkw6P0/2ROxlA=="
)


def demand(ok, reason):
    if not ok:
        raise ValueError(reason)


def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()


def verified_bootstrap(payload=_BOOTSTRAP):
    unpack = zlib.decompressobj()
    raw = unpack.decompress(base64.b64decode(payload, validate=True), BOOTSTRAP_SIZE + 1)
    demand(unpack.eof and not unpack.unused_data and not unpack.unconsumed_tail and
           len(raw) == BOOTSTRAP_SIZE and hashlib.sha256(raw).hexdigest() == BOOTSTRAP_SHA256 and
           git_blob(raw) == BOOTSTRAP_BLOB, "helper do bootstrap não corresponde à fonte verificada")
    ns = {"__name__": "_verified_mapid_bootstrap_helpers"}
    exec(compile(raw, "<verified MapID bootstrap helpers>", "exec"), ns)
    demand(ns["ENTRY"] == CORE_ENTRY and ns["PROTOCOL"] == "1",
           "interface do bootstrap difere do comando QA")
    return ns


def check_snapshot_hashes(path):
    total = 0
    dir_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    file_flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    dfd = os.open(path, dir_flags)
    try:
        d_info = os.fstat(dfd)
        demand(d_info.st_uid == os.geteuid() and not d_info.st_mode & 0o077
               and set(os.listdir(dfd)) == {"PBS"}, "pasta do snapshot não é privada")
        pfd = os.open("PBS", dir_flags, dir_fd=dfd)
        try:
            p_info = os.fstat(pfd)
            demand(p_info.st_uid == os.geteuid() and not p_info.st_mode & 0o077
                   and set(os.listdir(pfd)) == SNAPSHOT_HASHES.keys(), "PBS não é o snapshot esperado")
            for name, expected in SNAPSHOT_HASHES.items():
                with os.fdopen(os.open(name, file_flags, dir_fd=pfd), "rb") as file:
                    st = os.fstat(file.fileno())
                    demand(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == os.geteuid()
                           and not st.st_mode & 0o077 and 0 < st.st_size <= 8_000_000,
                           "snapshot inválido: " + name)
                    total += st.st_size
                    demand(total <= MAX_SNAPSHOT_TOTAL, "snapshot excede o limite")
                    raw = file.read(st.st_size + 1)
                    demand(len(raw) == st.st_size and hashlib.sha256(raw).hexdigest() == expected,
                           "snapshot não corresponde ao conteúdo esperado: " + name)
        finally:
            os.close(pfd)
    finally:
        os.close(dfd)
    return path


def select_known_snapshot(home):
    """Locate only an exact six-file snapshot already in the private MapID cache."""
    base = home / ".cache" / BUILD_CACHE
    demand(base.is_dir() and not base.is_symlink() and base.resolve(strict=True) == base,
           "cache privado MapID não encontrado; nenhum download iniciado")
    frontier = [base]
    for _ in range(4):
        following = []
        for folder in frontier:
            # Never follow a link or inspect unrelated save, game, or home trees.
            if not re.fullmatch(r"[a-zA-Z0-9_.-]+", folder.name):
                continue
            try:
                st = folder.lstat()
                if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.geteuid() or st.st_mode & 0o077:
                    continue
                children = sorted(folder.iterdir())
                if folder != base and [child.name for child in children] == ["PBS"]:
                    try:
                        return check_snapshot_hashes(validate_snapshot(folder, home))
                    except (OSError, ValueError):
                        continue
                if len(children) <= 64:
                    following.extend(child for child in children
                                     if child.name not in {"PBS", "Data", "project", "game", "scratch"}
                                     and child.is_dir() and not child.is_symlink())
                    demand(len(following) <= 256, "busca interrompida; informe o snapshot exato")
            except OSError:
                continue
        frontier = following
    raise ValueError("snapshot autenticado não localizado; nenhum download iniciado. Use --snapshot com a captura privada dos seis PBS.")


def validate_snapshot(path, home):
    base = home / ".cache" / BUILD_CACHE
    demand(path.is_absolute() and path != base and path.is_relative_to(base) and
           path.resolve(strict=True) == path,
           "a captura deve ficar dentro do cache privado canônico desta oficina")
    for folder in (path, path / "PBS"):
        info = folder.lstat()
        demand(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid() and
               not info.st_mode & 0o077, "pasta da captura não é privada ou é indireta")
    demand({p.name for p in path.iterdir()} == {"PBS"} and
           {p.name for p in (path / "PBS").iterdir()} == NATIVE_PBS,
           "a captura deve conter somente os seis PBS verificados")
    for name in NATIVE_PBS:
        info = (path / "PBS" / name).lstat()
        demand(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.geteuid() and
               not info.st_mode & 0o077 and 0 < info.st_size <= 8_000_000,
               "arquivo da captura não é um PBS privado direto: " + name)
    # Digest and size budget are rechecked by the exact core before its first
    # workshop download. This preflight never reads or moves the six files.
    return path


RESUME = r"""
from pathlib import Path
import sys

from qa.mapid_lab import android_integrated_termux_launcher as core
from qa.mapid_lab.android_integrated_termux_context import verified

pin, checkout = sys.argv[1:]
home = Path.home().resolve(strict=True)
work = core.private_dir(home / ".cache" / "BlueMapID-Android-Integrado-build" / pin)
active = core.read_json(work / "active.json")
core.require(type(active) is dict and active.keys() == {"schema", "revision", "session"} and
             type(active["schema"]) is int and active["schema"] == 1 and active["revision"] == pin and
             type(active["session"]) is str and core.SESSION.fullmatch(active["session"]),
             "sessão QA ativa não pertence a esta revisão")
session = core.private_dir(work / active["session"])
project = core.private_dir(session / "project")
scratch = core.private_dir(session / "scratch")
core.require(verified(project, scratch) == pin, "origem da oficina QA não corresponde à revisão fixa")
core.main(pin, bootstrap_protocol=1, project_cache=Path(checkout))
"""


def validate_core(project):
    files = {project.joinpath(*CORE_ENTRY.split(".")).with_suffix(".py"): CORE_LAUNCHER_BLOB,
             project / "qa/mapid_lab/android_integrated_workshop.py": CORE_WORKSHOP_BLOB}
    for file, blob in files.items():
        info = file.lstat()
        demand(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= 524288 and
               file.resolve(strict=True) == file and git_blob(file.read_bytes()) == blob,
               "a revisão não contém o core QA exato")


def command(project, snapshot):
    prefix = [sys.executable, "-E", "-s", "-B", "-u"]
    if snapshot is None:
        return prefix + ["-c", RESUME, CORE_REVISION, str(project)]
    return prefix + ["-m", CORE_ENTRY, CORE_REVISION, "--bootstrap-protocol", "1",
                     "--project-cache", str(project), "--regional-merged-pbs", str(snapshot)]


def main(argv=None):
    parser = argparse.ArgumentParser(description="MapID Android QA: oficina descartável, sem entrega pública.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--start", action="store_true", help="Busca só a captura autenticada já guardada no cache privado MapID.")
    mode.add_argument("--snapshot", type=Path, help="Preparação inicial: pasta privada exata dos seis PBS.")
    mode.add_argument("--resume", action="store_true", help="Retoma só a oficina desta revisão já iniciada.")
    args = parser.parse_args(argv)
    demand(__debug__, "execute o comando QA sem otimização do Python")
    helpers = verified_bootstrap()
    home = Path.home().resolve(strict=True)
    demand(helpers["HOME"].fullmatch(str(home)), "execute no Termux, não no JoiPlay")
    helpers["private_dir"](home)
    snapshot = (select_known_snapshot(home) if args.start else
                check_snapshot_hashes(validate_snapshot(args.snapshot, home)) if args.snapshot is not None else None)
    build_root = home / ".cache" / BUILD_CACHE / CORE_REVISION
    active = build_root / "active.json"
    if args.resume:
        demand(active.is_file() and not active.is_symlink(),
               "a oficina QA desta revisão ainda não existe; não fui buscar material de outra tentativa")
        helpers["private_dir"](build_root)
    else:
        demand(not os.path.lexists(active), "a oficina QA já está ativa; execute somente com --resume")
    git_path = shutil.which("git")
    demand(git_path is not None,"Git é necessário no Termux")
    parent = helpers["private_dir"](home / ".cache", create=True, base=True)
    cache = helpers["private_dir"](parent / helpers["CACHE"], create=True)
    with helpers["one_session"](cache, CORE_REVISION):
        project, reused = helpers["checkout_owned"](cache, CORE_REVISION, helpers["Git"](git_path))
        validate_core(project)
        print("Código QA fixo já no cache." if reused else "Código QA fixo verificado.", flush=True)
        print("Oficina descartável. O jogo neste teste não é uma versão publicada.", flush=True)
        return subprocess.run(command(project, snapshot), cwd=project, env=helpers["safe_env"](),
                              umask=0o077).returncode


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        sys.exit("Oficina QA não avançou: " + str(error))
