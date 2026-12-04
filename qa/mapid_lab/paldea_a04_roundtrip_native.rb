# QA-only true reciprocal Player Touch proof; no save, no production hooks.
module PaldeaA04ReciprocalNative
  MARKER="MAPID_PALDEA_A04_NATIVE_SIX_TOUCH_ROUNDTRIP_OK"
  DELTA={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  STATIC=[[8012,8001,2,[16,27],[16,28],[1,15],2,6],[8001,8012,1,[15,28],[15,29],[28,30],2,2],[8012,8001,1,[28,30],[28,29],[15,28],8,8],[8001,8012,3,[21,1],[21,0],[36,27],8,8],[8012,8001,3,[36,27],[36,28],[21,1],2,2],[8001,8012,2,[1,15],[0,15],[16,27],4,8]].freeze

  def self.need(ok,why)
    raise why unless ok
  end

  def self.position
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.move(d,x,y,allow=true)
    before=position
    dx,dy=DELTA.fetch(d)
    expect=allow ? [before[0],before[1]+dx,before[2]+dy] : before
    need(expect==[before[0],x,y] && !$DEBUG && !$game_player.through &&
         !$game_temp.player_transferring && !pbMapInterpreter.running?,"invalid native pre-move state #{before.inspect}")
    need($game_player.passable?(before[1],before[2],d)==allow,"wrong collision mask #{before.inspect}/#{d}")
    $game_player.move_generic(d,true)
    deadline=System.uptime+4
    while $game_player.moving? || $game_player.jumping?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime<deadline,"movement timeout")
    end
    need(position==expect,"wrong native move expected #{expect.inspect} got #{position.inspect}")
  end

  def self.walk(profile,name,rows)
    results=[0,0]
    flag=File.join(profile,"walk-stage.txt")
    rows.each_with_index do |(d,x,y,allow),i|
      File.binwrite(flag,"#{name}/#{i} #{position.inspect} -> #{[x,y].inspect}")
      move(d,x,y,allow)
      $scene.updateMaps
      $scene.updateSpritesets
      need(!$game_temp.player_transferring && !pbMapInterpreter.running? &&
           !$game_map.events.values.any?(&:starting),"side route unexpectedly triggered a transfer")
      results[allow ? 0 : 1]+=1
    end
    results
  end

  def self.cross(edge,profile)
    from,to,eid,approach,cap,arrival,d,arrive_facing=edge
    File.binwrite(File.join(profile,"walk-stage.txt"),"touch #{from} event #{eid} -> #{to}")
    need(position==[from,*approach] && $game_map.events.keys.sort==[1,2,3],"wrong reach before Player Touch")
    event=$game_map.events.fetch(eid)
    need(event.trigger==1 && [event.x,event.y]==cap && !event.starting,"missing untouched Player Touch")
    move(d,*cap)
    need(event.starting,"walking the actual tile did not start Player Touch")
    interp=pbMapInterpreter
    need(!interp.running?,"interpreter already executing before this trigger")
    interp.setup_starting_event
    need(interp.running? && interp.instance_variable_get(:@event_id)==eid,
         "interpreter selected an unreviewed event")
    deadline=System.uptime+4
    until $game_temp.player_transferring
      interp.update
      need(interp.running? && System.uptime<deadline,"Player Touch did not request its real transfer")
      Graphics.update
    end
    want=[to,*arrival]
    need([$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y]==want,
         "touch event requested a different region or landing point")
    $scene.transfer_player
    interp.update
    need(position==want && !$game_temp.player_transferring && !interp.running? &&
         $game_player.direction==arrive_facing && !$game_map.events.values.any?(&:starting),
         "wrong arrival direction, lingering event, or instant retrigger #{position.inspect}")
  end

  def self.run
    nonce=ENV.fetch("BLUE_PALDEA_A04_RECIPROCAL_NONCE")
    profile=File.realpath(ENV.fetch("BLUE_PALDEA_A04_RECIPROCAL_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).casecmp?(profile) &&
         Dir.empty?(saves),"not a fresh Windows test profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    seed,itinerary,counts=load_data("Data/blue-paldea-a04-roundtrip-native-route.dat")
    index=load_data("Data/MapInfos.rxdata")
    need(seed==[8012,16,26] && counts==[248,3,6] && itinerary.filter_map { |_,e| e }==STATIC &&
         itinerary.map { |trail,_| trail.length }==[1,27,21,26,39,33,35,34,34,1] &&
         index.fetch(8012).name=="South Province (Area One)" && index.fetch(8001).name=="Los Platos" &&
         [8000,8002,8028,8029].none? { |id| index.key?(id) },
         "wrong capped neighbors or reciprocal fixture")
    SaveData.initialize_bootup_values
    Game.start_new
    $DEBUG=false
    $game_system.encounter_disabled=true
    $PokemonGlobal.surfing=false
    $PokemonGlobal.diving=false
    pbUpdateVehicle
    $map_factory.setup(seed[0])
    $game_player.moveto(seed[1],seed[2])
    need(position==seed && !$game_player.through,"wrong isolated start")
    old_scene=$scene
    $scene=Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      actual=[0,0,0]
      itinerary.each_with_index do |(trail,edge),i|
        moved,blocked=walk(profile,"trail #{i}",trail)
        actual[0]+=moved
        actual[1]+=blocked
        if edge
          cross(edge,profile)
          actual[2]+=1
        end
      end
      need(actual==counts && position==seed && Dir.empty?(saves),
           "exact roundtrip or save isolation failed")
      File.binwrite("Data/blue-paldea-a04-roundtrip-pass.txt",[nonce,MARKER,*counts].join(","))
      puts MARKER
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old_scene
    end
  end
end
