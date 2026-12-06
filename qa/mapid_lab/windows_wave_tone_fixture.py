"""Non-production tone control for the exact Windows engine; never a release gate."""
import hashlib
import io
import math
from pathlib import Path
import struct
import wave
import zlib

from scripts.official_rules.prepare_restore import RubyString, dump

GAME_BLOB="3f9b0654963334e033f59d34a42d52b12135feeb"
GAME_SHA="5c75e92fcbb6ec50b9f8fc61913d751a8945d6a1fc69c3017c7b8686b532bf04"
FILES={
    "Game.exe":(14732288,GAME_BLOB),
    "x64-msvcrt-ruby310.dll":(9768764,"d2d47425804485ae751eb009f7c6d0679ccef4d3"),
    "zlib1.dll":(120302,"92b6761aba93ff29eaaf45bea9edd5af4d0de5d7"),
}
RATE=24000
MAIN=b"""
def wait_ms(seconds)
  until_at=System.uptime+seconds
  while System.uptime<until_at
    Graphics.update
    Input.update
  end
end
def mark(phase)
  File.open("phase-"+phase+".txt","wb") { |io| io.write(ENV.fetch("BLUE_QA_WAVE_NONCE")) }
end
wait_ms(1.8)
mark("quiet-end")
Audio.bgm_play("Audio/BGM/blue-synthetic.wav",80,100)
mark("tone-start")
wait_ms(3.0)
Audio.bgm_stop
mark("tone-end")
wait_ms(1.2)
mark("fixture-end")
exit
"""


def need(ok,error):
    if not ok:
        raise ValueError(error)


def verify_binary(name,path):
    need(not path.is_symlink() and path.is_file(),"missing pinned fixture runtime")
    raw=path.read_bytes()
    n,g=FILES[name]
    need(len(raw)==n and hashlib.sha1(("blob %d" % n).encode()+b"\0"+raw).hexdigest()==g,
         "runtime digest disagrees with exact Decades pin")
    if name=="Game.exe":
        need(hashlib.sha256(raw).hexdigest()==GAME_SHA,"stock runtime identity mismatch")


def source_wav():
    sink=io.BytesIO()
    size=4*RATE
    raw=bytearray(size*2)
    for n in range(size):
        # Low amplitude, two frequencies, short fade and no copyrighted inputs.
        factor=min(1,n/(RATE/20),(size-1-n)/(RATE/20))
        sample=0.12*factor*(math.sin(2*math.pi*440*n/RATE)+0.4*math.sin(2*math.pi*660*n/RATE))
        struct.pack_into("<h",raw,n*2,int(sample*32767))
    with wave.open(sink,"wb") as out:
        out.setparams((1,2,RATE,size,"NONE","not compressed"))
        out.writeframes(raw)
    return sink.getvalue()


def script_archive():
    return b"\x04\x08"+dump([[0,RubyString(b"Main"),RubyString(zlib.compress(MAIN))]])


def config(wav_path):
    target=Path(wav_path).as_posix()
    need(all(c not in target for c in ("\r","\n",";","#",'"')),"unsafe scratch pathname")
    return ("[general]\ndrivers=wave\nfrequency=48000\nchannels=stereo\nsample-type=short\n"
            + "[wave]\nfile="+target+"\n").encode("utf8")
