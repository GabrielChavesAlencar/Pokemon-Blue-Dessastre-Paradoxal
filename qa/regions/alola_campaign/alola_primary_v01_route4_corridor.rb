# frozen_string_literal: true
require_relative "alola_primary_v01_heahea_story"

module BlueAlolaV01Route4Corridor
  H=BlueAlolaV01HeaheaStory
  X=BlueAlolaV01Route2Beach
  L=BlueAlolaPrimaryV01Lab
  GATE="Alola V01: Cancela sul de Paniola"
  PORTS={
    into_route4:[6002,[88,40],9,[48,22],[47,22],6,"Alola V01: Rota 4 a partir de Heahea",[0,6013,1,29,6,0]],
    into_city:[6013,[44,34],1,[0,29],[1,29],4,"Alola V01: Rota 4 para Heahea",[0,6002,47,22,4,0]],
    into_valley:[6013,[44,34],2,[7,2],[7,3],8,"Alola V01: Rota 4 para Vale Pikachu",[0,6042,25,32,8,0]],
    into_town:[6013,[44,34],3,[36,3],[36,4],8,"Alola V01: Rota 4 para Paniola",[0,6003,26,40,8,0]],
    out_valley:[6042,[44,34],1,[25,33],[25,32],2,"Alola V01: Vale Pikachu para Rota 4",[0,6013,7,3,2,0]],
    out_town:[6003,[44,42],1,[26,41],[26,40],2,"Alola V01: Paniola para Rota 4",[0,6013,36,4,2,0]],
  }.freeze

  def self.unlocked?
    st=H.state
    st && st["heahea"]=="route4"
  end

  def self.parts(key)
    [[12,"BlueAlolaV01Route4Corridor.#{key}?"],PORTS.fetch(key).last,[],[]]
  end

  def self.exact_port?(e,key)
    _,_,_,tile,_,_,name,_=PORTS.fetch(key)
    p=e && e.pages.first
    e && p && e.pages.length==1 && [e.name,e.x,e.y]==[name,*tile] &&
      p.trigger==0 && p.graphic.opacity==0 && L.exact_commands?(p.list,[111,201,412,0],parts(key))
  end

  def self.gate_page?(e)
    return false unless e && [e.name,e.x,e.y]==[GATE,26,38] && e.pages.length==2
    a,b=e.pages
    a.graphic.tile_id==1446 && a.trigger==0 && !a.through && !a.condition.self_switch_valid &&
      L.exact_commands?(a.list,[355,0],[["BlueAlolaV01Route4Corridor.open_gate"],[]]) &&
      b.graphic.tile_id==0 && b.through && b.condition.self_switch_valid && b.condition.self_switch_ch=="A"
  end

  def self.ready?
    ids=[6002,6013,6003,6042]
    paths=ids.map { |id| "Data/Map#{id}.rxdata" }
    return false unless paths.all? { |f| File.file?(f) }
    stamp=paths.map { |f| [File.size(f),File.mtime(f)] }
    return @ready if @stamp==stamp
    maps=ids.zip(paths.map { |f| load_data(f) }).to_h
    @ready=!!(maps.values.map(&:tileset_id).uniq.length==1 &&
      PORTS.all? { |key,(mid,size,id,_,_,_,_,_)|
        m=maps.fetch(mid)
        [m.width,m.height]==size && exact_port?(m.events[id],key)
      })
    @ready&&=gate_page?(maps.fetch(6003).events[2])
    @stamp=stamp
    @ready
  rescue Errno::ENOENT,TypeError,NoMethodError,ArgumentError
    false
  end

  def self.permit?(key)
    return false unless unlocked? && ready?
    *actor,_=PORTS.fetch(key)
    e=X.actor(*actor)
    e && L.exact_commands?(e.list,[111,201,412,0],parts(key))
  end
  def self.into_route4?; permit?(:into_route4); end
  def self.into_city?; permit?(:into_city); end
  def self.into_valley?; permit?(:into_valley); end
  def self.into_town?; permit?(:into_town); end
  def self.out_valley?; permit?(:out_valley); end
  def self.out_town?; permit?(:out_town); end

  def self.open_gate
    return false unless unlocked? && ready?
    event=X.actor(6003,[44,42],2,[26,38],[26,39],8,GATE)
    return false unless event && event.tile_id==1446 && !event.through &&
      L.exact_commands?(event.list,[355,0],[["BlueAlolaV01Route4Corridor.open_gate"],[]]) &&
      !$game_self_switches[[6003,2,"A"]]
    $game_self_switches[[6003,2,"A"]]=true
    $game_map.need_refresh=true
    true
  end
end
