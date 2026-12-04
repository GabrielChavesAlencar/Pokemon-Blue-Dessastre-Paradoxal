# Invoked only by a future isolated Windows MapID Lab runner.
# No reference to this file exists in production Main, plugins, or workflows.
module BlueMapIDGalarPostwickNative
  MAP = 7000
  SLOT = "File A".freeze
  SIZE = [36,26].freeze
  SPAWN = [12,16].freeze
  COURT = [27,19].freeze
  VECS = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  MARKER = "MAPID_GALAR_GD06_WINDOWS_POSTWICK_LOAD_WALK_SEALED_EDGES_SAVE_OK".freeze
  ROUTE = [
    ["player_house", [8,12], "44488488"],
    ["slumbering_weald_approach", [1,18], "226222244444444"],
    ["hop_house", [23,13], "666666668666866666666666888"],
    ["route_1_approach", [25,1], "66666888884484888888"],
    ["training_court", [27,19], "2222226266222222222224"],
    ["spawn", [12,16], "444488844444444444"],
  ].freeze
  CAPS = {"slumbering_weald_approach"=>[4,[0,18]], "route_1_approach"=>[8,[25,0]]}.freeze

  def self.need(ok, message)
    raise message unless ok
  end

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  def self.map_idle?
    !$DEBUG && !$game_player.through && !pbMapInterpreter.running? &&
      !$game_temp.player_transferring && $scene.is_a?(Scene_Map)
  end

  def self.trace(stage)
    File.binwrite(File.join(@profile,"stage.txt"), stage + "\n")
  end

  def self.assert_map(p)
    need(position == [MAP,*p], "Postwick expects #{p.inspect}; got #{position.inspect}")
    tilesets = load_data("Data/Tilesets.rxdata")
    kanto = load_data("Data/Map276.rxdata")
    postwick = load_data("Data/Map7000.rxdata")
    infos = load_data("Data/MapInfos.rxdata")
    need(infos.fetch(MAP).name == "Postwick" && postwick.tileset_id == kanto.tileset_id &&
      [$game_map.width,$game_map.height] == SIZE &&
      $game_map.tileset_name == tilesets.fetch(postwick.tileset_id).tileset_name &&
      $game_map.events.empty? && postwick.events.empty? && postwick.encounter_list.empty?,
      "not the mounted Postwick pilot with the current Kanto palette")
    need(map_idle?, "native player/collision/scene baseline drift")
  end

  def self.animate
    deadline = System.uptime + 4
    while $game_player.moving? || $game_player.jumping?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime < deadline, "native move animation did not settle")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    Graphics.update
  end

  def self.step(d)
    before = position
    dx,dy = VECS.fetch(d)
    x,y = before.values_at(1,2)
    need(map_idle? && $game_player.passable?(x,y,d), "blocked at #{before.inspect} facing #{d}")
    $game_player.move_generic(d,true)
    animate
    need(map_idle? && position == [MAP,x+dx,y+dy], "incorrect movement #{before.inspect} facing #{d}")
    @walked += 1
  end

  def self.reject_cap(d, target)
    before = position
    dx,dy = VECS.fetch(d)
    x,y = before.values_at(1,2)
    need([x+dx,y+dy] == target && $game_map.valid?(*target),
      "wrong native approach or off-map cap: #{target.inspect}")
    need(!$game_player.passable?(x,y,d), "postwick exit leaked at #{target.inspect}")
    $game_player.move_generic(d,true)
    animate
    need(map_idle? && position == before, "postwick cap moved the player")
    @caps += 1
  end

  def self.follow(legs)
    legs.each do |label, where, route|
      trace("walking to #{label}")
      route.each_char { |direction| step(Integer(direction)) }
      need(position == [MAP,*where], "did not reach #{label}")
      reject_cap(*CAPS[label]) if CAPS.key?(label)
    end
  end

  # The host invokes this from the guard immediately before the installed Main
  # would normally run Game.set_up_system; the trusted product already loaded its
  # settings and plugins. The host rejects anything outside its hosted scratch.
  def self.run
    @profile = File.realpath(ENV.fetch("BLUE_MAPID_GALAR_PROFILE"))
    nonce = ENV.fetch("BLUE_MAPID_GALAR_NONCE")
    mode = ENV.fetch("BLUE_MAPID_GALAR_PHASE")
    need(File.basename(@profile).casecmp?("blue-mapid-gd06-profile") &&
      nonce.match?(/\A[0-9a-f]{24}\z/) && ["save","reload"].include?(mode),
      "unexpected native proof scope")
    saves = File.realpath(File.join(@profile,"saves"))
    need(File.dirname(saves).casecmp?(@profile), "not the isolated saves folder")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR, saves.freeze)
    path = SaveData.get_full_path(SLOT)
    need(File.dirname(File.expand_path(path)).casecmp?(saves) &&
      File.basename(path) == "File A.rxdata", "save path escaped the scratch profile")
    # mkxp enters its debug bootstrap to compile the freshly staged sandbox.
    # Disable debug movement before driving and asserting physical collision.
    $DEBUG = false
    SaveData.initialize_bootup_values
    need(Settings::LANGUAGES.size <= 1, "interactive language prompt not supported")
    Game.set_up_system
    @walked = 0
    @caps = 0
    if mode == "save"
      need(Dir.empty?(saves), "non-empty save profile")
      trace("start fresh anonymous game")
      Game.start_new
      $map_factory.setup(MAP)
      $game_player.moveto(*SPAWN)
      $game_system.encounter_disabled = true
      $scene = Scene_Map.new
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      assert_map(SPAWN)
      follow(ROUTE[0...-1])
      assert_map(COURT)
      need(@walked == 92 && @caps == 2, "native traversal count drift")
      $player.party.replace([Pokemon.new(:BULBASAUR,20)])
      $player.money = 731
      need($bag.add(:POTION,2), "could not set anonymous inventory sentinel")
      trace("native save at training court")
      need(Game.save(SLOT, safe: true) && File.file?(path) && !File.symlink?(path) &&
        File.size(path) > 100 && Dir.children(saves) == [File.basename(path)],
        "expected exactly one anonymous File A")
    else
      trace("load anonymous game in a second process")
      need(File.file?(path) && !File.symlink?(path) && Dir.children(saves) == [File.basename(path)],
        "the only disposable File A was missing")
      snapshot = SaveData.read_from_file(path)
      need(snapshot.is_a?(Hash), "invalid disposable save shape")
      SaveData.mark_values_as_unloaded
      Game.load(snapshot)
      $game_system.encounter_disabled = true
      $scene = Scene_Map.new
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      assert_map(COURT)
      need($player.party.map(&:species) == [:BULBASAUR] && $player.party.first.level == 20 &&
        $player.money == 731 && $bag.quantity(:POTION) == 2, "anonymous game state did not round-trip")
      follow(ROUTE[-1,1])
      assert_map(SPAWN)
      need(@walked == 18 && @caps == 0, "return traversal count drift")
    end
    File.binwrite(File.join(@profile,"#{mode}.txt"),
      [nonce,MARKER,mode,MAP,*position.values_at(1,2),@walked,@caps].join(","))
  end
end
