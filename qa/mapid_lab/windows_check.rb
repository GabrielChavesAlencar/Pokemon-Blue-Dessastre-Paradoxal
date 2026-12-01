# This injected Main exists only in the disposable Windows QA copy.
module BlueMapIDWindowsQA
  IDS = [999, 1000, 1001, 5000, 9000, 9999, 10000].freeze
  SLOT = "Blue MapID Lab Synthetic".freeze
  VECTORS = {2 => [0,1], 4 => [-1,0], 6 => [1,0], 8 => [0,-1]}.freeze
  def self.need(ok, desc); raise desc unless ok; end
  def self.pos; [$game_map.map_id, $game_player.x, $game_player.y]; end
  def self.stage(txt); File.binwrite(File.join(@profile, "stage.txt"), txt); end

  def self.mount
    orig = load_data("Data/MapInfos.rxdata")
    new_infos = load_data("BlueMapIDFixture/MapInfos.rxdata")
    need(new_infos.keys == IDS && (orig.keys & new_infos.keys).empty?, "map index collision")
    # The native spawn map is only the boot control. Its terrain is not a
    # fixture blank. Stock Map022 has 469 bare cells with this passable floor.
    donor = load_data("Data/Map022.rxdata")
    tileset = load_data("Data/Tilesets.rxdata").fetch(donor.tileset_id)
    floor = 384
    need(donor.tileset_id == 27 && (tileset.passages[floor] & 15) == 0 &&
         tileset.priorities[floor] == 0 && tileset.terrain_tags[floor] == 0, "donor floor changed")
    observed = 0
    donor.height.times do |y|
      donor.width.times do |x|
        observed += 1 if donor.data[x,y,0] == floor && donor.data[x,y,1] == 0 && donor.data[x,y,2] == 0
      end
    end
    need(observed == 469, "donor floor usage changed: #{observed}")
    IDS.each do |id|
      file = format("Map%03d.rxdata", id)
      need(!File.exist?(File.join("Data", file)), "occupied #{file}")
      map = load_data(File.join("BlueMapIDFixture", file))
      map.tileset_id = donor.tileset_id
      map.height.times { |y| map.width.times { |x| map.data[x,y,0] = floor } }
      map.events.each_value { |e| e.pages[0].graphic.character_name = "Object_Cut" }
      save_data(map, File.join("Data", file))
    end
    existing = orig.keys.sort
    save_data(orig.merge(new_infos), "Data/MapInfos.rxdata")
    merged = load_data("Data/MapInfos.rxdata")
    need(merged.keys.sort == (existing + IDS).sort && merged.keys.size == existing.size + IDS.size,
         "native MapInfos merge failed")
  end

  # Native PBS connection, distinct from the command-201 doors. Preserve the
  # original graph and compile only this disposable one-edge overlay.
  def self.mount_connection
    file = "Data/map_connections.dat"
    original = load_data(file)
    need(original.is_a?(Array) && original.none? { |row| IDS.include?(row[0]) || IDS.include?(row[3]) },
      "legacy connection already references a fixture map")
    source = File.join(@profile,"map_connections_qa.txt")
    File.binwrite(source, "999,East,0,1000,West,0\n")
    Compiler.send(:compile_connections, source)
    added = load_data(file)
    need(added.is_a?(Array) && added.size == 1 && added.first.values_at(0,3) == [999,1000],
      "native compiler did not produce isolated seam")
    save_data(original + added, file)
    need(load_data(file) == original + added, "native connection merge did not persist")
    MapFactoryHelper.clear
    need(MapFactoryHelper.mapsConnected?(999,1000) &&
         MapFactoryHelper.mapsConnected?(1000,999), "compiled seam missing in map factory")
  end

  # Stock encounter data in the scratch profile only. Zero automatic chance
  # keeps route timing repeatable; the explicit field encounter uses the real
  # lookup, species generation, battle scene, and escape decision.
  def self.mount_encounter
    old_ids = GameData::Encounter::DATA.keys
    id = :"10000_0"
    need(!old_ids.include?(id) && GameData::Species.try_get(:RATTATA), "encounter fixture collision")
    GameData::Encounter.register(id: id, map: 10000, version: 0,
      step_chances: {Land: 0}, types: {Land: [[100, :RATTATA, 4, 4]]})
    need(GameData::Encounter::DATA.keys == old_ids + [id], "encounter table write-set changed")
    GameData::Encounter.save
  end

  module EscapeInput
    def pbStartBattle(battle)
      super
      return unless BlueMapIDWindowsQA.encounter_active?
      wild = battle.pbParty(1).compact
      BlueMapIDWindowsQA.need(battle.wildBattle? && battle.singleBattle? &&
        wild.length == 1 && wild[0].species == :RATTATA && wild[0].level == 4 &&
        wild[0].hp > 0 && battle.decision == 0, "wrong loaded high-ID wild battle")
    end
    def pbCommandMenu(*args)
      return super unless BlueMapIDWindowsQA.encounter_active?
      BlueMapIDWindowsQA.record_input
      3
    end
    def pbDisplayPausedMessage(message, &block)
      return super unless BlueMapIDWindowsQA.encounter_active?
      pbDisplayMessage(message,false,&block)
    end
    def pbDisplayConfirmMessage(*args)
      return super unless BlueMapIDWindowsQA.encounter_active?
      true
    end
    def pbEndBattle(outcome)
      BlueMapIDWindowsQA.record_battle(outcome, @battle.decision) if BlueMapIDWindowsQA.encounter_active?
      super
    end
  end

  def self.encounter_active?; @active == true; end
  def self.record_input
    @inputs += 1
    need(@inputs <= 4, "native escape input timed out")
  end
  def self.record_battle(outcome, decision)
    need(@battle == 0 && outcome == 3 && decision == 3, "native wild battle did not escape")
    @battle = decision
  end

  def self.prove_encounter
    need(pos == [10000,5,6] && GameData::Encounter.exists?(10000,0) &&
      $PokemonEncounters.has_encounter_type?(:Land), "high-ID encounter not loaded from the scratch data")
    @active = true
    @inputs = 0
    Battle::Scene.prepend(EscapeInput)
    setBattleRule("single", "canrun", "outcome", -1)
    need(pbEncounter(:Land) && @inputs > 0 && @battle == 3 && $game_temp.battle_rules.empty?,
      "high-ID field encounter did not complete")
  ensure
    @active = false
  end

  def self.step(d)
    before = pos
    dx, dy = VECTORS.fetch(d)
    need($game_player.passable?(before[1],before[2],d), "blocked native floor")
    $game_player.move_generic(d,true)
    need(pos == [before[0], before[1]+dx,before[2]+dy], "native stepping failed")
    deadline = System.uptime + 4
    while $game_player.moving?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime < deadline, "native walk animation timeout")
    end
    @steps += 1
  end

  def self.border(from, to, direction)
    factory = $map_factory
    setter = factory.method(:setCurrentMap)
    need(pos == from && !pbMapInterpreter.running? && !$game_temp.player_transferring, "bad seam start")
    dx,dy = VECTORS.fetch(direction)
    x,y = from.values_at(1,2)
    need(!$game_map.valid?(x+dx,y+dy) && $game_player.passable?(x,y,direction), "native seam is blocked")
    $game_player.move_generic(direction,true)
    deadline = System.uptime + 4
    while $game_player.moving?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime < deadline, "native seam animation timeout")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    Graphics.update
    need(pos == to && $map_factory.equal?(factory) && factory.method(:setCurrentMap) == setter &&
      !pbMapInterpreter.running? && !$game_temp.player_transferring, "map factory did not cross seam")
    @steps += 1
    @seams += 1
  end

  def self.prove_seam
    2.times { step(2) }
    4.times { step(6) }
    border([999,15,8],[1000,0,8],6)
    border([1000,0,8],[999,15,8],4)
    4.times { step(4) }
    2.times { step(8) }
    need(pos == [999,11,6] && @seams == 2, "native seam did not return")
  end

  def self.press(id, facing)
    event = $game_map.events.fetch(id)
    need(event.trigger == 0 && !event.starting && !pbMapInterpreter.running?, "unexpected action event")
    $game_player.turn_generic(facing)
    need($game_player.check_event_trigger_there([0]) && event.starting, "action button missed event #{id}")
    interpreter = pbMapInterpreter
    interpreter.setup_starting_event
    need(interpreter.running? && interpreter.instance_variable_get(:@event_id) == id, "wrong native event")
    deadline = System.uptime + 6
    while interpreter.running? && !$game_temp.player_transferring
      Graphics.update
      interpreter.update
      need(System.uptime < deadline, "interpreter timed out")
    end
    if $game_temp.player_transferring
      $scene.transfer_player
      interpreter.update
    end
  end

  def self.forward(target)
    step(6) while pos[1] < 11
    press(1,6)
    need(pos == [target,3,6] && !$game_temp.player_transferring, "native forward map mismatch #{target}")
  end

  def self.backward(target)
    step(4) while pos[1] > 3
    press(2,4)
    need(pos == [target,11,6] && !$game_temp.player_transferring, "native return map mismatch #{target}")
  end

  def self.write_result
    flag = $game_self_switches[[10000,3,"A"]] ? 1 : 0
    body = [ENV.fetch("BLUE_MAPID_NONCE"), @mode, *pos, @steps, flag, @battle, @seams].join(",")
    File.binwrite(File.join(@profile, "#{@mode}.txt"), body)
  end

  def self.run
    @profile = File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
    @mode = ENV.fetch("BLUE_MAPID_MODE")
    @steps = 0
    @battle = 0
    @seams = 0
    stage("game initialization")
    Game.initialize
    need(Settings::LANGUAGES.size <= 1, "language selector unsupported")
    saves = File.realpath(File.join(@profile,"saves"))
    need(File.dirname(saves).downcase == @profile.downcase, "nonisolated save directory")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    slot = SaveData.get_full_path(SLOT)
    need(File.dirname(File.expand_path(slot)).downcase == saves.downcase, "slot outside QA profile")
    Game.set_up_system
    if @mode == "save"
      need(Dir.empty?(saves), "unexpected preexisting saves")
      stage("donor control and sparse map mount")
      Game.start_new
      need(pos.first.between?(1,275) && $game_map.width > 0, "donor game control failed")
      mount
      mount_connection
      mount_encounter
      $data_system.start_map_id, $data_system.start_x, $data_system.start_y = [999,10,6]
      Game.start_new
      need(pos == [999,10,6] && !$game_player.through && !$DEBUG, "map999 native boot failed")
      $scene.createSpritesets
      Graphics.transition(0)
      stage("999 to 1000 and return")
      forward(1000)
      press(2,4)
      need(pos == [999,11,6], "native return to map999 failed")
      stage("999 to 1000 contiguous borders and return")
      prove_seam
      stage("higher maps")
      IDS.drop(1).each { |id| forward(id) }
      2.times { step(6) }
      need(pos == [10000,5,6] && !$game_self_switches[[10000,3,"A"]], "wrong high-ID NPC baseline")
      press(3,8)
      need(pos == [10000,5,6] && $game_self_switches[[10000,3,"A"]], "native self-switch did not persist")
      $player.party << Pokemon.new(:HAWLUCHA, 90)
      stage("native save at 10000")
      need(Game.save(SLOT, safe: true) && File.file?(slot) && File.size(slot) > 0, "native Game.save failed")
    elsif @mode == "reload"
      stage("new process native reload")
      need(File.file?(slot) && Dir.children(saves) == [File.basename(slot)], "missing or extra save slot")
      snapshot = SaveData.read_from_file(slot)
      need(snapshot.is_a?(Hash), "unexpected save type")
      SaveData.mark_values_as_unloaded
      Game.load(snapshot)
      $scene.createSpritesets
      need(pos == [10000,5,6] && $game_self_switches[[10000,3,"A"]] && $game_map.events[3],
           "reloaded map, event or switch mismatch")
      Graphics.transition(0)
      stage("high-ID native encounter")
      prove_encounter
      stage("walk and return from 10000 through 999")
      IDS.reverse.drop(1).each { |id| backward(id) }
    else
      raise "invalid test mode"
    end
    write_result
  end
end

begin
  $DEBUG = false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueMapIDNoPluginModal
    def error(message); raise RuntimeError, message; end
    def pluginErrorMsg(name, script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueMapIDNoPluginModal)
  PluginManager.runPlugins
  BlueMapIDWindowsQA.run
rescue Exception => error
  text = ([error.class.to_s, error.message] + Array(error.backtrace).first(8)).join("\n")
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"), "stage.txt"), text)
  warn text
  exit! 1
end
exit
