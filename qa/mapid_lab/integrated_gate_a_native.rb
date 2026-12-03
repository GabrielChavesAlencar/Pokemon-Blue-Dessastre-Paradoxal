# QA fixture only; never packaged with a release.
module BlueMapIDComposedQA
  def self.need(ok,text); raise text unless ok; end
  def self.position; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.cross(from,to,d)
    original = $map_factory
    need(position == from && !pbMapInterpreter.running? && !$game_temp.player_transferring,"seam start")
    need($game_player.passable?(from[1],from[2],d),"stock geometry edge blocked #{from}")
    $game_player.move_generic(d,true)
    t = System.uptime + 4
    while $game_player.moving?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime < t,"animation timeout")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    Graphics.update
    need(position == to && $map_factory.equal?(original) && !pbMapInterpreter.running? &&
      !$game_temp.player_transferring,"native joined geography expected #{to}, saw #{position}")
  end
  def self.pair(a,b,d,back)
    # Set the starting point of this geometry probe, not an in-game trip.
    # Game.start_new would apply the game's normal Kanto default spawn.
    # The two steps below still have to cross the native connection both ways.
    $DEBUG=false
    $map_factory.setup(a[0])
    $game_player.moveto(a[1],a[2])
    $scene=Scene_Map.new
    need(position == a && !$game_player.through && !$DEBUG,
         "geometry QA start drift: #{position.inspect}, through=#{$game_player.through}")
    $scene.createSpritesets
    Graphics.transition(0)
    cross(a,b,d)
    cross(b,a,back)
  end
  def self.run
    ids=(1000..1073).to_a
    infos=load_data("Data/MapInfos.rxdata")
    files=Dir.glob("Data/Map[0-9]*.rxdata").map { |f| Integer(File.basename(f)[/\d+/],10) }.sort
    count = File.file?("Data/blue-mapid-ib03-index.txt") ? 990 : 463
    need(infos.size==count && files==infos.keys.sort && (([348,352]+ids)-infos.keys).empty?,
         "engine map index differs from mounted files")
    need(BlueMapIDCompileGeography.compile_johto("Data/blue-mapid-ia02-johto-connections.txt")==42,
         "runtime compiler did not mount all Johto seams")
    MapFactoryHelper.clear
    SaveData.initialize_bootup_values
    Game.start_new
    need(BlueKantoPilot.kanto_map_id(87)==348 && BlueKantoPilot.kanto_map_id(93)==352,
         "native Kanto IDs differ from contract")
    $game_system.encounter_disabled=true
    $player.party.replace([Pokemon.new(:BULBASAUR,20)])
    seams=KantoK05CityNativeCheck.cross!(348,352)
    need(seams.map { |rec| [rec.fetch("from")[0],rec.fetch("to")[0],rec.fetch("native_move")] }==
         [[348,352,true],[352,348,true]],"Kanto roundtrip failed")

    pair([1001,31,0],[1000,31,46],8,2)
    need(position==[1001,31,0],"Johto roundtrip was not completed")
  end
end
