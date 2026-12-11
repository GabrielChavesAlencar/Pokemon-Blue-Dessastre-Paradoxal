from copy import deepcopy
from pathlib import Path
import hashlib
import json
import sys

ART = '56a4615270911597f39c00fc3b5faa2cf27bfdab77335689007c74ecaaab34ae'
GEOMETRY = '17b981277a3356f70dccf406001f4c870e375ca0bf09a7490dffd0107c5c0645'
BLOB = '0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11'
REGISTRY_REV = '82f0c7029596c3f5f99f3c8337d341d18478a70f'
COMPLEX = 'unova:bw:cold_storage'

def bounds(poly):
    xs, ys = zip(*poly)
    return min(xs), min(ys), max(xs), max(ys)

def validate(v, maps):
    assert v['kind'] == 'private_visual_candidate_only' and v['version'] == 'V1'
    assert v['owner'] == 'unova' and v['map_id'] is None
    assert v['place'] == 'Cold Storage - main warehouse' and v['art_sha256'] == ART
    assert v['grid'] == [34, 34] and v['tile_px'] == 32
    assert v['dimensions'] == [n * v['tile_px'] for n in v['grid']]
    org = v['original']
    assert org['dimensions'] == [540, 532] and org['uniform_comparison_scale'] == 2
    assert org['canvas_offset_px'] == [4, 10] and not v['atlas']['resampling']
    ref = v['reference_coordinate_space']
    assert bounds(ref['floor_shell']) == (11, 3, 525, 525)
    assert bounds(ref['floor']) == (19, 85, 521, 524)
    assert (179 - 126) == v['measurements']['original_south_threshold_width']
    assert (525 - 11) == v['measurements']['original_inner_wall_width_at_north']
    anchors = v['visual_anchors']
    assert set(anchors) == {'only_exterior_port', 'plasma_container_opening_only', 'return_stair'}
    exterior, container, stair = (anchors[k] for k in
            ('only_exterior_port', 'plasma_container_opening_only', 'return_stair'))
    for a in anchors.values():
        assert a['preview_xy'] == [
            n * org['uniform_comparison_scale'] + o
            for n, o in zip(a['original_xy'], org['canvas_offset_px'])
        ]
    assert exterior['original_xy'] == [152, 521]
    assert container['original_xy'] == [98, 181]
    assert stair['original_xy'] == [38, 397]
    assert exterior['original_xy'][0] - container['original_xy'][0] == 54
    assert exterior['original_xy'][0] - container['original_xy'][0] == v['measurements']['entrance_and_container_center_horizontal_separation_ref_px']
    xl, yt, xr, yb = ref['freestanding_stairs']['west_return']
    sx, sy = stair['original_xy']
    assert xl < sx < xr and yt < sy < yb
    assert container['original_xy'][1] < sy < exterior['original_xy'][1]
    patches = ref['ice_patches']
    assert set(patches) == {'west_first_field', 'central_dogleg'}
    west, center = (bounds(patches[k]) for k in ('west_first_field', 'central_dogleg'))
    assert west == (87, 279, 183, 403) and list(west) == v['measurements']['original_first_ice_patch_BBox']
    assert center == (215, 194, 378, 319) and list(center) == v['measurements']['original_central_ice_BBox']
    assert west[2] < center[0] and len(patches['central_dogleg']) == 18
    assert set(ref['raised_block_banks']) == {'west_ice_block_bank', 'northeast_l_ice_block_bank'}
    wr = bounds(ref['raised_block_banks']['west_ice_block_bank'])
    assert wr[0] < west[0] and wr[1] < west[1] and wr != west
    runtime = v['runtime']
    assert set(runtime) == {'transfers', 'new_ids', 'ice_slide_logic', 'collision_data',
        'battles', 'events', 'items', 'yard_duplicate', 'plasma_container_interior', 'integration'}
    assert not any(runtime.values())
    r = v['registry_evidence']
    assert r['scope'] == 'complex_only' and r['map_id'] == 4015
    assert r['registry_key'] == COMPLEX and r['blob'] == BLOB and r['ref'] == REGISTRY_REV
    assert maps[COMPLEX]['state'] == r['state'] == 'reserved' and maps[COMPLEX]['owner'] == 'unova'
    assert [k for k,x in maps.items() if x.get('id') == 4015] == [COMPLEX]
    assert [k for k in maps if k.startswith('unova:') and 'cold_storage' in k] == [COMPLEX]

raw = Path(__file__).with_name('unova-cold-storage-warehouse-v1-geometry.json').read_bytes()
digest = hashlib.sha256(raw).hexdigest()
assert digest == GEOMETRY, f'Exact approved geometry byte hash differs: {digest}'
b = (Path(sys.argv[1]) / 'qa/mapid_lab/extended_registry.json').read_bytes()
assert hashlib.sha1(f'blob {len(b)}\0'.encode() + b).hexdigest() == BLOB
v, maps = json.loads(raw), json.loads(b)['maps']
validate(v, maps)

cases = [
    (lambda z: z.update(map_id=4015), 'reuse complex Map4015'),
    (lambda z: z['runtime'].update(transfers=1), 'activate a transfer'),
    (lambda z: z['runtime'].update(ice_slide_logic=1), 'activate ice-slide logic'),
    (lambda z: z['runtime'].update(plasma_container_interior=True), 'include separate container interior'),
    (lambda z: z['runtime'].update(yard_duplicate=True), 'duplicate the exterior yard'),
    (lambda z: z['visual_anchors'].update(extra_exterior_port=z['visual_anchors']['return_stair']), 'convert return stairs into extra exterior exit'),
    (lambda z: z['reference_coordinate_space']['ice_patches'].pop('central_dogleg'), 'omit the central ice patch'),
    (lambda z: z['original'].update(uniform_comparison_scale=3), 'change comparison scale'),
]
for change, label in cases:
    mutated = deepcopy(v)
    change(mutated)
    try:
        validate(mutated, maps)
    except AssertionError:
        pass
    else:
        raise AssertionError(f'Must reject {label}')

print(f'UNOVA_COLD_STORAGE_WAREHOUSE_APPROVED_V1_GEOMETRY_QA_OK mapid=unassigned complex_map=4015 grid=34x34 exterior_ports=1 ice_fields=2 negative_cases={len(cases)} source_only=true new_transfers=0 geometry={digest} art_ref={ART}')
