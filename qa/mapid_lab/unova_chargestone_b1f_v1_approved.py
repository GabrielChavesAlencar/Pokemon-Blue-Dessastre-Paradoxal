from copy import deepcopy
from hashlib import sha1,sha256
from pathlib import Path
import json,sys

SHA = 'd2275a471abafa64bc81f835a55b4e949313e74015ba28f121a08c13557607fb'
ART = '05c2a5cb6d4792982c0220c2ad086b2695624bdf25a760fc0ecac6ae1528af2b'
BLOB = '0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11'
REV = '82f0c7029596c3f5f99f3c8337d341d18478a70f'
COMPLEX = 'unova:bw:chargestone_cave'

def validate(v,maps):
    assert (v['kind'],v['version'],v['owner'],v['region'],v['place']) == ('private_visual_candidate_only','V1','unova','Unova','Chargestone Cave B1F')
    assert v['map_id'] is None and v['art_sha256'] == ART
    assert v['grid'] == [28,29] and v['tile_px'] == 32
    assert v['dimensions'] == [896,928] == [n*v['tile_px'] for n in v['grid']]
    o = v['original']
    assert o['dimensions'] == [882,910] and o['uniform_comparison_scale'] == 1 and o['canvas_offset_px'] == [7,9]
    assert v['dimensions'] == [n+2*d for n,d in zip(o['dimensions'],o['canvas_offset_px'])]
    assert o['preceding_approved_1f_art_sha256'] == 'fa9c12457a39329fc9d33d98dd2e49b43e4b44ee9e689cdd5809c346247f36b6'
    assert o['bw1_annotation_sha256'] == '1f81d82f75ae716223524bb33e589efbd94d9b349f6aad1e1acb096425be19cd'
    assert not v['atlas']['resampling']
    crop = o['bw1_port_crops_exact_pixels_match']
    assert set(crop) == {'b2f','north_east','south_west','south_east','inside_steps'}
    g = v['reference_coordinate_space']
    assert len(g['shell']) == 40 and len(g['floor_regions']) == 7 and len(g['raised_rock']) == 13
    assert len(g['fixed_charged_crystals']) == len(g['floating_crystals_visual']) == 5
    a=v['visual_anchors']
    steps=g['external_floor_steps']
    expected = {
        'one_f_story_arrival_southeast': ([830,733], 'south_east', '1F b1f_southeastern_story_descent'),
        'one_f_west_optional_return': ([120,623], 'south_west', '1F b1f_west_item_branch'),
        'one_f_main_return_northeast': ([689,108], 'north_east', '1F b1f_northern_return_to_n_side'),
        'b2f_northwest_branch': ([444,157], 'b2f', 'optional B2F, not drawn or enabled'),
    }
    assert set(a) == set(expected)
    assert set(steps) == set(expected)-{'b2f_northwest_branch'}
    assert v['adjacency_correspondence_reference_only'] == {k: e[2] for k,e in expected.items()}
    assert len({tuple(entry['original_xy']) for entry in a.values()})==4
    for k,(p,cname,_) in expected.items():
        assert a[k]['original_xy'] == p and a[k]['preview_xy'] == [p[0]+7,p[1]+9]
        x1,y1,x2,y2=crop[cname]
        assert x1 < p[0] < x2 and y1 < p[1] < y2
        if k in steps:
            xs,ys=zip(*steps[k])
            assert min(xs) < p[0] < max(xs) and min(ys) < p[1] < max(ys)
    assert set(g['internal_level_steps']) == {'plasma_corridor_southern_treads','upper_chamber_east_treads'}
    corridor=g['plasma_corridor_reference_centerline_visual_only']
    assert corridor[0] == [828,736] and corridor[-1] == [686,110] and len(corridor) == 26
    assert v['remaining_floor_not_drawn']['floor'] == 'B2F'
    rt=v['runtime']
    assert set(rt) == {'transfers','new_ids','collision_data','battles','events','items','active_push_mechanics','other_floor_drawn','b2w2_specific_content','integration'}
    assert not any(rt.values())
    r=v['registry_evidence']
    assert (r['scope'],r['map_id'],r['registry_key'],r['state'],r['ref'],r['blob']) == ('cave_complex_only',4014,COMPLEX,'reserved',REV,BLOB)
    assert maps[COMPLEX]['owner'] == 'unova' and maps[COMPLEX]['state'] == 'reserved'
    assert [k for k,d in maps.items() if d.get('id') == 4014] == [COMPLEX]
    assert [k for k in maps if k.startswith('unova:') and 'chargestone' in k] == [COMPLEX]

raw=Path(__file__).with_name('unova-chargestone-b1f-v1-geometry.json').read_bytes()
digest=sha256(raw).hexdigest()
assert digest == SHA, f'Expected exact geometry, got {digest}'
b=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert sha1(f'blob {len(b)}\0'.encode()+b).hexdigest() == BLOB
v,maps=json.loads(raw),json.loads(b)['maps']
validate(v,maps)
mutations = [
    lambda d:d.update(map_id=4014),
    lambda d:d['visual_anchors'].pop('one_f_west_optional_return'),
    lambda d:d['visual_anchors']['b2f_northwest_branch'].update(original_xy=[689,108]),
    lambda d:d['adjacency_correspondence_reference_only'].update(one_f_main_return_northeast='1F b1f_west_item_branch'),
    lambda d:d['reference_coordinate_space']['external_floor_steps'].update(b2f_northwest_branch=[[444,157]]),
    lambda d:d['runtime'].update(transfers=1),
    lambda d:d['runtime'].update(active_push_mechanics=1),
    lambda d:d['runtime'].update(other_floor_drawn=True),
]
for mutate in mutations:
    wrong=deepcopy(v)
    mutate(wrong)
    try:
        validate(wrong,maps)
    except AssertionError:
        pass
    else:
        raise AssertionError('Reject altered geometry or scope')
print(f'UNOVA_CHARGESTONE_B1F_APPROVED_V1_GEOMETRY_QA_OK mapid=unassigned complex_map=4014 grid=28x29 one_f_stairs=3 separate_b2f_branch=1 outdoor_exits=0 negative_cases={len(mutations)} source_only=true new_transfers=0 geometry={digest} art_ref={ART}')
