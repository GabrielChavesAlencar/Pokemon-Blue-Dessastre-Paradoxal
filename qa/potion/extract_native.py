"""Test against only the pinned donor's item routines, never package game data."""
import hashlib
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.ruby_marshal import loads  # noqa: E402

data = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(data).hexdigest() != "45a274306e513d760670d6b01803d9b12d797ce97efb388bbde6f73c18a52bda":
    raise SystemExit("unexpected Decades Scripts.rxdata")
want = (b"Event_Handlers", b"Item_Utilities", b"Item_Effects", b"Item_BattleEffects")
code = {name: zlib.decompress(src).decode() for _, name, src in loads(data) if name in want}
field = code[b"Item_Effects"]
battle = code[b"Item_BattleEffects"]
field = field[field.index("ItemHandlers::UseOnPokemon.add(:POTION,"):field.index("ItemHandlers::UseOnPokemon.add(:FRESHWATER,")]
battle = battle[battle.index("ItemHandlers::BattleUseOnPokemon.add(:POTION,"):battle.index("ItemHandlers::BattleUseOnPokemon.add(:SUPERPOTION,")]
Path(sys.argv[2]).write_text("\n".join([code[want[0]], code[want[1]], field, battle]), encoding="utf-8")
