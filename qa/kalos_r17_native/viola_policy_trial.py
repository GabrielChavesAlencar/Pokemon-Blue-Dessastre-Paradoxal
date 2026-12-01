"""Create an isolated Viola policy proof and update only its two installed scripts."""
from hashlib import sha256
from pathlib import Path
import sys
import re

PLUGIN_PATH=Path("Plugins")/"ZZZZ Blue Story and Presentation"
CACHED=Path("Data")/"PluginScripts.rxdata"
BASELINE="KALOS_VIOLA_NATIVE_BATTLE_OK:2_FOES_BUG_ONCE_TM83_REFUSED"
EXPECTED={
    "Story.rb":(
        "6c176bd3e64ce081a8ea31f9a14f87f28ec0bd2b2513407af31d3938b6ae3168",
        "bd66f99a1bfde86a07f362eb175929861d5f54b4f199b67f2ade29a20729a88c",
    ),
    "Campaign.rb":(
        "08a1f69e1cd524fc687a3496dd9bc203b247e116ed68892a80f777ae3131bd13",
        "ebee2b9046f2382f6b99a126c84b94dfe1e7d755c6771b55e6c415ebb54c1279",
    ),
}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def direct(root,relative):
    path=root/relative
    need(path.resolve(strict=True)==path and path.is_file() and not path.is_symlink(),
         "Missing or unexpected scratch input: "+str(relative))
    return path


def sha(blob):
    return sha256(blob).hexdigest()


def text_hash(blob):
    return sha(blob.replace(b"\r\n",b"\n"))


def prepare(old,new):
    old=old.resolve(strict=True)
    new=new.absolute()
    need(old.name=="kalos-viola-battle-overlay" and new.name=="kalos-viola-policy-overlay" and
         old.parent==new.parent and not new.exists(),"Need distinct proof folders")
    need(direct(old,"native-proof.txt").read_text("ascii")==BASELINE,"Baseline must already be green")
    trace=direct(old,"stage-proof.txt").read_text("ascii").splitlines()
    need(any(re.fullmatch(r"EFFECTIVE_PARTY \[\[:MASQUERAIN, 70, [1-9]\d*\], \[:VIVILLON, 70, [1-9]\d*\]\] DECISION=0",line)
             for line in trace),"Baseline must exhibit the original native species difference")
    payload=("MapInfos.rxdata","Map297.rxdata","Map298.rxdata","Map299.rxdata",
             "PBS/trainers_kalos_opening.txt","PBS/trainer_types_kalos_opening.txt",
             "KalosOpeningBattle.rb","KalosOpeningStory.rb")
    files={p:direct(old,p).read_bytes() for p in payload}
    new.mkdir()
    (new/"PBS").mkdir()
    for rel,data in files.items():
        (new/rel).write_bytes(data)
    print("KALOS_POLICY_STANDALONE_FIXTURE_ONLY",flush=True)


def install_in_scratch(work,copy,qa):
    need(copy.parent==work and copy.name in ("kalos-viola-policy-throwaway","kalos-viola-item-throwaway") and
         qa.parent==work and qa.name=="kalos-r17-native-dry-tools" and
         copy.resolve(strict=True)==copy and qa.resolve(strict=True)==qa,
         "Policy installer is only for the isolated hosted clone")
    need(not (copy/"Game.rgssad").exists(),"Packed archive would skip native plugin recompilation")
    archive=direct(copy,CACHED)
    patches=[]
    for name,(old,new) in EXPECTED.items():
        p=direct(copy,PLUGIN_PATH/name)
        data=direct(qa,"policy-"+name).read_bytes()
        need(text_hash(p.read_bytes())==old and text_hash(data)==new,"Unpinned policy input: "+name)
        patches.append((p,data))
    plugins=copy/"Plugins"
    def snapshot():
        result={}
        for path in plugins.rglob("*"):
            if path.name=="meta.txt" or path.suffix.lower()==".rb":
                rel=path.relative_to(copy)
                result[rel]=sha(direct(copy,rel).read_bytes())
        return result
    before=snapshot()
    need(all(p.relative_to(copy) in before for p,_ in patches),"Missing actual native plugin")
    for p,data in patches:
        p.write_bytes(data)
    after=snapshot()
    need(set(before)==set(after) and {k for k in before if before[k]!=after[k]}==
         {p.relative_to(copy) for p,_ in patches},"Unexpected plugin source changes")
    # An argv debug boot compiles all existing installed plugin files from scratch,
    # with only these two source changes. Never hand-edit the full native cache.
    archive.unlink()
    need(not archive.exists(),"Must force the actual native plugin loader to rebuild this scratch cache")
    print("KALOS_POLICY_RECOMPILE_REQUIRED:Story.rb,Campaign.rb",flush=True)


if __name__=="__main__":
    prepare(*map(Path,sys.argv[1:]))
