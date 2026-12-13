from copy import deepcopy
from hashlib import sha1,sha256
from pathlib import Path
import json,sys

SHA = 'b56f1c5e8f954171d80e45c4acf66e0a063ad86576b7baf40df60c089586703a'
ART = 'fa9c12457a39329fc9d33d98dd2e49b43e4b44ee9e689cdd5809c346247f36b6'
BLOB = '0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11'
REV = '82f0c7029596c3f5f99f3c8337d341d18478a70f'
COMPLEX = 'unova:bw:chargestone_cave'

def validate(v,maps):
    assert (v['kind'],v['version'],v['owner'],v['region'],v['place']) == ('private_visual_candidate_only','V1','unova','Unova','Chargestone Cave 1F')
    assert v['map_id'] is None and v['art_sha256'] == ART
    assert v['grid'] == [46,28] and v['tile_px'] == 32
    assert v['dimensions'] == [1472,896] == [n*v['tile_px'] for n in v['grid']]
    o = v['original']
    assert o['dimensions'] == [1458,896] and o['uniform_comparison_scale'] == 1 and o['canvas_offset_px'] == [7,0]
    assert v['dimensions'] == [n+2*d for n,d in zip(o['dimensions'],o['canvas_offset_px'])]
    assert not v['atlas']['resampling']
    g = v['reference_coordinate_space']
    assert len(g['shell']) == 15
    assert set(g['floor_regions']) == {'west_floor_loop','west_return_spur','upper_magnet_lane','central_descent_spine','east_upper_lane','east_nook','right_bridge_approach','upper_internal_mouth','sealed_underpass_view'}
    assert len(g['raised_islands']) == 29 and len(g['dark_cliffs']) == 6
    assert len(g['fixed_charged_crystals']) == len(g['floating_crystals_visual']) == 10
    assert g['bridge'] == [671,608,1003,648]
    assert set(g['stairs']) == {'west_east_west_treads','west_and_east_side_treads'}
    assert all(len(xs)==4 for xs in g['stairs'].values())
    a=v['visual_anchors']
    expected = {
        'route_6_southwest':[97,862],
        'mistralton_northeast':[1322,106],
        'b1f_west_item_branch':[384,636],
        'b1f_southeastern_story_descent':[1148,748],
        'b1f_northern_return_to_n_side':[950,116],
        'bridge_west_approach':[672,628],
        'bridge_east_approach':[1000,628],
        'n_exit_side_visual_only':[1242,222],
    }
    assert set(a) == set(expected)
    for k,p in expected.items():
        assert a[k]['original_xy'] == p and a[k]['preview_xy'] == [p[0]+7,p[1]]
    assert all(len({tuple(a[k]['original_xy']) for k in ks})==len(ks) for ks in (
        ('route_6_southwest','mistralton_northeast','b1f_west_item_branch','b1f_southeastern_story_descent','b1f_northern_return_to_n_side'),
        ('bridge_west_approach','bridge_east_approach')))
    xl,yt,xr,yb=g['bridge']
    west,east=(a[k]['original_xy'] for k in ('bridge_west_approach','bridge_east_approach'))
    assert xl < west[0] < east[0] < xr and yt < west[1] == east[1] < yb
    assert 0 < west[0]-xl <= 3 and 0 < xr-east[0] <= 3
    assert len(v['story_sequence_reference_only']) == 7
    assert [x['floor'] for x in v['remaining_floors_not_drawn']] == ['B1F','B2F']
    rt=v['runtime']
    assert set(rt) == {'transfers','new_ids','collision_data','battles','events','items','active_push_mechanics','lower_floors_drawn','b2w2_content','integration'}
    assert not any(rt.values())
    r=v['registry_evidence']
    assert (r['scope'],r['map_id'],r['registry_key'],r['state'],r['ref'],r['blob']) == ('cave_complex_only',4014,COMPLEX,'reserved',REV,BLOB)
    assert maps[COMPLEX]['owner'] == 'unova' and maps[COMPLEX]['state'] == 'reserved'
    assert [k for k,d in maps.items() if d.get('id') == 4014] == [COMPLEX]
    assert [k for k in maps if k.startswith('unova:') and 'chargestone' in k] == [COMPLEX]

raw=Path(__file__).with_name('unova-chargestone-1f-v1-geometry.json').read_bytes()
digest=sha256(raw).hexdigest()
assert digest == SHA, f'Expected exact geometry, got {digest}'
b=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert sha1(f'blob {len(b)}\0'.encode()+b).hexdigest() == BLOB
v,maps=json.loads(raw),json.loads(b)['maps']
validate(v,maps)
mutations = [
    lambda d:d.update(map_id=4014),
    lambda d:d['visual_anchors'].pop('b1f_northern_return_to_n_side'),
    lambda d:d['visual_anchors'].update(extra_outside=d['visual_anchors']['mistralton_northeast']),
    lambda d:d['visual_anchors']['mistralton_northeast'].update(original_xy=[1315,105],preview_xy=[1322,105]),
    lambda d:d['reference_coordinate_space'].update(bridge=[710,608,1003,648]),
    lambda d:d['runtime'].update(active_push_mechanics=1),
    lambda d:d['runtime'].update(transfers=1),
    lambda d:d['runtime'].update(lower_floors_drawn=1),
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
print(f'UNOVA_CHARGESTONE_1F_APPROVED_V1_GEOMETRY_QA_OK mapid=unassigned complex_map=4014 grid=46x28 exterior_thresholds=2 b1f_mouths=3 bridge=1 negative_cases={len(mutations)} source_only=true new_transfers=0 geometry={digest} art_ref={ART}')
