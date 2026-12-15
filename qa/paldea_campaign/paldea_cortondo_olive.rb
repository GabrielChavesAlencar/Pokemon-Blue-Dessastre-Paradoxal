# Cortondo-only event policy for the reviewed court, not a route or badge unlock.
module PaldeaCortondoOlive
  H=PaldeaTreasureHunt
  A=H::A
  F=H::F
  MAP=8003
  KEY="paldea.cortondo.olive.v1".freeze
  TABLE={"desk"=>"Paldea: Cortondo registration [QA]",
         "attendant"=>"Paldea: Cortondo course attendant [QA]",
         "olive"=>"Paldea: Cortondo movable olive [QA]"}.freeze
  START=[41,13].freeze
  GOAL=[53,14].freeze
  D={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze

  def self.in_court?(xy)
    xy.is_a?(Array) && xy.length==2 && xy.all? { |v| v.is_a?(Integer) } &&
      (39..53).cover?(xy[0]) && (9..14).cover?(xy[1])
  end

  def self.pos(event)
    [event.x,event.y]
  end

  def self.owner?(map,event,id,kind)
    map && map.map_id==MAP && F.owner?(map,event,id,TABLE.fetch(kind))
  end

  def self.state(global)
    s=A.current_state(global)[KEY]
    return nil if s.nil?
    valid=s.is_a?(Hash) && s.keys.sort==%w[phase xy] &&
      (s["phase"]=="registered" && s["xy"].nil? ||
       s["phase"]=="active" && in_court?(s["xy"]) && s["xy"]!=GOAL ||
       s["phase"]=="passed" && s["xy"]==GOAL)
    raise ArgumentError,"Unrecognized Cortondo trial save" unless valid
    s
  end

  def self.write(global,phase,xy)
    s={"phase"=>phase.freeze,"xy"=>xy && xy.dup.freeze}.freeze
    global.instance_variable_set(A::STORE,A.current_state(global).merge(KEY=>s).freeze)
  end

  def self.event_is_adjacent?(hero,event)
    dx,dy=D.fetch(hero.direction,[0,0])
    (dx!=0 || dy!=0) && [hero.x+dx,hero.y+dy]==pos(event)
  end

  def self.register(global:,map:,event:,id:,player:)
    return :wrong_owner unless owner?(map,event,id,"desk") && event_is_adjacent?(player,event)
    return :briefing_required unless H.briefed?(global)
    return :already_registered if state(global)
    write(global,"registered",nil)
    :registered
  end

  # Only a later native map binder can place the event; this routine never
  # grants a badge or opens a door. Returning to the course can resume position.
  def self.begin_or_resume(global:,map:,event:,id:,player:)
    return :wrong_owner unless owner?(map,event,id,"attendant") && event_is_adjacent?(player,event)
    return :briefing_required unless H.briefed?(global)
    prior=state(global)
    return :desk_required unless prior
    return :finished if prior["phase"]=="passed"
    return :resume if prior["phase"]=="active"
    write(global,"active",START)
    :started
  end

  # The caller supplies the native single-step movement operation. Only a
  # witnessed one-square displacement with intact ownership can advance state.
  def self.push(global:,map:,event:,id:,player:,legal:,step:)
    return :wrong_owner unless owner?(map,event,id,"olive") && event_is_adjacent?(player,event) && in_court?(pos(player))
    return :briefing_required unless H.briefed?(global)
    current=state(global)
    return :not_active unless current && current["phase"]=="active"
    return :stale_position unless pos(event)==current["xy"]
    return :busy if @pushing
    d=player.direction
    dx,dy=D.fetch(d)
    xy=[event.x+dx,event.y+dy]
    return :blocked unless in_court?(xy) && legal.call(event,d,xy)
    @pushing=true
    begin
      step.call(event,d)
      return :blocked if pos(event)==current["xy"]
      raise "Olive moved incorrectly" unless pos(event)==xy && state(global)==current &&
                                            owner?(map,event,id,"olive")
      done=xy==GOAL
      write(global,done ? "passed" : "active",xy)
      done ? :passed : :pushed
    ensure
      @pushing=false
    end
  end

  def self.passed?(global)
    H.briefed?(global) && state(global)&.fetch("phase")=="passed"
  end
end
