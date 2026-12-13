"""Run in an isolated source fixture. No Game.exe, installer or saves."""
from pathlib import Path
from struct import pack
import argparse
import json
from collections import Counter
from server.ruby_marshal import RubyData, loads
from stage import serialize
from alola_route01_primary import engine_bytes
from alola_route01_primary_home import wire_home
from alola_route01_primary_starter import wire_starter
from alola_route01_primary_hau import wire_hau
from alola_primary_v01_opening import (HOME,ROUTE,SPRITES,ITEMS,HOME_SPAWN,get_matrix,
    layout,need,obj,promote)
from alola_primary_v01_encounters import choose, load_rules
from alola_primary_v01_zones import CERT, bind, game_table, native_cells
HERE=Path(__file__).resolve().parent

def native_empty(params,layers,slot):
    w,h=params['size']
    data=tuple(n for layer in layers for n in layer)
    audio=obj('AudioFile',name=b'',volume=100,pitch=100)
    tbl=RubyData('Table',pack('<5I',3,w,h,3,len(data))+pack(f'<{len(data)}H',*data))
    return serialize(obj('Map',width=w,height=h,tileset_id=slot,autoplay_bgm=False,bgm=audio,
        autoplay_bgs=False,bgs=audio,encounter_list=[],encounter_step=30,data=tbl,events={}))

def catalog_test():
    src=HERE.parents[1]/'mapid_lab'
    reg=json.loads((src/'extended_registry.json').read_text())['maps']
    allrefs=Counter(x['id'] for x in reg.values())
    alola={x['id'] for x in reg.values() if x['owner']=='alola' and x['state']=='reserved'}
    cfg=json.loads((HERE/'primary_v01/catalog.json').read_text())
    assert cfg['release_enabled'] is False
    assert Counter(x['group'] for x in cfg['entries'])==dict(routes=17,exteriors=61,interiors=26)
    assert {x['key'] for x in cfg['entries'] if not x['owner_refs']}=={
        'interiors-03','interiors-05','interiors-23'}
    dimensional = next(x for x in cfg['entries'] if x['key']=='interiors-10')
    assert dimensional['owner_refs']==[6099] and dimensional['game_status']=='qa_reserved_candidate'
    assert reg['alola:usum:heahea_dimensional_research_lab']['id']==6099
    jewellery = next(x for x in cfg['entries'] if x['key']=='interiors-12')
    assert jewellery['owner_refs']==[6100] and jewellery['game_status']=='qa_reserved_candidate'
    assert reg['alola:usum:olivia_jewellery']['id']==6100
    hano = next(x for x in cfg['entries'] if x['key']=='interiors-13')
    assert hano['owner_refs']==[6054,6101] and hano['game_status']=='qa_reserved_candidate'
    assert reg['alola:usum:hano_resort_lobby']['id']==6101
    library = next(x for x in cfg['entries'] if x['key']=='interiors-14')
    assert library['owner_refs']==[6102] and library['game_status']=='qa_reserved_candidate'
    assert reg['alola:usum:malie_library']['id']==6102
    photo = next(x for x in cfg['entries'] if x['key']=='interiors-26')
    assert photo['owner_refs']==[6098] and reg['alola:usum:hauoli_photo_club']['id']==6098
    assert len({x['key'] for x in cfg['entries']})==104
    assert all(i in alola and allrefs[i]==1 for x in cfg['entries'] for i in x['owner_refs'])
    assert all(x['art_path'].startswith('docs/alola/') and '..' not in x['art_path'].split('/')
               for x in cfg['entries'])
    story=json.loads((HERE/'primary_v01/story_outline.json').read_text())
    assert len(story['beats'])==11 and all(set(b['owners'])<=alola for b in story['beats'])

