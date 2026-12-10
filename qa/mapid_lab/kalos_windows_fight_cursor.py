"""Pick the next adjacent physical fight-menu key from observed valid slots."""
from collections import deque


def next_step(cursor,target,occupied):
    slots=frozenset(occupied)
    if not slots or not slots<=set(range(4)) or cursor not in slots or target not in slots:
        raise ValueError("Fight cursor/target outside occupied parsed move slots")
    if target==cursor:
        return None
    # 0 1
    # 2 3  -- don't route through a vacant move in the last cell.
    seen={cursor}
    q=deque([(cursor,None)])
    while q:
        at,first=q.popleft()
        for neighbor,key in ((at^1,4 if at&1 else 6),(at^2,8 if at&2 else 2)):
            if neighbor not in slots or neighbor in seen:
                continue
            chosen=first if first is not None else key
            if neighbor==target:
                return chosen
            seen.add(neighbor)
            q.append((neighbor,chosen))
    raise ValueError("Fight cursor has no occupied-slot path to selected move")


if __name__=="__main__":
    assert next_step(1,2,[0,1,2])==4
    assert next_step(0,2,[0,1,2])==2
    assert next_step(2,2,[0,1,2]) is None
    assert next_step(3,0,[0,1,2,3])==4
    for wrong in ((1,2,[1,2]),(3,2,[0,1,2]),(1,4,[0,1,2]),(1,2,[0,1,2,7])):
        try:
            next_step(*wrong)
        except ValueError:
            pass
        else:
            raise AssertionError("An unwitnessed or disconnected slot was accepted")
    print("MAPID_WINDOWS_KALOS_R05_FIGHT_CURSOR_CONTRACT_OK three_slots_no_empty_corner=true wrong_slots_rejected=true native=false")
