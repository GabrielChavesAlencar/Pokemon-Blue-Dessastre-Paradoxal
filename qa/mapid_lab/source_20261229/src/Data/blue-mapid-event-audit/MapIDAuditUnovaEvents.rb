# Scoped Unova opening exits: extend only the two native audited doorway events.
# No events are cloned, no raw map/passage is rewritten, and no persistent state is added.
module MapIDAuditUnovaEvents
  SPEC={
    4002=>{eid:3,name:"Unova QA door 3",dims:[28,34,266],center:[21,0],xs:[20,21,22],y:0,in_y:1,dir:8,
           tiles:[[404,432],[405,405],[406,433]],
           cmds:[[111,0,[12,"BlueUnovaOpeningStory.checked_in?"]],[201,1,[0,4004,53,62,2,0]],
                 [411,0,[]],[355,1,["BlueUnovaOpeningStory.block_route"]],[412,0,[]],[0,0,[]]]},
    4003=>{eid:1,name:"Unova QA door 1",dims:[22,15,264],center:[8,14],xs:[7,8,9],y:14,in_y:13,dir:2,
           tiles:[[605,586],[606,587],[607,588]],cmds:[[201,0,[0,4002,8,8,2,0]],[0,0,[]]]}
  }.freeze
  def self.bound?; @bound==true; end
  def self.step; @step; end
  def self.context?; @context==true; end
  def self.clear!
    @step=nil
    @context=false
  end
  def self.map
    defined?($game_map) ? $game_map : nil
  end
  def self.owner(live=map)
    return nil unless live && live.events.is_a?(Hash)
    row=SPEC[live.map_id]
    return nil unless row
    raw=live.instance_variable_get(:@map)
    return nil unless raw.is_a?(RPG::Map) && [raw.width,raw.height,raw.tileset_id]==row[:dims]
    e=raw.events[row[:eid]]
    actual=live.events[row[:eid]]
    return nil unless e && actual && e.id==row[:eid] && e.name==row[:name] &&
      [e.x,e.y]==row[:center] && e.pages.size==1 && actual.id==row[:eid] &&
      actual.name==row[:name] && [actual.x,actual.y]==row[:center] &&
      actual.map_id==live.map_id && actual.trigger==1 && actual.character_name=="" && actual.through
    p=e.pages.first
    c=p.condition
    g=p.graphic
    return nil unless p.trigger==1 && p.through && p.direction_fix && p.move_type==0 &&
      !c.switch1_valid && !c.switch2_valid && !c.variable_valid && !c.self_switch_valid &&
      g.tile_id==0 && g.character_name=="" && g.opacity==255 &&
      p.list.map{|k|[k.code,k.indent,k.parameters]}==row[:cmds] &&
      actual.list.map{|k|[k.code,k.indent,k.parameters]}==row[:cmds]
    row[:xs].each_with_index do |x,i|
      [[row[:y],row[:tiles][i][0]],[row[:in_y],row[:tiles][i][1]]].each do |y,tile|
        return nil unless [raw.data[x,y,0],raw.data[x,y,1],raw.data[x,y,2]]==[tile,0,0]
        return nil if raw.events.values.any?{|other|other.id!=row[:eid] && other.x==x && other.y==y}
        return nil if live.events.values.any?{|other|other.id!=row[:eid] && other.x==x && other.y==y}
      end
    end
    [row,actual]
  end
  def self.owned?(event)
    live=map
    row=live && SPEC[live.map_id]
    return false unless row && event.id==row[:eid] && event.map_id==live.map_id
    pair=owner(live)
    pair && pair[1].equal?(event)
  end
  def self.before_move(player,dir)
    @step=nil
    live=map
    row=live && SPEC[live.map_id]
    return nil unless row && player.equal?($game_player) &&
      dir==row[:dir] && row[:xs].include?(player.x) && player.y==row[:in_y]
    return nil unless $game_system && !$game_system.map_interpreter.running? &&
      !player.instance_variable_get(:@move_route_forcing) && !player.jumping?
    pair=owner(live)
    return nil unless pair
    [live,player,player.x,player.y,dir,pair[1]]
  end
  def self.after_move(seat)
    return unless seat
    live,player,x,y,dir,e=seat
    row=SPEC[live.map_id]
    return unless map.equal?(live) && $game_player.equal?(player) &&
      player.x==x && player.y==row[:y] && !player.jumping? &&
      player.instance_variable_get(:@move_initial_x)==x &&
      player.instance_variable_get(:@move_initial_y)==y && player.moving? &&
      owned?(e)
    @step=seat
  end
  def self.permitted?(event=nil,x=nil,y=nil)
    return false unless @context && @step
    live,player,sx,sy,dir,owner_event=@step
    row=SPEC[live.map_id]
    return false unless map.equal?(live) && player.equal?($game_player) &&
      !player.moving? && !player.jumping? && player.x==sx && player.y==row[:y] &&
      sy==row[:in_y] && dir==row[:dir] &&
      (!$game_system.map_interpreter.running?) && owned?(owner_event)
    return false if event && !event.equal?(owner_event)
    return false if x && x!=player.x
    return false if y && y!=player.y
    true
  end
  def self.around_here(player,triggers)
    row=map && SPEC[map.map_id]
    return yield unless row && player.equal?($game_player)
    previous=@context
    @context=true
    begin
      # Action checks never authorize an owned exit. Native [1,2] only after a complete step.
      old=@step
      @step=nil unless triggers==[1,2]
      yield
    ensure
      @step=(triggers==[1,2] ? nil : old)
      @context=previous
    end
  end
  module Player
    def move_generic(dir,*args,&block)
      seat=MapIDAuditUnovaEvents.before_move(self,dir)
      result=super
      MapIDAuditUnovaEvents.after_move(seat)
      result
    end
    def moveto(*args,&block)
      MapIDAuditUnovaEvents.clear! if self.equal?($game_player)
      super
    end
    def check_event_trigger_here(triggers,*args,&block)
      MapIDAuditUnovaEvents.around_here(self,triggers){super(triggers,*args,&block)}
    end
  end
  module Event
    def at_coordinate?(x,y)
      if MapIDAuditUnovaEvents.context? && MapIDAuditUnovaEvents.owned?(self)
        return MapIDAuditUnovaEvents.permitted?(self,x,y)
      end
      super
    end
    def start(*args,&block)
      if MapIDAuditUnovaEvents.owned?(self)
        return unless MapIDAuditUnovaEvents.permitted?(self)
      end
      super
    end
  end
  def self.bind!
    return true if bound?
    return false unless defined?(BluePocoUnovaOpening) && BluePocoUnovaOpening.ready? &&
      defined?(Game_Player) && defined?(Game_Event)
    Game_Player.prepend(Player) unless Game_Player.ancestors.include?(Player)
    Game_Event.prepend(Event) unless Game_Event.ancestors.include?(Event)
    @bound=true
  end
  module Boot
    def note(message,*args,&block)
      ans=super
      if message.is_a?(String) && message.start_with?("PALDEA_FASTBOOT_FINISH")
        MapIDAuditUnovaEvents.bind!
      end
      ans
    end
  end
  def self.install_boot!
    if defined?(BluePocoUnovaOpening) && BluePocoUnovaOpening.ready?
      bind!
    elsif defined?(Paldea02)
      Paldea02.singleton_class.prepend(Boot) unless Paldea02.singleton_class.ancestors.include?(Boot)
      true
    else
      false
    end
  end
end
