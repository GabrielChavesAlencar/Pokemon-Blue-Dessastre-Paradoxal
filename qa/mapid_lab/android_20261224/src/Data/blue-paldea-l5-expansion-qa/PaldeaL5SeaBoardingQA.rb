# frozen_string_literal: true
# Candidate integration adapter only; no self-binding, no saved-field writes.
module PaldeaL5SeaBoardingQA
  KEY = :paldea_l5_sea_boarding_scope
  MAPS = [8130,8131,8132,8133,8114,8117,8118].freeze
  EXACT_8094 = [8094,1120,34,37,34,38,2].freeze
  DIRECTIONS = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  SOURCE_API = :swim_receipt?
  def self.bound?
    !@rows.nil?
  end
  def self.configure!(rows:, source_pin:)
    return false if bound? || !source_pin.respond_to?(:call)
    return false unless defined?(PaldeaLegendsTrail) && PaldeaLegendsTrail.respond_to?(SOURCE_API)
    return false unless defined?(BlueRegionalPolicy) && BlueRegionalPolicy.respond_to?(:field_result) &&
      defined?(PaldeaL5ExpansionQA) && defined?(Game_Map) && defined?(Game_Event) &&
      (Object.private_method_defined?(:pbStartSurfing) || Object.method_defined?(:pbStartSurfing))
    native=PaldeaLegendsTrail.method(SOURCE_API)
    # Caller must prove source bytes in this actual approved build, not in a preview-only ZIP.
    return false unless source_pin.call(native)==true
    checked={}
    rows.each do |mid,eid,sx,sy,x,y,d|
      delta=DIRECTIONS[d]
      return false unless (MAPS.include?(mid) || [mid,eid,sx,sy,x,y,d]==EXACT_8094) && eid.is_a?(Integer) && (1100..1199).cover?(eid) &&
        [sx,sy,x,y].all?{|n|n.is_a?(Integer) && n>=0} && delta==[x-sx,y-sy] &&
        !checked.key?([mid,eid]) && checked.values.none?{|r|r[0]==mid && [r[4],r[5]]==[x,y]}
      checked[[mid,eid].freeze]=[mid,eid,sx,sy,x,y,d].freeze
    end
    return false unless MAPS.all?{|mid|checked.values.any?{|r|r[0]==mid}}
    @native_receipt=native
    @rows=checked.freeze
    Game_Event.prepend(BoardingEvent) unless Game_Event.ancestors.include?(BoardingEvent)
    BlueRegionalPolicy.singleton_class.prepend(BoardingPolicy) unless BlueRegionalPolicy.singleton_class.ancestors.include?(BoardingPolicy)
    Object.prepend(BoardingLaunch) unless Object.ancestors.include?(BoardingLaunch)
    true
  rescue StandardError
    @rows=nil
    @native_receipt=nil
    false
  end
  def self.row(mid,eid)
    @rows && @rows[[mid,eid]]
  end
  def self.label(mid,eid)
    "Paldea: mar #{mid} embarque #{eid}"
  end
  def self.can_install?(mid)
    bound? && (MAPS.include?(mid) || mid==8094 && row(8094,1120)) && PaldeaL5ExpansionQA.active?(mid) && PaldeaL5ExpansionQA.locally_ready?(mid)
  end
  def self.field_points?(map,role,mid,eid,sx,sy,x,y)
    if mid==8094
      return false unless [mid,eid,sx,sy,x,y,2]==EXACT_8094 && role.id==612 &&
        role.autotile_names[1]=="PaldeaL5SeaStillExact" && role.autotile_names[6]==role.autotile_names[1] &&
        role.passages[96]==15 && role.terrain_tags[96]==0 &&
        role.passages[396]==0 && role.priorities[396]==0 && role.terrain_tags[396]==3 &&
        role.passages[336]==0 && role.priorities[336]==0 && role.terrain_tags[336]==7 &&
        map.data[sx,sy,0]==396 && map.data[x,y,0]==336
      return [1,2].all?{|z|map.data[sx,sy,z]==0 && map.data[x,y,z]==0}
    end
    PaldeaL5ExpansionQA.point?(map,role,sx,sy,:dry) && PaldeaL5ExpansionQA.point?(map,role,x,y,:surf)
  end
  def self.add_events!(mid,map,role)
    return false unless can_install?(mid)
    plans=@rows.values.select{|r|r[0]==mid}
    return false unless plans.all? do |m,e,sx,sy,x,y,_d|
      !map.events.key?(e) && !map.events.values.any?{|ev|[[x,y],[sx,sy]].include?([ev.x,ev.y])} &&
        field_points?(map,role,m,e,sx,sy,x,y)
    end
    # Allocate and stamp all events before mutation, so a bad source cannot leave a partial row.
    objects=plans.map do |m,e,_sx,_sy,x,y,_d|
      ev=RPG::Event.new(x,y)
      ev.id=e
      ev.name=label(m,e)
      page=ev.pages.fetch(0)
      page.trigger=0
      page.through=true
      page.list=[RPG::EventCommand.new(355,0,["PaldeaL5SeaBoardingQA.board(@event_id,get_character(0))"]),
                 RPG::EventCommand.new(0,0,[])]
      ev
    end
    objects.each{|ev|map.events[ev.id]=ev}
    true
  rescue StandardError
    false
  end
  def self.campaign_permitted?(global)
    return false unless bound? && global && @native_receipt && defined?(PaldeaLegendsTrail) &&
      PaldeaLegendsTrail.method(SOURCE_API)==@native_receipt
    @native_receipt.call(global)==true
  rescue StandardError
    false
  end
  def self.in_annex?
    bound? && $game_map && can_install?($game_map.map_id)
  end
  def self.ready?
    token=Thread.current[KEY]
    return false unless token && in_annex?
    mid,eid,actor=token
    r=row(mid,eid); hero=$game_player; global=$PokemonGlobal; temp=$game_temp; map=$game_map
    return false unless r && actor && hero && global && temp && $map_factory && map.map_id==mid &&
      !temp.in_battle && !temp.player_transferring && !global.surfing && !hero.moving? && !hero.jumping? &&
      BlueRegionalPolicy.state && BlueRegionalPolicy.state.fetch("current", nil)=="PALDEA"
    _,_,sx,sy,x,y,face=r
    interpreter=Object.new.send(:pbMapInterpreter)
    return false unless map.events[eid].equal?(actor) && interpreter && interpreter.running? &&
      interpreter.get_character(0).equal?(actor) && actor.name==label(mid,eid) && [actor.x,actor.y]==[x,y] &&
      [hero.x,hero.y,hero.direction]==[sx,sy,face] &&
      [map.data[sx,sy,0],map.data[x,y,0]]==(mid==8094 ? [396,336] : [385,386]) &&
      [1,2].all?{|z|map.data[sx,sy,z]==0 && map.data[x,y,z]==0} &&
      $map_factory.getFacingCoords(hero.x,hero.y,hero.direction)==[x,y] && hero.pbFacingTerrainTag.can_surf_freely &&
      hero.can_ride_vehicle_with_follower? && !(map.metadata && map.metadata.always_bicycle)
    campaign_permitted?(global)
  rescue StandardError
    false
  end
  def self.board(eid,actor)
    return false unless in_annex? && !Thread.current[KEY] && row($game_map.map_id,eid)
    owned=[$game_map.map_id,eid,actor].freeze
    Thread.current[KEY]=owned
    return false unless ready?
    # Let native RGSS trigger Surf and walking/jump. Never force a position or write @surfing.
    Object.new.send(:pbStartSurfing)
    $PokemonGlobal.surfing==true
  ensure
    Thread.current[KEY]=nil if owned && Thread.current[KEY].equal?(owned)
  end
  module BoardingEvent
    def over_trigger?
      r=PaldeaL5SeaBoardingQA.row(map.map_id,id)
      return false if r && [x,y]==r[4,2] && name==PaldeaL5SeaBoardingQA.label(r[0],r[1])
      super
    end
  end
  module BoardingPolicy
    def field_result(move, selected=nil)
      normal=super
      return normal unless move==:SURF && selected.nil? && [:event,:hm].include?(normal)
      PaldeaL5SeaBoardingQA.ready? ? :allowed : normal
    end
  end
  module BoardingLaunch
    private
    def pbStartSurfing(*args,&blk)
      return false if PaldeaL5SeaBoardingQA.in_annex? && !PaldeaL5SeaBoardingQA.ready?
      super
    end
  end
end
