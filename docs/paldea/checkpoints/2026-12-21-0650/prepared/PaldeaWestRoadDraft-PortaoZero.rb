# frozen_string_literal: true
# Unmounted prototype. No save or global map writes.
module PaldeaWestRoadDraft
  ROWS={
    porto_road: [8007,49,15,48,15,8019,50,45,8,"Trilha para Medali"].freeze,
    from_porto: [8019,49,45,50,45,8007,47,15,6,"Voltar a Porto Marinada"].freeze,
    towards_west3: [8019,64,13,63,13,8020,42,34,8,"Trilha para o Oeste 3 e Medali"].freeze,
    from_west2: [8020,43,34,43,35,8019,63,13,4,"Voltar ao Oeste 2"].freeze,
  }.freeze
  def self.prepare(verified:,maps:,isolated_copy:)
    return nil unless isolated_copy.equal?(true) && verified.respond_to?(:call) && maps.respond_to?(:fetch)
    needed=[8007,8019,8020,8009]
    return nil unless needed.all? { |mid| verified.call(mid)==true }
    staged={}
    ROWS.each do |key,row|
      a,x,y,sx,sy,b,dx,dy,direction,label=row
      source=maps.fetch(a); target=maps.fetch(b)
      return nil unless source.is_a?(RPG::Map) && target.is_a?(RPG::Map)
      return nil unless dry?(source,x,y) && dry?(source,sx,sy) && dry?(target,dx,dy)
      return nil if source.events.values.any? { |other| [other.x,other.y]==[x,y] }
      return nil if target.events.values.any? { |other| [other.x,other.y]==[dx,dy] }
      pool=(staged[a] ||= {})
      e=RPG::Event.new(x,y)
      e.id=((source.events.keys+pool.keys).max || 0)+1
      e.name="Paldea: "+label+" [QA]"
      page=e.pages.fetch(0)
      page.trigger=[:porto_road,:from_west2].include?(key) ? 0 : 1
      page.through=true
      page.graphic.character_name=[:porto_road,:from_west2].include?(key) ? "PaldeaWestRoadSignQA" : ""
      page.direction_fix=true
      guard="PaldeaWestRoadDraft.allow?(:#{key},@event_id,get_character(0))"
      page.list=[
        RPG::EventCommand.new(111,0,[12,guard]),
        RPG::EventCommand.new(201,1,[0,b,dx,dy,direction,0]),
        RPG::EventCommand.new(412,0,[]),
        RPG::EventCommand.new(0,0,[])
      ]
      pool[e.id]=e
    end
    staged
  rescue KeyError,ArgumentError,TypeError
    nil
  end

  def self.dry?(map,x,y)
    x>=0 && y>=0 && x<map.width && y<map.height &&
      map.data[x,y,0]==385 && map.data[x,y,1]==0 && map.data[x,y,2]==0
  end

  def self.allow?(key,id,event)
    # Absent explicit isolated admission means no travel, even if source is loaded manually.
    return false unless defined?(PaldeaWestRoadDraftProfile) && PaldeaWestRoadDraftProfile.active? == true
    row=ROWS[key]
    return false unless row && $game_map && $game_player && event && $game_temp &&
      !$game_temp.in_battle && !$game_temp.player_transferring && !$PokemonGlobal&.surfing
    return false if key==:porto_road && !(defined?(PaldeaTreasureHunt) && PaldeaTreasureHunt.briefed?($PokemonGlobal))
    a,x,y,sx,sy,b,_dx,_dy,_dir,label=row
    hero=$game_player
    at_gate = if key==:porto_road
      hero.y==y && ((hero.x==sx && hero.direction==6) || (hero.x==x+1 && hero.direction==4))
    elsif key==:from_west2
      # This sign lies on the only southbound bridge approach. Walking past it must not return to West Two.
      ([hero.x,hero.y,hero.direction]==[sx,sy,8]) ||
        ([hero.x,hero.y,hero.direction]==[x-1,y,6])
    else
      [hero.x,hero.y]==[x,y]
    end
    $game_map.map_id==a && PaldeaWestRoadDraftProfile.admitted?(a,b)==true &&
      event.equal?($game_map.events[id]) && [event.x,event.y]==[x,y] &&
      at_gate && event.name=="Paldea: "+label+" [QA]"
  end
end
