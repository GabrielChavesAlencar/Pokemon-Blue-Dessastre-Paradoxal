# frozen_string_literal: true

require_relative "alola_seam_iki_diagnose"

module AlolaHomeNative
  CASE="ALOLA_AL01BJ_NATIVE_SOUTH_BRIDGE_TO_IKI_ROUNDTRIP_OK"
  BASE="ALOLA_AL01BJ_STOCK_BASELINE_OK"
  START=[6012,32,14].freeze
  LIP=[6012,35,27].freeze
  LAND=[6010,16,1].freeze
  IKI=[6010,7,1].freeze
  ID=996
  DOOR=997
  TOWN=[6000,14,25].freeze
  PLATFORM=[6000,14,9].freeze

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

  def self.leg(mid,label,goal,count)
    route=File.readlines("Data/alola-south-#{mid}-#{label}.csv",chomp:true)
    need(route.length==count,"wrong leg size")
    route.each do |line|
      fields=line.split(",").map { |n| Integer(n,10) }
      d,x,y=fields
      dx,dy={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.fetch(d)
      source,cx,cy=position
      need(fields.length==3 && source==mid && [cx+dx,cy+dy]==[x,y],"non-local physical step")
      step(d,[mid,x,y])
    end
    need(position==goal,"wrong leg endpoint")
  end

  def self.cross(from,d,to,xy)
    map=$game_map
    need(position==from && quiet? && map.events.keys==[ID] &&
         !$game_player.passable?(from[1],from[2],d),"boundary is not sealed for walking")
    event=map.events.fetch(ID)
    need([event.x,event.y]==xy && event.trigger==0 && !event.through,
      "native event, collision or Action trigger differs")
    $game_player.turn_generic(d)
    need($game_player.check_event_trigger_there([0]) && event.starting,
      "engine refused the correct native Action")
    deadline=System.uptime+16
    settle=0
    while settle<3
      Graphics.update
      Input.update
      $scene.update
      need(System.uptime<deadline,"native bridge crossing stopped at #{position.inspect}")
      settle=quiet? && position==to ? settle+1 : 0
    end
    need($game_map.events.keys==[ID] && $game_player.direction==d,
      "arrival changed facing or carried a foreign event")
  end

  def self.door_seen
    map,event,from=@door
    need(event && map.equal?($game_map) && map.events[event.id].equal?(event) &&
      pbMapInterpreter.running? && pbMapInterpreter.get_self.equal?(event) &&
      position==from && !@door_seen,"wrong temporary Iki door interpreter")
    @door_seen=true
  end

  def self.iki_door(from,edge,d,to,back_facing)
    map=$game_map
    baseline=map.events.keys
    need(position==from && quiet? && !baseline.include?(DOOR) &&
      !$game_player.passable?(from[1],from[2],d),"Iki threshold does not remain solid")
    ev=RPG::Event.new(*edge)
    ev.id=DOOR
    ev.name="Alola QA - passagem de Iki"
    page=ev.pages.fetch(0)
    page.trigger=0
    page.through=true
    page.list=[RPG::EventCommand.new(355,0,["AlolaHomeNative.door_seen"]),
               RPG::EventCommand.new(201,0,[0,*to,back_facing,0]),
               RPG::EventCommand.new(0,0,[])]
    target=Game_Event.new(from[0],ev,map)
    map.events[DOOR]=target
    @door=[map,target,from]
    @door_seen=false
    $game_player.turn_generic(d)
    need($game_player.check_event_trigger_there([0]) && target.starting,"Iki Action did not start")
    deadline=System.uptime+16
    stable=0
    while stable<3
      Graphics.update
      Input.update
      $scene.update
      need(System.uptime<deadline,"Iki transfer did not return control")
      stable=quiet? && position==to ? stable+1 : 0
    end
    need(@door_seen && $game_player.direction==back_facing,"Iki did not use the native owned door")
    @iki_crossings+=1
  ensure
    if target
      need(map.events.delete(DOOR).equal?(target) && map.events.keys==baseline,
        "temporary door cleanup changed base events")
    end
    @door=nil
  end

  def self.enter_town(receipt)
    need(position==IKI && quiet?,"not at the exact Route 1 gate")
    unless @bridge_ticket && @bridge_ticket.equal?(receipt) && !@used
      @refused+=1
      return false
    end
    iki_door(IKI,[7,0],8,TOWN,8)
    @used=true
    true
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
    need($game_map.map_id==278 && GameData::Species.try_get(:BULBASAUR),"Kanto baseline missing")
    phase=ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    if phase=="baseline"
      need([6000,6010,6012].none? { |id| File.exist?("Data/Map#{id}.rxdata") },"Alola in baseline")
      File.binwrite("Data/alola-home6027-baseline.txt",[nonce,BASE,278].join(","))
      return
    end
    need(phase=="southbridge" && [6011,6028,6030,6036].none? { |id|
      File.exist?("Data/Map#{id}.rxdata") },"unexpected adjacent map in isolated bridge")
    r1=load_data("Data/Map6010.rxdata")
    r3=load_data("Data/Map6012.rxdata")
    town=load_data("Data/Map6000.rxdata")
    donor=load_data("Data/Map276.rxdata").tileset_id
    need([r1.width,r1.height,r3.width,r3.height]==[38,59,43,29] &&
      [r1.tileset_id,r3.tileset_id,town.tileset_id]==[donor,donor,donor] &&
      [town.width,town.height]==[29,27] && town.events.empty? &&
      r1.events.keys==[ID] && r3.events.keys==[ID],"wrong admitted maps or palette")
    $map_factory.setup(START[0])
    $game_player.moveto(*START[1..]) # initial disposable spawn; no later teleport
    old=$scene
    $scene=Scene_Map.new
    $game_system.encounter_disabled=true
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.install!
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        leg(6012,"forward",LIP,16)
        step(2,LIP,false)
        cross(LIP,2,LAND,[35,28])
        @bridge_ticket=Object.new.freeze
        @used=false
        @refused=@iki_crossings=0
        leg(6010,"forward",IKI,9)
        step(8,IKI,false)
        need(!enter_town(Object.new) && position==IKI && $game_map.events.keys==[ID],
          "forged invitation opened Iki")
        need(enter_town(@bridge_ticket) && position==TOWN && $game_map.events.empty?,
          "native bridge arrival failed to admit Iki")
        (9..24).to_a.reverse.each { |y| step(8,[6000,14,y]) }
        need(position==PLATFORM && $game_map.events.empty? &&
          town.data[14,0,1]==town.data[14,26,1],"Iki plaza or opposite Mahalo cap differs")
        (10..25).each { |y| step(2,[6000,14,y]) }
        step(2,TOWN,false)
        iki_door(TOWN,[14,26],2,IKI,2)
        need(!enter_town(@bridge_ticket) && @refused==2 && @iki_crossings==2,
          "already consumed bridge receipt reopened Iki")
        leg(6010,"return",LAND,9)
        step(8,LAND,false)
        cross(LAND,8,LIP,[16,0])
        leg(6012,"return",START,16)
        need(position==START && quiet? && Dir.empty?(saves),"wrong native return or save")
      end
      File.binwrite("Data/alola-home6027-southbridge.txt",[nonce,CASE,16,9,32,82,4,4,2,0].join(","))
      puts CASE
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old
    end
  end
end
