# Inert J20D reception menu, no competitions, points, or real save files.
module BlueJohtoGoldenrod
  def self.progress; $flags; end
end
Team = Struct.new(:party)
Owner = Struct.new(:id)
Member = Struct.new(:name,:level,:personalID,:owner,:able?,:speed,:attack,:defense,:totalhp)
def _INTL(message,*args)
  args.each_with_index { |v,i| message = message.gsub("{#{i+1}}",v.to_s) }
  message
end
def pbMessage(message, options=nil, _cancel=nil)
  $messages << message
  return nil unless options
  hook,$menu_hook = $menu_hook,nil
  hook.call if hook
  0
end
def pbConfirmMessage(message)
  $messages << message
  hook,$confirm_hook = $confirm_hook,nil
  hook.call if hook
  !$decline
end
def check(reason)
  raise reason unless yield
end
require ARGV.fetch(0)
desk = BlueJohtoPokeathlonDesk
origin = Member.new("A",41,123,Owner.new(7),true,50,55,59,130)
replacement = Member.new("B",38,124,Owner.new(7),true,42,54,60,111)
$player = Team.new([origin])
$game_map = Struct.new(:map_id).new(990)
$flags = {"ilex_passed"=>"false"}
$messages = []
check("Nonboolean Ilex or float map ID reached reception") { !desk.register(990) && !desk.register(990.0) }
$flags["ilex_passed"] = true
$menu_hook = proc { $player.party[0] = replacement }
check("Menu drift registered a replacement Pokemon") { !desk.register(990) && !$flags.key?(desk::KEY) }
$player.party[0] = origin
$confirm_hook = proc { $player = Team.new([origin]) }
check("Another player obtained stale card") { !desk.register(990) && !$flags.key?(desk::KEY) }
$confirm_hook = proc { $game_map.map_id = 991 }
check("A map change committed old registration") { !desk.register(990) && !$flags.key?(desk::KEY) }
$game_map.map_id = 990
$confirm_hook = proc { origin.owner.id = 8 }
check("Changed Pokémon owner committed stale identity") { !desk.register(990) && !$flags.key?(desk::KEY) }
origin.owner.id = 7
$decline = true
check("Decline saved the card") { !desk.register(990) && !$flags.key?(desk::KEY) }
$decline = false
check("Valid practice card did not reflect exact chosen identity") do
  desk.register(990) && $flags[desk::KEY] == {"pokemon_id"=>123,"owner_id"=>7}
end
$flags = Marshal.load(Marshal.dump($flags))
check("Reloaded card report invented performance / changed another flag") do
  desk.card(990) && $messages.last.include?("Velocidade 50 / Ataque 55 / Defesa 59 / PS máx. 130") &&
    $flags.keys.sort == [desk::KEY,"ilex_passed"].sort
end
$player.party = [replacement]
check("Missing participant reused another Pokémon") { !desk.card(990) }
puts "JOHTO_J20D_POKEATHLON_PRACTICE_IDENTITY_SOURCE_ONLY"
