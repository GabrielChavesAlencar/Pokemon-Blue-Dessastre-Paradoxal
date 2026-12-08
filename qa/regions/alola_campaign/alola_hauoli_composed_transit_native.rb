# frozen_string_literal: true

require_relative "alola_seam_iki_diagnose"

module AlolaHomeNative
  CASE="ALOLA_AL01AF_NATIVE_HAUOLI_COMPOSED_ROUNDTRIP_OK"
  BASE="ALOLA_AL01AF_STOCK_BASELINE_OK"
  START=[6010,32,24].freeze

  def self.need(condition, text)
    raise text unless condition
  end

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  def self.quiet?
    !$game_player.moving? && !$game_player.jumping? && !$game_temp.player_transferring &&
      !pbMapInterpreter.running? && !$game_map.events.values.any?(&:starting)
  end

  def self.step(direction, dest, allowed=true)
    old=position
    need(quiet? && !$game_player.through,"unstable movement before #{old.inspect}")
    need($game_player.passable?(old[1],old[2],direction)==allowed,
         "engine collision mismatch from #{old.inspect}/#{direction}")
    $game_player.move_generic(direction,true)
    deadline=System.uptime+12
    quiet_ticks=0
    loop do
      Graphics.update
      Input.update
      $scene.update
      need(System.uptime<deadline,"expected #{dest.inspect}; actual #{position.inspect}")
      quiet_ticks=position==dest && quiet? ? quiet_ticks+1 : 0
      break if quiet_ticks>=3
    end
  end

  def self.touch
    owner,live,point=@active
    need(@touches==0 && owner.equal?($game_map) && owner.events[live.id].equal?(live) &&
      pbMapInterpreter.running? && pbMapInterpreter.get_self.equal?(live) &&
      position==point && live.trigger==1,"foreign or premature seam event")
    @touches+=1
  end

  def self.cross(trigger_pos, walk_direction, destination, facing)
    owner=$game_map
    need(owner.events.empty? && @active.nil? && trigger_pos[0]==owner.map_id,"seam not isolated")
    event=RPG::Event.new(*trigger_pos[1..])
    event.id=1
    event.name="Alola QA - ligação exterior de Hauoli"
    page=event.pages.fetch(0)
    page.through=true
    page.trigger=1
    page.list=[RPG::EventCommand.new(355,0,["AlolaHomeNative.touch"]),
      RPG::EventCommand.new(201,0,[0,*destination,facing,0]),RPG::EventCommand.new(0,0,[])]
    live=Game_Event.new(owner.map_id,event,owner)
    owner.events[live.id]=live
    @touches=0
    @active=[owner,live,trigger_pos]
    step(walk_direction,destination)
    need(@touches==1 && $game_player.direction==facing && $game_map.events.empty?,
         "missing touch, incorrect facing or return overlapped")
  ensure
    if live
      need(owner.events[live.id].equal?(live),"ownership changed before cleanup")
      owner.events.delete(live.id)
    end
    @active=nil
  end

  def self.walk(label, start, reverse=false)
    rows=File.readlines("Data/alola-hauoli-#{label}.txt").map do |entry|
      dir,x,y=entry.strip.split(",").map { |s| Integer(s,10) }
      need([2,4,6,8].include?(dir),"invalid walking record")
      [dir,x,y]
    end
    if reverse
      points=[start]+rows.map { |_,x,y| [position[0],x,y] }
      rows=rows.each_with_index.map { |(dir,_,_),i| [10-dir,*points[i][1..]] }.reverse
    else
      need(position==start,"wrong walking origin")
    end
    probes=[]
    rows.each do |d,x,y|
      step(d,[position[0],x,y])
      step(4,[6010,1,48],false) if !reverse && position==[6010,1,48]
      if !reverse && position==[6001,155,48]
        step(2,[6001,155,48],false)
        probes << :sea
      end
      probes << :school if !reverse && position==[6010,1,48]
    end
    need(probes==(reverse ? [] : (label=="route" ? [:school] : [:sea])),"missing or repeated collision probe")
    rows.length
  end

  def self.run
    nonce=ENV.fetch("BLUE_ALOLA_HOME6027_NONCE")
    profile=File.realpath(ENV.fetch("BLUE_ALOLA_HOME6027_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase==profile.downcase &&
         Dir.empty?(saves),"not an empty disposable profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new
    need($game_map.map_id==278 && !GameData::Species.try_get(:BULBASAUR).nil?,"Kanto baseline missing")
    phase=ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    if phase=="baseline"
      need([6027,6010].none? { |id| File.exist?("Data/Map#{id}.rxdata") },"Alola in baseline")
      File.binwrite("Data/alola-home6027-baseline.txt",[nonce,BASE,278].join(","))
      return
    end
    need(phase=="hauoli_composed_transit" && [6000,6027,6028,6029,6030,6031].none? { |id| File.exist?("Data/Map#{id}.rxdata") },
      "unrelated map unexpectedly available")
    route=load_data("Data/Map6010.rxdata")
    yard=load_data("Data/Map6001.rxdata")
    need(route.events.empty? && yard.events.empty? && [route.width,route.height,yard.width,yard.height]==[38,59,178,58],
      "composed exterior bytes or ownership differ before mounting")
    $map_factory.setup(START[0])
    $game_player.moveto(*START[1..])
    old=$scene
    $scene=Scene_Map.new
    $game_system.encounter_disabled=true
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.install!
      # This isolated itinerary is longer than the native 300-step timer.
      # Suspend only that named callback; unexpected writes still hit the fence.
      scratch_auto_save=EventHandlers.remove(:on_player_step_taken,:auto_save)
      need(scratch_auto_save.instance_of?(Proc) &&
           File.basename(scratch_auto_save.source_location.fetch(0)).include?("Auto Multi Save.rb"),
           "expected native step autosave callback not found")
      walked=0
      from_city=[6001,176,35]
      from_route=[6010,1,52]
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        walked+=walk("route",START)
        need(position==from_route,"footpath did not reach exact west threshold")
        cross([6010,0,52],4,from_city,4)
        walked+=walk("city",from_city)
        need(position==[6001,116,11],"did not reach the commercial junction")
        walked+=walk("city",from_city,true)
        need(position==from_city,"did not return to city east threshold")
        cross([6001,177,35],6,from_route,6)
        walked+=walk("route",START,true)
        need(position==START && quiet? && @active.nil? && $game_map.events.empty? && Dir.empty?(saves),
          "round trip, closed school/sea, or save fence failed")
      end
      File.binwrite("Data/alola-home6027-hauoli_composed_transit.txt",[nonce,CASE,6010,6001,walked,2,2].join(","))
      puts CASE
    ensure
      EventHandlers.add(:on_player_step_taken,:auto_save,scratch_auto_save) if scratch_auto_save
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old
    end
  end
end
