import hashlib,json,sys
from pathlib import Path
raw=Path(__file__).with_name('unova-nacrene-lenora-v1-geometry.json').read_bytes()
digest=hashlib.sha256(raw).hexdigest(); assert digest=='edee0085978e4d76f8d8cecdac317c544f5460b4b086327dce3790dba4dcb8ab'
v=json.loads(raw); a=v['art']; g=v['source_xy_geometry']
assert v['schema']=='unova-private-authored-visual-v1' and v['mapid'] is None
assert a['grid']==[13,22] and a['canvas_px']==[416,704] and a['tile_px']==32 and not a['nonuniform_scale']
assert [i*2 for i in v['reference']['pixel_extent']]==a['canvas_px']
assert not any(v['activity'].values()) and a['retail_reference_pixels_in_raw']==0
w,e=g['two_vitrines_bbox']
assert e[0]-w[2]==g['vitrine_gap_px']==62
assert g['south_rail_west_bbox'][0]<g['south_tread_bbox'][0]
assert g['study_desk_bbox'][3]<g['wide_internal_stair_bbox'][1]<g['rug_bbox'][1]<g['single_exterior_access_south_bbox'][1]
assert g['study_only_north_access'] and g['back_wall_decor_not_exit'] and not v['registry']['independent_mapid_verified']
p=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert hashlib.sha1(f'blob {len(p)}\0'.encode()+p).hexdigest()==v['registry']['blob']
m=json.loads(p)['maps']
assert m['unova:bw:nacrene_gym']['id']==4036 and m['unova:bw:nacrene_museum']['id']==4037
assert not any('lenora' in k or ('nacrene' in k and ('basement' in k or 'b1f' in k)) for k in m)
assert a['raw_sha256']=='f7a2742a93b0c652f19a84725e39a1f06a0b8eef865670132daba41e58136236'
print(f"UNOVA_NACRENE_LENORA_APPROVED_V1_GEOMETRY_QA_OK mapid=unassigned grid=13x22 south_exit=1 vitrines=2 study_only=true source_only=true new_transfers=0 geometry={digest} art_ref={a['raw_sha256']}")
