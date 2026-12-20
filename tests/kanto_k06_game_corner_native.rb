# Controlled in-engine test; input and transfers use native helpers, battle
# outcomes are stubbed. Never load this file in a distribution.
module KantoK06CornerNative
  C = KantoNativeCheck
  N = KantoK05CityNativeCheck

  def self.check(value, label)
    raise "Corner QA: #{label}" unless value
    value
  end

  def self.start_poster(map, anchor)
    comp = C.opening_component(map,anchor)
    event = $game_map.events.fetch(52)
    $game_map.events.each_value { |e| e.clear_starting }
    if event.over_trigger?
      standing = [event.x,event.y]
      check(comp.key?(standing), "poster trigger tile not reachable")
      $game_player.moveto(*standing)
      dir = $game_player.direction
      $game_player.check_event_trigger_here([0])
    else
      witness = check(C.opening_action_witness(comp,event), "poster frontage not reachable")
      standing,dir = witness.values_at("standing","direction")
      $game_player.moveto(*standing)
      $game_player.direction = dir
      $game_player.check_event_trigger_there([0])
    end
    check(event.starting, "native poster action did not start")
    [event,standing,dir]
  end

  def self.closed_poster(map, anchor)
    event, = start_poster(map,anchor)
    ip = pbMapInterpreter
    ip.setup_starting_event
    check(ip.running? && ip.instance_variable_get(:@event_id)==event.id, "incorrect poster interpreter")
    deadline = System.uptime + 5
    while ip.running? && System.uptime < deadline && !$game_temp.player_transferring
      ip.update
      Graphics.update
    end
    check(!ip.running? && !$game_temp.player_transferring && $game_map.map_id==map,
          "closed poster unexpectedly transferred")
  end

  def self.open_poster(map, entry, anchor)
    event,standing,dir = start_poster(map,anchor)
    C.cerulean_native_started_transfer!(event,entry,standing,dir,true)
  end

  def self.run
    SaveData.initialize_bootup_values
    spawn = BlueRegionStart.kanto_spawn
    check(BlueRegionStart.kanto_compact_maps(spawn)&.size == 184, "fixture registry not ready")
    check(BlueRegionStart.request_initial("KANTO"),"cannot select Kanto")
    Game.start_new
    check(BlueKantoPilot.kanto_current?, "wrong new-game region")
    $player.party.replace([Pokemon.new(:BULBASAUR,20)])
    $game_system.encounter_disabled = true
    BlueKantoPilot.progress["pilot_starter"] = "BULBASAUR"
    check(BlueKantoPilot.starter == :BULBASAUR,"fixture starter not registered")
    Object.send(:define_method,:pbMessage) { |*args| args[1].is_a?(Array) ? 0 : nil }
    Object.send(:define_method,:pbConfirmMessage) { |*args| true }
    city, corner, entry = [114,129,131].map { |source| BlueKantoPilot.kanto_map_id(source) }
    check([city,corner,entry].all? && [city,corner,entry].uniq.size==3,"distinct maps not installed")
    N.door!(city,corner,12,[34,27],[9,13])
    N.door!(corner,city,20,[9,13],[34,27])
    N.door!(city,corner,13,[39,26],[30,8])
    N.door!(corner,city,31,[30,8],[39,26])
    N.door!(city,corner,12,[34,27],[9,13])

    check(GameData::Trainer.exists?(:BLUE_KANTO_ROCKET,"Game Corner Guard",0),"compiled guard missing")
    calls=0
    TrainerBattle.define_singleton_method(:start) do |type,name,version=0|
      GameData::Trainer.get(type,name,version)
      KantoK06CornerNative.check(type==:BLUE_KANTO_ROCKET && name=="Game Corner Guard",
                                 "incorrect battle identity")
      calls+=1
      calls==2
    end
    closed_poster(corner,[9,13])
    check($game_map.map_id==corner && !$game_temp.player_transferring,"poster opened before battle")
    N.service!(corner,[9,13],54)
    check(calls==1 && !BlueKantoGameCorner.guard_won?, "loss unlocked guard")
    closed_poster(corner,[9,13])
    check($game_map.map_id==corner && !$game_temp.player_transferring,"poster opened after loss")
    N.service!(corner,[9,13],54)
    check(calls==2 && BlueKantoGameCorner.guard_won?, "retry did not record win")
    slot="K06 Game Corner Isolated CI"
    path=SaveData.get_full_path(slot)
    check(!File.exist?(path),"not a fresh disposable save")
    begin
      check(Game.save(slot) && File.file?(path),"save failed")
      C.reload_native_slot(path)
      check($game_map.map_id==corner && BlueKantoGameCorner.guard_won?,"win lost on reload")
      open_poster(corner,entry,[9,13])
      check($game_map.map_id==entry,"hidden entrance did not load")
      N.door!(entry,corner,6,[12,2],[15,2])
      N.door!(corner,city,20,[15,2],[34,27])
      check($game_map.map_id==city,"could not return to city after Rocket entrance")
    ensure
      File.delete(path) if File.file?(path)
    end
    File.write("Data/blue-k06-corner-native-proof.txt","KANTO_K06_CORNER_CONTROLLED_NATIVE_ROUTE_OK\n")
  end
end
