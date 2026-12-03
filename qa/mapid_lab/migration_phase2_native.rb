# Opt-in native witness. The caller restricts every path to a hosted QA case.
module BlueMapIDPhase2
  SLOT = "File A"
  ROWS = {
    "kanto_k04_fixture" => [86, 604, 347, 12, 20, 2],
    "kanto_k06_fixture" => [125, 276, 598, 6, 9, 1]
  }.freeze

  def self.need(test, message)
    raise message unless test
  end

  def self.write(name, value)
    File.open(File.join(@root, name), "wbx") { |f| f.write("#{@nonce},#{value}\n") }
  end

  def self.runtime_identity
    index = load_data("Data/MapInfos.rxdata")
    need(index.is_a?(Hash) && index.key?(@map) && index.key?(@home), "expected native map identity missing")
    need(index.fetch(@map).name.to_s.match?(@source == 86 ? /\ARoute 9\z/i : /\ACeladon Diner\z/i),
         "map belongs to a different place")
    need(index.fetch(@home).name.to_s.match?(/Rock Tunnel.*(?:Center|Centre)|(?:Center|Centre).*Rock Tunnel/i),
         "healing map belongs to a different place")
    if @integrated
      need(index.size == 990 && index.key?(9001) && BlueKantoPilot.kanto_map_id(@source) == @map &&
           BlueKantoPilot.kanto_map_id(88) == @home, "unexpected integrated map registry")
    else
      need(index.size == 207 + (@source == 86 ? 165 : 182) && !index.key?(9001),
           "wrong isolated legacy catalogue")
    end
  end

  def self.select_qa_slot(folder)
    parent = File.realpath(File.join(@root, folder))
    need(File.dirname(parent).casecmp?(@root), "slot escapes disposable profile")
    SaveData.send(:remove_const, :SAVE_DIR)
    SaveData.const_set(:SAVE_DIR, parent.freeze)
    path = SaveData.get_full_path(SLOT)
    need(File.dirname(path).casecmp?(parent) && File.basename(path) == "File A.rxdata",
         "unexpected ordinary title slot")
    path
  end

  def self.check_position
    need([$game_map.map_id, $game_player.x, $game_player.y] == [@map, @x, @y] &&
         $game_map.events.key?(@event) &&
         [2,4,6,8].any? { |direction| $game_player.passable?(@x,@y,direction) },
         "current coordinates or authored event are invalid in the native map")
    center = Game_Map.new
    center.setup(@home)
    need(center.valid?(7,8) && [2,4,6,8].any? { |direction| center.passable?(7,8,direction) },
         "healing coordinates are not passable on the native Center map")
  end

  def self.check_state
    check_position
    pokemon = $player.party.first
    need(pokemon && $player.party.length == 1 && pokemon.species == :BULBASAUR &&
         pokemon.level == 20 && $player.money == 731 && $bag.quantity(:POTION) == 2 &&
         $PokemonGlobal.blue_regions["initial"] == "KANTO" &&
         $PokemonGlobal.blue_regions["current"] == "KANTO" &&
         $PokemonGlobal.blue_regions["pilot_met_mom"] == true,
         "trainer, bag, party or story state changed")
    need([$PokemonGlobal.pokecenterMapId,$PokemonGlobal.pokecenterX,$PokemonGlobal.pokecenterY] == [@home,7,8] &&
         $PokemonGlobal.escapePoint == [@map,@x,@y,2] &&
         $PokemonGlobal.visitedMaps[@map] == true && $PokemonGlobal.visitedMaps[@home] == true &&
         $game_self_switches[[@map,@event,"A"]] && !$game_self_switches[[@integrated ? @old : @new,@event,"A"]],
         "respawn, return, visited state or event state differs")
    pokemon.personalID
  end

  def self.new_field
    BlueRegionStart.request_initial("KANTO") if @integrated
    Game.start_new
    $PokemonGlobal.blue_regions = BlueRegions.new_state("KANTO")
    $map_factory.setup(@map)
    $game_player.moveto(@x,@y)
    $game_player.turn_down
    check_position
  end

  def self.seed
    path = select_qa_slot("seed")
    need(!File.exist?(path), "synthetic seed already exists")
    new_field
    $player.party.replace([Pokemon.new(:BULBASAUR,20)])
    $player.money = 731
    need($bag.add(:POTION,2) && $player.badge_count.zero?, "synthetic player setup failed")
    $PokemonGlobal.blue_regions["pilot_met_mom"] = true
    $PokemonGlobal.escapePoint = [@map,@x,@y,2]
    $PokemonGlobal.pokecenterMapId = @home
    $PokemonGlobal.pokecenterX = 7
    $PokemonGlobal.pokecenterY = 8
    $PokemonGlobal.pokecenterDirection = 2
    $PokemonGlobal.mapTrail = [@map,@home]
    $PokemonGlobal.visitedMaps = []
    $PokemonGlobal.visitedMaps[@map] = true
    $PokemonGlobal.visitedMaps[@home] = true
    $game_self_switches[[@map,@event,"A"]] = true
    pokemon = check_state
    need(Game.save(SLOT, safe:true) && File.file?(path), "native synthetic save rejected")
    write("seed.txt", "#{@map},#{@x},#{@y},#{pokemon}")
  end

  def self.dispatch_translation
    input = File.join(@root, "sealed", "File A.rxdata")
    output = select_qa_slot("candidate")
    need(File.file?(input) && !File.symlink?(input) && File.size(input).between?(100, 4_000_000) &&
         !File.exist?(output), "invalid sealed synthetic bytes")
    original = File.binread(input)
    data = File.open(input, "rb") do |stream|
      decoded = Marshal.load(stream)
      need(stream.eof? && decoded.is_a?(Hash), "unexpected native fixture layout")
      decoded
    end
    need(data.fetch(:player).save_slot == SLOT &&
         data.fetch(:map_factory).map.map_id == @old &&
         data.fetch(:game_player).x == @x && data.fetch(:game_player).y == @y, "source map/slot/point not attested")
    rest = data.keys - [:map_factory, :global_metadata, :self_switches]
    preserved = rest.to_h { |key| [key, Marshal.dump(data.fetch(key))] }
    meta = data.fetch(:global_metadata)
    need(meta.safesave && meta.blue_regions.values_at("initial","current") == ["KANTO","KANTO"] &&
         meta.eventvars.empty? && !meta.healingSpot &&
         meta.instance_variable_get(:@pokecenterMapId) == 606 &&
         [meta.pokecenterX,meta.pokecenterY,meta.pokecenterDirection] == [7,8,2] &&
         meta.escapePoint == [@old,@x,@y,2] && meta.mapTrail == [@old,606] &&
         meta.visitedMaps.each_index.select { |id| meta.visitedMaps[id] } == [@old,606].sort &&
         data.fetch(:map_metadata).erasedEvents.empty? && data.fetch(:map_metadata).movedEvents.empty?,
         "unattested saved map references")
    switches = data.fetch(:self_switches).instance_variable_get(:@data)
    need(switches == { [@old,@event,"A"] => true }, "unsupported saved event keys")
    meta.escapePoint = [@new,@x,@y,2]
    meta.pokecenterMapId = 349
    meta.mapTrail = [@new,349]
    visited = []
    visited[@new] = true
    visited[349] = true
    meta.visitedMaps = visited
    switches.delete([@old,@event,"A"])
    switches[[@new,@event,"A"]] = true

    # Rebuild the cached map through the real target engine. Never open the
    # original File A in the integrated load menu, where its old numbers mean
    # something different. The original safesave flag still forces disk reload.
    new_field
    data[:map_factory] = $map_factory
    need(rest.all? { |key| Marshal.dump(data.fetch(key)) == preserved[key] },
         "translation changed an unrelated component of the native slot")
    File.open(output, "wbx") { |file| Marshal.dump(data, file) }
    again = Marshal.load(File.binread(output))
    need(rest.all? { |key| Marshal.dump(again.fetch(key)) == preserved[key] } &&
         again.fetch(:map_factory).map.map_id == @new &&
         again.fetch(:global_metadata).mapTrail == [@new,349] &&
         File.binread(input) == original, "candidate did not round trip or source bytes changed")
    write("translate.txt", "#{@new},#{@x},#{@y},#{data.fetch(:player).party.first.personalID}")
  end

  module ObserveMenu
    def pbChoose(commands, index = nil)
      BlueMapIDPhase2.need(index == 0 && commands[index] == " <- File A -> ",
                           "original load menu did not display File A")
      BlueMapIDPhase2.write("ready.txt", "File A,0")
      result = super
      BlueMapIDPhase2.need(result == index, "native Continue was not selected")
      BlueMapIDPhase2.write("choice.txt", "File A,0")
      result
    end
  end

  def self.continue_menu
    path = select_qa_slot(@phase)
    need(File.file?(path) && !File.symlink?(path) && SaveData.get_newest_save_slot == SLOT &&
         PokemonLoad_Scene.instance_method(:pbChoose).owner == BlueKantoTitle::Scene &&
         PokemonLoadScreen.instance_method(:pbStartLoadScreen).source_location.first.include?("Auto Multi Save"),
         "unexpected normal Continue slot or menu")
    PokemonLoad_Scene.prepend(ObserveMenu)
    $scene = Scene_DebugIntro.new
    $scene.main
    expected = Integer(ENV.fetch("BLUE_PHASE2_PARTY"))
    need(check_state == expected, "different Pokemon after native Continue")
    write("#{@phase}.txt", "#{@map},#{@x},#{@y},#{expected}")
  end

  def self.run
    @name = ENV.fetch("BLUE_PHASE2_PROFILE")
    @source,@old,@new,@x,@y,@event = ROWS.fetch(@name)
    @root = File.realpath(ENV.fetch("BLUE_PHASE2_ROOT"))
    @nonce = ENV.fetch("BLUE_PHASE2_NONCE")
    @phase = ENV.fetch("BLUE_PHASE2_MODE")
    need(File.basename(@root) == "blue-mapid-phase2-#{@name}" && @nonce.match?(/\A[0-9a-f]{32}\z/),
         "wrong hosted synthetic profile")
    @integrated = %w[translate continue-migrated].include?(@phase)
    @map,@home = @integrated ? [@new,349] : [@old,606]
    runtime_identity
    case @phase
    when "compile-legacy" then nil
    when "seed" then seed
    when "translate" then dispatch_translation
    when "continue-migrated", "continue-restored" then continue_menu
    else raise "unexpected synthetic operation"
    end
  end
end
