fragment = File.binread(ARGV.fetch(0))
module BlueM03Observer
  MAP = 10000
  POS = [5, 6].freeze
  KEY = [MAP, 3, "A"].freeze
end
def pbMessage(s)
  $messages << s
end
eval("def save_ui_probe\n" + fragment + "\n  :native_path\nend", TOPLEVEL_BINDING, "m03-ui-probe")
Place = Struct.new(:map_id)
Person = Struct.new(:x,:y)
def check(map, x, y, active, expectation, pattern = nil)
  $game_map = map.nil? ? nil : Place.new(map)
  $game_player = Person.new(x,y)
  $game_self_switches = {BlueM03Observer::KEY => active}
  before = $game_self_switches.dup
  $messages = []
  raise "wrong return" unless save_ui_probe == expectation
  raise "mutated event" unless $game_self_switches == before
  raise "wrong notice #{$messages.inspect}" unless (pattern ? $messages.length == 1 && pattern.match?($messages.first) : $messages.empty?)
end
check(nil,5,6,true,false,/indisponivel/)
check(999,5,6,true,false,/apenas no Lab 10000/)
check(10000,6,6,true,false,/posicao 6,6/)
check(10000,5,6,false,false,/ainda nao ativada/)
check(10000,5,6,true,:native_path)
puts "M03_SAVE_UI_HINTS_OK tests=5 state_writes=0 native=false"
