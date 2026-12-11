"""Inventory exact Kalos approvals and separate archival art from installable map inputs."""
from collections import Counter
from hashlib import sha1, sha256
import json
import subprocess
from pathlib import Path
from struct import unpack

ROOT = Path('kalos-approved-archive/docs/mapas-aprovados/kalos')
GROUPS = {'rotas': 22, 'outros exteriores': 37, 'cenas do lote de interiores': 64}
R06_SLUGS = {'camphrier', 'parfum', 'r05', 'r06', 'r07', 'shabboneau'}
R06_IDS = [5022, 5106, 5110, 5111, 5112, 5139]

def require(test, message):
    if not test:
        raise ValueError(message)

def png(root, z):
    rel = Path(z['asset'])
    require(not rel.is_absolute() and '..' not in rel.parts and rel.suffix == '.png',
            'invalid approval asset path')
    p = root / rel
    require(root.resolve() in p.resolve().parents and not p.is_symlink(), 'unowned art path')
    raw = p.read_bytes()
    require(raw[:16] == b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR', 'not canonical PNG')
    size = list(unpack('>II', raw[16:24]))
    require(all(size), 'invalid approval dimensions')
    if 'dimensions' in z:
        require(size == z['dimensions'], 'approval dimensions differ')
    else:
        require(rel.parts[0] == 'art' and isinstance(z.get('map_id'), int),
                'new asset lacks approval dimensions')
    require(sha256(raw).hexdigest() == z['sha256'], 'approval bytes differ')
    key = sha1(('blob %d\0' % len(raw)).encode() + raw).hexdigest()
    tree_path = (Path('docs/mapas-aprovados/kalos') / rel).as_posix()
    pinned = subprocess.check_output(
        ['git', '-C', 'kalos-approved-archive', 'rev-parse', 'HEAD:' + tree_path],
        text=True).strip()
    require(key == pinned == z.get('git_blob_sha1', pinned), 'Git image identity differs')
    return rel

def main():
    files, slugs, seq = set(), set(), set()
    seen, tiers = Counter(), Counter()
    picks = {}
    data = json.loads((ROOT / 'index.json').read_text(encoding='utf-8'))
    for e in data['entries']:
        slot = (e['group'], e['order'])
        slug = e['slug']
        require(slot not in seq and slug not in slugs and e['visual_approval'] is True,
                'duplicate or unapproved scene')
        require(isinstance(e['revision'], int) and e['revision'] > 0, 'bad approval revision')
        slugs.add(slug)
        seq.add(slot)
        seen[e['group']] += 1
        legacy = ([e['clean_png']] if e.get('clean_png') else []) + e.get('clean_pngs', [])
        recovered = e.get('recovered_approved_pngs', [])
        all_art = legacy + recovered
        require(all_art, f'approved image missing: {slug}')
        for z in all_art:
            rel = png(ROOT, z)
            require(rel not in files, 'duplicate approval PNG')
            files.add(rel)
        proofs = [z['proof'] for z in recovered]
        clean_panel = 'painel_autoral_limpo_na_resolucao_da_previa' in proofs
        master = bool(legacy) or any(p.startswith('mestre_png_confirmado_por_') for p in proofs)
        kind = 'master' if master else 'clean_panel' if clean_panel else 'marked_panel'
        if kind == 'marked_panel':
            require(proofs and set(proofs) == {'painel_aprovado_com_marcadores'}, 'unknown art type')
        tiers[kind] += 1
        if slug in R06_SLUGS:
            picks[slug] = {'revision': e['revision'], 'art': kind}
    require(seen == GROUPS and len(files) == 125, 'Kalos archive coverage diverges')
    require(seq == {(k, i) for k, n in GROUPS.items() for i in range(1, n + 1)}, 'holes in approval order')
    require(tiers == {'master': 47, 'clean_panel': 22, 'marked_panel': 54}, 'art tiers diverge')
    require(set(picks) == R06_SLUGS, 'R06 approval inventory incomplete')
    # Provenance only. Pixel files alone never become RGSS map data or receipts.
    print('MAPID_KALOS_APPROVED_INSTALLER_INTAKE_OK ' + json.dumps({
        'scenes': 123, 'pngs': len(files), 'tiers': tiers, 'r06_ids': R06_IDS,
        'r06_archive_entries': picks, 'rgss_maps_written': 0, 'native': False,
        'installer_built': False, 'panel_usable_as_runtime_geometry': False
    }, sort_keys=True))

if __name__ == '__main__':
    main()
