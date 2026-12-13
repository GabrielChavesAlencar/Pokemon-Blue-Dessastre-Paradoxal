# frozen_string_literal: true
require_relative "alola_primary_v01_route3_seam"

module BlueAlolaV01MeadowPath
  T=BlueAlolaV01Route3Seam
  K=BlueAlolaV01KukuiZDemo
  X=BlueAlolaV01Route2Beach
  L=BlueAlolaPrimaryV01Lab
  FIELD=:@blue_alola_v01_meadow_path
  CALL="BlueAlolaV01MeadowPath.ask_lillie"
  LILLIE_NAME="Alola V01: Lillie no Prado"
  LILLIE_SPRITE="AlolaV01LillieKanto"
  PORTS={
    into_meadow:[6012,[43,44],2,[21,17],[21,18],8,"Alola V01: Rota 3 para Prado",[0,6036,46,10,4,0]],
    into_route:[6036,[48,36],1,[47,10],[46,10],6,"Alola V01: Prado para Rota 3",[0,6012,21,18,2,0]],
    into_cave:[6036,[48,36],3,[8,29],[8,30],8,"Alola V01: Prado para Seaward Cave",[0,6037,2,8,6,0]],
    out_cave:[6037,[34,27],1,[1,8],[2,8],4,"Alola V01: Seaward para Prado",[0,6036,8,30,2,0]],
  }.freeze

  def self.state
    prior=K.state
    return nil unless prior && prior["shown"]
    expected=prior.merge("asked_lillie"=>true).freeze
    actual=$PokemonGlobal.instance_variable_get(FIELD)
    return prior.merge("asked_lillie"=>false).freeze if actual.nil?
    expected if actual==expected
  end

  def self.parameters(key)
    [[12,"BlueAlolaV01MeadowPath.#{key}?"],PORTS.fetch(key).last,[],[]]
  end

  def self.exact_page?(event,key)
    _,_,_,tile,_,_,name,_=PORTS.fetch(key)
    e=event
    p=e && e.pages.first
    e && [e.name,e.x,e.y]==[name,*tile] && e.pages.length==1 &&
      p.trigger==0 && p.graphic.opacity==0 &&
      L.exact_commands?(p.list,[111,201,412,0],parameters(key))
  end

  def self.ready?
    r,m,c=[6012,6036,6037].map { |id| "Data/Map#{id}.rxdata" }
    return false unless [r,m,c].all? { |f| File.file?(f) }
    stamp=[r,m,c].map { |f| [File.size(f),File.mtime(f)] }
    return @ready if @stamp==stamp
    route,meadow,cave=[r,m,c].map { |f| load_data(f) }
    @ready=!!([route.width,route.height]==[43,44] && [meadow.width,meadow.height]==[48,36] &&
      [cave.width,cave.height]==[34,27] && route.tileset_id==meadow.tileset_id &&
      route.tileset_id!=cave.tileset_id &&
      exact_page?(route.events[2],:into_meadow) && exact_page?(meadow.events[1],:into_route) &&
      exact_page?(meadow.events[3],:into_cave) && exact_page?(cave.events[1],:out_cave))
    @stamp=stamp
    @ready
  rescue Errno::ENOENT,TypeError,NoMethodError,ArgumentError
    false
  end

  def self.allowed?(key)
    *actor,args=PORTS.fetch(key)
    mark=state
    return false unless mark && ready?
    return false if [:into_cave,:out_cave].include?(key) && !mark["asked_lillie"]
    event=X.actor(*actor)
    valid=event && args==parameters(key)[1] && L.exact_commands?(event.list,[111,201,412,0],parameters(key))
    if valid && key==:into_route && defined?(BlueAlolaV01Route3Hau)
      BlueAlolaV01Route3Hau.prepare_arrival!
    end
    valid
  end

  def self.into_meadow?; allowed?(:into_meadow); end
  def self.into_route?; allowed?(:into_route); end
  def self.into_cave?; allowed?(:into_cave); end
  def self.out_cave?; allowed?(:out_cave); end

  def self.lillie_actor?
    e=X.actor(6036,[48,36],2,[43,9],[43,10],8,LILLIE_NAME)
    e && L.actor?(2,LILLIE_NAME,43,9,LILLIE_SPRITE) && L.exact_commands?(e.list,[355,0],[[CALL],[]])
  end

  def self.tell(line); pbMessage(line.dup); end

  def self.ask_lillie
    mark=state
    return :unavailable unless mark && ready? && lillie_actor?
    tell("Lillie: Nebby entrou naquele buraco na parede! Você pode ir atrás dele?")
    return :unavailable unless state==mark && lillie_actor?
    return :reminder if mark["asked_lillie"]
    $PokemonGlobal.instance_variable_set(FIELD,mark.merge("asked_lillie"=>true).freeze)
    :requested
  end
end
