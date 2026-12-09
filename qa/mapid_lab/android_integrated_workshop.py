"""Assemble the read-only-source-derived Android compiler workshop in isolated QA."""
from pathlib import Path
import sys


def prepare(tmp, *, termux=False, with_audio=False, qa_elm_visual=None, qa_sinnoh_seal=False, qa_kalos_opening_seal=False):
    if not __debug__:
        raise RuntimeError('execute a oficina sem otimização do Python')
    import json
    import os
    from pathlib import Path
    import subprocess
    import sys
    from scripts.install_game import BASE_COMMIT, install
    from kanto_reindexed_build import stage_verified as stage_kanto
    from kanto_reindexed_k06 import stage_verified as stage_celadon
    from server.ruby_marshal import loads

    root = Path.cwd().resolve()
    tmp = tmp.resolve(strict=True)
    if qa_sinnoh_seal and (termux or with_audio or qa_elm_visual is not None or
            os.getenv("GITHUB_ACTIONS")!="true" or os.getenv("GITHUB_WORKFLOW_REF")!=
            "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/.github/workflows/mapid-sinnoh-991-audio-seal.yml@refs/heads/qa/mapid-android-integrated-parity"):
        raise ValueError("Sinnoh audio seal requires the named disposable Linux job")
    if qa_kalos_opening_seal and (termux or with_audio or qa_elm_visual is not None or qa_sinnoh_seal or
            os.getenv("GITHUB_ACTIONS")!="true" or os.getenv("GITHUB_WORKFLOW_REF")!=
            "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/.github/workflows/mapid-kalos-approved-opening-991.yml@refs/heads/qa/mapid-android-integrated-parity"):
        raise ValueError("Kalos opening seal requires the named disposable Linux job")
    if termux:
        from qa.mapid_lab.android_integrated_termux_context import verified
        revision=verified(root,tmp)
        from shutil import which
        tar=which('bsdtar')
        if not tar:
            raise SystemExit('Instale o bsdtar/libarchive no Termux antes de continuar.')
        bin_dir=tmp/'bin'
        bin_dir.mkdir(mode=0o700)
        (bin_dir/'tar').symlink_to(Path(tar).resolve(strict=True))
        os.environ['PATH']=str(bin_dir)+os.pathsep+os.environ['PATH']
        os.environ.pop('GH_TOKEN',None)
        subprocess.run([sys.executable,root/'scripts/regions/ensure_source.py'],check=True,timeout=900)
    else:
        runner=Path(os.environ['RUNNER_TEMP']).resolve(strict=True)
        assert sys.platform=='linux' and tmp.parent==runner and root==Path(os.environ['GITHUB_WORKSPACE']).resolve()
        revision=os.environ['GITHUB_SHA']
    johto_audio=None
    if with_audio:
        from scripts.mapid_windows import johto_verified_bgm as jb
        from concurrent.futures import ThreadPoolExecutor
        cache=(Path.home().resolve()/'.cache/BlueMapID-Android-Integrado-build/author-audio'
               if termux else tmp/'author-audio')
        cache.mkdir(mode=0o700,exist_ok=True)
        assert cache.resolve(strict=True)==cache and cache.is_dir() and not cache.is_symlink()
        names=sorted(name for name,row in jb.TRACKS.items() if row[2])
        with ThreadPoolExecutor(max_workers=2) as workers:
            outcomes=dict(zip(names,workers.map(lambda name: jb.from_cache(cache,name),names)))
        # One bounded repeat only on transport failure, never on hash or origin errors.
        for name,(result,origin) in tuple(outcomes.items()):
            if result.raw is None and result.reason in ('connection_interrupted','timeout'):
                outcomes[name]=jb.from_cache(cache,name)
        for name,(result,origin) in outcomes.items():
            jb.report_track(name,origin,result)
        missing=[name[5:8] for name,(result,_) in outcomes.items() if result.raw is None]
        if missing:
            raise RuntimeError('Áudio original de Johto indisponível antes da montagem: '+','.join(missing))
        johto_audio={name:result.raw for name,(result,_) in outcomes.items()}
    game = root/'game'
    assert not game.exists() and BASE_COMMIT == 'ff6091b23603b3298ad72a7584b02a51e1d01c0e'
    install(root, game, skip_kanto=True, install_windows_editor=False, isolated_region='kanto')
    assert subprocess.check_output(['git','--no-replace-objects','-C',game,'rev-parse','HEAD'],text=True).strip() == BASE_COMMIT
    work = root/'.blue-work'
    frlg = work/'frlg-source/Essentials FRLG'
    first, final = work/'kanto-mapid-reindexed-178', work/'kanto-mapid-reindexed-182'
    receipt, verified = tmp/'blue-mapid-kr04a-kanto.json', tmp/'blue-mapid-kr04c-kanto.json'
    original = (game/'Data/MapInfos.rxdata').read_bytes()
    stage_kanto(game, frlg, first, receipt)
    stage_celadon(frlg, first, final, receipt, verified)
    idx = loads((final/'Data/MapInfos.rxdata').read_bytes())
    base = loads(original)
    assert len(idx) == 389 and len(base) == 207 and set(base) < set(idx)
    assert all(idx[k] == row for k, row in base.items())
    assert (game/'Data/MapInfos.rxdata').read_bytes() == original
    doc = json.loads(verified.read_text())
    assert doc['total_candidate_maps'] == 182 and doc['base_maps_preserved'] == 207
    print('MAPID_ANDROID_KANTO_SOURCE_ASSEMBLY_OK maps=182 stock=207 native=false installer=false')
    from shutil import which
    from qa.unified_campaign import johto_author_source as johto
    from johto_lab_census import main as census
    from johto_lab_projection import main as projection
    from johto_lab_compose import main as compose
    from johto_lab_connections import main as connections
    from integrated_gate_a import stage_verified as combined

    cache = tmp/'blue-mapid-johto-cache'
    cache.mkdir(mode=0o700)
    from time import sleep
    from urllib.error import HTTPError, URLError

    # Retry only the pinned original endpoint when its download service is
    # temporarily unavailable. Never reinterpret a new link, wrong hash or cache.
    def fetch_johto():
        for attempt, wait in enumerate((0, 2, 6), 1):
            if wait:
                sleep(wait)
            try:
                return johto.download()
            except HTTPError as exc:
                if exc.code not in (408, 429, 500, 502, 503, 504) or attempt == 3:
                    raise
            except (URLError, TimeoutError):
                if attempt == 3:
                    raise
            except johto.SourceError as exc:
                if str(exc) != "A página do autor não devolveu um download direto." or attempt == 3:
                    raise
            print(f'MAPID_ANDROID_JOHTO_AUTHOR_RETRY attempt={attempt}', flush=True)

    archive = johto.acquire(cache, fetch=fetch_johto, private=termux)
    seven = Path(which('7z') or which('7zz') or '/missing-7z').resolve(strict=True)
    extracted = tmp/'blue-mapid-inert-johto'
    pack = 'Remastered Kanto Johto Map Pack'
    source = extracted/pack
    members = ['MapInfos', *(f'Map{id:03}' for id in range(79,153))]
    subprocess.run([str(seven),'x',str(archive),f'-o{extracted}',
                    *(f'{pack}/Data/{name}.rxdata' for name in members),'-y','-bd'],
                   check=True,timeout=120,stdout=subprocess.DEVNULL)
    c, p = tmp/'blue-mapid-jr03.json', tmp/'blue-mapid-jr04.json'
    j, r = tmp/'blue-mapid-jr05-stage', tmp/'blue-mapid-jr05.json'
    census(source, archive, c)
    projection(c, p)
    compose(seven, archive, source, p, j, r)
    connections(seven, archive, source, j, r, tmp/'blue-mapid-jr06a-connections.txt',
                tmp/'blue-mapid-jr06a.json')
    combined(tmp)
    actual = loads((tmp/'blue-mapid-ia01-stage/Data/MapInfos.rxdata').read_bytes())
    assert set(actual) == set(idx) | set(range(1000,1074))
    assert len(actual) == 463 and all(actual[k] == row for k, row in base.items())
    assert original == (game/'Data/MapInfos.rxdata').read_bytes()
    print('MAPID_ANDROID_KANTO_JOHTO_SOURCE_UNION_OK stock=207 kanto=182 johto=74 reserved_elm=false native=false installer=false')
    from copy import deepcopy
    from hoenn_lab_generated_stage import run as stage_hoenn
    from integrated_gate_b import CONTROL, A_MARKER, HOENN, H_ART, checked, merge, paths, read_map_data, verified, serialize
    from projection import map_file

    base_pal = loads(read_map_data(game,'Data/Tilesets.rxdata'))
    a = tmp/'blue-mapid-ia01-stage'
    prior = json.loads((tmp/'blue-mapid-ia01.json').read_bytes())
    assert prior['marker']==A_MARKER and prior['maps']==463
    a_hashes = prior['staged_sha256']
    infos, palettes = [loads(verified(a, n, a_hashes[n])) for n in sorted(CONTROL)]
    assert len(infos)==463 and palettes[:len(base_pal)]==base_pal and all(infos[i]==v for i,v in base.items())
    first_idx, first_pal = deepcopy(infos), deepcopy(palettes)
    original_casefold={x.relative_to(final).as_posix().casefold() for x in (final/'Data').glob('Map*.rxdata')} | {
        (f'Graphics/{x}').casefold() for x in paths(final/'Graphics')}
    jfiles = dict(checked(a,a_hashes))
    assert not original_casefold & {x.casefold() for x in jfiles}
    occupied=original_casefold | {x.casefold() for x in jfiles}
    before_names=set(occupied)
    hr, h_doc = tmp/'blue-mapid-hr06-stage', tmp/'hoenn-211.json'
    stage_hoenn(hr,h_doc)
    h = json.loads(h_doc.read_bytes())
    author = json.loads((hr/'author-report.json').read_bytes())
    assert h['marker']=='MAPID_HOENN_HR05B_211_TERRAINS_WITH_SIX_BUILDERS_OK'
    assert h['author_staged']==author['author_terrains_staged']==205 and len(h['generated_staged'])==6 and not h['events_imported']
    h_hashes = dict(author['stage_sha256'])
    h_hashes['Data/MapInfos.rxdata']=h['combined_index_sha256']
    for v in h['generated_staged'].values():
        rel='Data/'+map_file(v['map_id'])
        assert rel not in h_hashes
        h_hashes[rel]=v['sha256']
    files={}
    remap=merge(base,base_pal,infos,palettes,occupied,files,'hoenn',hr/'terrain',h_hashes,HOENN,H_ART)
    assert len(infos)==674 and set(infos)==set(first_idx)|HOENN
    assert all(infos[k]==v for k,v in first_idx.items()) and palettes[:len(first_pal)]==first_pal
    assert not before_names & {k.casefold() for k in files}
    assert all(read_map_data(game,'Data/'+map_file(i))==read_map_data(final,'Data/'+map_file(i)) for i in base)
    from android_integrated_sinnoh_source import retry_linux, test_vector
    from sinnoh_lab_provenance import PACKS, classify_verified_archive
    from sinnoh_lab_author_stage import compose as sinnoh_original
    from sinnoh_lab_authored_stage import construct as sinnoh_authored, MARKER as S_MARKER
    from integrated_gate_b import SINNOH, S_ART

    sw=tmp/'mapid-sinnoh-sr02'
    sw.mkdir()
    sp=sw/PACKS['maps'][0]
    with sp.open('xb') as stream:
        test_vector()
        if termux:
            from sinnoh_source_download import retry_download
            from android_integrated_sinnoh_source import download_from_verified_author
            retry_download('maps',stream,fetch=download_from_verified_author)
        else:
            retry_linux(stream)
    sd=sw/'provenance.json'
    classify_verified_archive(sp,sd)
    prov=json.loads(sd.read_bytes())
    proof=sinnoh_original(sp,prov,sw/'terrain')
    s=sinnoh_authored(sw,prov,proof)
    assert s['marker']==S_MARKER and s['original_staged']==128 and len(s['authored_staged'])==16
    assert not s['campaign_events_imported'] and s['stock_preserved']==207
    with (tmp/'blue-mapid-sr05-stage.json').open('x',encoding='utf-8') as regional_receipt:
        json.dump(s,regional_receipt,sort_keys=True,indent=2)
    before, bp, bh, seen=deepcopy(infos),deepcopy(palettes),{p:__import__('hashlib').sha256(v).digest() for p,v in files.items()},set(occupied)
    smap=merge(base,base_pal,infos,palettes,occupied,files,'sinnoh',sw/'terrain',s['file_sha256'],SINNOH,S_ART)
    assert len(infos)==818 and set(infos)==set(before)|SINNOH
    assert all(infos[n]==v for n,v in before.items()) and palettes[:len(bp)]==bp
    assert set(remap.values()).isdisjoint(smap.values())
    assert all(__import__('hashlib').sha256(files[k]).digest()==v for k,v in bh.items())
    assert not seen & {k.casefold() for k in set(files)-set(bh)}
    # Match the pinned Windows data recipe. These original 172
    # extra terrain entries are not newly playable campaigns.
    from integrated_gate_b_regions import finish
    from integrated_kalos_opening_preflight import stage_verified as kalos_doors
    from physical_prologue_baseline import compose_verified_baseline
    from hashlib import sha256

    provenance=root/'kalos-provenance'
    provenance.mkdir()
    kalos_rev='20205a1ef79766b783b72add9989741ad46c3888'
    subprocess.run(['git','-C',provenance,'init','-q'],check=True,timeout=30)
    subprocess.run(['git','-C',provenance,'fetch','--depth=1','--no-tags',
                    'https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal.git',kalos_rev],check=True,timeout=320)
    subprocess.run(['git','-C',provenance,'checkout','--detach',kalos_rev],check=True,timeout=120)
    assert subprocess.check_output(['git','--no-replace-objects','-C',provenance,'rev-parse','HEAD'],text=True).strip()==kalos_rev
    stage818,pal818=deepcopy(infos),deepcopy(palettes)
    extra=finish(tmp,provenance,game,base,base_pal,infos,palettes,occupied,files)
    assert extra['unova']==7 and extra['kalos']==165 and extra['kalos_terrain_only']
    assert len(infos)==990 and all(infos[n]==row for n,row in stage818.items()) and palettes[:len(pal818)]==pal818
    # Write only detached overlay within this disposable worker; never export it.
    files['Data/MapInfos.rxdata']=serialize(infos)
    files['Data/Tilesets.rxdata']=serialize(palettes)
    assert loads(files['Data/MapInfos.rxdata'])==infos and loads(files['Data/Tilesets.rxdata'])==palettes
    out=tmp/'blue-mapid-ib02-stage'
    out.mkdir()
    for rel,blob in files.items():
        dest=out/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as handle:
            handle.write(blob)
    with (tmp/'blue-mapid-ib02.json').open('x',encoding='utf-8') as receipt:
        json.dump(dict(extra,maps_indexed=990, stock_unchanged=207,
                      hoenn=h['author_staged']+len(h['generated_staged']),
                      sinnoh=s['original_staged']+len(s['authored_staged']),
                      unmounted=[], hoenn_palette_slots=remap, sinnoh_palette_slots=smap,
                      staged_sha256={p:sha256(data).hexdigest() for p,data in files.items()}),receipt)
    kalos_doors(tmp,provenance)
    mounted, spec=compose_verified_baseline(tmp)
    projected=loads((mounted/'Data/MapInfos.rxdata').read_bytes())
    assert mounted==final and spec['map_count']==990 and not spec['game_exe_started']
    assert len(projected)==990 and len({mid for mid in projected if 9000<=mid<10000})==207 and 1074 not in projected
    assert {9000+mid for mid in base} <= projected.keys() and set(base).isdisjoint(projected)
    print('MAPID_ANDROID_990_BASELINE_WITH_DECADES_REINDEX_OK maps=990 starter_join_pending=true native=false installer=false')
    from physical_prologue_baseline import join_android_ci_proposals, collect_detached_proposals
    from scripts.mapid_windows.physical_prologue_package import JOHTO_EXTRA, SHAPES
    overrides, joined, elm, birch, sinnoh = (collect_detached_proposals if termux else join_android_ci_proposals)(mounted, archive, tmp, seven, spec)
    after=loads(overrides['Data/MapInfos.rxdata'])
    assert len(after)==991 and set(after)==set(projected)|{1074}
    assert elm['proposed_mapid']==1074 and sinnoh['provider_enabled'] is False
    assert not joined['game_exe_started'] and not joined['installer_created']
    event_counts=joined['event_inventory']
    assert event_counts[1074]==5 and event_counts[2004]==6 and sum(event_counts[i] for i in SHAPES['SINNOH'][0])==16
    assert loads((mounted/'Data/MapInfos.rxdata').read_bytes())==projected
    proposed=tmp/'integrated-prologue-overrides'
    proposed.mkdir()
    for rel,data in overrides.items():
        dest=proposed/rel
        assert dest.resolve().is_relative_to(proposed)
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as out:
            out.write(data)
    assert not (mounted/'Data/Map1074.rxdata').exists()
    print('MAPID_ANDROID_991_PHYSICAL_SOURCE_JOIN_OK maps=991 elm=1074 prologues=3 game_exe=false installer=false')
    from qa_k04_migration import ISOLATED_ORG,jsonc
    from scripts.mapid_windows.regional_start_stage import prepare as stage_title, PLUGIN
    from physical_prologue_native_stage import append_verified_provider, get_verified_asset, ELM_META
    from scripts.mapid_windows.runtime_prepare import SCRIPT as COMPILE_HELPER

    if with_audio or qa_sinnoh_seal:
        from scripts.mapid_windows.regional_opening_audio import stage_sinnoh
        need_audio=stage_sinnoh(mounted,tmp,overrides,qa_followup=qa_sinnoh_seal)
        if not need_audio:
            raise RuntimeError('A fonte original do áudio de Sinnoh não foi verificada.')
        if qa_sinnoh_seal:
            with (tmp/"sinnoh-991-audio-preseal.json").open('x',encoding='utf-8') as out:
                json.dump(need_audio,out,sort_keys=True)
    # The joined source is now mounted ONLY in the disposable assembly.
    # An intact compile request prevents the provider from offering uncompiled starts.
    pending=mounted/'Data/blue-compile-request.txt'
    if pending.exists():
        assert pending.is_file() and not pending.is_symlink() and not pending.resolve().is_relative_to(game)
    else:
        with pending.open('xb') as req:
            req.write(b"compile")
    for rel,data in overrides.items():
        dest=mounted/('Data/blue-mapid-elm-metadata.txt' if rel==ELM_META else rel)
        assert dest.resolve().is_relative_to(mounted) and not dest.is_symlink()
        with dest.open('wb' if dest.is_file() else 'xb') as out:
            out.write(data)
    ids=tuple(sorted(loads((mounted/'Data/MapInfos.rxdata').read_bytes())))
    assert len(ids)==991 and 1074 in ids
    elm_atlas="Graphics/Tilesets/BLUE_JOHTO_ELM_INSIDE.png"
    elm_source=("Data/Map1074.rxdata","Data/Tilesets.rxdata",elm_atlas)
    elm_expected={rel:joined["proposal_sha256"].get(rel) for rel in elm_source}
    if qa_elm_visual is not None:
        if termux or with_audio or os.getenv("GITHUB_ACTIONS")!="true" or os.getenv("GITHUB_REPOSITORY")!=\
                "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" or os.getenv("GITHUB_WORKFLOW_REF")!=\
                "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/.github/workflows/mapid-johto-elm-991-visual-seal.yml@refs/heads/qa/mapid-android-integrated-parity":
            raise ValueError("Elm visual QA is restricted to the named disposable workflow")
        paths={rel:mounted/rel for rel in elm_source}
        assert all(f.is_file() and f.resolve(strict=True)==f and sha256(f.read_bytes()).hexdigest()==elm_expected[rel]
                   for rel,f in paths.items())
        index_before=(mounted/"Data/MapInfos.rxdata").read_bytes()
        delta=qa_elm_visual(mounted)
        assert type(delta) is dict and set(delta)==set(paths)
        assert all(type(data) is bytes and 0<len(data)<8_000_000 and sha256(data).hexdigest()!=elm_expected[rel]
                   for rel,data in delta.items())
        assert sha256(delta[elm_source[0]]).hexdigest()==\
            "235410785153968e7d6ee7264ab29ca0d6c42fac7621dfe099f4b431f0679a30"
        assert (mounted/"Data/MapInfos.rxdata").read_bytes()==index_before
        assert all(f.resolve(strict=True)==f and sha256(f.read_bytes()).hexdigest()==elm_expected[rel] for rel,f in paths.items())
        for rel,f in paths.items():
            # The workshop remains private until all three files and the new receipt match.
            f.write_bytes(delta[rel])
            elm_expected[rel]=sha256(delta[rel]).hexdigest()
    get_verified_asset(mounted,birch)
    stage_title(mounted)
    append_verified_provider(mounted,joined,ids,installed=True)
    if with_audio:
        from scripts.mapid_windows.regional_opening_audio import render_johto, JOHTO_PLUGIN
        from scripts.mapid_windows import hoenn_verified_bgm as hb
        from scripts.mapid_windows import johto_verified_bgm as jb
        if termux:
            hb.mount_verified_audio(mounted,tmp,strict=True)
        else:
            hb.stage_android_ci(mounted,tmp)
        sound=jb.stage_verified_audio(mounted,lambda:johto_audio)
        plugin=mounted/JOHTO_PLUGIN
        plugin.write_bytes(render_johto(plugin.read_text(encoding='utf-8'),sound).encode('utf-8'))
        assert len(sound)==6 and 1074 in sound
    from qa.mapid_lab.android_integrated_sos_compile import apply_compile_inputs
    apply_compile_inputs(mounted)
    helper=(root/'scripts/mapid_windows/CompileGeography.rb').read_bytes()
    with (mounted/COMPILE_HELPER).open('xb') as out:
        out.write(helper)

    cfg_file=mounted/'mkxp.json'
    cfg=jsonc(cfg_file.read_text(encoding='utf-8-sig'))
    assert cfg.get('dataPathOrg')==ISOLATED_ORG and isinstance(cfg.get('dataPathApp'),str)
    assert not any(k in cfg for k in ('preloadScript','gameFolder','execName'))
    cfg.update(dataPathOrg='Blue MapID', dataPathApp='Android Integrado', windowTitle='Blue MapID - Android')
    cfg_file.write_text(json.dumps(cfg,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    assert 'Android Integrado'==json.loads(cfg_file.read_bytes())['dataPathApp']
    start=(mounted/PLUGIN/'RegionStart.rb').read_text(encoding='utf-8')
    title=(mounted/PLUGIN/'TitleKanto.rb').read_text(encoding='utf-8')
    travel=(mounted/PLUGIN/'RegionTravel.rb').read_text(encoding='utf-8')
    assert start.count('BlueMapIDLabRegionalStart.enable!')==1 and 'BlueMapIDRegionalPrologue' in start
    assert 'BlueMapIDHoennPhysicalRelease.ready?' in start and '"Data/blue-compile-request.txt"' in start
    assert title.count('def self.mapid_request_new_game(region)')==1
    assert travel.count('BlueMapIDRegionalPrologue.exact_world?(index)')==5
    if not termux:
        for rel in (PLUGIN/'RegionStart.rb', PLUGIN/'RegionTravel.rb', PLUGIN/'TitleKanto.rb', COMPILE_HELPER):
            subprocess.run(['ruby','-c',mounted/rel],check=True,timeout=30)
    # Retain the exact stock-derived archive until the real Android compiler
    # boundary and receipt logic are added; no receipt or compiled claim.
    assert pending.is_file()
    assert not (mounted/'Data/blue-mapid-setup-compiled.txt').exists()
    assert not (mounted/'Data/blue-mapid-hoenn-physical-provider.rb').exists()
    selected=['Data/MapInfos.rxdata','Data/Map1074.rxdata','Data/blue-mapid-elm-metadata.txt',
              'Data/blue-compile-request.txt',str(PLUGIN/'RegionStart.rb'),str(PLUGIN/'RegionTravel.rb'),
              str(PLUGIN/'TitleKanto.rb'),COMPILE_HELPER,'mkxp.json']
    with (tmp/'android-integrated-precompile.json').open('x',encoding='utf-8') as state:
        json.dump({'source_maps':991,'isolated_profile':cfg['dataPathApp'],'compiled':False,'installer':False,
                   'files':{p:sha256((mounted/p).read_bytes()).hexdigest() for p in selected}},state)
    print('MAPID_ANDROID_REGIONAL_PRECOMPILE_OK maps=991 mobile_profile=true compiled=false installer=false')
    from qa.mapid_lab.android_integrated_compile_boundary import render, REQUEST, RECEIPT
    from qa.mapid_lab.android_integrated_compile_receipt import (
        ARCHIVE, CHANNEL, OWNER, SOURCE, PRIMARY, KALOS_OPENING, OVERLAY,
        INDEX, canonical_json, map_file, record, validate_owner, validate_source,
    )
    from scripts.android.early_input import install as mobile_input
    from secrets import token_hex
    from qa_k04_migration import jsonc
    from k06_approach_migration import SAVE as QA_SENTINEL

    qa_save=mounted/QA_SENTINEL
    if qa_save.exists():
        assert qa_save.is_file() and not qa_save.is_symlink()
        assert qa_save.read_bytes()==b'test save marker; not actual game data'
        qa_save.unlink()
    for save_dir in (mounted/'saves',mounted/'Save'):
        assert not save_dir.exists() or (save_dir.is_dir() and not save_dir.is_symlink() and not any(save_dir.iterdir()))
    # Retain both privately-owned archives, never include them in Download.
    # The postcompile verifier rebuilds the one approved Input edit from the
    # original rather than trusting a hash supplied by the public workshop.
    archive_path=mounted/ARCHIVE
    assert archive_path.resolve(strict=True)==archive_path and archive_path.is_file()
    original_archive=archive_path.read_bytes()
    assert original_archive[:2]==b"\x04\x08"
    original_out=tmp/'original-archive.rxdata'
    with original_out.open('xb') as out:
        out.write(original_archive)
    assert mobile_input(mounted)
    from qa.mapid_lab.android_integrated_postcompile_plan import approved_normal
    assert approved_normal(original_archive,archive_path.read_bytes())==record(archive_path.read_bytes())
    mobile=mounted/'Data/blue-mobile.txt'
    if not mobile.exists():
        with mobile.open('xb') as file:
            file.write(b'Blue MapID Android integrated compile\n')
    assert mobile.is_file() and not mobile.is_symlink()

    bindings={
        'mobile': {'plugin':'Blue Battle Hub','source':'Plugins/ZZZZ Blue Battle Lab/Mobile.rb'},
        'region_start': {'plugin':'Blue Battle Presentation and Story','source':str(PLUGIN/'RegionStart.rb')},
        'region_travel': {'plugin':'Blue Battle Presentation and Story','source':str(PLUGIN/'RegionTravel.rb')},
        'title': {'plugin':'Blue Battle Presentation and Story','source':str(PLUGIN/'TitleKanto.rb')},
    }
    scope=PRIMARY|{'Data/'+map_file(i) for i in ids}|{OVERLAY+map_file(i) for i in KALOS_OPENING}|{row['source'] for row in bindings.values()}
    def checked_read(rel):
        p=mounted/rel
        assert p.resolve(strict=True)==p and p.is_file() and not p.is_symlink()
        return p.read_bytes()
    for rel in elm_source:
        if sha256(checked_read(rel)).hexdigest()!=elm_expected[rel]:
            raise ValueError("Owned Elm file differs from the exact join output: "+rel)
    scope=scope|{elm_atlas}
    if qa_kalos_opening_seal:
        from qa.mapid_lab.kalos_approved_opening_991 import apply
        opening=apply(mounted,tmp)
        scope=scope|set(opening["compile_assets"])
        with (tmp/"kalos-approved-opening-preseal.json").open("x",encoding="utf-8") as out:
            json.dump(opening,out,sort_keys=True)
    normal=checked_read(ARCHIVE)
    source={'schema':1,'channel':CHANNEL,'revision':revision,'baseline_ids':sorted(projected),
            'files':{rel:record(checked_read(rel)) for rel in sorted(scope)},'plugin_bindings':bindings}
    assert validate_source(source)==set(ids)
    scope_digest=sha256(canonical_json(source)).hexdigest()
    nonce=token_hex(16)
    from qa.mapid_lab.android_compiler_output_receipt import collect_private_before
    before_outputs=collect_private_before(mounted)
    compiler, request, dirname=render(normal,ids,scope_digest,nonce,before_outputs=before_outputs)
    owner={'schema':2,'channel':CHANNEL,'nonce':nonce,'scope_digest':scope_digest,'compiler':record(compiler),
           'before_outputs':before_outputs}
    validate_owner(source,owner)
    normal_out=tmp/'ordinary-archive.rxdata'
    with normal_out.open('xb') as out:
        out.write(normal)
    compile_root=tmp/dirname
    assert not compile_root.exists() and not compile_root.is_symlink()
    mounted.rename(compile_root)
    for rel,data in ((SOURCE,canonical_json(source)),(OWNER,canonical_json(owner)),(REQUEST,request)):
        output=compile_root/rel
        assert output.parent.resolve().is_relative_to(compile_root)
        with output.open('xb') as out:
            out.write(data)
    assert not (compile_root/RECEIPT).exists()
    (compile_root/ARCHIVE).write_bytes(compiler)
    assert record((compile_root/ARCHIVE).read_bytes())==owner['compiler'] and normal_out.read_bytes()==normal
    print(f'MAPID_ANDROID_OWNED_WORKSHOP_OK maps={len(ids)} attested_assets={len(scope)} source_only=true native=false installer=false')
    return compile_root, normal_out, source, owner


if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('workshop',type=Path)
    parser.add_argument('--termux',action='store_true')
    parser.add_argument('--audio',action='store_true')
    args=parser.parse_args()
    prepare(args.workshop,termux=args.termux,with_audio=args.audio or args.termux)
