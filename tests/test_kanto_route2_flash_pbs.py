import ast
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

ROOT=Path(__file__).resolve().parents[1]
def isolate(read, declarations, options=None):
    tree=ast.parse(read.read_text(encoding="utf-8"))
    blocks=[]
    for stmt in tree.body:
        if isinstance(stmt,ast.FunctionDef) and stmt.name in declarations:
            blocks.append(stmt)
        if isinstance(stmt,ast.Assign) and any(isinstance(n,ast.Name) and n.id in declarations for n in stmt.targets):
            blocks.append(stmt)
    context=dict(options or {})
    exec(compile(ast.Module(body=blocks,type_ignores=[]),str(read),"exec"),context)
    return context

pbs=isolate(ROOT/"scripts/regions/pbs.py",{"read_blocks","HEADER"},{"re":re})
module=isolate(ROOT/"scripts/regions/k04_gameplay.py",{"install_flash_item","FLASH_ITEM_KEY","FLASH_ITEM_FIELDS","append"},pbs)
install=module["install_flash_item"]
key=module["FLASH_ITEM_KEY"]

class FlashPBS(unittest.TestCase):
    def test_adds_one_nonconsumable_hm_and_preserves_stock(self):
        with TemporaryDirectory() as name:
            root=Path(name); stock=root/"items.txt"; owned=root/"items_kanto.txt"
            original=b"[HM05]\nFieldUse = HM\nMove = WATERFALL\n[TM70]\nFieldUse = TR\nMove = FLASH\n"
            old_owned=b"[BIKEVOUCHER]\nName = Bike Voucher\n"
            stock.write_bytes(original);owned.write_bytes(old_owned)
            install(root); pose=owned.read_bytes()
            install(root)
            self.assertEqual(owned.read_bytes(),pose)
            self.assertTrue(pose.startswith(old_owned))
            self.assertEqual(stock.read_bytes(),original)
            rows=pbs["read_blocks"](owned,{key})[key]
            self.assertIn("FieldUse = HM",rows); self.assertIn("Move = FLASH",rows)
            self.assertIn("Consumable = false",rows)

    def test_refuses_collision_including_empty_fragment(self):
        for source in ("items.txt","items_kanto.txt"):
            with TemporaryDirectory() as name:
                root=Path(name); existing=root/source
                bad=f"[{key}]\n".encode(); existing.write_bytes(bad)
                with self.assertRaises(ValueError): install(root)
                self.assertEqual(existing.read_bytes(),bad)
