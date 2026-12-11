import hashlib,json,sys
from pathlib import Path
raw=Path(__file__).with_name('unova-pinwheel-interior-v1-geometry.json').read_bytes()
digest=hashlib.sha256(raw).hexdigest(); assert digest=='57cc83ac8b26db857893ee0930f9a8ee2135bf331b5b3a94589ac3ec564c8d67'
v=json.loads(raw); r=v['registry']; p=v['ports_visual']
assert v['state']=='visual_reference_only_not_mounted'
assert v['grid_xy']==[72,42] and v['native_cell_xy']==[32,32] and v['retail_composition_view_xy']==[2304,1330]
assert v['bottom_padding_px']==14 and v['source']['no_retail_raster_in_raw']
w,e=v['west_bridge_px'],v['east_bridge_px']
assert e[0]-w[2]==v['between_bridges_open_px']==27 and w[1]==e[1] and w[3]==e[3]
assert p['n_skyarrow']==[1331,326] and p['se_approved_exterior']==[1546,1047] and p['all_transfers_unchanged']
assert v['main_road_east_jog_dx_px']==1546-1331 and v['main_road_north_to_southeast_axial_dy_px']==1047-326
assert len(v['grass_by_sector'])==16 and len(v['steps_approximate_slope_axis_visual'])==12
assert len(v['annotation_four_story_waypoints_px_nonexact'])==4 and v['return_to_north_road']
assert not any((v['event_count'],v['new_warp_count'],v['mechanics_added'],v['separate_exterior_recreated'],r['independent_id_allocated']))
assert r['independent_interior_id'] is None and r['same_logical_registry_as_exterior']
b=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==r['blob']
m=json.loads(b)['maps']; row=m[r['complex_symbol']]
assert row['id']==r['complex_legacy_id']==4044 and row['state']==r['complex_state']=='reserved'
assert sum(t.get('id')==4044 for t in m.values())==1 and not any('pinwheel' in k and 'interior' in k for k in m)
assert v['art_sha256']=='2bdecd9d774535ac505e14e5a6c8608c4e22e2ee7ed464648136fefd1fdff130'
print(f"UNOVA_PINWHEEL_INTERIOR_APPROVED_V1_GEOMETRY_QA_OK mapid=unassigned complex=4044 grid=72x42 bridges=2 gap_px=27 source_only=true new_transfers=0 geometry={digest} art_ref={v['art_sha256']}")
