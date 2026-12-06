"""Create a deterministic, source-only Android installer candidate for QA."""
import argparse
import hashlib
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
import zipfile

ROOT = Path(__file__).resolve().parents[2]
MODULES = (
    "android_m03_boot_preflight", "android_m03_compose_smoke", "android_m03_empty_plugin_runtime",
    "android_m03_fixture_spawn_draft", "android_m03_inert_observer_assembly",
    "android_m03_normal_boot_contract", "android_m03_pinned_save_bind", "android_m03_playable_candidate",
    "android_m03_preview_title", "android_m03_python_overlay", "android_m03_source_bootstrap",
    "android_m03_supervised_archive", "android_m03_termux_preview", "android_m03_ui_hook_draft",
    "baseline", "compose_android_m03_boot_probe", "stage_android_m03_supervised",
    "verify_android_pilot_overlay", "windows_boot",
)
PATHS = tuple("qa/mapid_lab/" + mod + ".py" for mod in MODULES) + (
    "scripts/official_rules/prepare_restore.py",
    "server/ruby_marshal.py",
)
ENTRY = "INSTALAR-MAPID-PREVIA.py"
SOURCE_CHECK = """from pathlib import Path
import runpy
import sys
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "qa/mapid_lab"))
from android_m03_termux_preview import install
if sys.argv[1:] == ["--check-files"]:
    print("M03_SOURCE_BUNDLE_IMPORT_OK no_game_download=true")
elif not sys.argv[1:]:
    runpy.run_module("android_m03_termux_preview", run_name="__main__")
else:
    raise SystemExit("Opção inválida.")
""".encode("utf-8")
README = """Candidata NÃO PUBLICADA do MapID Android (prévia de laboratório).
A pasta contém só código Python. Não inclui jogo, APK, save ou músicas.
Não é a edição de cinco regiões, nem substitui o atualizador Android estável.

Dependências do comando: Termux com Python 3.11+ e Git; Ruby não é necessário.
O processo busca o jogo no repositório original, com revisão fixa, e guarda
o Git na pasta privada do Termux. Não precisa redistribuir o jogo.
A instalação de verdade, quando aprovada, usa:
    python INSTALAR-MAPID-PREVIA.py
Não mova nem renomeie a pasta gerada no Download; o perfil é ligado ao caminho.
No JoiPlay, Game.exe é o da pasta criada para essa prévia. Não selecione
a pasta do jogo estável nem importe saves pessoais para a cópia de teste.
"""

def collect():
    files = {ENTRY: SOURCE_CHECK, "LEIA-ME-PREVIA.txt": README.encode("utf-8")}
    for name in PATHS:
        p = ROOT / name
        if p.resolve(strict=True) != p or not p.is_file() or not p.stat().st_size <= 200_000:
            raise ValueError("invalid release-source input: " + name)
        data = p.read_bytes()
        compile(data, name, "exec")
        files[name] = data
    return files

def write(path, files):
    with zipfile.ZipFile(path, "x", compression=zipfile.ZIP_STORED) as z:
        for name, data in sorted(files.items()):
            if not name.endswith((".py", ".txt")):
                raise ValueError("source-only allowlist excludes " + name)
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            z.writestr(info, data)
    with zipfile.ZipFile(path) as z:
        if z.namelist() != sorted(files) or any(z.read(name) != files[name] for name in files):
            raise ValueError("produced source bundle failed byte verification")

def main(output):
    files = collect()
    if output.exists() or output.is_symlink() or not output.name.startswith("MapID-Android-Preview-Source-QA"):
        raise ValueError("use a fresh temporary QA source archive name")
    write(output, files)
    with TemporaryDirectory(prefix="mapid-source-copy-", dir=output.parent) as tmp:
        twin = Path(tmp) / "comparison.zip"
        write(twin, files)
        if twin.read_bytes() != output.read_bytes():
            raise ValueError("source archive not reproducible")
    print("M03_SOURCE_ONLY_BUNDLE_OK files=%d binary_assets=0 reproducible=true sha256=%s" %
          (len(files), hashlib.sha256(output.read_bytes()).hexdigest()))

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    main(p.parse_args().output)
