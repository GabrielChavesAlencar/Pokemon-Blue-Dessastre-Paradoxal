"""A04ac QA witness parser. No map writes or production Paldea registration."""
import paldea_cabo_poco as cabo
import paldea_a04p_los_platos_center as nurse

BASE="refs/heads/qa/mapid-paldea-a04ac-los-platos-stock-respawn"
PROBE="paldea_a04ac_los_platos_respawn_native.rb"
MARKER="MAPID_PALDEA_A04AC_LOS_PLATOS_STOCK_RESPAWN_OK"
STOCK_SCRIPTS={
    b"Overworld":"0562e9fa2524c34a9de952b8588851904225380b2e6b41ee9f8e7a6f964ad0dd",
    b"Overworld_MapTransitionAnims":"ca4955508975ea0c5d55c3091877c4e60204d8f0e31a5b09f9d5d72ce92ddcb9",
}
POINT=[8001,27,11,8]
AWAY=[8012,36,27]
ROAD_OUT=[[8001,8012,3,[21,1],[21,0],[36,27],8,8]]
SOURCE_A04R={"run":47383173352,"head":"2f844c53ee0e180a316be1db4c6fa7d6caf1cc3c"}


def check_route(roads):
    cabo.need(isinstance(roads,list) and len(roads)==6 and
              roads[1:2]==ROAD_OUT and len(roads[0])==16 and
              (nurse.ID,*nurse.FRONT,8)==tuple(POINT),
              "not the witnessed Los Platos nurse and Area One exit")


def verify(value, nonce):
    expected=[nonce,MARKER,"8001,27,11,8","8012,36,27","17","2","one_stock_blackout",
              "seeded_faint_no_battle","no_save","no_regional_policy"]
    cabo.need(value.splitlines()==expected,"invalid Los Platos stock checkpoint witness")
    return dict(point=POINT.copy(),blackout_origin=AWAY.copy(),physical_walk_steps=18,physical_touch_steps=1,
                physical_road_transfers=1,stock_blackout_transfers=1,save_files_written=0,
                native_heal_confirmed=True,faint_seeded_by_qa=True,
                regional_policy_validated=False,production_nurse_changed=False,
                proof_predecessor=SOURCE_A04R.copy())
