# frozen_string_literal: true

require_relative "alola_seam_iki_diagnose"

module AlolaHomeNative
  CASE="ALOLA_AL01AY_NATIVE_ROUTE02_VERDANT_ROUNDTRIP_OK"
  BASE="ALOLA_AL01AY_STOCK_BASELINE_OK"
  START=[6011,13,34].freeze
  ROUTE_LIP=[6011,36,3].freeze
  CAVE_LIP=[6032,22,56].freeze
  UPPER=[6011,22,1].freeze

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

  def self.door_seen
    owner,live,stand = @door
    need(owner.equal?($game_map) && owner.events[live.id].equal?(live) &&
      pbMapInterpreter.running? && pbMapInterpreter.get_self.equal?(live) &&
      position==stand && @touches==0,"foreign or duplicate Verdant door event")
    @touches += 1
  end

  def self.cross(stand,face,direction,destination,facing)
    owner = $game_map
    need(position==stand && owner.events.empty? && @door.nil?,"wrong reciprocal door")
    need(!$game_player.passable?(stand[1],stand[2],direction),"solid face was unsealed by terrain")
    event=RPG::Event.new(*face)
    event.id=1
    event.name="Alola QA - ligação recíproca R02/Verdant"
    page=event.pages.fetch(0)
    page.trigger=0
    page.through=true
    page.list=[RPG::EventCommand.new(355,0,["AlolaHomeNative.door_seen"]),
      RPG::EventCommand.new(201,0,[0,*destination,facing,0]),RPG::EventCommand.new(0,0,[])]
    live=Game_Event.new(owner.map_id,event,owner)
    owner.events[live.id]=live
    @touches=0
    @door=[owner,live,stand]
    $game_player.turn_generic(direction)
    need($game_player.check_event_trigger_there([0]) && live.starting,"native Action failed at solid face")
    deadline=System.uptime+16
    settle=0
    loop do
      Graphics.update
      Input.update
      $scene.update
      need(System.uptime<deadline,"native transfer did not arrive: #{position.inspect}")
      settle=quiet? && position==destination ? settle+1 : 0
      break if settle>=3
    end
    need(@touches==1 && $game_player.direction==facing && $game_map.events.empty?,
         "native door did not resolve cleanly")
  ensure
    if live
      need(owner.events[live.id].equal?(live),"door actor ownership changed")
      owner.events.delete(live.id)
    end
    @door=nil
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
      need([6011,6032].none? { |id| File.exist?("Data/Map#{id}.rxdata") },"Alola in baseline")
      File.binwrite("Data/alola-home6027-baseline.txt",[nonce,BASE,278].join(","))
      return
    end
    need(phase=="route02_verdant" && !File.exist?("Data/Map6012.rxdata"),"Route 3 unexpectedly mounted")
    {6011=>[40,36],6032=>[44,58]}.each do |id,size|
      map=load_data("Data/Map#{id}.rxdata")
      need(map.events.empty? && [map.width,map.height]==size,"wrong composed terrain bytes")
    end
    $map_factory.setup(START[0])
    $game_player.moveto(*START[1..])
    old=$scene
    $scene=Scene_Map.new
    $game_system.encounter_disabled=true
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.install!
      walked=blocked=warps=0
      dirs={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        File.readlines("Data/alola-route02-verdant.txt").each do |line|
          cells=line.strip.split(",").map { |s| Integer(s,10) }
          allow,d,x,y=cells
          need(cells.length==4 && [0,1].include?(allow) && dirs.has_key?(d),"invalid itinerary")
          oldpos=position
          dx,dy=dirs.fetch(d)
          need(allow==1 ? [oldpos[1]+dx,oldpos[2]+dy]==[x,y] : oldpos==[6011,x,y],"nonlocal itinerary")
          step(d,[6011,x,y],allow==1)
          if allow==1
            walked+=1
          else
            blocked+=1
            need(blocked==1 && position==UPPER || blocked==2 && position==ROUTE_LIP,
              "Route 3 and Verdant negative controls are not distinct")
            if position==ROUTE_LIP
              cross(ROUTE_LIP,[36,2],8,CAVE_LIP,8)
              warps+=1
              [55,54,53].each { |yy| step(8,[6032,22,yy]) }
              [54,55,56].each { |yy| step(2,[6032,22,yy]) }
              step(2,CAVE_LIP,false)
              blocked+=1
              cross(CAVE_LIP,[22,57],2,ROUTE_LIP,2)
              warps+=1
            end
          end
        end
        need(position==START && quiet? && $game_map.events.empty? && Dir.empty?(saves) &&
          warps==2 && blocked==3,"roundtrip or save fence failed")
      end
      File.binwrite("Data/alola-home6027-route02_verdant.txt",
        [nonce,CASE,6011,6032,walked,6,blocked,warps,0].join(","))
      puts CASE
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old
    end
  end
end
