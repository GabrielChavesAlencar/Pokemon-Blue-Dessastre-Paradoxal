"""Mount just the approved Klawf den in an early-campaign QA fixture."""
import argparse
from pathlib import Path
from append_approved_sectors import append_sectors
from mount_approved_last_base_art import SITES

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","archive","out"): p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    source="cavernas/a05-herba-doce-klawf/mapa.png"
    match=[(mid,key,tuple(p for p in pieces if p[0]==source)) for mid,key,pieces in SITES if mid==8014]
    if len(match)!=1 or len(match[0][2])!=1:
        raise ValueError("The approved Klawf sector changed")
    append_sectors(a.base,a.archive,a.out,match,"provincial-approaches-receipt.json",0,
                   "provincial-caves-and-eatery-receipt.json","PALDEA_APPROVED_KLAWF_NATIVE_FIXTURE_MOUNT_OK")
