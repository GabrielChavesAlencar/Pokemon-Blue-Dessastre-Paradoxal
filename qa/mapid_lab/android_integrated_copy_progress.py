"""Low-overhead, byte-weighted progress for a private MapID handoff."""
from time import monotonic


def copy_progress(label, files, names, *, emit=None, now=monotonic, interval=8):
    """Return a callback, not a receipt; done is printed only by the publisher."""
    if emit is None:
        emit=lambda message: print(message,flush=True)
    starts={}
    total=0
    for name in names:
        if name not in files:
            continue
        size=files[name]["size"]
        starts[name]=(len(starts)+1,total,size)
        total+=size
    next_message=now()
    last_amount=-1

    def checkpoint(name, offset):
        nonlocal next_message,last_amount
        if name not in starts:
            return
        index,begin,size=starts[name]
        if not isinstance(offset,int) or not 0 <= offset <= size:
            return
        amount=begin+offset
        when=now()
        if amount <= last_amount or when < next_message:
            return
        percentage=min(99,int(amount*100/max(1,total)))
        emit(f"{label}: arquivo {index}/{len(starts)}, {percentage}% dos dados.")
        next_message=when+interval
        last_amount=amount
    return checkpoint