def encounter_test():
    checks=0
    for key,zone in load_rules().items():
        for night in (False,True):
            cond=zone['unlock'];method=zone['method']
            args=dict(method=method,night=night)
            assert choose(key,**args,progress=set(),roll=0,level_roll=0) is None
            assert choose(key,method='fishing',night=night,progress={cond},roll=0,level_roll=0) is None
            got=Counter()
            for roll in range(100):
                s,f,l=choose(key,**args,progress={cond},roll=roll,level_roll=zone['max']-zone['min'])
                assert l==zone['max']
                got[(s,f)]+=1;checks+=1
            assert got=={(s,f):w for s,f,w in zone['night' if night else 'day']}
    assert choose('home',method='grass',night=False,progress={'starter_selected'},roll=0,level_roll=0) is None
    return checks

def native_test(source, outside):
    tiles=loads((source/'Data/Tilesets.rxdata').read_bytes());inside=tiles[3];land=tiles[1]
    h=native_empty({'size':[22,16]},[[760]*352,[0]*352,[0]*352],3)
    art=outside.read_bytes()
    r=engine_bytes(land,art,(1,native_empty))
    base=wire_home(h,r)
    base[ROUTE]=wire_hau(wire_starter(base[ROUTE]),land)
    files={n:(source/'Graphics/Characters'/(n+'.png')).read_bytes() for n in SPRITES}
    kws=dict(home_sheet=inside,route_sheet=land,home_atlas=(source/'Graphics/Tilesets/Interior general.png').read_bytes(),
             route_atlas=art,source_sprites=files,mounted_names={n:n for n in SPRITES})
    out=promote(base[HOME],base[ROUTE],**kws)
    for mid in (HOME,ROUTE):
        before=loads(base[mid]);after=loads(out[mid])
        for gid,g in before.attrs['@events'].items():assert g==after.attrs['@events'][gid]
        assert not after.attrs['@encounter_list']
        try:promote(out[HOME],out[ROUTE],**kws)
        except ValueError as e:assert 'occupied' in str(e)
        else:raise AssertionError('double apply accepted')
    assert layout(loads(base[ROUTE]))==layout(loads(out[ROUTE]))
    assert [a for l in layout(loads(out[HOME]))[2] for a in l]==get_matrix()[1]
    e=loads(out[ROUTE]).attrs['@events']
    for i,(sym,xy) in ITEMS.items():
        assert  [e[i].attrs['@x'],e[i].attrs['@y']]==list(xy)
        a,b=e[i].attrs['@pages']; assert [v.attrs['@code'] for v in a.attrs['@list']]==[111,123,412,0]
        assert b.attrs['@condition'].attrs['@self_switch_valid'] is True
    candidate=loads(out[ROUTE])
    zones=bind(candidate,land)
    assert Counter(zones.values())=={'outskirts':66,'west_and_near_iki':12}
    assert zones[(3,7)]=='west_and_near_iki' and zones[(51,44)]=='outskirts'
    assert not {(42,37),(49,8),(17,15),(28,16)} & set(zones)
    assert len(game_table(candidate,land).splitlines())==90
    print('ALOLA_PRIMARY_V01_ZONES_CERTIFICATE_OK_169_MATCH_78_BOUND')
    print('ALOLA_PRIMARY_OPENING_NATIVE_BYTES_OK', 'home',len(out[HOME]),'route',len(out[ROUTE]),'spawn',HOME_SPAWN)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--frlg',type=Path)
    ap.add_argument('--outside',type=Path)
    a=ap.parse_args()
    need(bool(a.frlg)==bool(a.outside),'both test source paths required')
    catalog_test()
    print('ALOLA_PRIMARY_CATALOG_104_VISUAL_ENTRIES_OK')
    print('ALOLA_PRIMARY_ROUTE01_ENCOUNTER_REFERENCE_OK',encounter_test())
    with CERT.open(encoding="ascii",newline="") as f:
        assert len(native_cells(f))==169
    for row in ("0,0\n0,0", "68,30", "bad,25", "0,65"):
        try: native_cells(row.splitlines())
        except ValueError: pass
        else: raise AssertionError("invalid native CSV accepted")
    if a.frlg:native_test(a.frlg,a.outside)
