"""Apply only the leased partial native regional retry."""
from qa.mapid_lab.android_joiplay_digest_retry_session import _migrate
from qa.mapid_lab.android_native_regional_retry_plan import plan

LEASE = "joiplay-native-regional-retry-v1.json"


def migrate(private_stage, download_dir, journal_parent, *, source, owner, checkpoint=None):
    return _migrate(private_stage, download_dir, journal_parent, source=source, owner=owner,
                    checkpoint=checkpoint, lease=LEASE, planner=plan)
