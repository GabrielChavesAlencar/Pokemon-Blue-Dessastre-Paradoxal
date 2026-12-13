"""Static atlas page boundaries; no engine or saves."""
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from PIL import Image
from unova_batch_visual_atlases import compile_art

class Paging(unittest.TestCase):
    def test_spill_preserves_rgba_and_last_partial_page(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            img=Image.new("RGBA",(33*32,32*32))
            for i in range(33*32):
                x=i%33*32; y=i//33*32
                img.paste((i%256,i//256,173,(i%254)+1),(x,y,x+32,y+32))
            src=root/"src.png"
            img.save(src)
            info=compile_art(src,sha256(src.read_bytes()).hexdigest(),root/"out")
            self.assertEqual([x["slots"] for x in info["atlas_pages"]],[1024,32])
            self.assertEqual([x["height_px"] for x in info["atlas_pages"]],[4096,128])
            self.assertFalse(info["rpg_maker_tileset_compatible"])

    def test_bad_grid_not_normalized(self):
        with tempfile.TemporaryDirectory() as t:
            src=Path(t)/"src.png"
            Image.new("RGBA",(31,32)).save(src)
            out=Path(t)/"out"
            expected=sha256(src.read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError,"Source changed"):
                compile_art(src,"wrong hash",out)
            self.assertEqual(compile_art(src,expected,out)["status"],"requires_grid_review")
            self.assertFalse(out.exists())

if __name__=="__main__":
    unittest.main()
