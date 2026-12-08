# Source + isolated RGSS contract. No native startup, save, Gen 9 or donor download.
require "json"
require_relative "kanto_saffron_gates_runtime"

class Game_Event
  def list; raw.pages[0].list; end
end

gates = BlueKantoSaffronGates
legacy_script = 'pbMessage(BlueKantoPilot.t("The gate to Saffron is closed. Use the Underground Path.", "A portaria de Saffron esta fechada. Use a Passagem Subterranea."))'
root = File.expand_path("..", __dir__)
input = JSON.parse(File.read(File.join(root, "qa/mapid_lab/kanto_remap_candidate.json")))
staging = File.read(File.join(root, "scripts/regions/build_k06_approach.py"))
mapping = input.fetch("maps").values.to_h { |row| [row.fetch("source_id"),row.fetch("candidate_id")] }
check("K06 temporary page identity from current stager and exact MapID remap",
  staging.include?("TEMP_GATES={(108,2),(112,2)}") &&
  staging.include?("b'#{legacy_script}'") &&
  [mapping[57],mapping[62],mapping[108],mapping[112],mapping[168]] == [323,328,366,370,402])

def stage_k06(map, gates, source, script, wrong_indent: false)
  route, outside, back, inbound = gates::GATES.fetch(source)
  id = map.map_id
  marker = RPG::Event.new(*inbound)
  marker.id = 2
  marker.name = "K06 donor preview door"
  marker.pages[0].trigger = 1
  marker.pages[0].list = [RPG::EventCommand.new(355,wrong_indent ? 1 : 0,[script]),
                        RPG::EventCommand.new(0,0,[])]
  outward = RPG::Event.new(*outside)
  outward.id = 1
  outward.name = "K06 existing return door"
  outward.pages[0].trigger = 1
  outward.pages[0].list = [RPG::EventCommand.new(201,0,[0,BlueKantoPilot.scope.fetch(route),*back,0,0]),
                           RPG::EventCommand.new(0,0,[])]
  map.events.merge!(1=>Game_Event.new(id,outward,map),2=>Game_Event.new(id,marker,map))
end

Dir.mktmpdir("blue-mapid-mapid-saffron-") do |folder|
  Dir.chdir(folder) do
    FileUtils.mkdir_p("Data")
    manifest = {"maps"=>mapping,"lab_only"=>true,"content_stage"=>"K06_CELADON_SERVICES_CI",
                "mapid_runtime"=>"BlueMapIDLabWindows-v1"}
    File.write("Data/blue-kanto-install.json", JSON.generate(manifest))
    mapping.each_value { |dest| File.write("Data/Map%03d.rxdata" % dest, "") }
    BlueKantoPilot.scope = mapping
    BlueKantoPilot.local = {}
    $game_system = Struct.new(:map_interpreter).new(Struct.new(:running) { def running?; running; end }.new(false))
    $map_factory = PokemonMapFactory.new
    gates.instance_variable_set(:@stamp,nil)
    [108,112].zip([4,6]).each do |source, direction|
      # The real map first installs the two K06 source-owned events.
      BlueKantoPilot.active = false
      $game_map = Game_Map.new
      $game_map.setup(mapping.fetch(source))
      script = legacy_script
      stage_k06($game_map,gates,source,script)
      original_return = $game_map.events.fetch(1)
      obsolete = $game_map.events.fetch(2)
      BlueKantoPilot.active = true
      $map_factory.maps=[$game_map]
      check("#{source}: old loaded room upgrades without changing event IDs",
        Scene_Map.new.createSpritesets==:native_scene && $game_map.events.keys.sort==[1,2,4102] &&
        $game_map.events.fetch(1).equal?(original_return) && !$game_map.events.fetch(2).equal?(obsolete))
      inward = $game_map.events.fetch(2)
      point = gates::GATES.fetch(source)[3]
      $game_player = Game_Player.new(point[0]-(direction==4 ? -1 : 1),point[1],direction,false)
      $bag = Bag.new(0)
      BlueKantoPilot.local.clear
      check("#{source}: guarded city door calls exact Tea condition at original threshold",
        inward.list.map(&:code)==[111,201,412,0] &&
        inward.list[1].parameters==[0,mapping.fetch(168),*gates::GATES.fetch(source)[4],0,1] &&
        !gates.enter_city?(source) && $bag.tea==0)
      check("#{source}: directional bump starts replacement at event ID 2",
        $game_player.check_event_trigger_touch(direction) && inward.starts==1)
      $bag.tea=1
      check("#{source}: exactly one Tea yields shared receipt, no duplicate on revisit",
        gates.enter_city?(source) && $bag.tea==0 && gates.enter_city?(source) &&
        !gates.install($game_map) && $game_map.events.fetch(2).equal?(inward))

      [ [script + " # custom",false], [script,true] ].each do |candidate,bad_indent|
        BlueKantoPilot.active=false
        custom=Game_Map.new
        custom.setup(mapping.fetch(source))
        stage_k06(custom,gates,source,candidate,wrong_indent: bad_indent)
        previous=custom.events.fetch(2)
        BlueKantoPilot.active=true
        gates.install(custom)
        check("#{source}: unrelated event at same ID/coordinate stays intact",
          custom.events.fetch(2).equal?(previous) && !custom.events.key?(4101))
      end
    end
    [ :legacy_manifest, :standalone_pilot, :bad_scope, :foreign ].each do |kind|
      doc = manifest.dup
      FileUtils.rm_f("Kanto pilot.json")
      case kind
      when :legacy_manifest then doc.delete("mapid_runtime")
      when :standalone_pilot then File.write("Kanto pilot.json", File.read("Data/blue-kanto-install.json"))
      when :bad_scope then BlueKantoPilot.scope = mapping.merge(107=>422)
      end
      File.write("Data/blue-kanto-install.json", JSON.generate(doc))
      gates.instance_variable_set(:@stamp,nil)
      BlueKantoPilot.active = false
      map = Game_Map.new
      map.setup(mapping.fetch(108))
      stage_k06(map,gates,108,legacy_script)
      previous = map.events.fetch(2)
      BlueKantoPilot.active = kind != :foreign
      gates.install(map)
      check("#{kind}: original exact placeholder is untouched outside the MapID scope",
        map.events.fetch(2).equal?(previous) && !map.events.key?(4101))
      BlueKantoPilot.scope = mapping
    end
  end
end
