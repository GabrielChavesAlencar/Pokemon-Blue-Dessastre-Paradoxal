require "json"
require "tmpdir"
require_relative "../scripts/regions/KalosCoumarineRail"
module BlueKalosOpening
  def self.regional_state; $region; end
end
module RPG
  Map = Struct.new(:width, :height, :events)
end
Command = Struct.new(:code, :indent, :parameters)
Portal = Struct.new(:id, :map_id, :name, :x, :y, :list, :pages)
Page = Struct.new(:list)
CurrentMap = Struct.new(:map_id, :events)
Actor = Struct.new(:event, :x, :y) do
  def pbFacingEvent(_); event; end
  def can_map_transfer_with_follower?; true; end
end
Temp = Struct.new(:player_transferring)
def load_data(path); Marshal.load(File.binread(path)); end
def _INTL(text); text; end
def pbMessage(*); end
def pbConfirmMessage(*); $prompts += 1; $confirm.call; end
PAGES = JSON.parse(File.read(ARGV.fetch(0), encoding: "utf-8"))
H = BlueKalosCoumarineRail
def check(ok, label); raise label unless ok; end
def setup_return(from, to)
  $region = {}
  down, up = PAGES.values_at("harbor", "hill")
  down_commands = down.fetch("commands").map { |c,i,p| Command.new(c,i,p.dup) }
  down_commands[1].parameters[1] = to
  portal = Portal.new(2, from, "Kalos Portal COUMARINE_ESTACAO_MARINA", *down.fetch("platform"), down_commands)
  $game_map = CurrentMap.new(from, {2 => portal})
  $game_player = Actor.new(portal, *down.fetch("standing"))
  $game_temp = Temp.new(false)
  $prompts = 0
  $confirm = -> { true }
  up_commands = up.fetch("commands").map { |c,i,p| Command.new(c,i,p.dup) }
  up_commands[1].parameters[1] = from
  reciprocal = Portal.new(2, to, "Kalos Portal COUMARINE_ESTACAO_ALTA", *up.fetch("platform"), nil, [Page.new(up_commands)])
  [sprintf("Data/Map%03d.rxdata", to), RPG::Map.new(*up.fetch("shape"), {2 => reciprocal})]
end

Dir.mktmpdir("kalos-monorail-descent") do |dir|
  Dir.chdir(dir) do
    Dir.mkdir("Data")
    file, authentic = setup_return(5040, 5041)
    File.binwrite(file, Marshal.dump(authentic))
    check(H.board?(:harbor) && $prompts == 1, "authentic high-ID safe descent refused")
    file, authentic = setup_return(25, 23)
    good = Marshal.dump(authentic)
    File.binwrite(file, good)
    check(H.board?(:harbor) && $prompts == 1, "paired low alias refused")
    $prompts = 0
    File.binwrite(file, "existing file is not a map")
    check(!H.board?(:harbor) && $prompts == 0, "corrupt existing destination accepted")
    different_map = Marshal.load(good)
    different_map.events.delete(2)
    File.binwrite(file, Marshal.dump(different_map))
    check(!H.board?(:harbor) && $prompts == 0, "wrong existing map accepted")
    wrong_reply = Marshal.load(good)
    wrong_reply.events[2].pages[0].list[1].parameters[1] = 27
    File.binwrite(file, Marshal.dump(wrong_reply))
    check(!H.board?(:harbor) && $prompts == 0, "mismatched return accepted")
    wrong_landing = Marshal.load(good)
    wrong_landing.events[2].pages[0].list[1].parameters[2] = 9
    File.binwrite(file, Marshal.dump(wrong_landing))
    check(!H.board?(:harbor) && $prompts == 0, "mismatched reciprocal landing accepted")
    File.binwrite(file, good)
    $confirm = -> { File.binwrite(file, Marshal.dump(different_map)); true }
    check(!H.board?(:harbor) && $prompts == 1, "destination changed during confirm")
  end
end
puts "KALOS_COUMARINE_DESCENT_DESTINATION_OK cases=7 direction=descent_only no_r12"
