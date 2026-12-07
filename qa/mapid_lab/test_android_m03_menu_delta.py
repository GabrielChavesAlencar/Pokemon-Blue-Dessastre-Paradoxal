"""Pure 640x320 rendered selection controls; no inputs or emulator."""
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import unittest

from PIL import Image, ImageDraw, ImageFont

from qa.mapid_lab.android_m03_menu_delta import paired_menu_delta
from qa.mapid_lab.android_m03_selection_visual import ATLAS, BG, DISPLAY, FIT, MODES, STRETCH, SelectionVisual


def png(im):
    out=BytesIO(); im.save(out,format="PNG"); return out.getvalue()


class DeltaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        top = Path(os.environ["M03_MENU_SYNTHETIC_ASSETS"]).resolve(strict=True)
        cls.model = SelectionVisual(*[(top / p[0]).read_bytes() for p in (BG,ATLAS)])
        cls.font = ImageFont.truetype("DejaVuSans.ttf",22)

    def render(self,state,rect,mode,*,overlay=True,label="MapID Lab (Preview)",edit=None):
        stage=self.model.templates[state].copy()
        draw=ImageDraw.Draw(stage)
        draw.text((80,94),label,font=self.font,fill=(248,248,248))
        if overlay:
            for box in ((60,27,72,129),(466,26,511,372)):
                draw.rectangle(box,fill=(44,28,120))
        if edit:
            edit(stage)
        out=Image.new("RGB",DISPLAY)
        out.paste(stage.resize((rect[2]-rect[0],rect[3]-rect[1]),mode),rect[:2])
        return png(out)

    def evaluate(self,one,two,rects):
        return paired_menu_delta(one,two,rects,baseline_sha256=sha256(one).hexdigest())

    def test_realistic_bounds_filters_and_side_overlays(self):
        for rect in (FIT, STRETCH, (125,3,526,304), (117,0,535,314), (112,0,539,320)):
            for mode in MODES:
                with self.subTest(rect=rect,mode=mode):
                    one,two=[self.render(s,rect,mode) for s in (1,2)]
                    hits=self.evaluate(one,two,[rect])
                    self.assertTrue(hits)
                    self.assertEqual((hits[0].selection.viewport,hits[0].selection.selected_row),(rect,2))
                    self.assertTrue(all(len(g)>=2 for g in hits[0].rail_y))
                    self.assertGreaterEqual(hits[0].vote_count,56)
                    self.assertLessEqual(hits[0].phase_cost,12)

    def test_small_coarse_crop_error_keeps_bounded_crops(self):
        real=(112,0,539,320)
        coarse=[(115,1,535,319),(110,1,541,319),(112,0,539,320),(113,0,539,320),(114,0,539,320)]
        a,b=[self.render(s,real,Image.Resampling.BILINEAR) for s in (1,2)]
        hits=self.evaluate(a,b,coarse)
        self.assertTrue(hits)
        self.assertLessEqual(len(hits),4)
        self.assertTrue(all(c.selection.viewport in coarse for c in hits))

    def test_malformed_wrong_baseline_and_partial_transitions_refused(self):
        r,m=FIT,Image.Resampling.NEAREST
        a=self.render(1,r,m)
        def retain_first_row(im):
            im.paste(self.model.templates[1].crop((210,32,440,78)),(210,32))
        def retain_one_rail(im):
            im.paste(self.model.templates[1].crop((210,120,440,126)),(210,120))
        def coat_one_flat_line(im):
            draw=ImageDraw.Draw(im)
            for y in (32,72,80,120):
                draw.line((210,y,440,y), fill=(255,155,0))
        def change_left(im):
            ImageDraw.Draw(im).rectangle((0,0,47,383),fill=(0,0,0))
        for image in (a,b"wrong",self.render(2,STRETCH,m),
                      self.render(2,r,m,edit=retain_first_row),self.render(2,r,m,edit=retain_one_rail),
                      self.render(1,r,m,edit=coat_one_flat_line),self.render(2,r,m,edit=change_left)):
            with self.subTest(image=len(image)):
                self.assertFalse(self.evaluate(a,image,[r]))
        b=self.render(2,r,m)
        self.assertFalse(paired_menu_delta(a,b,[r]))  # default is the actual known production-frame SHA
        self.assertFalse(self.evaluate(a,b,[r]*41))

    def test_border_delta_is_never_a_label_witness(self):
        a=self.render(1,FIT,Image.Resampling.BILINEAR)
        wrong=self.render(2,FIT,Image.Resampling.BILINEAR,label="MapID Lab (Practice)")
        selection=self.evaluate(a,wrong,[FIT])[0].selection
        self.assertFalse(selection.confirms_label("MapID Lab (Practice)"))


if __name__ == "__main__":
    unittest.main()
