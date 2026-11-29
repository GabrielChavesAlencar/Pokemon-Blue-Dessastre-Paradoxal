# Disposable QA only. Called by a pinned published game boot, not packaged.

module KalosLegacyNativeQA
  REGIONS = %w[KANTO HOENN DECADES].freeze

  def self.check(value, why)
    raise "Kalos legacy save QA: #{why}" unless value
    value
  end

  def self.snapshot
    region = $PokemonGlobal.blue_regions
    {
      "point" => [$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction],
      "center" => BlueRegionalRespawn.checkpoint,
      "escape" => $PokemonGlobal.escapePoint,
      "healing" => $PokemonGlobal.healingSpot,
      "current" => region&.fetch("current",nil),
      "remembered" => region&.fetch("regional_pokecenters",{}),
      "owner" => region&.fetch("regional_pokecenter_owner",nil)
    }
  end

  def self.set_disposable_center(point)
    id,x,y,dir = point
    $map_factory.setup(id)
    check($game_map.valid?(x,y),"invalid Center coordinates")
    $game_player.moveto(x,y)
    $game_player.direction = dir
    pbSetPokemonCenter
    check(BlueRegionalRespawn.checkpoint==point,"native Center setter differs")
  end

  def self.write_case(region, scratch)
    check(BlueRegionStart.request_initial(region),"published start missing #{region}")
    Game.start_new
    current = $PokemonGlobal.blue_regions&.fetch("current",nil)
    check(current == region || (region=="DECADES" && current.nil?), "wrong start region #{region}")
    pos = snapshot.fetch("point")
    center = BlueRegionalRespawn.fallback(region)
    check(center && BlueRegionalRespawn.valid?(center),"missing valid fallback #{region}")
    set_disposable_center(center)
    $map_factory.setup(pos[0])
    $game_player.moveto(pos[1],pos[2])
    $game_player.direction = pos[3]
    # Controlled saved locations from actual old map roles. These assignments
    # do not claim to play the original escape rope or healing event.
    $PokemonGlobal.escapePoint = pos.dup
    $PokemonGlobal.healingSpot = center[0,3]
    slot = "Kalos Legacy Disposable #{region}"
    intended = snapshot
    check(Game.save(slot),"native write failed #{region}")
    source = SaveData.get_full_path(slot)
    raw = File.binread(source)
    File.binwrite(File.join(scratch,"#{region}.save"),raw)
    File.binwrite(File.join(scratch,"#{region}.expected"),Marshal.dump(intended))
    File.delete(source)
  end

  def self.read_case(region, scratch)
    path = File.join(scratch,"#{region}.save")
    expected = Marshal.load(File.binread(File.join(scratch,"#{region}.expected")))
    raw = File.binread(path)
    state = SaveData.read_from_file(path)
    check(state.is_a?(Hash) && state.keys.include?(:global_metadata),"no native save schema #{region}")
    SaveData.mark_values_as_unloaded
    Game.load(state)
    actual = snapshot
    check(actual==expected,"save changed location or anchors #{region}")
    BlueRegionalRespawn.before_blackout!
    check(BlueRegionalRespawn.checkpoint==actual.fetch("center"),"blackout rerouted valid old Center #{region}")
    check(File.binread(path)==raw,"reader rewrote fixture #{region}")
  end

  def self.run
    # The harness passes a private runner subdirectory, never a user profile.
    scratch = File.realpath(ENV.fetch("KALOS_LEGACY_QA_SCRATCH"))
    check(File.basename(scratch)=="kalos-legacy-fixtures","invalid fixture path")
    role = ENV.fetch("KALOS_LEGACY_QA_ROLE")
    SaveData.initialize_bootup_values
    region = ENV.fetch("KALOS_LEGACY_QA_REGION")
    check(REGIONS.include?(region),"unknown region")
    case role
    when "H09_WRITER" then write_case(region,scratch)
    when "H11_READER" then read_case(region,scratch)
    else raise "Kalos legacy save QA: invalid role"
    end
    File.write(File.join(scratch,"#{role}-#{region}.report"),"KALOS_LEGACY_#{role}_OK:#{region}")
  end
end
