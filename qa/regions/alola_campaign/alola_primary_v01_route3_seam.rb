# frozen_string_literal: true
require_relative "alola_primary_v01_kukui_z_demo"

module BlueAlolaV01Route3Seam
  K=BlueAlolaV01KukuiZDemo
  X=BlueAlolaV01Route2Beach
  L=BlueAlolaPrimaryV01Lab
  R2=6011
  R3=6012
  R2_EDGE=[39,3].freeze
  R2_STAND=[38,3].freeze
  R3_EDGE=[0,13].freeze
  R3_STAND=[1,13].freeze
  R2_NAME="Alola V01: Rota 2 para Rota 3"
  R3_NAME="Alola V01: Rota 3 para Rota 2"
  R2_ARGS=[0,R3,*R3_STAND,6,0].freeze
  R3_ARGS=[0,R2,*R2_STAND,4,0].freeze

  def self.expected(kind,args)
    [[12,"BlueAlolaV01Route3Seam.#{kind}?"],args,[],[]]
  end

  # Shape, tile slot and the single authenticated reciprocal event. This method
  # cannot call story state: that state itself reads Verdant gallery readiness.
  def self.verified_map?
    file="Data/Map6012.rxdata"
    return false unless File.file?(file)
    route2="Data/Map6011.rxdata"
    return false unless File.file?(route2)
    stamp=[File.size(file),File.mtime(file),File.size(route2),File.mtime(route2)]
    return @verified if @stamp==stamp
    map=load_data(file)
    e=map.events[1]
    p=e && e.pages.first
    @verified=!!([map.width,map.height]==[43,44] && map.tileset_id==load_data(route2).tileset_id &&
      known_events?(map.events) && map.encounter_list.empty? && e && [e.name,e.x,e.y]==[R3_NAME,*R3_EDGE] &&
      e.pages.length==1 && p.trigger==0 && p.graphic.opacity==0 &&
      L.exact_commands?(p.list,[111,201,412,0],expected(:can_return,R3_ARGS)))
    @stamp=stamp
    @verified
  rescue Errno::ENOENT,TypeError,NoMethodError,ArgumentError
    false
  end

  def self.known_events?(events)
    return true if events.keys==[1]
    return false unless defined?(BlueAlolaV01MeadowPath) &&
      BlueAlolaV01MeadowPath.exact_page?(events[2],:into_meadow)
    return true if events.keys.sort==[1,2]
    return false unless defined?(BlueAlolaV01Route3Hau) &&
      [3,4].all? { |id| BlueAlolaV01Route3Hau.owned_page?(events[id],id) }
    return true if events.keys.sort==[1,2,3,4]
    events.keys.sort==[1,2,3,4,5] && defined?(BlueAlolaV01Route3Return) &&
      BlueAlolaV01Route3Return.exact_page?(events[5],:into_route1)
  end

  def self.can_enter?
    e=X.actor(R2,[40,36],29,R2_EDGE,R2_STAND,6,R2_NAME)
    return false unless e && L.exact_commands?(e.list,[111,201,412,0],expected(:can_enter,R2_ARGS))
    state=K.state
    !!(state && state["shown"] && verified_map?)
  end

  def self.can_return?
    e=X.actor(R3,[43,44],1,R3_EDGE,R3_STAND,4,R3_NAME)
    return false unless e && L.exact_commands?(e.list,[111,201,412,0],expected(:can_return,R3_ARGS))
    state=K.state
    !!(state && state["shown"] && verified_map?)
  end
end
