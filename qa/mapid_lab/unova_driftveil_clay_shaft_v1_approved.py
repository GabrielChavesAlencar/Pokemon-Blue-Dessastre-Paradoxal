from copy import deepcopy
from hashlib import sha1, sha256
from pathlib import Path
import json
import sys

SHA = '8255823ae4c766a42d570ab183874097d8aa9f8088b6fbe5d1f757cd4b267bba'
ART = '619f0331fd470770032e6267c0bc45c53ea54c38a65dcb9af17df4b4e1d8b92c'
BLOB = '0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11'
REV = '82f0c7029596c3f5f99f3c8337d341d18478a70f'
COMPLEX = 'unova:bw:driftveil_gym'
LIFT_ORDER = ('upper_hall_land_profile','upper_center','upper_east','middle_east','middle_west','lower_west','final_central_descent')

def validate(v, maps):
    assert (v['kind'], v['version'], v['owner'], v['region']) == ('private_visual_candidate_only','V1','unova','Unova')
    assert v['map_id'] is None and v['place'] == 'Driftveil Gym - main shaft' and v['art_sha256'] == ART
    assert v['grid'] == [24,36] and v['tile_px'] == 32
    assert v['dimensions'] == [768,1152] == [n * v['tile_px'] for n in v['grid']]
    orig = v['original']
    assert orig['dimensions'] == [368,560] and orig['uniform_comparison_scale'] == 2
    assert orig['canvas_offset_px'] == [16,16] and not v['atlas']['resampling']
    assert v['dimensions'] == [2 * (n+o) for n,o in zip(orig['dimensions'],orig['canvas_offset_px'])]
    g = v['reference_coordinate_space']
    assert len(g['shaft_shell']) == 23 and len(g['catwalks']) == 7
    assert g['catwalks']['lower_west_perch'][2] < g['catwalks']['lower_east_perch'][0]
    assert g['catwalks']['rear_upper_level_1'][1] < g['catwalks']['rear_crossing_level_2'][1] < g['catwalks']['lower_central_bridge'][1]
    faces = g['visible_lift_faces']
    assert tuple(faces) == LIFT_ORDER
    for f in faces.values():
        xmin,ymin,xmax,ymax = f['b']
        assert xmin < xmax and ymin < ymax
        left,right = f['panels']
        assert (left[2],right[2]) == ('up','down') and left[3] is (not right[3])
        assert xmin <= left[0] < right[0] <= xmax and ymin <= left[1] <= right[1] <= ymax
    anchors = v['visual_anchors']
    assert set(anchors) == {'arrival_from_hall','rear_west_catwalk_turn','final_central_lift'}
    for anchor in anchors.values():
        assert anchor['preview_xy'] == [2*n+16 for n in anchor['original_xy']]
    hx,hy = anchors['arrival_from_hall']['original_xy']
    wx,wy = anchors['rear_west_catwalk_turn']['original_xy']
    fx,fy = anchors['final_central_lift']['original_xy']
    assert [hx,hy,wx,wy,fx,fy] == [183,116,31,243,185,449]
    x1,y1,x2,y2=faces['final_central_descent']['b']
    assert x1 < fx < x2 and y1 < fy < y2 and hy < wy < fy
    topology = v['story_topology_reference_only']
    assert len(topology) == 11, 'Expected exact number of reference edges'
    actual = [(r['from'],r['to'],r['direction'],r['optional']) for r in topology]
    expected = [
       ('hall','Felix_landing','down',False),
       ('Felix_landing','second_level','down',False),
       ('second_level','Sterling_optional','up',True),
       ('Sterling_optional','second_level','down',True),
       ('second_level','Don_landing','rear_and_west_catwalk',False),
       ('Don_landing','third_level','down',False),
       ('third_level','Isaac_optional','up_right',True),
       ('Isaac_optional','third_level','down',True),
       ('third_level','upper_walkway','up_rear_lift',False),
       ('upper_walkway','Katie_walkway','horizontal',False),
       ('Katie_walkway','bottom_arena','down_final_central',False),
    ]
    assert actual == expected
    runtime = v['runtime']
    assert set(runtime) == {'transfers','new_ids','collision_data','battles','events','items','working_lifts','conveyors','hall_included','arena_included','other_region_changes','integration'}
    assert not any(runtime.values())
    r = v['registry_evidence']
    assert (r['scope'],r['map_id'],r['registry_key'],r['state'],r['ref'],r['blob']) == ('gym_complex_only',4021,COMPLEX,'reserved',REV,BLOB)
    assert maps[COMPLEX]['owner'] == 'unova' and maps[COMPLEX]['state'] == 'reserved'
    assert [k for k,d in maps.items() if d.get('id') == 4021] == [COMPLEX]
    assert [k for k in maps if k.startswith('unova:') and 'driftveil_gym' in k] == [COMPLEX]

raw = Path(__file__).with_name('unova-driftveil-clay-shaft-v1-geometry.json').read_bytes()
digest = sha256(raw).hexdigest()
assert digest == SHA, f'Expected exact approved geometry, received {digest}'
b = (Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert sha1(f'blob {len(b)}\0'.encode()+b).hexdigest() == BLOB
v, maps = json.loads(raw), json.loads(b)['maps']
validate(v,maps)

mutations = [
    lambda d:d.update(map_id=4021),
    lambda d:d['reference_coordinate_space']['visible_lift_faces'].pop('lower_west'),
    lambda d:d['story_topology_reference_only'][8].update(direction='down'),
    lambda d:d['story_topology_reference_only'][10].update(direction='up'),
    lambda d:d['story_topology_reference_only'][6].update(optional=False),
    lambda d:d['runtime'].update(conveyors=1),
    lambda d:d['runtime'].update(working_lifts=1),
    lambda d:d['runtime'].update(arena_included=True),
]
for mutate in mutations:
    wrong = deepcopy(v)
    mutate(wrong)
    try:
        validate(wrong,maps)
    except AssertionError:
        pass
    else:
        raise AssertionError('Reject altered approved geometry/scope')
print(f'UNOVA_DRIFTVEIL_CLAY_SHAFT_APPROVED_V1_GEOMETRY_QA_OK mapid=unassigned complex_map=4021 grid=24x36 lift_faces=7 reference_edges=11 mandatory_rear_ascent=1 final_central_descent=1 negative_cases={len(mutations)} source_only=true new_transfers=0 geometry={digest} art_ref={ART}')
