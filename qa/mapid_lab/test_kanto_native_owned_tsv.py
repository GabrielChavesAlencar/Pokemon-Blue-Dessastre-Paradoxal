"""Cross-language regression for the Windows-only fixture's private transport."""
import json
from pathlib import Path
import subprocess
import unittest
from qa.mapid_lab.kanto_playtest_native import plan_wire, read_mechanics_wire, NO_CUE

SIDE=Path(__file__).with_name("kanto_playtest_native.rb")
NONCE="a"*32
REV="b"*40
SET={"nonce":NONCE,"revision":REV}
MODE={"mode":"mechanics","label":"mechanics"}
RUBY=r"""
require ARGV.fetch(0)
x=BlueMapIDKantoPlaytestQA.decode_plan(STDIN.binmode.read)
need=BlueMapIDKantoPlaytestQA
if x.fetch("mode")=="mechanics"
  h={"field"=>12,"battle_active"=>12,"battle_bench"=>12,"amounts"=>[20,60,120]}
  f={"dark_map"=>350,"radius"=>[12,240],"native_effect"=>true,"thunder_required"=>true,
     "waterfall_preserved"=>true,"moves_unchanged"=>true}
  print need.encode_mechanics(x.merge("potions"=>h,"flash"=>f,"save_created"=>false))
else
  print x.fetch("music").fetch("348").fetch(0).bytes.pack("C*").unpack1("H*")+"\n"
  print x.fetch("connection").join(",")+"\n"
  print x.fetch("geometry")+"\n"
end
"""
def invoke(b):
    return subprocess.run(["ruby","--disable-gems","-e",RUBY,str(SIDE.resolve())],
                          input=b,capture_output=True,check=False)
class TransportTest(unittest.TestCase):
    def test_mechanics(self):
        b=plan_wire(SET|MODE)
        run=invoke(b)
        self.assertEqual(run.returncode,0,run.stderr)
        receipt=read_mechanics_wire(run.stdout,NONCE,REV)
        self.assertEqual(receipt["flash"]["radius"],[12,240])
        self.assertEqual(receipt["potions"]["amounts"],[20,60,120])
        self.assertIs(receipt["save_created"],False)
        for hot in (run.stdout.replace(b"\t12\t",b"\t13\t",1),run.stdout[:-1],run.stdout+b"\n",
                    run.stdout.replace(b"a"*32,b"c"*32,1),run.stdout[:-2]+b"1\n",run.stdout.replace(b"\t240\t",b"\t0\t",1)):
            with self.assertRaises((ValueError,RuntimeError)):
                read_mechanics_wire(hot,NONCE,REV)
    def test_routes(self):
        preset=SET|{"mode":"route","label":"candidate","geometry":"c"*64,"connection":[348,"S",0,352,"N",36]}
        for name,cue in (("Pokémon Rota 10",["Pokémon Rota 10",85,100]),(NO_CUE[0],list(NO_CUE))):
            b=plan_wire(preset|{"music":{"348":cue,"352":cue}})
            run=invoke(b)
            self.assertEqual(run.returncode,0,run.stderr)
            self.assertEqual(run.stdout.decode("ascii").splitlines(),[name.encode().hex(),"348,S,0,352,N,36","c"*64])
            for corrupt in (b.replace(b"\t352\t",b"\t348\t"),b.replace(b"\t36\t",b"\t036\t"),
                            b.replace(b"\tcandidate",b"\tother"),b.replace(b"\t0\t36\t",b"\t0\t1001\t"),
                            b.replace(name.encode().hex().encode(),b"ff"),b[:-1],b+b"extra\n",b"\0"+b):
                failure=invoke(corrupt)
                self.assertNotEqual(failure.returncode,0,corrupt)
                self.assertEqual(failure.stdout,b"")
    def test_scope(self):
        with self.assertRaises((ValueError,RuntimeError)):
            plan_wire(SET|MODE|{"unexpected":1})
        b=plan_wire(SET|MODE)
        for bad in (b.replace(b"BLUE_KANTO_QA_1",b"BLUE_KANTO_QA_9"), b+b"music\n",
                    b.replace(b"\tmechanics\tmechanics",b"\tmechanics\tbefore")):
            self.assertNotEqual(invoke(bad).returncode,0)

if __name__=="__main__":
    unittest.main()
