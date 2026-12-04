# QA-only true reciprocal Player Touch proof; no save, no production hooks.
module PaldeaPocoSeamNative
  MARKER="MAPID_PALDEA_A02B_NATIVE_CABO_POCO_POCO_PATH_RETURN_OK"
  DELTA={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  STATIC=[[8000,8028,[18,2],[18,1],[15,30],8],
          [8028,8000,[15,30],[15,31],[18,2],2]].freeze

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
    from,to,approach,cap,arrival,d=edge
    File.binwrite(File.join(profile,"walk-stage.txt"),"touch #{from} -> #{to}")
    need(position==[from,*approach] && $game_map.events.keys==[1],"wrong reach before Player Touch")
    event=$game_map.events.fetch(1)
    need(event.trigger==1 && [event.x,event.y]==cap && !event.starting,"missing untouched Player Touch")
    move(d,*cap)
    need(event.starting,"walking the actual tile did not start Player Touch")
    interp=pbMapInterpreter
    need(!interp.running?,"interpreter already executing before this trigger")
    interp.setup_starting_event
    need(interp.running? && interp.instance_variable_get(:@event_id)==1,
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
         $game_player.direction==d && !$game_map.events.values.any?(&:starting),
         "wrong arrival direction, lingering event, or instant retrigger #{position.inspect}")
  end

  def self.run
    nonce=ENV.fetch("BLUE_PALDEA_SEAM_NONCE")
    profile=File.realpath(ENV.fetch("BLUE_PALDEA_SEAM_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).casecmp?(profile) &&
         Dir.empty?(saves),"not a fresh Windows test profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    spawn,edges,go,around,back,counts=load_data("Data/blue-paldea-poco-seam-native-route.dat")
    index=load_data("Data/MapInfos.rxdata")
    need(spawn==[13,12] && edges==STATIC && counts==[15,94,15,2] &&
         index.fetch(8000).name=="Cabo Poco" && index.fetch(8028).name=="Poco Path" && !index.key?(8029),
         "wrong closed-neighbor fixture")
    SaveData.initialize_bootup_values
    Game.start_new
    $DEBUG=false
    $game_system.encounter_disabled=true
    $PokemonGlobal.surfing=false
    $PokemonGlobal.diving=false
    pbUpdateVehicle
    $map_factory.setup(8000)
    $game_player.moveto(*spawn)
    need(position==[8000,*spawn] && !$game_player.through,"wrong isolated start")
    old_scene=$scene
    $scene=Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      a=walk(profile,"Cabo approach",go)
      cross(edges[0],profile)
      b=walk(profile,"Poco caps",around)
      cross(edges[1],profile)
      c=walk(profile,"Cabo return",back)
      need([a,b,c]==[[15,0],[94,2],[15,0]] && position==[8000,*spawn] &&
           Dir.empty?(saves),"exact reciprocal walk failed or wrote a save")
      File.binwrite("Data/blue-paldea-poco-seam-pass.txt",[nonce,MARKER,*counts,2].join(","))
      puts MARKER
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old_scene
    end
  end
end
