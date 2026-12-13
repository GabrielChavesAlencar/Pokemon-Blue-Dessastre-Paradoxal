# frozen_string_literal: true
require_relative "alola_primary_v01_route3_bridge"

module BlueAlolaV01Route3Return
  B=BlueAlolaV01Route3Bridge
  X=BlueAlolaV01Route2Beach
  L=BlueAlolaPrimaryV01Lab
  PORTS={
    into_route1:[6012,[43,44],5,[33,43],[33,42],2,
      "Alola V01: Sul da Rota 3 para Rota 1",[0,6010,19,3,2,0]],
    into_route3:[6010,[68,65],105,[19,2],[19,3],8,
      "Alola V01: Rota 1 para sul da Rota 3",[0,6012,33,42,8,0]],
  }.freeze

  def self.args(key)
    [[12,"BlueAlolaV01Route3Return.#{key}?"],PORTS.fetch(key).last,[],[]]
  end

  def self.exact_page?(event,key)
    _,_,_,tile,_,_,name,_=PORTS.fetch(key)
    page=event && event.pages.first
    event && [event.name,event.x,event.y]==[name,*tile] && event.pages.length==1 &&
      page.trigger==0 && page.graphic.opacity==0 &&
      L.exact_commands?(page.list,[111,201,412,0],args(key))
  end

  def self.ready?
    r1,r3=[6010,6012].map { |id| "Data/Map#{id}.rxdata" }
    return false unless File.file?(r1) && File.file?(r3)
    stamp=[r1,r3].map { |f| [File.size(f),File.mtime(f)] }
    return @ready if @stamp==stamp
    a,b=[r1,r3].map { |f| load_data(f) }
    @ready=!!([a.width,a.height,b.width,b.height]==[68,65,43,44] &&
      a.tileset_id==b.tileset_id && exact_page?(a.events[105],:into_route3) &&
      exact_page?(b.events[5],:into_route1) && a.events[4] &&
      [a.events[4].x,a.events[4].y]==[8,3])
    @stamp=stamp
    @ready
  rescue Errno::ENOENT,TypeError,NoMethodError,ArgumentError
    false
  end

  def self.allowed?(key)
    return false unless ready? && B.released?
    *actor,_=PORTS.fetch(key)
    e=X.actor(*actor)
    e && L.exact_commands?(e.list,[111,201,412,0],args(key))
  end

  def self.into_route1?; allowed?(:into_route1); end
  def self.into_route3?; allowed?(:into_route3); end
end
